"""
判题模块
支持 choice / judge / fill / short / code 五种题型
"""
from kg_loader import get_question


def judge_answer(question_id: str, student_answer: str) -> dict:
    """
    判断学生答案是否正确
    返回 {"correct": bool, "correct_answer": str, "question": dict}
    """
    q = get_question(question_id)
    if not q:
        return {"correct": False, "correct_answer": "", "question": {}}

    correct_answer = str(q.get("answer", "")).strip()
    student = str(student_answer).strip()
    q_type = q.get("type", "")

    if q_type == "choice":
        # 单选：大小写不敏感
        correct = student.upper() == correct_answer.upper()

    elif q_type == "judge":
        # 判断题：true/false，兼容中文"对/错"
        mapping = {"对": "true", "错": "false", "正确": "true", "错误": "false"}
        normalized = mapping.get(student.lower(), student.lower())
        correct = normalized == correct_answer.lower()

    elif q_type in ("fill", "short", "code"):
        # 填空/简答/代码：关键词匹配（包含即得分）
        correct = _keyword_match(student, correct_answer)

    else:
        correct = student.lower() == correct_answer.lower()

    return {
        "correct": correct,
        "correct_answer": correct_answer,
        "question": q,
    }


def _keyword_match(student: str, correct: str) -> bool:
    """简单关键词匹配：学生答案包含正确答案的核心词即视为正确"""
    # 取正确答案中最长的连续中文/英文片段作为关键词
    keywords = [w.strip() for w in correct.replace("，", " ").replace(",", " ").split() if len(w.strip()) > 1]
    if not keywords:
        return student.strip().lower() == correct.strip().lower()
    # 只要包含任意一个关键词即得分（宽松判定，适合简答）
    student_lower = student.lower()
    return any(kw.lower() in student_lower for kw in keywords)
