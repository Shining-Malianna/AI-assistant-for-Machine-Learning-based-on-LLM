#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
RAG Pipeline with 本地 LLM 语义分块 + Ollama Embedding + Ollama生成
流程：PDF → OCR → 清洗 → qwen:7b语义分块 → qwen:7b Embedding → FAISS索引 → 检索 → LLM生成
"""

import os
import re
import io
import json
import numpy as np
import requests
import faiss
from typing import List, Tuple

try:
    import fitz
    import pytesseract
    from PIL import Image
    HAS_PDF_TOOLS = True
except ImportError:
    HAS_PDF_TOOLS = False

# ============ 配置 ============
OLLAMA_API = "http://localhost:11434/api"
OLLAMA_MODEL = "qwen:7b"
OLLAMA_CHUNK_MODEL = "qwen:7b"  # 用 qwen 做语义分块，中文理解更准
PDF_PATH = "/home/shiki/ml_sources/zzh.pdf"
DATA_DIR = os.path.join(os.path.dirname(__file__), "data")
CHUNKS_FILE = os.path.join(DATA_DIR, "chunks.json")
EMBEDDINGS_FILE = os.path.join(DATA_DIR, "embeddings.npy")

os.makedirs(DATA_DIR, exist_ok=True)

# ============ Ollama Embedding ============
def local_embed(texts: List[str]) -> np.ndarray:
    """使用本地 Ollama qwen:7b 批量生成语义向量"""
    embeddings = []
    for i, text in enumerate(texts):
        print(f"  embedding {i+1}/{len(texts)}...", end="\r")
        resp = requests.post(
            f"{OLLAMA_API}/embed",
            json={"model": OLLAMA_MODEL, "input": text},
            timeout=120
        )
        resp.raise_for_status()
        vec = resp.json()["embeddings"][0]
        embeddings.append(vec)
    print()
    return np.array(embeddings, dtype=np.float32)

# ============ DeepSeek 语义分块 ============
def deepseek_chunk_batch(text_batch: str) -> List[str]:
    """
    调用本地 Ollama llama3 对单批文本做语义分块。
    """
    system_prompt = (
        "你是文本处理专家，处理OCR扫描的中文机器学习教材。"
        "将输入文本按语义完整性切分，每块约200字。规则：\n"
        "1. 不在句子中间截断\n"
        "2. 忽略OCR乱码（无意义字母串、乱码符号）\n"
        "3. 数学公式与说明文字放同一块\n"
        "4. 只输出JSON数组，不含其他文字\n"
        '示例：["第一块内容", "第二块内容"]'
    )
    user_prompt = f"切分以下OCR文本为语义完整的块（每块约200字），输出JSON数组：\n\n{text_batch}"

    payload = {
        "model": OLLAMA_CHUNK_MODEL,
        "prompt": user_prompt,
        "system": system_prompt,
        "stream": False,
        "temperature": 0.1,
    }

    resp = requests.post(f"{OLLAMA_API}/generate", json=payload, timeout=120)
    resp.raise_for_status()
    content = resp.json().get("response", "").strip()

    # 解析 JSON 数组，兼容 ```json``` 包裹
    try:
        match = re.search(r'\[.*\]', content, re.DOTALL)
        if match:
            chunks = json.loads(match.group())
            return [c.strip() for c in chunks if isinstance(c, str) and len(c.strip()) >= 20]
    except (json.JSONDecodeError, ValueError):
        pass

    # 回退：按换行分割
    return [line.strip() for line in content.split('\n') if len(line.strip()) >= 20]


def chunk_text_with_deepseek(text: str, batch_size: int = 800, overlap: int = 100) -> List[str]:
    """
    将长文本分批发给本地 llama3 做语义分块。
    batch_size 控制在 800 字（约 600 token），避免超出 llama3 上下文。
    """
    all_chunks = []
    pos = 0
    total = len(text)
    batch_num = 0

    while pos < total:
        end = min(pos + batch_size, total)

        # 在句子边界截断，避免切断语义
        if end < total:
            for punct in ['。', '！', '？', '\n', '.', '!', '?', '；']:
                last = text.rfind(punct, pos + batch_size // 2, end)
                if last != -1:
                    end = last + 1
                    break

        batch = text[pos:end]
        batch_num += 1
        print(f"  DeepSeek分块 批次{batch_num} (位置 {pos}-{end}/{total})...", end="\r")

        try:
            chunks = deepseek_chunk_batch(batch)
            all_chunks.extend(chunks)
        except Exception as e:
            print(f"\n  批次{batch_num}失败 ({e})，使用规则分块回退")
            fallback = [s.strip() for s in re.split(r'[。！？\n]', batch) if len(s.strip()) >= 20]
            all_chunks.extend(fallback)

        # 下一批从 end-overlap 开始，保留边界上下文
        pos = end - overlap if end < total else total

    print(f"\n  共生成 {len(all_chunks)} 个原始块")

    # 去重：相邻批次重叠可能导致前50字相同
    seen = set()
    unique = []
    for c in all_chunks:
        key = c[:50]
        if key not in seen:
            seen.add(key)
            unique.append(c)

    print(f"  去重后 {len(unique)} 个块")
    return unique


# ============ Ollama 生成 ============
def ollama_generate(prompt: str, system_prompt: str = "") -> str:
    """调用 Ollama 本地模型生成答案"""
    payload = {
        "model": OLLAMA_MODEL,
        "prompt": prompt,
        "stream": False,
        "temperature": 0.3,
    }
    if system_prompt:
        payload["system"] = system_prompt

    print("   等待Ollama响应...")
    resp = requests.post(f"{OLLAMA_API}/generate", json=payload, timeout=180)
    resp.raise_for_status()
    return resp.json().get("response", "").strip()


# ============ PDF 提取 ============
def extract_text_from_pdf(pdf_path: str, start_page: int = 52, end_page: int = 67) -> str:
    if not HAS_PDF_TOOLS:
        return None
    if not os.path.exists(pdf_path):
        print(f"PDF不存在: {pdf_path}")
        return None

    doc = fitz.open(pdf_path)
    texts = []
    for page_num in range(start_page, min(end_page, len(doc))):
        page = doc[page_num]
        rect = page.rect
        # 裁剪：去页眉(上20%)、页脚(下10%)、左右边距(各10%)
        clip = fitz.Rect(
            rect.width * 0.1,
            rect.height * 0.2,
            rect.width * 0.9,
            rect.height * 0.9
        )
        pix = page.get_pixmap(dpi=200, clip=clip)
        img = Image.open(io.BytesIO(pix.tobytes()))
        text = pytesseract.image_to_string(
            img,
            lang="chi_sim+eng",
            config="--oem 3 --psm 6"
        )
        texts.append(text)

    print(f"✅ 提取{len(texts)}页文本")
    return "\n".join(texts)


# ============ 清洗 ============
def clean_text(text: str) -> str:
    lines = text.split("\n")
    clean_lines = []
    for line in lines:
        line = line.strip()
        if not line or len(line) < 3:
            continue
        # 有效字符占比低于20%视为乱码行
        valid_chars = len(re.findall(r'[\u4e00-\u9fff\w]', line))
        if valid_chars / len(line) < 0.2:
            continue
        clean_lines.append(line)

    text = "\n".join(clean_lines)
    text = re.sub(r'\n{3,}', '\n\n', text)  # 保留段落结构
    return text.strip()


# ============ 持久化 ============
def save_data(chunks: List[str], embeddings: np.ndarray):
    with open(CHUNKS_FILE, "w", encoding="utf-8") as f:
        json.dump(chunks, f, ensure_ascii=False, indent=2)
    np.save(EMBEDDINGS_FILE, embeddings)
    print(f"✅ 已保存 {len(chunks)} 个分块 → {CHUNKS_FILE}")
    print(f"✅ 已保存向量矩阵 {embeddings.shape} → {EMBEDDINGS_FILE}")

def load_data() -> Tuple[List[str], np.ndarray]:
    with open(CHUNKS_FILE, "r", encoding="utf-8") as f:
        chunks = json.load(f)
    embeddings = np.load(EMBEDDINGS_FILE)
    print(f"✅ 加载 {len(chunks)} 个分块，向量维度 {embeddings.shape}")
    return chunks, embeddings

def data_exists() -> bool:
    return os.path.exists(CHUNKS_FILE) and os.path.exists(EMBEDDINGS_FILE)


# ============ FAISS 检索 ============
def build_index(embeddings: np.ndarray) -> faiss.Index:
    dim = embeddings.shape[1]
    index = faiss.IndexFlatIP(dim)  # 内积 = 归一化后的余弦相似度
    norms = np.linalg.norm(embeddings, axis=1, keepdims=True)
    norm_emb = embeddings / (norms + 1e-8)
    index.add(norm_emb)
    return index

def retrieve(query: str, chunks: List[str], embeddings: np.ndarray, k: int = 3) -> List[Tuple[str, float]]:
    query_vec = local_embed([query])[0]
    query_vec = query_vec / (np.linalg.norm(query_vec) + 1e-8)

    index = build_index(embeddings)
    D, I = index.search(np.array([query_vec], dtype=np.float32), k=k)

    return [(chunks[i], float(D[0][idx])) for idx, i in enumerate(I[0])]


# ============ RAG 生成 ============
def rag_generate(query: str, context_chunks: List[str]) -> str:
    context = "\n\n".join([f"【片段{i+1}】\n{chunk}" for i, chunk in enumerate(context_chunks)])

    system_prompt = (
        "你是机器学习领域的教学助手，专注于线性回归等统计学习方法。"
        "参考文档来自OCR扫描，可能有乱码，请忽略乱码，提取有意义的内容回答问题。"
        "回答准确清晰，用自己的语言解释，不直接复制乱码文本。"
        "若文档内容不足，基于线性回归基础知识作答并说明。"
    )

    prompt = f"""以下是教材参考片段（OCR扫描，部分可能有乱码，忽略即可）：

