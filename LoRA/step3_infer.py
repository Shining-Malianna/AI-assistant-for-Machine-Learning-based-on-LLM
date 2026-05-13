"""
任务三 + 四：推理阶段 + 最小 Demo
用法：python step3_infer.py "什么是梯度下降？"
依赖：pip install requests
"""
import sys
import sqlite3
import requests

# ── 路径配置 ──────────────────────────────────────────────────────────────
OLLAMA_URL  = "http://localhost:11434/api/generate"
OLLAMA_MODEL = "qwen:7b"          # ollama 中的模型名
DB_PATH     = "/home/shiki/26graduate/DB/ml_course.db"
MAX_NEW_TOKENS = 512

# ── 1. 数据库关键词检索 ───────────────────────────────────────────────────
def retrieve(query: str, top_k: int = 3) -> str:
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    results = []

    # 提取关键词（简单按空格/标点切分，取最长词）
    import re
    keywords = re.findall(r'[\u4e00-\u9fa5a-zA-Z0-9]+', query)
    keywords = sorted(keywords, key=len, reverse=True)[:3]

    for kw in keywords:
        # 搜知识点
        cur.execute(
            "SELECT name, description FROM knowledge_points WHERE name LIKE ? OR description LIKE ? LIMIT 2",
            (f"%{kw}%", f"%{kw}%")
        )
        for name, desc in cur.fetchall():
            results.append(f"[知识点] {name}：{(desc or '')[:200]}")

        # 搜题目
        cur.execute(
            "SELECT question_text, correct_answer FROM questions WHERE question_text LIKE ? OR knowledge_point LIKE ? LIMIT 2",
            (f"%{kw}%", f"%{kw}%")
        )
        for qtext, ans in cur.fetchall():
            results.append(f"[例题] {qtext[:150]} （答案：{ans}）")

        if len(results) >= top_k:
            break

    conn.close()
    # 去重并截取 top_k
    seen, unique = set(), []
    for r in results:
        if r not in seen:
            seen.add(r)
            unique.append(r)
        if len(unique) >= top_k:
            break

    return "\n".join(unique) if unique else "（未检索到相关课程内容）"

# ── 2. 构造 Prompt ────────────────────────────────────────────────────────
def build_prompt(question: str, context: str) -> str:
    return (
        "【助教设定】\n"
        "你是机器学习助教，回答必须：\n"
        "- 结构清晰\n"
        "- 包含错误分析\n"
        "- 面向本科生\n\n"
        f"【课程知识】\n{context}\n\n"
        f"【问题】\n{question}\n\n"
        "### 回答:\n"
    )

# ── 3. 调用 ollama API 推理 ───────────────────────────────────────────────
def ask(question: str) -> str:
    context = retrieve(question)
    prompt  = build_prompt(question, context)

    resp = requests.post(OLLAMA_URL, json={
        "model": OLLAMA_MODEL,
        "prompt": prompt,
        "stream": False,
        "options": {
            "num_predict": MAX_NEW_TOKENS,
            "temperature": 0.7,
            "top_p": 0.9,
            "repeat_penalty": 1.1,
        }
    }, timeout=120)
    resp.raise_for_status()
    return resp.json()["response"]

# ── 5. Demo 入口 ──────────────────────────────────────────────────────────
if __name__ == "__main__":
    question = sys.argv[1] if len(sys.argv) > 1 else "什么是梯度下降？"
    print(f"\n问题：{question}\n")
    print("─" * 50)
    answer = ask(question)
    print(answer)
