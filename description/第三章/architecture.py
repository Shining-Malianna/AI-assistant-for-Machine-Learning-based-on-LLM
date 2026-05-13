"""
architecture.py - 绘制机器学习AI助教系统总体架构图
输出: architecture.png
"""

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
import matplotlib.patheffects as pe

plt.rcParams['font.family'] = 'WenQuanYi Micro Hei'
plt.rcParams['axes.unicode_minus'] = False

fig, ax = plt.subplots(figsize=(18, 13))
ax.set_xlim(0, 18)
ax.set_ylim(0, 13)
ax.axis('off')

# ── 颜色方案 ────────────────────────────────────────────────
C_FE    = '#4f46e5'   # 前端层 - 靛蓝
C_BE    = '#0891b2'   # 后端层 - 蓝绿
C_DB    = '#059669'   # 数据层 - 绿
C_AI    = '#d97706'   # AI层   - 橙
C_ARROW = '#6b7280'
C_BG    = '#f8fafc'
C_LIGHT = '#f1f5f9'

fig.patch.set_facecolor(C_BG)
ax.set_facecolor(C_BG)


def draw_layer_box(ax, x, y, w, h, color, alpha=0.12, lw=2.0, ls='-'):
    rect = FancyBboxPatch((x, y), w, h,
                          boxstyle="round,pad=0.08",
                          facecolor=color, alpha=alpha,
                          edgecolor=color, linewidth=lw, linestyle=ls)
    ax.add_patch(rect)


def draw_box(ax, x, y, w, h, color, text, fontsize=9.5, text_color='white',
             bold=True, sub_text=None):
    rect = FancyBboxPatch((x, y), w, h,
                          boxstyle="round,pad=0.07",
                          facecolor=color, alpha=0.92,
                          edgecolor='white', linewidth=1.2)
    ax.add_patch(rect)
    weight = 'bold' if bold else 'normal'
    ty = y + h / 2 + (0.12 if sub_text else 0)
    ax.text(x + w / 2, ty, text,
            ha='center', va='center', fontsize=fontsize,
            color=text_color, fontweight=weight)
    if sub_text:
        ax.text(x + w / 2, y + h / 2 - 0.18, sub_text,
                ha='center', va='center', fontsize=7.5,
                color='white', alpha=0.85)


def draw_arrow(ax, x1, y1, x2, y2, label='', color=C_ARROW, bidirectional=False):
    style = '<->' if bidirectional else '->'
    ax.annotate('', xy=(x2, y2), xytext=(x1, y1),
                arrowprops=dict(arrowstyle=style, color=color,
                                lw=1.8, connectionstyle='arc3,rad=0'))
    if label:
        mx, my = (x1 + x2) / 2, (y1 + y2) / 2
        ax.text(mx + 0.12, my, label, fontsize=7.5, color=color,
                ha='left', va='center',
                bbox=dict(boxstyle='round,pad=0.2', facecolor='white',
                          edgecolor=color, alpha=0.85, linewidth=0.8))


# ══════════════════════════════════════════════════════════════
# 标题
# ══════════════════════════════════════════════════════════════
ax.text(9, 12.55, '机器学习课程 AI 助教系统 — 总体架构图',
        ha='center', va='center', fontsize=16, fontweight='bold',
        color='#1e293b')

# ══════════════════════════════════════════════════════════════
# 层 1：前端展示层  (y: 9.8 ~ 11.8)
# ══════════════════════════════════════════════════════════════
draw_layer_box(ax, 0.4, 9.7, 17.2, 2.15, C_FE, alpha=0.10, lw=1.8)
ax.text(0.75, 11.6, '前端展示层', fontsize=10, fontweight='bold', color=C_FE)
ax.text(0.75, 11.28, 'Vue 3 + Vite  |  端口 5173', fontsize=8, color=C_FE, alpha=0.8)

# 学生端视图
student_views = [
    ('练习选择', '章节/综合'),
    ('答题页面', 'QuizView'),
    ('解析报告', 'AnalysisView'),
    ('拓展阅读', 'ExtensionView'),
    ('AI 问答', 'ChatView'),
    ('历史记录', 'HistoryView'),
    ('知识图谱', '学生端'),
]
for i, (name, sub) in enumerate(student_views):
    x = 0.6 + i * 2.1
    draw_box(ax, x, 9.85, 1.88, 1.2, C_FE, name, fontsize=8.5, sub_text=sub)

# 教师端视图
teacher_views = [
    ('题目查询', 'QuestionQuery'),
    ('学生监控', 'StudentMonitor'),
    ('章节统计', 'ECharts'),
    ('知识热力图', '教师端'),
]
for i, (name, sub) in enumerate(teacher_views):
    x = 0.6 + i * 2.1 + 7 * 2.1 + 0.3
    draw_box(ax, x, 9.85, 1.88, 1.2, '#7c3aed', name, fontsize=8.5, sub_text=sub)

# 分隔线
ax.plot([14.86, 14.86], [9.85, 11.05], color='white', lw=1.2, alpha=0.6, ls='--')
ax.text(7.7, 10.45, '学生端（9个视图）', fontsize=8, color='white', ha='center',
        alpha=0.7, style='italic')
