"""
services/rag_chat_service.py - 助教对话 RAG 服务

流程：
  1. 从 knowledge_points 表加载全量知识点 (name, description, detail)
  2. 对用户问题做关键词检索，取 Top-K 最相关知识点作为上下文
  3. 将上下文 + 多轮历史拼入 prompt，调用 Ollama qwen:7b 生成回答
  4. 返回 (answer, retrieved_names) 供路由层持久化和响应
"""

import re
from models.db import get_db


# ── 检索参数 ──────────────────────────────────────────────────────────────────
DEFAULT_TOP_K = 3


# ── 1. 关键词分词 ─────────────────────────────────────────────────────────────

def _tokenize(text: str) -> set[str]:
    tokens = re.split(r'[\s，。！？、；：""''【】（）\(\)\[\],.!?;:]+', text)
    return {t.strip() for t in tokens if len(t.strip()) > 1}


# ── 2. 从数据库检索相关知识点 ─────────────────────────────────────────────────

def retrieve_knowledge(query: str, top_k: int = DEFAULT_TOP_K) -> list[dict]:
    """
    对 knowledge_points 表做关键词匹配，返回最相关的 Top-K 条记录。

    评分：name命中 +3，description命中 +2，detail命中 +1；
          整串子串命中额外加分。
    """
    db = get_db()
    rows = db.execute(
        "SELECT name, description, detail FROM knowledge_points"
    ).fetchall()

    query_tokens = _tokenize(query)
    query_lower = query.lower()

    scored = []
    for row in rows:
        name = (row["name"] or "").lower()
        desc = (row["description"] or "").lower()
        detail = (row["detail"] or "").lower()

        score = 0.0
        if query_lower in name:
            score += 10
        if query_lower in desc:
            score += 5
        if query_lower in detail:
            score += 2

        for tok in query_tokens:
            tok_l = tok.lower()
            if tok_l in name:
                score += 3
            if tok_l in desc:
                score += 2
            if tok_l in detail:
                score += 1

        if score > 0:
            scored.append((score, dict(row)))

    scored.sort(key=lambda x: x[0], reverse=True)
    return [kp for _, kp in scored[:top_k]]


# ── 3. 构建 RAG Prompt ────────────────────────────────────────────────────────

def _build_rag_prompt(query: str, retrieved: list[dict]) -> str:
    if retrieved:
        parts = []
        for i, kp in enumerate(retrieved, 1):
            part = f"【知识点{i}】{kp['name']}\n"
            if kp.get("description"):
                part += f"概述：{kp['description']}\n"
            if kp.get("detail"):
                part += f"详细内容：\n{kp['detail']}\n"
            parts.append(part)
        context = "\n".join(parts)
    else:
        context = "（未检索到匹配知识点，请结合机器学习通用知识回答）"

    return f"""以下是从机器学习课程知识库中检索到的相关内容：

{context}

---

学生提问：{query}

请基于以上知识库内容，用中文给出清晰、准确、有深度的回答。
- 先直接回答问题的核心要点
- 再结合知识库内容补充详细解释
- 如有必要，给出公式或例子帮助理解
- 使用 Markdown 格式，结构清晰"""


# ── 4. 主入口 ─────────────────────────────────────────────────────────────────

def rag_chat(query: str, history_ctx: list[dict], top_k: int = DEFAULT_TOP_K) -> tuple[str, list[str]]:
    """
    Args:
        query:       用户本轮问题
        history_ctx: 多轮历史 [{"role": "user"/"assistant", "content": "..."}]
        top_k:       检索知识点数量

    Returns:
        (answer_text, retrieved_kp_names)
    """
    from utils.ollama import chat_completion

    retrieved = retrieve_knowledge(query, top_k=top_k)
    user_prompt = _build_rag_prompt(query, retrieved)

    messages = [
        {
            "role": "system",
            "content": (
                "你是一位机器学习课程的专业AI助教，擅长用深入浅出的方式解释机器学习概念。"
                "请基于提供的知识库内容给出准确、有条理的中文回答，使用 Markdown 格式。"
            ),
        }
    ]
    messages.extend(history_ctx)
    messages.append({"role": "user", "content": user_prompt})

    answer = chat_completion(messages, temperature=0.7, max_tokens=1536)
    retrieved_names = [kp["name"] for kp in retrieved]
    return answer, retrieved_names
