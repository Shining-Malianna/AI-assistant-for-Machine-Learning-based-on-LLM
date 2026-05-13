"""
RAG/rag_chat.py - 机器学习AI助教 RAG 问答脚本（独立可运行）

原理：
  1. 从 ml_course.db 的 knowledge_points 表读取所有知识点 (name, description, detail)
  2. 对用户问题做关键词匹配，检索最相关的 Top-K 知识点片段
  3. 将检索到的上下文 + 多轮对话历史拼入 prompt
  4. 调用本地 Ollama (qwen:7b) 生成高质量回答

用法：
  python3 RAG/rag_chat.py
  python3 RAG/rag_chat.py --question "什么是梯度下降？"
  python3 RAG/rag_chat.py --top_k 5 --question "L1和L2正则化的区别"
"""

import argparse
import sqlite3
import re
import sys
import httpx
from pathlib import Path

# ── 配置 ─────────────────────────────────────────────────────────────────────
DB_PATH = Path(__file__).parent.parent / "DB" / "ml_course.db"
OLLAMA_BASE_URL = "http://localhost:11434"
OLLAMA_MODEL = "qwen:7b"
DEFAULT_TOP_K = 3


# ── 1. 加载知识点库 ───────────────────────────────────────────────────────────

def load_knowledge_points(db_path: str) -> list[dict]:
    """从数据库读取所有知识点，返回 [{name, description, detail}, ...]"""
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    rows = conn.execute(
        "SELECT name, description, detail FROM knowledge_points"
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


# ── 2. 关键词检索 ─────────────────────────────────────────────────────────────

def _tokenize(text: str) -> set[str]:
    """简单中英文分词：按标点+空格切割，过滤长度<=1的词"""
    tokens = re.split(r'[\s，。！？、；：""''【】（）\(\)\[\],.!?;:]+', text)
    return {t.strip() for t in tokens if len(t.strip()) > 1}


def retrieve(query: str, kps: list[dict], top_k: int = DEFAULT_TOP_K) -> list[dict]:
    """
    对每个知识点计算关键词命中分数，返回 Top-K 最相关的知识点。

    评分规则：
      - 查询词出现在 name 中 +3分
      - 查询词出现在 description 中 +2分
      - 查询词出现在 detail 中 +1分
    """
    query_tokens = _tokenize(query)
    # 也把整段 query 作为子串直接匹配
    query_lower = query.lower()

    scored = []
    for kp in kps:
        name = (kp.get("name") or "").lower()
        desc = (kp.get("description") or "").lower()
        detail = (kp.get("detail") or "").lower()

        score = 0.0

        # 整串子串命中（最高优先级）
        if query_lower in name:
            score += 10
        if query_lower in desc:
            score += 5
        if query_lower in detail:
            score += 2

        # 分词命中
        for tok in query_tokens:
            tok_l = tok.lower()
            if tok_l in name:
                score += 3
            if tok_l in desc:
                score += 2
            if tok_l in detail:
                score += 1

        if score > 0:
            scored.append((score, kp))

    scored.sort(key=lambda x: x[0], reverse=True)
    return [kp for _, kp in scored[:top_k]]


# ── 3. 构建 RAG Prompt ────────────────────────────────────────────────────────

def build_prompt(query: str, retrieved: list[dict]) -> str:
    """拼装检索上下文 + 用户问题"""
    if retrieved:
        context_parts = []
        for i, kp in enumerate(retrieved, 1):
            part = f"【知识点{i}】{kp['name']}\n"
            if kp.get("description"):
                part += f"概述：{kp['description']}\n"
            if kp.get("detail"):
                part += f"详细内容：\n{kp['detail']}\n"
            context_parts.append(part)
        context_str = "\n".join(context_parts)
    else:
        context_str = "（未检索到相关知识点，请根据机器学习通用知识回答）"

    prompt = f"""以下是从机器学习课程知识库中检索到的相关内容：

{context_str}

---

学生提问：{query}

请基于以上知识库内容，用中文给出清晰、准确、有深度的回答。
- 先直接回答问题的核心
- 再结合知识库中的详细内容补充解释
- 如有必要，给出公式或例子帮助理解
- 回答结构清晰，使用 Markdown 格式"""
    return prompt


# ── 4. 调用 Ollama ────────────────────────────────────────────────────────────

def ollama_chat(messages: list[dict], temperature: float = 0.7, max_tokens: int = 1536) -> str:
    with httpx.Client(timeout=180.0) as client:
        resp = client.post(
            f"{OLLAMA_BASE_URL}/api/chat",
            json={
                "model": OLLAMA_MODEL,
                "messages": messages,
                "stream": False,
                "options": {
                    "temperature": temperature,
                    "num_predict": max_tokens,
                },
            },
        )
        resp.raise_for_status()
        return resp.json()["message"]["content"]


# ── 5. 主问答函数 ─────────────────────────────────────────────────────────────

def rag_answer(
    query: str,
    kps: list[dict],
    history: list[dict] | None = None,
    top_k: int = DEFAULT_TOP_K,
) -> tuple[str, list[dict]]:
    """
    Args:
        query:   用户本轮问题
        kps:     全量知识点列表（由 load_knowledge_points 加载）
        history: 多轮对话历史 [{"role": "user"/"assistant", "content": "..."}]
        top_k:   检索返回的知识点数量

    Returns:
        (answer_text, retrieved_kps)
    """
    if history is None:
        history = []

    retrieved = retrieve(query, kps, top_k=top_k)
    user_prompt = build_prompt(query, retrieved)

    messages = [
        {
            "role": "system",
            "content": (
                "你是一位机器学习课程的专业AI助教，擅长用深入浅出的方式解释机器学习概念。"
                "请基于提供的知识库内容给出准确、有条理的中文回答，使用 Markdown 格式。"
            ),
        }
    ]
    messages.extend(history)
    messages.append({"role": "user", "content": user_prompt})

    answer = ollama_chat(messages, temperature=0.7, max_tokens=1536)
    return answer, retrieved


# ── 6. 命令行交互 ─────────────────────────────────────────────────────────────

def interactive_mode(kps: list[dict], top_k: int) -> None:
    print("=== 机器学习AI助教 RAG 对话模式 ===")
    print(f"知识库：{len(kps)} 个知识点 | 模型：{OLLAMA_MODEL} | Top-K：{top_k}")
    print("输入 'quit' 或 Ctrl+C 退出\n")

    history: list[dict] = []
    while True:
        try:
            query = input("你：").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n再见！")
            break

        if not query:
            continue
        if query.lower() in ("quit", "exit", "q"):
            print("再见！")
            break

        answer, retrieved = rag_answer(query, kps, history=history, top_k=top_k)

        # 打印检索到的知识点名称
        if retrieved:
            names = "、".join(kp["name"] for kp in retrieved)
            print(f"\n[检索知识点] {names}")

        print(f"\n助教：{answer}\n")
        print("-" * 60)

        # 更新对话历史（保留最近 10 轮）
        history.append({"role": "user", "content": query})
        history.append({"role": "assistant", "content": answer})
        if len(history) > 20:
            history = history[-20:]


def single_query_mode(query: str, kps: list[dict], top_k: int) -> None:
    print(f"问题：{query}\n")
    answer, retrieved = rag_answer(query, kps, top_k=top_k)

    if retrieved:
        names = "、".join(kp["name"] for kp in retrieved)
        print(f"[检索知识点] {names}\n")

    print(f"助教回答：\n{answer}")


def main():
    parser = argparse.ArgumentParser(description="机器学习AI助教 RAG 问答")
    parser.add_argument("--question", "-q", type=str, default="", help="单次提问（不填则进入交互模式）")
    parser.add_argument("--top_k", "-k", type=int, default=DEFAULT_TOP_K, help=f"检索知识点数量（默认{DEFAULT_TOP_K}）")
    parser.add_argument("--db", type=str, default=str(DB_PATH), help="数据库路径")
    args = parser.parse_args()

    kps = load_knowledge_points(args.db)
    if not kps:
        print("错误：知识点库为空，请检查数据库路径", file=sys.stderr)
        sys.exit(1)

    if args.question:
        single_query_mode(args.question, kps, args.top_k)
    else:
        interactive_mode(kps, args.top_k)


if __name__ == "__main__":
    main()
