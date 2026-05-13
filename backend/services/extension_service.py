"""
services/extension_service.py - 拓展阅读生成服务
基于学生做题情况，从 extensions/knowledge_points 表获取基础数据，
调用 DeepSeek API 生成个性化学习推荐 HTML 页面
"""
import json
import logging
from models.db import get_db, row_to_dict
from utils.deepseek import chat_completion, clean_html, validate_html
from datetime import datetime

logger = logging.getLogger(__name__)


def _generate_fallback_html(user_id: str, total_answered: int, accuracy: float,
                            wrong_kp_names: list, ext_data: list, is_personalized: bool) -> str:
    """
    生成降级HTML模板(当DeepSeek API失败时使用)
    使用数据库资源生成简单但完整的HTML页面
    """
    current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    # 构建知识点卡片
    kp_cards = ""
    for ext in ext_data:
        reading_list = ""
        if ext.get("reading"):
            for item in ext["reading"]:
                reading_list += f"<li>{item}</li>"

        practice_list = ""
        if ext.get("practice"):
            for item in ext["practice"]:
                practice_list += f"<li>{item}</li>"

        next_steps_list = ""
        if ext.get("next_steps"):
            for item in ext["next_steps"]:
                next_steps_list += f"<li>{item}</li>"

        kp_cards += f"""
        <div class="kp-card">
            <h3>{ext.get('name', '未知知识点')}</h3>
            <p class="description">{ext.get('description', '暂无描述')}</p>

            <div class="section">
                <h4>📚 推荐阅读</h4>
                <ul>{reading_list if reading_list else '<li>暂无推荐</li>'}</ul>
            </div>

            <div class="section">
                <h4>💻 实践项目</h4>
                <ul>{practice_list if practice_list else '<li>暂无推荐</li>'}</ul>
            </div>

            <div class="section">
                <h4>🎯 后续学习</h4>
                <ul>{next_steps_list if next_steps_list else '<li>暂无推荐</li>'}</ul>
            </div>
        </div>
        """

    weak_points_html = ""
    if wrong_kp_names:
        weak_points_html = "<p><strong>您的薄弱知识点:</strong> " + ", ".join(wrong_kp_names) + "</p>"

    html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>拓展学习推荐</title>
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{
            font-family: system-ui, -apple-system, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            padding: 20px;
            line-height: 1.6;
        }}
        .container {{
            max-width: 1000px;
            margin: 0 auto;
            background: white;
            border-radius: 12px;
            padding: 30px;
            box-shadow: 0 10px 40px rgba(0,0,0,0.1);
        }}
        h1 {{
            color: #6366f1;
            margin-bottom: 10px;
            font-size: 2em;
        }}
        .meta {{
            color: #666;
            margin-bottom: 20px;
            padding-bottom: 20px;
            border-bottom: 2px solid #f0f0f0;
        }}
        .stats {{
            background: #f8f9ff;
            padding: 15px;
            border-radius: 8px;
            margin-bottom: 20px;
        }}
        .stats p {{
            margin: 5px 0;
        }}
        .kp-card {{
            background: white;
            border: 2px solid #e5e7eb;
            border-radius: 10px;
            padding: 20px;
            margin-bottom: 20px;
            transition: transform 0.2s;
        }}
        .kp-card:hover {{
            transform: translateY(-2px);
            border-color: #6366f1;
            box-shadow: 0 4px 12px rgba(99,102,241,0.1);
        }}
        .kp-card h3 {{
            color: #6366f1;
            margin-bottom: 10px;
        }}
        .description {{
            color: #666;
            margin-bottom: 15px;
            font-style: italic;
        }}
        .section {{
            margin-top: 15px;
        }}
        .section h4 {{
            color: #14b8a6;
            margin-bottom: 8px;
            font-size: 1.1em;
        }}
        .section ul {{
            margin-left: 20px;
        }}
        .section li {{
            margin: 5px 0;
            color: #444;
        }}
        .footer {{
            margin-top: 30px;
            padding-top: 20px;
            border-top: 2px solid #f0f0f0;
            text-align: center;
            color: #666;
        }}
        .encouragement {{
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 20px;
            border-radius: 10px;
            margin-top: 20px;
            text-align: center;
        }}
    </style>
</head>
<body>
    <div class="container">
        <h1>🎓 拓展学习推荐</h1>
        <div class="meta">
            <p>生成时间: {current_time}</p>
            <p>学生ID: {user_id}</p>
        </div>

        <div class="stats">
            <p><strong>学习统计:</strong></p>
            <p>累计答题: {total_answered} 题</p>
            <p>综合正确率: {accuracy}%</p>
            {weak_points_html}
            <p><strong>推荐类型:</strong> {'个性化推荐(基于错题分析)' if is_personalized else '通用推荐'}</p>
        </div>

        <h2 style="color: #6366f1; margin: 20px 0;">📖 推荐学习资源</h2>
        {kp_cards}

        <div class="encouragement">
            <h3>💪 加油!</h3>
            <p>学习是一个持续的过程,每一次练习都是进步的机会。</p>
            <p>建议您按照推荐的学习路径,循序渐进地掌握知识点。</p>
        </div>

        <div class="footer">
            <p>本页面由机器学习AI助教系统生成</p>
        </div>
    </div>
