"""
services/report_service.py - 学情报告生成服务
调用 DeepSeek API 生成个性化 HTML 学情报告，保存到本地文件系统
报告路径：{REPORT_BASE_DIR}/stu_{user_id}/{report_id}.html
"""
import os
import uuid
import json
from datetime import datetime, timezone
from models.db import get_db
from utils.deepseek import chat_completion, clean_html
from config import REPORT_BASE_DIR


def generate_report(user_id: str, submit_results: list[dict]) -> str:
    """
    生成学情报告并保存为 HTML 文件
    Args:
        user_id: 学生ID
        submit_results: 本次提交的判题结果（来自 answer_service.submit_answers）
    Returns:
        report_id（HTML 文件名，不含 .html 后缀）
    Raises:
        Exception: DeepSeek API 调用失败或文件写入失败时抛出
    """
    db = get_db()
    total = len(submit_results)
    correct_count = sum(1 for r in submit_results if r["is_correct"])
    wrong_count = total - correct_count
    score = round(correct_count / total * 100, 1) if total > 0 else 0

    # 1. 收集错题相关信息
    wrong_results = [r for r in submit_results if not r["is_correct"]]
    wrong_kp_names = list(set(r["knowledge_point"] for r in wrong_results))
    wrong_chapters = list(set(r["chapter"] for r in wrong_results))

    # 2. 查询错题知识点的详细描述
    kp_details = []
    if wrong_kp_names:
        placeholders = ",".join("?" * len(wrong_kp_names))
        kp_rows = db.execute(
            f"SELECT name, description, chapter FROM knowledge_points "
            f"WHERE name IN ({placeholders})",
            wrong_kp_names
        ).fetchall()
        kp_details = [dict(r) for r in kp_rows]

    # 3. 查询相关诊断规则（提供给 AI 参考）
    rules = db.execute(
        "SELECT rule_id, criteria, analysis, suggestion FROM diagnosis_rules LIMIT 20"
    ).fetchall()
    rules_text = "\n".join([
        f"• 规则{r['rule_id']}: 触发条件={r['criteria']} | 分析={r['analysis']} | 建议={r['suggestion']}"
        for r in rules
    ])

    # 4. 按章节统计本次错误率
    chapter_stats = {}
    for r in submit_results:
        ch = r["chapter"]
        if ch not in chapter_stats:
            chapter_stats[ch] = {"total": 0, "wrong": 0}
        chapter_stats[ch]["total"] += 1
        if not r["is_correct"]:
            chapter_stats[ch]["wrong"] += 1

    chapter_stats_text = "\n".join([
        f"  {ch}: {v['total']}题, 错{v['wrong']}题, "
        f"错误率{round(v['wrong']/v['total']*100, 1) if v['total'] > 0 else 0}%"
        for ch, v in chapter_stats.items()
    ])

    # 5. 查询学生历史整体表现
    history_row = db.execute(
        "SELECT COUNT(*) as total, SUM(correct) as correct_count "
        "FROM user_answers WHERE user_id = ?",
        (user_id,)
    ).fetchone()
    total_history = history_row["total"] if history_row else 0
    correct_history = (history_row["correct_count"] or 0) if history_row else 0

    # 6. 构建 DeepSeek Prompt
    prompt = f"""请你作为机器学习课程的 AI 助教，为以下学生生成一份专业、详细且美观的学情报告。

【学生信息】
学生ID: {user_id}
报告生成时间: {datetime.now().strftime('%Y年%m月%d日 %H:%M')}

【本次测试表现】
总题数: {total} 题
答对: {correct_count} 题
答错: {wrong_count} 题
得分率: {score}%

【各章节错误情况】
{chapter_stats_text}

【薄弱知识点】
{json.dumps(wrong_kp_names, ensure_ascii=False)}

【知识点详情】
{json.dumps(kp_details, ensure_ascii=False, indent=2)}

【历史整体表现】
累计答题: {total_history} 题，历史正确率: {round(correct_history/total_history*100, 1) if total_history > 0 else 0}%

【诊断规则参考】
{rules_text}

请生成一份完整的 HTML 学情报告，要求：
1. 包含完整的 HTML 结构（<!DOCTYPE html> 到 </html>）
2. 内嵌 CSS 样式（不依赖外部资源，使用渐变色和卡片设计，美观专业）
3. 报告包含以下模块：
   - 标题栏（学生ID、报告编号、生成时间）
   - 总体表现仪表盘（得分率用环形进度条 CSS 实现）
   - 各章节错误率分析表格
   - 薄弱知识点深度分析（每个知识点：定义、常见误区、复习建议）
   - 个性化学习建议（基于诊断规则，给出3-5条具体建议）
   - 下一步学习计划（按优先级排序）
4. 配色方案：主色 #4f46e5（靛蓝），辅色 #10b981（绿色），错误色 #ef4444（红色）
5. 字体使用 system-ui

只输出纯 HTML，从 <!DOCTYPE html> 开始，到 </html> 结束，不要包含任何 markdown 标记。"""

    # 7. 调用 DeepSeek 生成 HTML
    messages = [
        {"role": "system", "content": "你是专业的机器学习课程AI助教，擅长生成结构清晰、内容丰富的HTML格式学情报告。"},
        {"role": "user", "content": prompt}
    ]
    html_content = chat_completion(messages, temperature=0.7, max_tokens=4096)
    html_content = clean_html(html_content)

    # 确保是合法 HTML（简单检查）
    if not html_content.strip().lower().startswith("<!doctype"):
        html_content = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head><meta charset="UTF-8"><title>学情报告</title>
