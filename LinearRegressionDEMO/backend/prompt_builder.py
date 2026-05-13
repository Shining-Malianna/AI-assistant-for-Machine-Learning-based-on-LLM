"""
Prompt 工程模块
所有 Prompt 完全由知识图谱数据驱动，禁止硬编码内容
"""
import json
from kg_loader import (
    get_question,
    get_error_types,
    get_all_error_types,
    get_diagnose_rules,
    get_extension,
    get_all_extensions,
)


def build_error_prompt(question_id: str, student_answer: str) -> str:
    """
    构建错因解释 Prompt
    数据来源：exam.json（题目/答案/知识点） + wrong.json（错误类型/解释策略）
    """
    q = get_question(question_id)
    if not q:
        return f"题目 {question_id} 不存在，无法生成分析。"

    question_text = q.get("question", "")
    correct_answer = q.get("answer", "")
    q_type = q.get("type", "")
    options = q.get("options", [])

    # 找到该题所属知识点（通过 kg_loader 的 flatten 逻辑反查）
    # 这里直接从 wrong.json knowledge_mapping 中匹配
    from kg_loader import _wrong_data, _exam_data
    knowledge_point = _find_knowledge_point(question_id, _exam_data)
    error_types = get_error_types(knowledge_point) if knowledge_point else []
    all_error_types = get_all_error_types()

    # 构建选项文本
    options_text = ""
    if options:
        options_text = "\n选项：" + "、".join(
            [f"{chr(65+i)}.{opt}" for i, opt in enumerate(options)]
        )

    # 构建错误类型参考
    error_ref = ""
    if error_types:
        error_ref = "\n\n可能的错误类型参考：\n"
        for et in error_types:
            error_ref += (
                f"- 类型：{et.get('type', '')}，"
                f"定义：{et.get('定义', '')}，"
                f"解释策略：{et.get('解释策略', '')}\n"
            )
    else:
        # 没有精确映射时，提供全部错误类型
        error_ref = "\n\n错误类型参考：\n"
        for key, val in all_error_types.items():
            error_ref += f"- {key}：{val.get('定义', '')}\n"

    prompt = f"""你是一位线性回归课程的教学助手，请分析学生的答题错误并给出解释。

题目ID：{question_id}
题目类型：{q_type}
题目内容：{question_text}{options_text}
正确答案：{correct_answer}
学生答案：{student_answer}
所属知识点：{knowledge_point or "线性回归"}{error_ref}

请严格按照以下 JSON 格式输出，不要输出任何其他内容：
{{
  "error_reason": "错误原因分析（2-3句话）",
  "plain_explanation": "通俗解释（面向初学者，1-2句话）",
  "error_type": "错误类型（从参考类型中选择最匹配的key）",
  "suggestion": "学习建议（具体可操作，1-2条）"
}}"""
    return prompt


def build_analysis_prompt(user_records: list) -> str:
    """
    构建学情分析 Prompt
    数据来源：diagnose.json（分析维度/规则/模板） + wrong.json（错误分类）
    user_records: [{"question_id": "q1", "correct": bool, "student_answer": "..."}, ...]
    """
    diagnose = get_diagnose_rules()
    dimensions = diagnose.get("dimensions", {})
    weak_rules = diagnose.get("weak_point_rules", [])
    templates = diagnose.get("report_templates", {})
    all_error_types = get_all_error_types()

    total = len(user_records)
    correct_count = sum(1 for r in user_records if r.get("correct"))
    score = round(correct_count / total * 100) if total > 0 else 0

    wrong_records = [r for r in user_records if not r.get("correct")]

    # 统计错题知识点
    from kg_loader import _exam_data
    kp_errors: dict = {}
    for r in wrong_records:
        kp = _find_knowledge_point(r["question_id"], _exam_data)
        if kp:
            kp_errors[kp] = kp_errors.get(kp, 0) + 1

    weak_points = [kp for kp, cnt in kp_errors.items() if cnt >= 1]

    records_text = json.dumps(user_records, ensure_ascii=False, indent=2)
    dimensions_text = json.dumps(dimensions, ensure_ascii=False, indent=2)
    error_types_text = json.dumps(
        {k: v.get("定义", "") for k, v in all_error_types.items()},
        ensure_ascii=False,
    )
    weak_rule_text = weak_rules[0].get("条件", "") if weak_rules else ""
    template_text = json.dumps(templates, ensure_ascii=False)

    prompt = f"""你是一位机器学习课程的学情分析专家，请根据学生答题记录生成学情报告。

答题记录：
{records_text}

总题数：{total}，答对：{correct_count}，得分：{score}分
薄弱知识点（{weak_rule_text}）：{weak_points}

分析维度定义：
{dimensions_text}

错误类型定义：
{error_types_text}

报告等级模板：
{template_text}

请严格按照以下 JSON 格式输出，不要输出任何其他内容：
{{
  "score": {score},
  "level": "high/mid/low 之一",
  "summary": "综合评价（2-3句话）",
  "weak_points": ["薄弱知识点列表"],
  "error_distribution": {{"错误类型key": 数量}},
  "ability_assessment": {{
    "概念理解": "优秀/良好/薄弱",
    "数学能力": "优秀/良好/薄弱",
    "工程能力": "优秀/良好/薄弱"
  }},
  "suggestions": ["改进建议1", "改进建议2"]
}}"""
    return prompt


def build_extension_prompt(weak_points: list) -> str:
    """
    构建拓展学习推荐 Prompt
    数据来源：expand.json（学习路径/拓展知识/资源）
    """
    all_ext = get_all_extensions()

    # 收集与薄弱点相关的拓展内容
    relevant_ext = {}
    for kp in weak_points:
        ext = get_extension(kp)
        if ext:
            relevant_ext[kp] = ext

    # 若无精确匹配，提供全部拓展内容
    if not relevant_ext:
        relevant_ext = all_ext

    ext_text = json.dumps(relevant_ext, ensure_ascii=False, indent=2)
    weak_text = "、".join(weak_points) if weak_points else "线性回归基础"

    prompt = f"""你是一位机器学习课程的学习规划师，请根据学生的薄弱点生成个性化拓展学习推荐。

学生薄弱知识点：{weak_text}

可用拓展学习资源（来自知识图谱）：
{ext_text}

请严格按照以下 JSON 格式输出，不要输出任何其他内容：
{{
  "recommendations": [
    {{
      "knowledge_point": "知识点名称",
      "extend_to": ["推荐延伸学习的主题"],
      "learning_path": ["学习路径步骤"],
      "resources": ["推荐资源"],
      "reason": "推荐理由（1句话）"
    }}
  ],
  "overall_path": "整体学习路径建议（1-2句话）"
}}"""
    return prompt


def _find_knowledge_point(question_id: str, exam_data: dict) -> str:
    """从 exam.json 中反查题目所属知识点"""
    root = exam_data.get("linear_regression", {})
    for category in root.values():
        for topic_name, topic_data in category.items():
            for q in topic_data.get("questions", []):
                if q.get("id") == question_id:
                    return topic_name
    return ""
