"""
api_table.py - 绘制完整 API 接口表格
输出: api_table.png
"""

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches

plt.rcParams['font.family'] = 'WenQuanYi Micro Hei'
plt.rcParams['axes.unicode_minus'] = False

# ── 数据定义 ────────────────────────────────────────────────
# (分组, 方法, 路径, 权限, 描述, 请求体/参数)
ROWS = [
    # 认证模块
    ('认证模块', 'POST', '/api/auth/register', '公开',
     '用户注册', 'user_id / name / password / user_type'),
    ('认证模块', 'POST', '/api/auth/login',    '公开',
     '用户登录，返回 JWT Token', 'user_id / password'),
    ('认证模块', 'POST', '/api/auth/logout',   '登录',
     '退出登录（前端清除 Token）', '—'),

    # 学生端 - 题目
    ('学生端\n题目', 'GET', '/api/student/chapters',                     '学生',
     '获取全部章节列表', '—'),
    ('学生端\n题目', 'GET', '/api/student/questions/chapter/{chapter}',  '学生',
     '按章节获取所有题目', 'path: chapter'),
    ('学生端\n题目', 'GET', '/api/student/questions/comprehensive',      '学生',
     '综合练习抽题（50 题）', '—'),

    # 学生端 - 答题
    ('学生端\n答题', 'POST', '/api/student/submit',   '学生',
     '批量提交答案，返回判题结果', 'answers: [{question_id, answer}]'),
    ('学生端\n答题', 'POST', '/api/student/analysis', '学生',
     '按题目 ID 获取错误解析', 'question_ids: [...]'),
    ('学生端\n答题', 'POST', '/api/student/rag-analysis', '学生',
     'RAG + Ollama 生成详细错题解析', 'question_id'),
    ('学生端\n答题', 'GET',  '/api/student/history',  '学生',
     '获取历史答题记录及整体统计', '—'),

    # 学生端 - 题目详情
    ('学生端\n题目详情', 'GET', '/api/student/question/{question_id}',               '学生',
     '获取单题完整信息', 'path: question_id'),
    ('学生端\n题目详情', 'GET', '/api/student/question/{question_id}/option-analysis','学生',
     'DeepSeek 逐选项分析（结果缓存）', 'path: question_id'),

    # 学生端 - 报告
    ('学生端\n学情报告', 'POST', '/api/student/report/generate',      '学生',
     'DeepSeek 生成 HTML 学情报告并保存', 'submit_results: [...]'),
    ('学生端\n学情报告', 'GET',  '/api/student/reports',              '学生',
     '获取历史报告列表', '—'),
    ('学生端\n学情报告', 'GET',  '/api/student/report/{report_id}',   '学生',
     '读取指定报告 HTML 内容', 'path: report_id'),

    # 学生端 - 拓展 & 问答
    ('学生端\n拓展问答', 'POST', '/api/student/extensions/generate', '学生',
     'DeepSeek 生成个性化拓展推荐页', '—'),
    ('学生端\n拓展问答', 'POST', '/api/student/chat',                '学生',
     'Ollama 多轮 AI 问答（持久化历史）', 'question'),
    ('学生端\n拓展问答', 'GET',  '/api/student/chat/history',        '学生',
     '获取全部对话记录', '—'),

    # 教师端
    ('教师端\n题目', 'GET', '/api/teacher/questions',                        '教师',
     '题目查询，支持章节/难度/关键词筛选', 'chapter / difficulty / keyword'),
    ('教师端\n学生监控', 'GET', '/api/teacher/students',                     '教师',
     '全部学生列表及答题统计', '—'),
    ('教师端\n学生监控', 'GET', '/api/teacher/student/{student_id}/records', '教师',
     '查看指定学生答题详情', 'path: student_id'),
    ('教师端\n学生监控', 'GET', '/api/teacher/student/{student_id}/reports', '教师',
     '查看指定学生报告列表', 'path: student_id'),
    ('教师端\n学生监控', 'GET', '/api/teacher/student/{s_id}/report/{r_id}', '教师',
     '读取指定学生的指定报告', 'path: student_id, report_id'),
    ('教师端\n统计', 'GET', '/api/teacher/chapters/stats',                   '教师',
     '按章节聚合错误率统计（供 ECharts 渲染）', '—'),

    # 共用
    ('共用\n知识图谱', 'GET',  '/api/knowledge-graph',           '登录',
     '知识图谱节点与关系数据', '—'),
    ('共用\n知识图谱', 'POST', '/api/knowledge-graph/click',     '登录',
     '记录学生点击知识点（热度 +1）', 'kp_id'),
    ('共用\n知识图谱', 'GET',  '/api/knowledge-graph/heatmap',  '教师',
     '各知识点点击热度汇总', '—'),
    ('共用', 'GET', '/api/health', '公开',
     '健康检查', '—'),
]