<style>body{{font-family:system-ui;padding:20px;background:#f5f5f5;}}</style>
</head>
<body>
<h1>学情报告</h1>
<p>学生ID：{user_id}</p>
<p>得分率：{score}%（{correct_count}/{total}）</p>
<div>{html_content}</div>
</body></html>"""

    # 8. 保存到文件
    report_id = datetime.now().strftime("%Y%m%d%H%M%S") + "_" + str(uuid.uuid4())[:8]
    stu_dir = os.path.join(REPORT_BASE_DIR, f"stu_{user_id}")
    os.makedirs(stu_dir, exist_ok=True)

    report_path = os.path.join(stu_dir, f"{report_id}.html")
    with open(report_path, "w", encoding="utf-8") as f:
        f.write(html_content)

    return report_id


def list_reports(user_id: str) -> list[dict]:
    """
    列出学生所有历史学情报告（扫描文件系统）
    Returns:
        按时间倒序的报告列表 [{"report_id", "created_at", "file_size"}, ...]
    """
    stu_dir = os.path.join(REPORT_BASE_DIR, f"stu_{user_id}")
    if not os.path.exists(stu_dir):
        return []

    reports = []
    for fname in sorted(os.listdir(stu_dir), reverse=True):
        if fname.endswith(".html"):
            report_id = fname[:-5]  # 去掉 .html 后缀
            fpath = os.path.join(stu_dir, fname)
            stat = os.stat(fpath)
            reports.append({
                "report_id": report_id,
                "created_at": datetime.fromtimestamp(stat.st_mtime).strftime(
                    "%Y-%m-%d %H:%M:%S"
                ),
                "file_size": stat.st_size,
            })
    return reports


def get_report_content(user_id: str, report_id: str) -> str | None:
    """
    读取指定学情报告的 HTML 内容
    Returns:
        HTML 字符串，文件不存在时返回 None
    """
    # 安全校验：防止路径穿越攻击
    if ".." in report_id or "/" in report_id or "\\" in report_id:
        return None

    report_path = os.path.join(REPORT_BASE_DIR, f"stu_{user_id}", f"{report_id}.html")
    if not os.path.exists(report_path):
        return None

    with open(report_path, "r", encoding="utf-8") as f:
        return f.read()