ax.text(15.95, 10.45, '教师端（4个视图）', fontsize=8, color='white', ha='center',
        alpha=0.7, style='italic')

# ══════════════════════════════════════════════════════════════
# 箭头 前端 → 后端
# ══════════════════════════════════════════════════════════════
draw_arrow(ax, 9, 9.7, 9, 9.18,
           label='HTTP/JSON  Axios + JWT Token', bidirectional=True, color=C_FE)

# ══════════════════════════════════════════════════════════════
# 层 2：后端服务层  (y: 5.4 ~ 9.1)
# ══════════════════════════════════════════════════════════════
draw_layer_box(ax, 0.4, 5.3, 17.2, 3.8, C_BE, alpha=0.10, lw=1.8)
ax.text(0.75, 9.0, '后端服务层', fontsize=10, fontweight='bold', color=C_BE)
ax.text(0.75, 8.68, 'Flask (Python 3)  |  端口 8070', fontsize=8, color=C_BE, alpha=0.8)

# 路由层
draw_layer_box(ax, 0.6, 7.95, 4.8, 1.1, C_BE, alpha=0.18, lw=1.2)
ax.text(3.0, 9.0, '路由层 (Blueprint)', fontsize=8.5, ha='center', color=C_BE,
        fontweight='bold')
route_items = ['auth.py\n/api/auth', 'student.py\n/api/student', 'teacher.py\n/api/teacher']
route_colors = ['#0e7490', '#0891b2', '#06b6d4']
for i, (txt, c) in enumerate(zip(route_items, route_colors)):
    draw_box(ax, 0.75 + i * 1.56, 8.05, 1.42, 0.85, c, txt, fontsize=7.5)

# 业务逻辑层
draw_layer_box(ax, 5.7, 7.95, 6.0, 1.1, C_BE, alpha=0.18, lw=1.2)
ax.text(8.7, 9.0, '业务逻辑层 (Services)', fontsize=8.5, ha='center', color=C_BE,
        fontweight='bold')
svc_items = ['question\n_service', 'answer\n_service', 'report\n_service',
             'extension\n_service', 'rag\n_service']
for i, txt in enumerate(svc_items):
    draw_box(ax, 5.85 + i * 1.17, 8.05, 1.05, 0.85, '#0e7490', txt, fontsize=7)

# 工具层
draw_layer_box(ax, 12.0, 7.95, 5.4, 1.1, C_BE, alpha=0.18, lw=1.2)
ax.text(14.7, 9.0, '工具层 (Utils)', fontsize=8.5, ha='center', color=C_BE,
        fontweight='bold')
util_items = ['deepseek.py\n云端AI封装', 'ollama.py\n本地AI封装',
              'jwt_helper.py\nJWT认证', 'decorators.py\n权限装饰器']
for i, txt in enumerate(util_items):
    draw_box(ax, 12.15 + i * 1.3, 8.05, 1.18, 0.85, '#155e75', txt, fontsize=7)

# 中间行：认证 + 全局接口
draw_box(ax, 0.6, 6.7, 2.4, 0.9, '#0e7490',
         'Flask-CORS\n跨域配置', fontsize=8)
draw_box(ax, 3.2, 6.7, 2.4, 0.9, '#0e7490',
         'JWT 中间件\n权限校验', fontsize=8)
draw_box(ax, 5.8, 6.7, 3.0, 0.9, '#0e7490',
         '知识图谱接口\n/api/knowledge-graph', fontsize=8)
draw_box(ax, 9.0, 6.7, 3.0, 0.9, '#0e7490',
         '热力图接口\n/api/knowledge-graph/heatmap', fontsize=8)
draw_box(ax, 12.2, 6.7, 2.8, 0.9, '#0e7490',
         '健康检查\n/api/health', fontsize=8)
draw_box(ax, 15.2, 6.7, 2.2, 0.9, '#0e7490',
         'WAL 模式\n连接复用', fontsize=8)

# 配置层
draw_box(ax, 0.6, 5.45, 16.6, 0.9, '#164e63',
         'config.py — 全局配置（DB路径 / DeepSeek API Key / JWT密钥 / CORS白名单 / 端口）',
         fontsize=8.5)

# ══════════════════════════════════════════════════════════════
# 箭头 后端 → 数据 + AI
# ══════════════════════════════════════════════════════════════
draw_arrow(ax, 4.5, 5.3, 4.5, 4.75, color=C_BE, bidirectional=True)
draw_arrow(ax, 13.5, 5.3, 13.5, 4.75, color=C_AI, bidirectional=True)

# ══════════════════════════════════════════════════════════════
# 层 3：数据存储层  (y: 2.0 ~ 5.1) — 左侧
# ══════════════════════════════════════════════════════════════
draw_layer_box(ax, 0.4, 1.9, 8.2, 3.1, C_DB, alpha=0.10, lw=1.8)
ax.text(0.75, 4.85, '数据存储层', fontsize=10, fontweight='bold', color=C_DB)

