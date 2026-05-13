"""
routes/student.py - 学生端路由
所有接口需要学生权限（@student_required）
"""
import logging
from flask import Blueprint, request, jsonify, g
from utils.decorators import student_required
from services import (
    question_service,
    answer_service,
    report_service,
    extension_service,
    rag_service,
)

logger = logging.getLogger(__name__)
student_bp = Blueprint("student", __name__)


# ── 题目相关 ──────────────────────────────────────────────────────────────────

@student_bp.route("/chapters", methods=["GET"])
@student_required
def get_chapters():
    """GET /api/student/chapters - 获取所有章节列表"""
    chapters = question_service.get_chapters()
    return jsonify({"success": True, "chapters": chapters})


@student_bp.route("/questions/chapter/<path:chapter>", methods=["GET"])
@student_required
def get_chapter_questions(chapter: str):
    """
    GET /api/student/questions/chapter/{chapter}
    获取指定章节的所有题目
    """
    questions = question_service.get_questions_by_chapter(chapter)
    if not questions:
        return jsonify({
            "success": False,
            "message": f"未找到章节「{chapter}」的题目"
        }), 404
    return jsonify({
        "success": True,
        "chapter": chapter,
        "count": len(questions),
        "questions": questions
    })


@student_bp.route("/questions/comprehensive", methods=["GET"])
@student_required
def get_comprehensive_questions():
    """
    GET /api/student/questions/comprehensive
    获取综合练习题目（每章随机1-5题，共约50题）
    """
    questions = question_service.get_comprehensive_questions(total=50)
    return jsonify({
        "success": True,
        "count": len(questions),
        "questions": questions
    })


# ── 答题相关 ──────────────────────────────────────────────────────────────────

@student_bp.route("/submit", methods=["POST"])
@student_required
def submit_answers():
    """
    POST /api/student/submit
    批量提交答案，更新 user_answers 表和 questions 统计
    请求体：{"answers": [{"question_id": "q_1_1", "answer": "A"}, ...]}
    响应：{"success", "results": [{question_id, user_answer, correct_answer, is_correct, ...}]}
    """
    data = request.get_json(silent=True) or {}
    answers = data.get("answers", [])

    if not answers:
        return jsonify({"success": False, "message": "答案列表不能为空"}), 400

    # 验证格式
    for item in answers:
        if not isinstance(item, dict) or "question_id" not in item:
            return jsonify({"success": False, "message": "答案格式错误"}), 400

    try:
        results = answer_service.submit_answers(g.user_id, answers)
        correct_count = sum(1 for r in results if r["is_correct"])
        return jsonify({
            "success": True,
            "total": len(results),
            "correct_count": correct_count,
            "wrong_count": len(results) - correct_count,
            "score": round(correct_count / len(results) * 100, 1) if results else 0,
            "results": results
        })
    except Exception as e:
        return jsonify({"success": False, "message": f"提交失败：{str(e)}"}), 500


@student_bp.route("/analysis", methods=["POST"])
@student_required
def get_analysis():
    """
    POST /api/student/analysis
    获取题目的错误解析（来自 errors 表，按知识点匹配）
    请求体：{"question_ids": ["q_1_1", "q_1_2", ...]}
    """
    data = request.get_json(silent=True) or {}
    question_ids = data.get("question_ids", [])

    if not question_ids:
        return jsonify({"success": False, "message": "题目ID列表不能为空"}), 400

    analysis = answer_service.get_analysis(question_ids)
    return jsonify({"success": True, "analysis": analysis})


@student_bp.route("/rag-analysis", methods=["POST"])
@student_required
def get_rag_analysis():
    """
    POST /api/student/rag-analysis
    调用 Ollama qwen:7b 生成详细错题解析（RAG 方式）
    请求体：{"question_id": "q_1_1"}
    响应：{"success": True, "analysis": "..."}
    """
    data = request.get_json(silent=True) or {}
    question_id = data.get("question_id")

    if not question_id:
        return jsonify({"success": False, "message": "题目ID不能为空"}), 400

    try:
        analysis = rag_service.generate_rag_analysis(question_id)
        return jsonify({"success": True, "analysis": analysis})
    except Exception as e:
        logger.error(f"RAG 分析失败: {str(e)}", exc_info=True)
        return jsonify({
            "success": False,
            "message": f"分析生成失败：{str(e)}"
        }), 500


@student_bp.route("/history", methods=["GET"])
@student_required
def get_history():
    """
    GET /api/student/history
    获取学生历史做题记录（按时间倒序）
    """
    history = answer_service.get_history(g.user_id)
    stats = answer_service.get_student_stats(g.user_id)
    return jsonify({
        "success": True,
        "stats": stats,
        "history": history
    })


