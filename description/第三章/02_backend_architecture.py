#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""后端架构图  A4 宽度 (8.27 x 11.69 英寸)"""

import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle

plt.rcParams['font.sans-serif'] = ['Noto Sans CJK SC', 'WenQuanYi Micro Hei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False

fig = plt.figure(figsize=(8.27, 11.69), dpi=150)
ax  = fig.add_subplot(111)
ax.set_xlim(0, 8)
ax.set_ylim(0, 11)
ax.axis('off')

# ── 工具函数 ──────────────────────────────────────────────────
def box(ax, cx, cy, w, h, lines, fc, ec='#444', lw=1.6, fs=9.0):
    ax.add_patch(FancyBboxPatch(
        (cx - w/2, cy - h/2), w, h,
        boxstyle='round,pad=0.06', edgecolor=ec, facecolor=fc, linewidth=lw
    ))
    n   = len(lines)
    pad = 0.06
    for i, txt in enumerate(lines):
        ly = (cy + h/2 - pad) - (i + 0.5) * (h - 2*pad) / n
        fw = 'bold' if i == 0 else 'normal'
        ax.text(cx, ly, txt, ha='center', va='center',
                fontsize=fs + (0.5 if i == 0 else 0), fontweight=fw, color='#222')

def arr(ax, x1, y1, x2, y2, lbl='', lc='#555'):
    ax.annotate('', xy=(x2, y2), xytext=(x1, y1),
                arrowprops=dict(arrowstyle='->', color=lc, lw=1.6, mutation_scale=14))
    if lbl:
        mx, my = (x1+x2)/2, (y1+y2)/2
        ax.text(mx+0.12, my, lbl, fontsize=7.5, color=lc, va='center')

def section_bg(ax, y_bot, h, color, alpha=0.10):
    ax.add_patch(Rectangle((0.15, y_bot), 7.7, h,
                            facecolor=color, edgecolor='#aaa',
                            linewidth=0.8, alpha=alpha))

# ── 颜色 ──────────────────────────────────────────────────────
C_ENTRY   = '#FFD54F'
C_ROUTE   = '#FFCCBC'
C_SERVICE = '#B3E5FC'
C_UTIL    = '#FFE0B2'
C_MODEL   = '#E1BEE7'
C_EXT     = '#C8E6C9'

# ── 标题 ──────────────────────────────────────────────────────
ax.text(4, 10.6, '后端架构图  (Flask + SQLite)',
        ha='center', va='center', fontsize=14, fontweight='bold',
        bbox=dict(boxstyle='round,pad=0.45', facecolor='#BBDEFB', alpha=0.9))

# ── 入口 ──────────────────────────────────────────────────────
box(ax, 4.0, 9.8, 3.6, 0.6,
    ['app.py  (Flask App · 端口 8070)'], C_ENTRY)

arr(ax, 4.0, 9.5, 4.0, 9.2)

# ── Routes Layer ──────────────────────────────────────────────
section_bg(ax, 8.4, 0.95, '#FFCCBC')
ax.text(0.3, 9.0, '路由层', fontsize=8, color='#BF360C', fontweight='bold')

box(ax, 1.5, 8.75, 2.0, 0.6,
    ['auth.py', '注册 / 登录 / 登出'], C_ROUTE, fs=8.5)
box(ax, 4.0, 8.75, 2.2, 0.6,
    ['student.py', '11 个学生 API'], C_ROUTE, fs=8.5)
box(ax, 6.5, 8.75, 2.2, 0.6,
    ['teacher.py', '6 个教师 API'], C_ROUTE, fs=8.5)

arr(ax, 4.0, 9.5, 1.5, 9.05)
arr(ax, 4.0, 9.5, 4.0, 9.05)
arr(ax, 4.0, 9.5, 6.5, 9.05)

arr(ax, 1.5, 8.45, 1.5, 7.8)
arr(ax, 4.0, 8.45, 4.0, 7.8)
arr(ax, 6.5, 8.45, 6.5, 7.8)

# ── Services Layer ────────────────────────────────────────────
section_bg(ax, 6.35, 1.6, '#B3E5FC')
ax.text(0.3, 7.85, '业务逻辑层', fontsize=8, color='#01579B', fontweight='bold')

SVC = [
    (1.0,  'auth_service',      '密码哈希 / 注册校验'),
    (2.8,  'question_service',  '抽题算法'),
    (4.6,  'answer_service',    '答题 UPSERT'),
    (1.9,  'report_service',    'DeepSeek 学情报告'),
    (3.7,  'extension_service', 'DeepSeek 拓展推荐'),
    (5.5,  'rag_service',       'RAG + Ollama 解析'),
]
y_top, y_bot = 7.65, 6.6

for cx, name, desc in SVC[:3]:
    box(ax, cx, 7.35, 1.65, 0.55, [name, desc], C_SERVICE, fs=8.0)
for cx, name, desc in SVC[3:]:
    box(ax, cx, 6.80, 1.65, 0.55, [name, desc], C_SERVICE, fs=8.0)

# ── Utils Layer ───────────────────────────────────────────────
arr(ax, 4.0, 6.52, 4.0, 6.15)

section_bg(ax, 5.2, 1.1, '#FFE0B2')
ax.text(0.3, 6.2, '工具层', fontsize=8, color='#E65100', fontweight='bold')

box(ax, 1.5, 5.7, 2.0, 0.7,
    ['utils/jwt_helper.py', 'JWT Token 生成 / 验证',
     '@login/student/teacher_required'],
    C_UTIL, fs=7.8)
box(ax, 4.0, 5.7, 2.0, 0.7,
    ['utils/deepseek.py', 'DeepSeek API 封装',
     'chat_completion() 调用'],
    C_UTIL, fs=7.8)
box(ax, 6.5, 5.7, 2.0, 0.7,
    ['utils/ollama.py', 'Ollama 本地模型',
     'qwen:7b · RAG 推理'],
    C_UTIL, fs=7.8)

arr(ax, 4.0, 5.35, 4.0, 5.05)

# ── Models Layer ──────────────────────────────────────────────
section_bg(ax, 4.1, 1.1, '#E1BEE7')
ax.text(0.3, 5.1, '数据访问层', fontsize=8, color='#4A148C', fontweight='bold')

box(ax, 4.0, 4.6, 7.4, 0.8,
    ['models/db.py  (数据库连接管理)',
     '连接 SQLite · 执行 SQL · 解析 JSON 字段 · 返回字典列表',
     'get_db() · query() · execute() · close()'],
    C_MODEL, fs=8.5)

arr(ax, 4.0, 4.2, 4.0, 3.9)

# ── 外部依赖 ──────────────────────────────────────────────────
section_bg(ax, 2.6, 1.45, '#C8E6C9')
ax.text(0.3, 3.95, '外部服务 / 存储', fontsize=8, color='#1B5E20', fontweight='bold')

box(ax, 1.2, 3.3, 1.9, 0.95,
    ['SQLite', 'ml_course.db',
     '7张表 · 150道题'], C_EXT, fs=8.5)
box(ax, 3.5, 3.3, 2.0, 0.95,
    ['DeepSeek Cloud', 'deepseek-chat',
     'HTML 报告 / 拓展推荐'], C_EXT, fs=8.5)
box(ax, 5.8, 3.3, 2.0, 0.95,
    ['Ollama (本地)', 'qwen:7b',
     'RAG 错题解析'], C_EXT, fs=8.5)

arr(ax, 1.2, 4.2,  1.2,  3.78, lc='#2E7D32')
arr(ax, 4.0, 4.2,  3.5,  3.78, lc='#2E7D32')
arr(ax, 6.5, 5.35, 5.8,  3.78, lc='#2E7D32')

# ── JWT 说明 ──────────────────────────────────────────────────
ax.plot([0.2, 7.8], [2.45, 2.45], color='#bbb', lw=1)
ax.text(4, 2.3, '认证机制与核心设计', ha='center', fontsize=10,
        fontweight='bold', color='#333')

notes = [
    ('JWT 认证',
     '登录后签发 Token (7天)，Axios 拦截器自动附加到每个请求头'),
    ('权限装饰器',
     '@login_required  @student_required  @teacher_required  分层拦截'),
    ('UPSERT 答题',
     '同一 (user_id, question_id) 只保留一行，重做时更新 attempt_count / wrong_count'),
    ('报告存储',
     'DeepSeek 生成的 HTML 报告保存至  DB/stu_{user_id}/{timestamp}.html'),
]
for i, (title, desc) in enumerate(notes):
    ny = 2.0 - i * 0.48
    ax.text(0.3, ny, title + ':', fontsize=8.5, fontweight='bold', color='#1565C0')
    ax.text(2.0, ny, desc,         fontsize=8.2, color='#444')

plt.savefig('/home/shiki/26graduate/description/02_backend_architecture.png',
            dpi=150, bbox_inches='tight', facecolor='white')
print('✓ 后端架构图已生成')
plt.close()
