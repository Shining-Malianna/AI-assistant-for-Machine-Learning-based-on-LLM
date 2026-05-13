"""
route_table.py - 绘制前端完整路由表格
输出: route_table.png
"""

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

plt.rcParams['font.family'] = 'WenQuanYi Micro Hei'
plt.rcParams['axes.unicode_minus'] = False

# ── 数据定义 ────────────────────────────────────────────────
# (分组, 路径, 路由名称, 组件文件, 角色限制, 功能描述)
ROWS = [
    # 公共
    ('公共', '/',                    'home',
     'HomeView.vue',                 '无（公开）',
     '注册 / 登录入口，含图形验证码'),

    # 学生端
    ('学生端', '/student',                           'student-home',
     'student/StudentHomeView.vue',                  '学生 (stu)',
     '学生主页，功能导航卡片'),
    ('学生端', '/student/practice',                  'practice-select',
     'student/PracticeSelectView.vue',               '学生 (stu)',
     '选择练习模式：章节练习 / 综合练习'),
    ('学生端', '/student/quiz',                      'quiz',
     'student/QuizView.vue',                         '学生 (stu)',
     '答题页面，QuestionCard 卡片布局，批量提交'),
    ('学生端', '/student/analysis',                  'analysis',
     'student/AnalysisView.vue',                     '学生 (stu)',
     '答题解析页，展示错题列表及 RAG / DeepSeek 解析'),
    ('学生端', '/student/report/:reportId',           'report',
     'student/ReportView.vue',                       '学生 (stu)',
     '查看单份学情报告（内嵌 HTML 渲染）'),
    ('学生端', '/student/extension',                 'extension',
     'student/ExtensionView.vue',                    '学生 (stu)',
     'DeepSeek 个性化拓展阅读推荐（HTML 页面）'),
    ('学生端', '/student/question/:questionId',      'question-detail',
     'student/QuestionDetailView.vue',               '学生 (stu)',
     '题目详情：选项分析 + AI 自由问答'),
    ('学生端', '/student/history',                   'history',
     'student/HistoryView.vue',                      '学生 (stu)',
     '历史答题记录，含整体统计和逐题明细'),
    ('学生端', '/student/knowledge-graph',           'student-knowledge-graph',
     'KnowledgeGraphView.vue',                       '学生 (stu)',
     '知识图谱力导向图，支持节点详情查看与热度上报'),

    # 教师端
    ('教师端', '/teacher',                           'teacher-home',
     'teacher/TeacherHomeView.vue',                  '教师 (teacher)',
     '教师主页，功能导航卡片'),
    ('教师端', '/teacher/questions',                 'teacher-questions',
     'teacher/QuestionQueryView.vue',                '教师 (teacher)',
     '题目查询：章节 / 难度 / 关键词多条件筛选'),
    ('教师端', '/teacher/students',                  'teacher-students',
     'teacher/StudentMonitorView.vue',               '教师 (teacher)',
     '学生监控面板：准确率统计，点击查看学生详情'),
    ('教师端', '/teacher/stats',                    'teacher-stats',
     'teacher/ChapterStatsView.vue',                 '教师 (teacher)',
     '章节统计：ECharts 柱状图，错误率三色渐变着色'),
    ('教师端', '/teacher/knowledge-graph',           'teacher-knowledge-graph',
     'teacher/TeacherKnowledgeGraphView.vue',        '教师 (teacher)',
     '知识图谱热力图：各节点点击热度可视化'),

    # 通配
    ('通配', '/:pathMatch(.*)*',                    '—',
     '—',                                            '无',
     '404 重定向 → 首页 /'),
]

# ── 颜色方案 ─────────────────────────────────────────────────
GROUP_COLOR = {
    '公共':  '#374151',
    '学生端': '#2563eb',
    '教师端': '#b45309',
    '通配':  '#6b7280',
}
ROLE_COLOR = {
    '无（公开）':     '#6b7280',
    '学生 (stu)':   '#2563eb',
    '教师 (teacher)':'#b45309',
    '无':            '#6b7280',
}