# ── 学情报告相关 ───────────────────────────────────────────────────────────────

@student_bp.route("/report/generate", methods=["POST"])
@student_required
def generate_report():
    """
    POST /api/student/report/generate
    调用 DeepSeek 生成学情报告，保存为 HTML 文件
    请求体：{"submit_results": [...]}（来自 /submit 接口的返回结果）
    响应：{"success", "report_id"}
    """
    data = request.get_json(silent=True) or {}
    submit_results = data.get("submit_results", [])

    if not submit_results:
        return jsonify({"success": False, "message": "请先完成练习并提交答案"}), 400

    try:
        report_id = report_service.generate_report(g.user_id, submit_results)
        return jsonify({
            "success": True,
            "report_id": report_id,
            "message": "学情报告生成成功"
        })
    except Exception as e:
        return jsonify({"success": False, "message": f"报告生成失败：{str(e)}"}), 500


@student_bp.route("/reports", methods=["GET"])
@student_required
def list_reports():
    """
    GET /api/student/reports
    获取学生历史学情报告列表（扫描文件系统）
    """
    reports = report_service.list_reports(g.user_id)
    return jsonify({"success": True, "reports": reports})


@student_bp.route("/report/<path:report_id>", methods=["GET"])
@student_required
def get_report(report_id: str):
    """
    GET /api/student/report/{report_id}
    读取指定学情报告的 HTML 内容
    """
    html_content = report_service.get_report_content(g.user_id, report_id)
    if html_content is None:
        return jsonify({"success": False, "message": "报告不存在"}), 404
    return jsonify({"success": True, "html": html_content})


# ── 拓展阅读相关 ───────────────────────────────────────────────────────────────

@student_bp.route("/question/<question_id>", methods=["GET"])
@student_required
def get_question_detail(question_id: str):
    """
    GET /api/student/question/{question_id}
    获取单题完整信息（含选项、正确答案、知识点、章节）
    """
    from models.db import get_db, row_to_dict
    db = get_db()
    row = db.execute(
        "SELECT question_id, chapter, knowledge_point, question_text, "
        "options, correct_answer, difficulty FROM questions WHERE question_id = ?",
        (question_id,)
    ).fetchone()
    if not row:
        return jsonify({"success": False, "message": "题目不存在"}), 404
    return jsonify({"success": True, "question": row_to_dict(row)})


@student_bp.route("/question/<question_id>/option-analysis", methods=["GET"])
@student_required
def get_option_analysis(question_id: str):
    """
    GET /api/student/question/{question_id}/option-analysis
    调用 DeepSeek 分析该题每个选项正确或错误的原因
    结果缓存在 question_option_analysis 表中，避免重复调用
    """
    from models.db import get_db, row_to_dict
    import json as _json
    from utils.deepseek import chat_completion as ds_chat
    from datetime import datetime

    db = get_db()

    # 查题目
    row = db.execute(
        "SELECT question_id, chapter, knowledge_point, question_text, "
        "options, correct_answer FROM questions WHERE question_id = ?",
        (question_id,)
    ).fetchone()
    if not row:
        return jsonify({"success": False, "message": "题目不存在"}), 404

    q = row_to_dict(row)

    # 查缓存
    cached = db.execute(
        "SELECT analysis FROM question_option_analysis WHERE question_id = ?",
        (question_id,)
    ).fetchone()
    if cached:
        try:
            return jsonify({"success": True, "analysis": _json.loads(cached["analysis"]), "cached": True})
        except Exception:
            pass

    # 构建选项字符串
    options = q.get("options") or []
    if isinstance(options, str):
        try:
            options = _json.loads(options)
        except Exception:
            options = []
    options_str = "\n".join(f"{chr(65+i)}. {opt}" for i, opt in enumerate(options))

    prompt = f"""你是机器学习课程AI助教，请对以下单选题的每个选项给出简明分析：

题目：{q['question_text']}

选项：
{options_str}

正确答案：{q['correct_answer']}
所属章节：{q['chapter']}
考查知识点：{q['knowledge_point']}

请用 JSON 格式返回，结构如下（只输出 JSON，不要有任何其他文字）：
{{
  "A": {{"correct": true/false, "reason": "..."}},
  "B": {{"correct": true/false, "reason": "..."}},
  ...
}}
每个 reason 在 50 字以内，简洁说明该选项为何正确或错误。"""

    messages = [
        {"role": "system", "content": "你是机器学习课程的AI助教，请用JSON格式输出每个选项的分析，不要输出任何额外文字。"},
        {"role": "user", "content": prompt}
    ]

    try:
        raw = ds_chat(messages, temperature=0.3, max_tokens=1024)
        # 清理可能的 markdown 代码块
        raw = raw.strip()
        if raw.startswith("```"):
            raw = raw.split("\n", 1)[-1]
            if raw.endswith("```"):
                raw = raw[:-3]
        analysis = _json.loads(raw.strip())
    except Exception as e:
        logger.error(f"DeepSeek 选项分析失败: {e}", exc_info=True)
        return jsonify({"success": False, "message": f"分析生成失败：{str(e)}"}), 500

    # 写缓存
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    try:
        db.execute(
            "INSERT OR REPLACE INTO question_option_analysis (question_id, analysis, created_at) VALUES (?, ?, ?)",
            (question_id, _json.dumps(analysis, ensure_ascii=False), now)
        )
        db.commit()
    except Exception:
        pass  # 缓存失败不影响返回

    return jsonify({"success": True, "analysis": analysis, "cached": False})