db_boxes = [
    (0.6,  3.6, 'questions\n(150道题)', '#065f46'),
    (2.35, 3.6, 'users\n(用户账号)', '#065f46'),
    (4.1,  3.6, 'user_answers\n(答题记录)', '#065f46'),
    (5.85, 3.6, 'knowledge_points\n(知识图谱)', '#065f46'),
    (0.6,  2.55, 'errors\n(错误类型)', '#047857'),
    (2.35, 2.55, 'diagnosis_rules\n(诊断规则)', '#047857'),
    (4.1,  2.55, 'extensions\n(拓展资源)', '#047857'),
    (5.85, 2.55, 'chat_history\nkp_clicks\n缓存表', '#047857'),
]
for (x, y, txt, c) in db_boxes:
    draw_box(ax, x, y, 1.65, 0.85, c, txt, fontsize=7.5)

ax.text(4.5, 2.12, 'SQLite — ml_course.db  |  WAL 模式  |  JSON 字段自动解析',
        ha='center', fontsize=8, color=C_DB,
        bbox=dict(boxstyle='round,pad=0.25', facecolor='white',
                  edgecolor=C_DB, alpha=0.85))

# HTML 报告文件系统
draw_layer_box(ax, 0.4, 1.9, 8.2, 3.1, C_DB, alpha=0.0, lw=0)
draw_box(ax, 0.6, 2.0, 7.8, 0.35, '#064e3b',
         'HTML 报告文件系统：DB/stu_{user_id}/{report_id}.html', fontsize=8)

# ══════════════════════════════════════════════════════════════
# 层 4：AI 推理层  (y: 2.0 ~ 5.1) — 右侧
# ══════════════════════════════════════════════════════════════
draw_layer_box(ax, 9.0, 1.9, 8.6, 3.1, C_AI, alpha=0.10, lw=1.8)
ax.text(9.35, 4.85, 'AI 推理层', fontsize=10, fontweight='bold', color=C_AI)

# DeepSeek
draw_layer_box(ax, 9.2, 3.3, 4.0, 1.55, C_AI, alpha=0.20, lw=1.2)
ax.text(11.2, 4.72, 'DeepSeek API（云端）', fontsize=8.5, ha='center',
        color=C_AI, fontweight='bold')
ds_items = [
    ('学情报告生成', 'HTML，≤4096 token'),
    ('拓展阅读推荐', 'HTML，≤8192 token'),
    ('选项逐项解析', 'JSON，≤1024 token'),
]
for i, (name, sub) in enumerate(ds_items):
    draw_box(ax, 9.35 + i * 1.28, 3.4, 1.15, 1.0,
             '#b45309', name, fontsize=7, sub_text=sub)

# Ollama
draw_layer_box(ax, 13.4, 3.3, 4.0, 1.55, C_AI, alpha=0.20, lw=1.2)
ax.text(15.4, 4.72, 'Ollama qwen:7b（本地）', fontsize=8.5, ha='center',
        color=C_AI, fontweight='bold')
ol_items = [
    ('错题 RAG 解析', 'RAG 增强，≤2048 token'),
    ('AI 自由问答', '多轮对话，历史上下文'),
]
for i, (name, sub) in enumerate(ol_items):
    draw_box(ax, 13.55 + i * 1.92, 3.4, 1.75, 1.0,
             '#92400e', name, fontsize=7.5, sub_text=sub)

# 重试 & 缓存说明
draw_box(ax, 9.2, 2.55, 3.8, 0.65, '#78350f',
         'DeepSeek：指数退避重试（×3）\n失败降级为静态 HTML 模板', fontsize=7.5)
draw_box(ax, 13.2, 2.55, 4.2, 0.65, '#78350f',
         'Ollama：本地 localhost:11434\n超时 180s，支持多轮上下文', fontsize=7.5)

draw_box(ax, 9.2, 2.0, 8.2, 0.38, '#451a03',
         '选项分析结果缓存至 question_option_analysis 表，命中缓存秒级响应',
         fontsize=7.8)

# ══════════════════════════════════════════════════════════════
# 图例
# ══════════════════════════════════════════════════════════════
legend_items = [
    (C_FE,    '前端展示层'),
    (C_BE,    '后端服务层'),
    (C_DB,    '数据存储层'),
    (C_AI,    'AI 推理层'),
]
for i, (c, label) in enumerate(legend_items):
    px = 0.6 + i * 2.4
    ax.add_patch(mpatches.Rectangle((px, 0.55), 0.35, 0.25,
                                    facecolor=c, alpha=0.85, edgecolor='none'))
    ax.text(px + 0.5, 0.68, label, fontsize=8.5, va='center', color='#1e293b')

ax.text(17.8, 0.2, 'ML AI 助教系统', fontsize=7, color='#94a3b8',
        ha='right', va='bottom', style='italic')

plt.tight_layout(pad=0.3)
plt.savefig('/home/shiki/26graduate/description/architecture.png',
            dpi=180, bbox_inches='tight', facecolor=C_BG)
print('已保存: architecture.png')