# ── 颜色 ────────────────────────────────────────────────────
GROUP_COLORS = {
    '认证模块':   '#7c3aed',
    '学生端\n题目':    '#2563eb',
    '学生端\n答题':    '#0891b2',
    '学生端\n题目详情': '#0e7490',
    '学生端\n学情报告': '#059669',
    '学生端\n拓展问答': '#047857',
    '教师端\n题目':    '#b45309',
    '教师端\n学生监控': '#c2410c',
    '教师端\n统计':    '#9a3412',
    '共用\n知识图谱':  '#4338ca',
    '共用':           '#374151',
}
METHOD_COLOR = {
    'GET':  '#16a34a',
    'POST': '#d97706',
}
AUTH_COLOR = {
    '公开': '#6b7280',
    '登录': '#2563eb',
    '学生': '#0891b2',
    '教师': '#b45309',
}

# ── 布局常量 ─────────────────────────────────────────────────
N = len(ROWS)
ROW_H   = 0.44   # 每行高度（数据坐标）
HEAD_H  = 0.60   # 表头高度
TOTAL_H = HEAD_H + N * ROW_H + 0.6

COL_X = [0.18, 1.02, 2.08, 8.28, 9.28, 11.78]  # 列左边界
COL_W = [0.82, 1.04, 6.18, 0.98, 2.48, 7.52]   # 列宽
HEADERS = ['分组', '方法', 'API 路径', '权限', '功能描述', '请求参数 / Path变量']
PAGE_W  = sum(COL_W) + COL_X[0] + 0.18          # ≈ 18.98

BG = '#f8fafc'

fig, ax = plt.subplots(figsize=(PAGE_W, TOTAL_H))
ax.set_xlim(0, PAGE_W)
ax.set_ylim(0, TOTAL_H)
ax.axis('off')
fig.patch.set_facecolor(BG)
ax.set_facecolor(BG)

TOP = TOTAL_H - 0.28   # 起始 y（留顶部边距）

# ── 标题 ─────────────────────────────────────────────────────
ax.text(PAGE_W / 2, TOTAL_H - 0.14,
        '机器学习课程 AI 助教系统 — 完整 API 接口表',
        ha='center', va='center', fontsize=13, fontweight='bold', color='#1e293b')

# ── 表头 ─────────────────────────────────────────────────────
hy = TOP - HEAD_H
ax.add_patch(plt.Rectangle((COL_X[0], hy), sum(COL_W), HEAD_H,
                            facecolor='#1e293b', edgecolor='none'))
for ci, (hx, hw, ht) in enumerate(zip(COL_X, COL_W, HEADERS)):
    ax.text(hx + hw / 2, hy + HEAD_H / 2, ht,
            ha='center', va='center', fontsize=9.5,
            color='white', fontweight='bold')

# 表头分隔线
for hx in COL_X[1:]:
    ax.plot([hx, hx], [hy, hy + HEAD_H], color='#374151', lw=0.8)

# ── 数据行 ────────────────────────────────────────────────────
prev_group = None
group_start_y = None
group_rows = []   # (group, y_top, y_bot)