@student_bp.route("/chat", methods=["POST"])
@student_required
def chat():
    """
    POST /api/student/chat
    提问助教，支持两种模式：
      mode=rag  (默认) RAG 检索 knowledge_points.detail + Ollama qwen:7b
      mode=lora          LoRA 微调模型 Qwen2-1.5B 直接生成
    请求体：{"question": "...", "mode": "rag"|"lora"}
    响应：{"success", "answer", "mode", "sources": [...]}
    """
    data = request.get_json(silent=True) or {}
    question = (data.get("question") or "").strip()
    mode = (data.get("mode") or "rag").strip().lower()

    if not question:
        return jsonify({"success": False, "message": "问题不能为空"}), 400
    if mode not in ("rag", "lora"):
        return jsonify({"success": False, "message": "mode 必须为 rag 或 lora"}), 400

    from datetime import datetime
    from models.db import get_db

    db = get_db()
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    # 读取该学生最近 20 条对话作为多轮上下文
    rows = db.execute(
        "SELECT role, content FROM chat_history WHERE user_id = ? ORDER BY id DESC LIMIT 20",
        (g.user_id,)
    ).fetchall()
    history_ctx = [{"role": r["role"], "content": r["content"]} for r in reversed(rows)]

    try:
        if mode == "lora":
            from services.lora_chat_service import lora_chat
            answer, sources = lora_chat(question, history_ctx)
        else:
            from services.rag_chat_service import rag_chat
            answer, sources = rag_chat(question, history_ctx)
    except Exception as e:
        logger.error(f"Chat [{mode}] 调用失败: {e}", exc_info=True)
        return jsonify({"success": False, "message": f"助教回答失败：{str(e)}"}), 500

    # 持久化本次问答
    db.execute(
        "INSERT INTO chat_history (user_id, role, content, created_at) VALUES (?, 'user', ?, ?)",
        (g.user_id, question, now)
    )
    db.execute(
        "INSERT INTO chat_history (user_id, role, content, created_at) VALUES (?, 'assistant', ?, ?)",
        (g.user_id, answer, now)
    )
    db.commit()

    return jsonify({"success": True, "answer": answer, "mode": mode, "sources": sources})


@student_bp.route("/chat/history", methods=["GET"])
@student_required
def get_chat_history():
    """
    GET /api/student/chat/history
    获取当前学生的全部提问记录（按时间正序）
    """
    from models.db import get_db
    db = get_db()
    rows = db.execute(
        "SELECT id, role, content, created_at FROM chat_history WHERE user_id = ? ORDER BY id ASC",
        (g.user_id,)
    ).fetchall()
    history = [{"id": r["id"], "role": r["role"], "content": r["content"], "created_at": r["created_at"]} for r in rows]
    return jsonify({"success": True, "history": history})


@student_bp.route("/extensions/generate", methods=["POST"])
@student_required
def generate_extensions():
    """
    POST /api/student/extensions/generate
    根据学生做题情况，调用 DeepSeek 生成个性化拓展阅读 HTML 页面
    （联网检索推荐资源由 AI 模型自行整合到输出中）
    """
    logger.info(f"学生 {g.user_id} 请求生成拓展推荐")

    try:
        result = extension_service.generate_extensions(g.user_id)
        logger.info(f"学生 {g.user_id} 拓展推荐生成成功")
        return jsonify({"success": True, **result})
    except Exception as e:
        logger.error(f"学生 {g.user_id} 拓展推荐生成失败: {str(e)}", exc_info=True)
        return jsonify({
            "success": False,
            "message": f"拓展阅读生成失败：{str(e)}",
            "error_type": "system_error"
        }), 500