</body>
</html>"""

    return html


def generate_extensions(user_id: str) -> dict:
    """
    为学生生成个性化拓展阅读内容
    Args:
        user_id: 学生ID
    Returns:
        {"html": "完整HTML内容", "resources": [...拓展资源列表...]}
    """
    db = get_db()

    # 1. 获取学生答题中的错误知识点（从历史做题记录中）
    wrong_kps_rows = db.execute(
        """
        SELECT DISTINCT q.knowledge_point, q.chapter
        FROM user_answers ua
        JOIN questions q ON ua.question_id = q.question_id
        WHERE ua.user_id = ? AND ua.correct = 0
        ORDER BY ua.timestamp DESC
        LIMIT 10
        """,
        (user_id,)
    ).fetchall()
    wrong_kp_names = [r["knowledge_point"] for r in wrong_kps_rows]
    wrong_chapters = list(set(r["chapter"] for r in wrong_kps_rows))

    # 2. 从 extensions 表获取拓展资源（通过 knowledge_points 关联）
    ext_rows = []
    if wrong_kp_names:
        placeholders = ",".join("?" * len(wrong_kp_names))
        ext_rows = db.execute(
            f"""
            SELECT e.kp_id, e.next_steps, e.reading, e.practice,
                   k.name, k.chapter, k.description
            FROM extensions e
            JOIN knowledge_points k ON e.kp_id = k.kp_id
            WHERE k.name IN ({placeholders})
            LIMIT 5
            """,
            wrong_kp_names
        ).fetchall()

    # 如果没有匹配（学生没有错题或知识点未关联），使用随机推荐
    if not ext_rows:
        ext_rows = db.execute(
            """
            SELECT e.kp_id, e.next_steps, e.reading, e.practice,
                   k.name, k.chapter, k.description
            FROM extensions e
            JOIN knowledge_points k ON e.kp_id = k.kp_id
            ORDER BY RANDOM()
            LIMIT 4
            """
        ).fetchall()

    ext_data = [row_to_dict(r) for r in ext_rows]

    # 3. 获取学生整体表现摘要
    stats_row = db.execute(
        "SELECT COUNT(*) as total, SUM(correct) as correct_count "
        "FROM user_answers WHERE user_id = ?",
        (user_id,)
    ).fetchone()
    total_answered = stats_row["total"] if stats_row else 0
    accuracy = round(
        (stats_row["correct_count"] or 0) / total_answered * 100, 1
    ) if total_answered > 0 else 0

    # 4. 构建 DeepSeek Prompt (优化版本,更精炼)
    is_personalized = len(wrong_kp_names) > 0
    current_time = datetime.now().strftime("%Y年%m月%d日 %H:%M:%S")

    prompt = f"""为学生生成拓展学习推荐HTML页面。

【当前时间】
{current_time}

【学生情况】
ID: {user_id} | 答题: {total_answered}题 | 正确率: {accuracy}%
薄弱点: {json.dumps(wrong_kp_names, ensure_ascii=False)}
章节: {json.dumps(wrong_chapters, ensure_ascii=False)}

【推荐资源】
{json.dumps(ext_data, ensure_ascii=False, indent=2)}

【生成要求】
1. 页面头部: 标题、生成时间(使用上述当前时间)、学生情况摘要
2. 知识点卡片(每个薄弱点): 简介、学习路径、推荐书目、实践项目
3. 学习计划: 优先级任务、时间安排
4. 鼓励语

【HTML规范】
- 完整结构: <!DOCTYPE html>到</html>
- 内嵌CSS: 主色#6366f1,辅色#14b8a6,卡片布局
- 直接输出HTML,不用markdown包裹
- 确保标签完整闭合

直接输出HTML代码,从<!DOCTYPE html>开始。"""

    messages = [
        {"role": "system", "content": "你是机器学习AI助教,生成简洁美观的HTML学习推荐页面,直接输出HTML代码。"},
        {"role": "user", "content": prompt}
    ]

    # 5. 调用 DeepSeek API 生成 HTML (带错误处理和降级方案)
    html_content = None
    use_fallback = False

    try:
        logger.info(f"开始为学生 {user_id} 生成拓展推荐 (个性化: {is_personalized})")
        html_content = chat_completion(messages, temperature=0.8)
        html_content = clean_html(html_content)

        # 验证 HTML 完整性
        is_valid, error_msg = validate_html(html_content)
        if not is_valid:
            logger.warning(f"DeepSeek返回的HTML验证失败: {error_msg}, 使用降级模板")
            use_fallback = True

    except Exception as e:
        logger.error(f"DeepSeek API调用失败: {str(e)}, 使用降级模板")
        use_fallback = True

    # 6. 如果需要降级，使用模板生成
    if use_fallback:
        html_content = _generate_fallback_html(
            user_id, total_answered, accuracy,
            wrong_kp_names, ext_data, is_personalized
        )
        logger.info("已使用降级HTML模板生成内容")
    else:
        # 确保是合法 HTML (双重保险)
        if not html_content.strip().lower().startswith("<!doctype"):
            logger.warning("HTML缺少DOCTYPE声明，添加基础结构")
            html_content = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head><meta charset="UTF-8"><title>拓展学习推荐</title>
<style>body{{font-family:system-ui;padding:20px;background:#f0f4ff;}}</style>
</head>
<body>
<h1>拓展学习推荐</h1>
<div>{html_content}</div>
</body></html>"""

    logger.info(f"拓展推荐生成完成, HTML长度: {len(html_content)} 字符, 资源数: {len(ext_data)}")

    return {
        "html": html_content,
        "resources": ext_data,
        "weak_points": wrong_kp_names,
    }
