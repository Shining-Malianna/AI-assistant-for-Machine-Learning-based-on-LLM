"""
services/question_service.py - 题目查询服务
提供章节题目、综合练习题目的获取逻辑
"""
import random
from models.db import get_db, rows_to_list


# 章节列表（与数据库一致的固定顺序）
CHAPTER_ORDER = [
    "线性回归", "Logistic回归", "线性判别分析", "神经网络与脑科学",
    "误差反向传递算法", "深度学习", "MindSpore", "支持向量机",
    "机器学习模型评估", "贝叶斯分类器", "网络机器学习", "集成学习",
    "聚类", "主成分分析和非负矩阵分析", "机器学习相关理论"
]


def get_chapters() -> list[str]:
    """
    获取数据库中所有章节列表（按question_id顺序，确保章节显示顺序一致）
    """
    db = get_db()
    rows = db.execute(
        "SELECT DISTINCT chapter FROM questions ORDER BY question_id"
    ).fetchall()
    chapters = [r["chapter"] for r in rows]
    return chapters


def get_questions_by_chapter(chapter: str) -> list[dict]:
    """
    获取指定章节的所有题目（使用 questions_student 视图，不含统计数据）
    Args:
        chapter: 章节名称
    Returns:
        题目列表，每题包含 question_id, chapter, knowledge_point,
        question_text, options(list), correct_answer, difficulty, tags(list)
    """
    db = get_db()
    rows = db.execute(
        "SELECT * FROM questions_student WHERE chapter = ? ORDER BY question_id",
        (chapter,)
    ).fetchall()
    return rows_to_list(rows)


def get_comprehensive_questions(total: int = 50) -> list[dict]:
    """
    综合练习：从每个章节随机抽取题目，总计约 total 题
    策略：15章 × 基础3题 = 45题，再随机选5章各+1题 = 共50题（每章上限5题）

    Args:
        total: 目标题目总数，默认50题
    Returns:
        打乱顺序后的题目列表
    """
    db = get_db()

    # 获取所有章节
    chapters = get_chapters()
    n_chapters = len(chapters)

    if n_chapters == 0:
        return []

    # 计算每章基础分配数
    base_per_chapter = total // n_chapters  # 15章 → 3题
    base_per_chapter = max(1, min(base_per_chapter, 5))  # 限制在 1-5 之间

    # 初始化每章分配数
    allocations = {ch: base_per_chapter for ch in chapters}

    # 计算还差多少题，随机多分配给部分章节
    current_total = base_per_chapter * n_chapters
    remaining = total - current_total
    if remaining > 0:
        # 找出还能增加的章节（当前分配 < 5）
        eligible = [ch for ch in chapters if allocations[ch] < 5]
        extra_chapters = random.sample(eligible, min(remaining, len(eligible)))
        for ch in extra_chapters:
            allocations[ch] += 1

    # 按章节抽题
    result = []
    for chapter, count in allocations.items():
        rows = db.execute(
            "SELECT * FROM questions_student WHERE chapter = ? "
            "ORDER BY RANDOM() LIMIT ?",
            (chapter, count)
        ).fetchall()
        result.extend(rows_to_list(rows))

    # 打乱整体顺序
    random.shuffle(result)
    return result


def get_questions_for_teacher(chapter: str = None,
                               difficulty: str = None,
                               keyword: str = None) -> list[dict]:
    """
    教师端查询题目（使用 questions_teacher 视图，含统计数据）
    支持按章节、难度、关键词过滤
    """
    db = get_db()

    sql = "SELECT * FROM questions_teacher WHERE 1=1"
    params = []

    if chapter:
        sql += " AND chapter = ?"
        params.append(chapter)
    if difficulty:
        sql += " AND difficulty = ?"
        params.append(difficulty)
    if keyword:
        sql += " AND question_text LIKE ?"
        params.append(f"%{keyword}%")

    sql += " ORDER BY question_id"
    rows = db.execute(sql, params).fetchall()
    return rows_to_list(rows)
