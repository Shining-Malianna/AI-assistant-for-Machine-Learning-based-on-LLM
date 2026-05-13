"""
FastAPI 主应用
提供 /questions、/submit、/report 三个核心接口
"""
import sys
import os

# 确保 backend 目录在 Python 路径中
sys.path.insert(0, os.path.dirname(__file__))

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from typing import List

from kg_loader import get_all_questions, get_question
from judge import judge_answer
from prompt_builder import build_error_prompt
from llm import call_deepseek
from analysis import generate_report

app = FastAPI(title="线性回归学情诊断系统", version="1.0.0")

# 允许前端跨域访问
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# 挂载前端静态文件
FRONTEND_PATH = os.path.join(os.path.dirname(__file__), "..", "frontend")
if os.path.exists(FRONTEND_PATH):
    app.mount("/static", StaticFiles(directory=FRONTEND_PATH), name="static")


# ── 数据模型 ──────────────────────────────────────────────

class AnswerItem(BaseModel):
    question_id: str
    student_answer: str


class SubmitRequest(BaseModel):
    answers: List[AnswerItem]


# ── 接口 ──────────────────────────────────────────────────

@app.get("/questions")
def get_questions():
    """获取所有题目（不含答案）"""
    questions = get_all_questions()
    # 过滤掉答案字段，避免前端直接看到
    safe = []
    for q in questions:
        item = {k: v for k, v in q.items() if k != "answer"}
        safe.append(item)
    return {"questions": safe}


@app.post("/submit")
def submit_answers(req: SubmitRequest):
    """
    提交答案，返回判题结果 + AI 错因解析
    """
    if not req.answers:
        raise HTTPException(status_code=400, detail="答案列表不能为空")

    details = []
    correct_count = 0
    user_records = []

    for item in req.answers:
        result = judge_answer(item.question_id, item.student_answer)
        is_correct = result["correct"]
        if is_correct:
            correct_count += 1

        explanation = {}
        if not is_correct:
            # 调用 DeepSeek 生成错因解析
            prompt = build_error_prompt(item.question_id, item.student_answer)
            explanation = call_deepseek(prompt)
            # 兜底
            if "error" in explanation:
                explanation = {
                    "error_reason": "答案有误，请复习相关知识点",
                    "plain_explanation": f"正确答案是：{result['correct_answer']}",
                    "error_type": "unknown",
                    "suggestion": "建议重新阅读教材对应章节",
                }

        q = result["question"]
        details.append({
            "question_id": item.question_id,
            "question": q.get("question", ""),
            "options": q.get("options", []),
            "student_answer": item.student_answer,
            "correct_answer": result["correct_answer"],
            "correct": is_correct,
            "explanation": explanation,
        })

        user_records.append({
            "question_id": item.question_id,
            "correct": is_correct,
            "student_answer": item.student_answer,
        })

    total = len(req.answers)
    score = round(correct_count / total * 100) if total > 0 else 0

    # 将答题记录存入应用状态，供 /report 使用
    app.state.last_records = user_records
    app.state.last_details = details
    app.state.last_score = score

    return {
        "score": score,
        "correct_count": correct_count,
        "total": total,
        "details": details,
    }


@app.get("/report")
def get_report():
    """
    获取学情报告（需先调用 /submit）
    """
    records = getattr(app.state, "last_records", None)
    if not records:
        raise HTTPException(status_code=400, detail="请先提交答题记录")

    report = generate_report(records)
    report["score"] = getattr(app.state, "last_score", 0)
    report["details"] = getattr(app.state, "last_details", [])
    return report


@app.get("/health")
def health():
    return {"status": "ok"}
