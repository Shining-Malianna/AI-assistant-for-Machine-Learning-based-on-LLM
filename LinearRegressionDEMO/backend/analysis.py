"""
学情分析模块
整合判题结果，调用 DeepSeek 生成学情报告和拓展推荐
"""
from prompt_builder import build_analysis_prompt, build_extension_prompt
from llm import call_deepseek


def generate_report(user_records: list) -> dict:
    """
    根据答题记录生成完整学情报告
    user_records: [{"question_id": str, "correct": bool, "student_answer": str}, ...]
    返回: {"analysis": {...}, "extensions": [...]}
    """
    # 1. 生成学情分析
    analysis_prompt = build_analysis_prompt(user_records)
    analysis = call_deepseek(analysis_prompt)

    # 兜底处理
    if "error" in analysis:
        analysis = _fallback_analysis(user_records)

    # 2. 提取薄弱点，生成拓展推荐
    weak_points = analysis.get("weak_points", [])
    ext_prompt = build_extension_prompt(weak_points)
    extensions = call_deepseek(ext_prompt)

    if "error" in extensions:
        extensions = {"recommendations": [], "overall_path": "请复习线性回归基础知识"}

    return {"analysis": analysis, "extensions": extensions}


def _fallback_analysis(user_records: list) -> dict:
    """API 失败时的兜底分析（纯本地计算）"""
    total = len(user_records)
    correct = sum(1 for r in user_records if r.get("correct"))
    score = round(correct / total * 100) if total > 0 else 0

    if score >= 80:
        level, summary = "high", "掌握较好，可提升工程实践"
    elif score >= 60:
        level, summary = "mid", "基础尚可，需要加强关键概念"
    else:
        level, summary = "low", "基础薄弱，建议系统复习"

    return {
        "score": score,
        "level": level,
        "summary": summary,
        "weak_points": [],
        "error_distribution": {},
        "ability_assessment": {
            "概念理解": "待评估",
            "数学能力": "待评估",
            "工程能力": "待评估",
        },
        "suggestions": ["建议重新复习错题", "结合教材系统学习"],
    }
