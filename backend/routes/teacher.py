"""
routes/teacher.py - 教师端路由
所有接口需要教师权限（@teacher_required）
"""
from flask import Blueprint, request, jsonify
from utils.decorators import teacher_required
from models.db import get_db, rows_to_list, row_to_dict
from services import question_service
from services import report_service
import os
from config import REPORT_BASE_DIR
from datetime import datetime

teacher_bp = Blueprint("teacher", __name__)


# ── 题目查询 ──────────────────────────────────────────────────────────────────

@teacher_bp.route("/questions", methods=["GET"])
@teacher_required
def get_questions():
    """
    GET /api/teacher/questions
    查询题目（questions_teacher 视图，含统计数据）
    支持 Query 参数过滤：?chapter=线性回归&difficulty=easy&keyword=梯度
    """
    chapter = request.args.get("chapter", "").strip() or None
    difficulty = request.args.get("difficulty", "").strip() or None
    keyword = request.args.get("keyword", "").strip() or None

    questions = question_service.get_questions_for_teacher(chapter, difficulty, keyword)
    return jsonify({
        "success": True,
        "count": len(questions),
        "questions": questions
    })


# ── 学生监测 ──────────────────────────────────────────────────────────────────

@teacher_bp.route("/students", methods=["GET"])
@teacher_required
def get_students():
    """
    GET /api/teacher/students
    获取所有学生列表，附带做题统计信息
    """
    db = get_db()
    rows = db.execute(
        "SELECT user_id, name FROM users WHERE user_type = 'stu' ORDER BY user_id"
    ).fetchall()

    students = []
    for row in rows:
        uid = row["user_id"]
        # 获取每个学生的做题统计
        stats_row = db.execute(
            "SELECT COUNT(*) as total, SUM(correct) as correct_count "
            "FROM user_answers WHERE user_id = ?",
            (uid,)
        ).fetchone()
        total = stats_row["total"] if stats_row else 0
        correct = (stats_row["correct_count"] or 0) if stats_row else 0

        students.append({
            "user_id": uid,
            "name": row["name"],
            "total_answered": total,
            "correct_count": correct,
            "accuracy": round(correct / total * 100, 1) if total > 0 else 0,
        })

    return jsonify({"success": True, "count": len(students), "students": students})


@teacher_bp.route("/student/<student_id>/records", methods=["GET"])
@teacher_required
def get_student_records(student_id: str):
    """
    GET /api/teacher/student/{student_id}/records
    查看指定学生的做题情况详情
    """
    db = get_db()

    # 验证学生存在
    student = db.execute(
        "SELECT user_id, name FROM users WHERE user_id = ? AND user_type = 'stu'",
        (student_id,)
    ).fetchone()
    if not student:
        return jsonify({"success": False, "message": "学生不存在"}), 404

    # 获取做题记录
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
        (student_id,)
    ).fetchall()

    records = [{
        "question_id": r["question_id"],
        "answer": r["answer"],
        "correct": bool(r["correct"]),
        "timestamp": r["timestamp"],
        "chapter": r["chapter"],
        "knowledge_point": r["knowledge_point"],
        "question_text": r["question_text"],
        "correct_answer": r["correct_answer"],
        "difficulty": r["difficulty"],
    } for r in rows]

    # 统计信息
    total = len(records)
    correct_count = sum(1 for r in records if r["correct"])

    return jsonify({
        "success": True,
        "student": {"user_id": student["user_id"], "name": student["name"]},
        "stats": {
            "total": total,
            "correct_count": correct_count,
            "wrong_count": total - correct_count,
            "accuracy": round(correct_count / total * 100, 1) if total > 0 else 0,
        },
        "records": records
    })


@teacher_bp.route("/student/<student_id>/reports", methods=["GET"])
@teacher_required
def get_student_reports(student_id: str):
    """
    GET /api/teacher/student/{student_id}/reports
    查看指定学生的历史学情报告列表
    """
    db = get_db()
    student = db.execute(
        "SELECT user_id, name FROM users WHERE user_id = ? AND user_type = 'stu'",
        (student_id,)
    ).fetchone()
    if not student:
        return jsonify({"success": False, "message": "学生不存在"}), 404

    reports = report_service.list_reports(student_id)
    return jsonify({
        "success": True,
        "student": {"user_id": student["user_id"], "name": student["name"]},
        "reports": reports
    })


@teacher_bp.route("/student/<student_id>/report/<path:report_id>", methods=["GET"])
@teacher_required
def get_student_report(student_id: str, report_id: str):
    """
    GET /api/teacher/student/{student_id}/report/{report_id}
    读取指定学生的指定学情报告 HTML 内容（教师查看）
    """
    html_content = report_service.get_report_content(student_id, report_id)
    if html_content is None:
        return jsonify({"success": False, "message": "报告不存在"}), 404
    return jsonify({"success": True, "html": html_content})


# ── 章节统计 ──────────────────────────────────────────────────────────────────

@teacher_bp.route("/chapters/stats", methods=["GET"])
@teacher_required
def get_chapter_stats():
    """
    GET /api/teacher/chapters/stats
    按章节查看每题错误率，返回可供 ECharts 渲染的统计数据
    响应格式：
    {
      "chapters": {
        "线性回归": [
          {"question_id", "question_text", "attempt_count", "wrong_count", "error_rate"},
          ...
        ],
        ...
      },
      "chapter_summary": [
        {"chapter", "avg_error_rate", "total_attempts"},
        ...
      ]
    }
    """
    db = get_db()
    rows = db.execute(
        """
        SELECT
            question_id,
            chapter,
            question_text,
            attempt_count,
            wrong_count,
            CASE
                WHEN attempt_count > 0
                THEN ROUND(CAST(wrong_count AS FLOAT) / attempt_count * 100, 2)
                ELSE 0.0
            END AS error_rate
        FROM questions
        ORDER BY question_id
        """
    ).fetchall()

    # 按章节分组
    chapters_data = {}
    for r in rows:
        ch = r["chapter"]
        if ch not in chapters_data:
            chapters_data[ch] = []
        chapters_data[ch].append({
            "question_id": r["question_id"],
            "question_text": r["question_text"][:50] + "..." if len(r["question_text"]) > 50 else r["question_text"],
            "attempt_count": r["attempt_count"],
            "wrong_count": r["wrong_count"],
            "error_rate": r["error_rate"],
        })

    # 计算每章整体统计
    chapter_summary = []
    for ch, questions in chapters_data.items():
        total_attempts = sum(q["attempt_count"] for q in questions)
        total_wrong = sum(q["wrong_count"] for q in questions)
        avg_error_rate = round(total_wrong / total_attempts * 100, 2) if total_attempts > 0 else 0
        chapter_summary.append({
            "chapter": ch,
            "avg_error_rate": avg_error_rate,
            "total_attempts": total_attempts,
            "total_wrong": total_wrong,
            "question_count": len(questions),
        })

    return jsonify({
        "success": True,
        "chapters": chapters_data,
        "chapter_summary": chapter_summary  # 供概览图使用
    })