# ── 列定义 ──────────────────────────────────────────────────
# (header, x_left, width)
COLS = [
    ('分组',     0.18,  0.82),
    ('路由路径', 1.02,  4.50),
    ('路由名称', 5.54,  2.40),
    ('视图组件', 7.96,  4.20),
    ('角色限制', 12.18, 2.00),
    ('功能描述', 14.20, 5.30),
]
COL_X = [c[1] for c in COLS]
COL_W = [c[2] for c in COLS]
HEADERS = [c[0] for c in COLS]

# ── 布局常量 ─────────────────────────────────────────────────
N       = len(ROWS)
ROW_H   = 0.50
HEAD_H  = 0.60
TOTAL_H = HEAD_H + N * ROW_H + 0.78
PAGE_W  = COL_X[-1] + COL_W[-1] + 0.18

BG = '#f8fafc'
fig, ax = plt.subplots(figsize=(PAGE_W, TOTAL_H))
ax.set_xlim(0, PAGE_W)
ax.set_ylim(0, TOTAL_H)
ax.axis('off')
fig.patch.set_facecolor(BG)
ax.set_facecolor(BG)

TOP = TOTAL_H - 0.32

# ── 标题 ─────────────────────────────────────────────────────
ax.text(PAGE_W / 2, TOTAL_H - 0.16,
        '机器学习课程 AI 助教系统 — 前端完整路由表',
        ha='center', va='center', fontsize=13, fontweight='bold', color='#1e293b')

# ── 表头 ─────────────────────────────────────────────────────
hy = TOP - HEAD_H
ax.add_patch(plt.Rectangle((COL_X[0], hy), sum(COL_W), HEAD_H,
                            facecolor='#1e293b', edgecolor='none'))
for ci, (hx, hw, ht) in enumerate(zip(COL_X, COL_W, HEADERS)):
    ax.text(hx + hw / 2, hy + HEAD_H / 2, ht,
            ha='center', va='center', fontsize=9.5,
            color='white', fontweight='bold')
for hx in COL_X[1:]:
    ax.plot([hx, hx], [hy, hy + HEAD_H], color='#374151', lw=0.8)

# ── 数据行 ────────────────────────────────────────────────────
prev_group  = None
group_start = None
group_list  = []

for ri, row in enumerate(ROWS):
    group, path, name, comp, role, desc = row
    ry = TOP - HEAD_H - (ri + 1) * ROW_H

    # 交替行底色
    row_bg = 'white' if ri % 2 == 0 else '#f1f5f9'
    ax.add_patch(plt.Rectangle((COL_X[0], ry), sum(COL_W), ROW_H,
                               facecolor=row_bg, edgecolor='none'))

    # 分组追踪
    if group != prev_group:
        if prev_group is not None:
            group_list.append((prev_group, group_start, ry + ROW_H))
        group_start = ry + ROW_H
        prev_group  = group
    if ri == N - 1:
        group_list.append((group, group_start, ry))

    cy = ry + ROW_H / 2

    # 路由路径（等宽字体，蓝色，path param 高亮）
    path_disp = path
    ax.text(COL_X[1] + 0.16, cy, path_disp,
            ha='left', va='center', fontsize=8.4,
            color='#1d4ed8', fontfamily='monospace')

    # 路由名称
    name_color = '#6b7280' if name == '—' else '#374151'
    ax.text(COL_X[2] + 0.14, cy, name,
            ha='left', va='center', fontsize=8, color=name_color,
            style='italic' if name == '—' else 'normal')

    # 视图组件（等宽字体）
    comp_color = '#6b7280' if comp == '—' else '#047857'
    ax.text(COL_X[3] + 0.14, cy, comp,
            ha='left', va='center', fontsize=7.8,
            color=comp_color, fontfamily='monospace')

    # 角色限制 badge
    rc = ROLE_COLOR.get(role, '#6b7280')
    bw = COL_W[4] - 0.24
    ax.add_patch(plt.Rectangle((COL_X[4] + 0.12, ry + 0.10),
                               bw, ROW_H - 0.20,
                               facecolor=rc, edgecolor='none', alpha=0.12))
    ax.add_patch(plt.Rectangle((COL_X[4] + 0.12, ry + 0.10),
                               bw, ROW_H - 0.20,
                               facecolor='none', edgecolor=rc, linewidth=0.9))
    ax.text(COL_X[4] + COL_W[4] / 2, cy, role,
            ha='center', va='center', fontsize=7.6,
            color=rc, fontweight='bold')

    # 功能描述
    ax.text(COL_X[5] + 0.16, cy, desc,
            ha='left', va='center', fontsize=8.2, color='#1e293b')

    # 水平分隔线
    lc = '#e2e8f0' if ri % 2 == 0 else '#cbd5e1'
    ax.plot([COL_X[0], COL_X[0] + sum(COL_W)], [ry, ry], color=lc, lw=0.6)

