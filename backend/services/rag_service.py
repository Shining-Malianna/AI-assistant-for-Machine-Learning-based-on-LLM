"""
services/rag_service.py - RAG 检索 + Ollama 生成错题解析
从 ml_course.db 检索知识点、错误类型、诊断规则，调用 Ollama qwen:7b 生成详细解析
"""
import json
from models.db import get_db, row_to_dict
from utils.ollama import chat_completion


def generate_rag_analysis(question_id: str) -> str:
    """
    为指定题目生成详细的错题解析

    Args:
        question_id: 题目ID

    Returns:
        Ollama 生成的解析文本
    """
    db = get_db()

    # 1. 查询题目信息
    question = db.execute(
        """
        SELECT question_id, question_text, options, correct_answer,
               knowledge_point, chapter
        FROM questions WHERE question_id = ?
        """,
        (question_id,)
    ).fetchone()

    if not question:
        return "题目不存在"

    q_dict = row_to_dict(question)

    # 2. 查询知识点详情
    kp_name = question["knowledge_point"]
    kp_info = db.execute(
        """
        SELECT name, description, detail FROM knowledge_points
        WHERE name = ?
        """,
        (kp_name,)
    ).fetchone()

    kp_description = ""
    kp_detail = ""
    if kp_info:
        kp_description = kp_info["description"] or ""
        kp_detail = kp_info["detail"] or ""

    # 3. 查询相关错误类型
    all_errors = db.execute("SELECT description, strategy, related_kp FROM errors").fetchall()

    errors_context = ""
    for err in all_errors:
        try:
            related_kp = json.loads(err["related_kp"]) if err["related_kp"] else []
            if kp_name in related_kp or any(kp_name in rk for rk in related_kp):
                errors_context += f"- {err['description']}\n  纠正策略：{err['strategy']}\n"
        except (json.JSONDecodeError, TypeError):
            pass

    if not errors_context:
        errors_context = "暂无相关错误类型记录"

    # 4. 查询诊断规则
    diagnosis_rules = db.execute("SELECT criteria, analysis, suggestion FROM diagnosis_rules").fetchall()

    diagnosis_context = ""
    for rule in diagnosis_rules:
        diagnosis_context += f"- {rule['criteria']}: {rule['analysis']}\n"

    if not diagnosis_context:
        diagnosis_context = "暂无诊断规则"

    # 5. 构建 prompt
    options_str = ""
    if q_dict.get("options"):
        if isinstance(q_dict["options"], list):
            options_str = "\n".join([f"{chr(65+i)}. {opt}" for i, opt in enumerate(q_dict["options"])])
        else:
            options_str = str(q_dict["options"])

    prompt = f"""你是机器学习课程的AI助教，请对以下错题进行详细解析。

【题目信息】
题目：{q_dict.get('question_text', '')}
选项：
{options_str}
正确答案：{q_dict.get('correct_answer', '')}
所属章节：{q_dict.get('chapter', '')}
考查知识点：{kp_name}

【知识点参考资料】
{kp_description}

{kp_detail}

【常见错误类型】
{errors_context}

【诊断规则参考】
{diagnosis_context}

请从以下角度给出详细解析：
1. 正确答案解释（为什么选这个）
2. 该知识点的核心概念
3. 常见误区提醒
4. 学习建议"""

    # 6. 调用 Ollama 生成解析
    messages = [
        {
            "role": "system",
            "content": "你是一位经验丰富的机器学习课程讲师，擅长用清晰、深入的方式解释复杂概念。"
        },
        {
            "role": "user",
            "content": prompt
        }
    ]

    analysis = chat_completion(messages, temperature=0.7, max_tokens=2048)
    return analysis