{context}

---
问题：{query}

请用清晰的语言回答（忽略乱码，基于有效内容作答）："""

    return ollama_generate(prompt, system_prompt)


# ============ Main ============
def main():
    print("=" * 60)
    print("RAG Pipeline - DeepSeek语义分块 + text2vec + FAISS + Ollama")
    print("=" * 60)

    if data_exists():
        print("\n[索引] 发现缓存数据，直接加载...")
        chunks, embeddings = load_data()
    else:
        # Step 1: PDF 提取
        print("\n[1/4] 从PDF提取文本...")
        full_text = extract_text_from_pdf(PDF_PATH)
        if full_text is None:
            print("PDF不可用，使用示例文本")
            full_text = (
                "线性回归是机器学习中最基础的算法之一。给定训练集，线性回归的目标是学得一个线性模型以尽可能准确地预测实值输出。\n"
                "线性回归模型的形式为 f(x) = w^T x + b，其中 w 是权重向量，b 是偏置项。\n\n"
                "求解线性回归参数的常用方法是最小二乘法，即最小化均方误差（MSE）。\n"
                "均方误差对应欧氏距离，最小化均方误差等价于以欧氏距离为优化目标的参数求解。\n\n"
                "对于多元线性回归，可以使用矩阵形式 w* = (X^T X)^{-1} X^T y 求解。\n"
                "当特征数量很多时，可以使用正则化方法如岭回归（Ridge）和Lasso来防止过拟合。\n\n"
                "岭回归在目标函数中加入 L2 正则项，Lasso 加入 L1 正则项。\n"
                "线性模型具有很好的可解释性，权重 w 可以直观反映各特征对预测结果的贡献。\n"
                "对数线性回归（logistic regression）通过将线性回归的输出映射到概率空间，用于分类任务。\n"
            ) * 3

        # Step 2: 清洗
        print("\n[2/4] 清洗文本...")
        cleaned = clean_text(full_text)
        print(f"   文本长度: {len(cleaned)} 字符")

        # Step 3: DeepSeek 语义分块
        print("\n[3/4] DeepSeek语义分块...")
        chunks = chunk_text_with_deepseek(cleaned, batch_size=800, overlap=100)
        print(f"   最终 {len(chunks)} 个块")
        for i, c in enumerate(chunks[:3]):
            print(f"   块{i+1}: {c[:80]}...")

        # Step 4: Embedding
        print(f"\n[4/4] 生成语义向量...")
        embeddings = local_embed(chunks)
        print(f"   向量维度: {embeddings.shape}")

        save_data(chunks, embeddings)

    # 检索测试
    print("\n" + "=" * 60)
    print("检索测试")
    print("=" * 60)

    test_queries = [
        "什么是线性回归",
        "如何求解线性回归的参数",
        "线性回归和逻辑回归的区别",
    ]

    for query in test_queries:
        print(f"\n查询: {query}")
        results = retrieve(query, chunks, embeddings, k=2)
        print("相关片段 (相似度越高越好):")
        for i, (chunk, score) in enumerate(results):
            print(f"  [{i+1}] 相似度={score:.4f}  {chunk[:100]}...")

    # RAG 问答
    print("\n" + "=" * 60)
    print("RAG问答演示")
    print("=" * 60)

    qa_pairs = [
        "什么是线性回归？它的基本形式是什么？",
        "如何用最小二乘法求解线性回归参数？",
    ]

    for question in qa_pairs:
        print(f"\n问题: {question}")
        context_chunks = [chunk for chunk, _ in retrieve(question, chunks, embeddings, k=3)]
        answer = rag_generate(question, context_chunks)
        print(f"答案:\n{answer}\n")

    print("=" * 60)
    print("完成！")

if __name__ == "__main__":
    main()