# ── 分组列绘制 ────────────────────────────────────────────────
for gname, y_top, y_bot in group_list:
    gc = GROUP_COLOR.get(gname, '#374151')
    h  = y_top - y_bot
    ax.add_patch(plt.Rectangle((COL_X[0], y_bot), COL_W[0], h,
                               facecolor=gc, edgecolor='none', alpha=0.88))
    ax.text(COL_X[0] + COL_W[0] / 2, (y_top + y_bot) / 2,
            gname, ha='center', va='center', fontsize=8.5,
            color='white', fontweight='bold')
    ax.plot([COL_X[0], COL_X[0] + sum(COL_W)], [y_bot, y_bot],
            color='#94a3b8', lw=1.0)

# ── 外框 + 列分隔线 ──────────────────────────────────────────
bot_y = TOP - HEAD_H - N * ROW_H
ax.add_patch(plt.Rectangle((COL_X[0], bot_y), sum(COL_W), HEAD_H + N * ROW_H,
                           facecolor='none', edgecolor='#94a3b8', linewidth=1.2))
for hx in COL_X[1:]:
    ax.plot([hx, hx], [bot_y, TOP], color='#cbd5e1', lw=0.8)

# ── 路由守卫说明 ─────────────────────────────────────────────
guard_y = bot_y - 0.52
ax.add_patch(plt.Rectangle((COL_X[0], guard_y), sum(COL_W), 0.42,
                           facecolor='#f0f9ff', edgecolor='#bae6fd',
                           linewidth=0.9))
ax.text(COL_X[0] + 0.2, guard_y + 0.21,
        '全局路由守卫（router.beforeEach）：'
        '① 未登录访问受保护路由 → 重定向 /    '
        '② 角色不匹配（学生访问 /teacher/* 或反之）→ 重定向 /    '
        '③ 已登录用户访问 / → 自动跳转对应端主页',
        ha='left', va='center', fontsize=8, color='#0369a1')

# ── 底部统计 ─────────────────────────────────────────────────
stu_cnt  = sum(1 for r in ROWS if r[0] == '学生端')
tea_cnt  = sum(1 for r in ROWS if r[0] == '教师端')
ax.text(COL_X[0], guard_y - 0.22,
        f'共 {N} 条路由  |  学生端：{stu_cnt} 条  |  教师端：{tea_cnt} 条  |  '
        f'公共：1 条  |  通配 404：1 条  |  懒加载：所有视图组件均采用动态 import()',
        fontsize=8, color='#64748b')

plt.tight_layout(pad=0.1)
plt.savefig('/home/shiki/26graduate/description/route_table.png',
            dpi=160, bbox_inches='tight', facecolor=BG)
print('已保存: route_table.png')