for ri, row in enumerate(ROWS):
    group, method, path, auth, desc, params = row
    ry = TOP - HEAD_H - (ri + 1) * ROW_H

    # 行底色（交替）
    row_bg = 'white' if ri % 2 == 0 else '#f1f5f9'
    ax.add_patch(plt.Rectangle((COL_X[0], ry), sum(COL_W), ROW_H,
                               facecolor=row_bg, edgecolor='none'))

    # 分组列：同组合并（仅在首行绘制文字，末行划底线）
    if group != prev_group:
        if prev_group is not None:
            group_rows.append((prev_group, group_start_y, ry + ROW_H))
        group_start_y = ry + ROW_H
        prev_group = group
    if ri == N - 1:
        group_rows.append((group, group_start_y, ry))

    cy = ry + ROW_H / 2

    # 方法 badge
    mc = METHOD_COLOR.get(method, '#6b7280')
    ax.add_patch(plt.Rectangle((COL_X[1] + 0.06, ry + 0.07),
                               COL_W[1] - 0.12, ROW_H - 0.14,
                               facecolor=mc, edgecolor='none',
                               joinstyle='round'))
    ax.text(COL_X[1] + COL_W[1] / 2, cy, method,
            ha='center', va='center', fontsize=8,
            color='white', fontweight='bold')

    # 路径
    ax.text(COL_X[2] + 0.18, cy, path,
            ha='left', va='center', fontsize=8,
            color='#1e40af', fontfamily='monospace')

    # 权限 badge
    ac = AUTH_COLOR.get(auth, '#6b7280')
    ax.add_patch(plt.Rectangle((COL_X[3] + 0.06, ry + 0.09),
                               COL_W[3] - 0.12, ROW_H - 0.18,
                               facecolor=ac, edgecolor='none', alpha=0.15))
    ax.add_patch(plt.Rectangle((COL_X[3] + 0.06, ry + 0.09),
                               COL_W[3] - 0.12, ROW_H - 0.18,
                               facecolor='none', edgecolor=ac,
                               linewidth=0.8))
    ax.text(COL_X[3] + COL_W[3] / 2, cy, auth,
            ha='center', va='center', fontsize=7.8, color=ac, fontweight='bold')

    # 描述
    ax.text(COL_X[4] + 0.14, cy, desc,
            ha='left', va='center', fontsize=8.2, color='#1e293b')

    # 参数
    ax.text(COL_X[5] + 0.14, cy, params,
            ha='left', va='center', fontsize=7.8, color='#475569',
            style='italic' if params == '—' else 'normal')

    # 水平分隔线
    lc = '#e2e8f0' if ri % 2 == 0 else '#cbd5e1'
    ax.plot([COL_X[0], COL_X[0] + sum(COL_W)], [ry, ry], color=lc, lw=0.6)

# ── 分组列绘制 ────────────────────────────────────────────────
for gname, y_top, y_bot in group_rows:
    gc = GROUP_COLORS.get(gname, '#374151')
    h  = y_top - y_bot
    ax.add_patch(plt.Rectangle((COL_X[0], y_bot), COL_W[0], h,
                               facecolor=gc, edgecolor='none', alpha=0.88))
    ax.text(COL_X[0] + COL_W[0] / 2, (y_top + y_bot) / 2,
            gname, ha='center', va='center', fontsize=8,
            color='white', fontweight='bold')
    ax.plot([COL_X[0], COL_X[0] + sum(COL_W)], [y_bot, y_bot],
            color='#94a3b8', lw=0.9)

# ── 外框 + 列分隔线 ──────────────────────────────────────────
bot_y = TOP - HEAD_H - N * ROW_H
ax.add_patch(plt.Rectangle((COL_X[0], bot_y), sum(COL_W), HEAD_H + N * ROW_H,
                           facecolor='none', edgecolor='#94a3b8', linewidth=1.2))
for hx in COL_X[1:]:
    ax.plot([hx, hx], [bot_y, TOP], color='#cbd5e1', lw=0.8)

# ── 底部统计信息 ─────────────────────────────────────────────
ax.text(COL_X[0], bot_y - 0.22,
        f'共 {N} 个 API 端点  |  GET: {sum(1 for r in ROWS if r[1]=="GET")} 个  |'
        f'  POST: {sum(1 for r in ROWS if r[1]=="POST")} 个  |  '
        f'认证方式：JWT Bearer Token（7天有效）',
        fontsize=8, color='#64748b')

plt.tight_layout(pad=0.1)
plt.savefig('/home/shiki/26graduate/description/api_table.png',
            dpi=160, bbox_inches='tight', facecolor=BG)
print('已保存: api_table.png')
