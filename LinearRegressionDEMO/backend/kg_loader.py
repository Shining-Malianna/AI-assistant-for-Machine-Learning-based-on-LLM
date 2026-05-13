"""
知识图谱加载器
从 KnowledgeGraph/ 目录读取所有 JSON 文件，提供统一查询接口
"""
import os
import json

KG_PATH = os.getenv("KG_PATH", os.path.join(os.path.dirname(__file__), "..", "KnowledgeGraph"))


def _load_json(filename: str) -> dict:
    """加载指定 JSON 文件"""
    path = os.path.join(KG_PATH, filename)
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


# 启动时加载所有知识图谱数据
_exam_data = _load_json("exam.json")
_wrong_data = _load_json("wrong.json")
_diagnose_data = _load_json("diagnose.json")
_expand_data = _load_json("expand.json")


def _flatten_questions() -> dict:
    """将 exam.json 中嵌套的题目展平为 {id: question} 字典"""
    questions = {}
    root = _exam_data.get("linear_regression", {})
    for category in root.values():
        for topic_data in category.values():
            for q in topic_data.get("questions", []):
                questions[q["id"]] = q
    return questions


_questions_flat = _flatten_questions()


def get_question(question_id: str) -> dict:
    """根据题目 ID 获取题目信息"""
    return _questions_flat.get(question_id, {})


def get_all_questions() -> list:
    """获取所有题目列表"""
    return list(_questions_flat.values())


def get_error_types(knowledge_point: str) -> list:
    """根据知识点获取可能的错误类型列表"""
    mapping = _wrong_data.get("error_analysis", {}).get("knowledge_mapping", {})
    error_type_keys = mapping.get(knowledge_point, [])
    error_types_detail = _wrong_data.get("error_analysis", {}).get("error_types", {})
    result = []
    for key in error_type_keys:
        detail = error_types_detail.get(key, {})
        result.append({"type": key, **detail})
    return result


def get_all_error_types() -> dict:
    """获取所有错误类型定义"""
    return _wrong_data.get("error_analysis", {}).get("error_types", {})


def get_diagnose_rules() -> dict:
    """获取学情诊断规则和模板"""
    return _diagnose_data.get("learning_diagnosis", {})


def get_extension(knowledge_point: str) -> dict:
    """根据知识点获取拓展学习内容"""
    topics = _expand_data.get("learning_extension", {}).get("topics", {})
    return topics.get(knowledge_point, {})


def get_all_extensions() -> dict:
    """获取所有拓展学习内容"""
    return _expand_data.get("learning_extension", {}).get("topics", {})
