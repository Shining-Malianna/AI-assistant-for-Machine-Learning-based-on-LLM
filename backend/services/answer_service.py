"""
services/answer_service.py - 答案提交与做题记录服务
处理答案提交、统计更新、历史记录查询、错误解析
"""
from datetime import datetime, timezone
from models.db import get_db, rows_to_list, row_to_dict


def submit_answers(user_id: str, answers: list[dict]) -> list[dict]:
    """
    批量提交答案，更新 user_answers 表和 questions 统计数据
    使用 UPSERT 处理重复答题情况，精确维护 attempt_count/wrong_count

    Args:
        user_id: 学生ID
        answers: 答案列表 [{"question_id": "q_1_1", "answer": "A"}, ...]
    Returns:
        每题的判题结果列表 [{"question_id", "user_answer", "correct_answer",
                           "is_correct", "knowledge_point", "chapter"}, ...]
    """
    if not answers:
        return []

    db = get_db()

    # 1. 批量查询题目的正确答案和知识点信息（减少DB往返次数）
    qids = [a["question_id"] for a in answers]
    placeholders = ",".join("?" * len(qids))
    rows = db.execute(
        f"SELECT question_id, correct_answer, knowledge_point, chapter "
        f"FROM questions WHERE question_id IN ({placeholders})",
        qids
    ).fetchall()
    question_map = {r["question_id"]: dict(r) for r in rows}

    # 2. 记录时间戳
    timestamp = datetime.now(timezone.utc).isoformat()

    results = []

    for answer_item in answers:
        qid = answer_item["question_id"]
        user_answer = answer_item.get("answer", "")
        question_info = question_map.get(qid)

        if not question_info:
            continue  # 跳过不存在的题目ID

        correct_answer = question_info["correct_answer"]
        is_correct = 1 if user_answer == correct_answer else 0

        # 3. 检查是否已有历史答题记录（用于精确更新统计数据）
        existing = db.execute(
            "SELECT correct FROM user_answers WHERE user_id = ? AND question_id = ?",
            (user_id, qid)
        ).fetchone()

        # 4. UPSERT user_answers（复合主键冲突时更新）
        db.execute(
            """
            INSERT INTO user_answers (user_id, question_id, answer, correct, timestamp)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(user_id, question_id) DO UPDATE SET
                answer    = excluded.answer,
                correct   = excluded.correct,
                timestamp = excluded.timestamp
            """,
            (user_id, qid, user_answer, is_correct, timestamp)
        )

        # 5. 精确更新 questions 统计数据（避免重复计数）
        if existing is None:
            # 第一次答题：attempt_count +1，如果错了 wrong_count +1
            db.execute(
                "UPDATE questions SET attempt_count = attempt_count + 1, "
                "wrong_count = wrong_count + ? WHERE question_id = ?",
                (1 - is_correct, qid)
            )
        else:
            # 重做同一题：对错状态发生变化时才调整 wrong_count
            old_correct = existing["correct"]
            if old_correct != is_correct:
                delta = -1 if is_correct else 1  # 从错变对: -1; 从对变错: +1
                db.execute(
                    "UPDATE questions SET wrong_count = wrong_count + ? "
                    "WHERE question_id = ?",
                    (delta, qid)
                )

        results.append({
            "question_id": qid,
            "user_answer": user_answer,
            "correct_answer": correct_answer,
            "is_correct": bool(is_correct),
            "knowledge_point": question_info["knowledge_point"],
            "chapter": question_info["chapter"],
        })

    db.commit()
    return results


def get_history(user_id: str) -> list[dict]:
    """
    获取学生的历史做题记录（JOIN questions 表获取题目详情）
    Returns:
        按时间倒序的做题记录列表
    """
    db = get_db()
    rows = db.execute(
        """
        SELECT ua.question_id, ua.answer, ua.correct, ua.timestamp,
               q.chapter, q.knowledge_point, q.question_text,
               q.correct_answer, q.difficulty
        FROM user_answers ua
        JOIN questions q ON ua.question_id = q.question_id
        WHERE ua.user_id = ?
        ORDER BY ua.timestamp DESC
        """,
        (user_id,)
    ).fetchall()

    result = []
    for r in rows:
        result.append({
            "question_id": r["question_id"],
            "answer": r["answer"],
            "correct": bool(r["correct"]),
            "timestamp": r["timestamp"],
            "chapter": r["chapter"],
            "knowledge_point": r["knowledge_point"],
            "question_text": r["question_text"],
            "correct_answer": r["correct_answer"],
            "difficulty": r["difficulty"],
        })
    return result


def get_analysis(question_ids: list[str]) -> list[dict]:
    """
    获取题目的错误解析（从 errors 表中按知识点匹配）
    Args:
        question_ids: 题目ID列表（通常是本次答题中做错的题）
    Returns:
        每题对应的错误解析信息
    """
    if not question_ids:
        return []

    db = get_db()

    # 获取题目的知识点信息
    placeholders = ",".join("?" * len(question_ids))
    questions = db.execute(
        f"SELECT question_id, knowledge_point, chapter, question_text, "
        f"options, correct_answer FROM questions WHERE question_id IN ({placeholders})",
        question_ids
    ).fetchall()

    # 获取所有错误解析
    all_errors = db.execute("SELECT * FROM errors").fetchall()

    # 按知识点关键词匹配错误解析
    analysis_result = []
    for q in questions:
        kp = q["knowledge_point"]
        matched_errors = []

        for err in all_errors:
            # 检查 related_kp JSON 数组中是否包含当前知识点
            try:
                import json
                related_kp = json.loads(err["related_kp"]) if err["related_kp"] else []
                if kp in related_kp or any(kp in rk for rk in related_kp):
                    matched_errors.append({
                        "error_id": err["error_id"],
                        "description": err["description"],
                        "strategy": err["strategy"],
                    })
            except Exception:
                pass

        # 如果没有精确匹配，返回通用提示
        if not matched_errors:
            matched_errors = [{
                "error_id": "general",
                "description": f"该题考查「{kp}」知识点，请复习相关概念",
                "strategy": "建议重新阅读教材对应章节，理解核心概念后再练习",
            }]

        q_dict = row_to_dict(q)
        analysis_result.append({
            "question_id": q["question_id"],
            "question_text": q["question_text"],
            "knowledge_point": kp,
            "chapter": q["chapter"],
            "correct_answer": q["correct_answer"],
            "errors": matched_errors[:3],  # 最多返回3条相关错误解析
        })

    return analysis_result


def get_student_stats(user_id: str) -> dict:
    """
    获取学生整体答题统计信息（用于报告生成）
    """
    db = get_db()
    row = db.execute(
        """
        SELECT
            COUNT(*) as total,
            SUM(correct) as correct_count,
            COUNT(DISTINCT q.chapter) as chapters_covered
        FROM user_answers ua
        JOIN questions q ON ua.question_id = q.question_id
        WHERE ua.user_id = ?
        """,
        (user_id,)
    ).fetchone()

    if not row or row["total"] == 0:
        return {"total": 0, "correct_count": 0, "wrong_count": 0,
                "accuracy": 0, "chapters_covered": 0}

    total = row["total"]
    correct = row["correct_count"] or 0
    return {
        "total": total,
        "correct_count": correct,
        "wrong_count": total - correct,
        "accuracy": round(correct / total * 100, 1),
        "chapters_covered": row["chapters_covered"],
    }
