#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""整体系统架构图  A4 宽度 (8.27 x 11.69 英寸)"""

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
        ax.text(mx+0.1, my, lbl, fontsize=7.5, color=lc, va='center')

def layer(ax, y_bot, h, label, fc, ec='#999', label_color='#333'):
    ax.add_patch(Rectangle((0.15, y_bot), 7.7, h,
                            facecolor=fc, edgecolor=ec, linewidth=1, alpha=0.18))
    ax.text(0.35, y_bot + h - 0.18, label,
            fontsize=8, fontweight='bold', color=label_color, va='top')

# ── 颜色 ──────────────────────────────────────────────────────
C_USR   = '#B3E5FC'
C_FE    = '#80DEEA'
C_BE    = '#FFCCBC'
C_AI    = '#E1BEE7'
C_DB    = '#C8E6C9'
C_EXT   = '#FFF9C4'

# ════════════════════════════════════════════════════════
# 标题
# ════════════════════════════════════════════════════════
ax.text(4, 10.6, '机器学习 AI 助教系统  整体架构',
        ha='center', va='center', fontsize=14, fontweight='bold',
        bbox=dict(boxstyle='round,pad=0.45', facecolor='#BBDEFB', alpha=0.9))

# ════════════════════════════════════════════════════════
# 第一层：用户端
# ════════════════════════════════════════════════════════
layer(ax, 9.5, 0.85, '用户端', C_USR, label_color='#01579B')

box(ax, 2.2, 9.88, 2.6, 0.52,
    ['学生端  (浏览器)', 'Vue 3 App · 端口 5173'], C_USR, fs=8.5)
box(ax, 5.8, 9.88, 2.6, 0.52,
    ['教师端  (浏览器)', 'Vue 3 App · 端口 5173'], C_USR, fs=8.5)

arr(ax, 2.2, 9.62, 2.8, 9.18)
arr(ax, 5.8, 9.62, 5.2, 9.18)

# ════════════════════════════════════════════════════════
# 第二层：前端
# ════════════════════════════════════════════════════════
layer(ax, 8.2, 1.25, '前端层  (Vue 3 + Vite)', C_FE, label_color='#006064')

box(ax, 4.0, 8.85, 7.3, 0.95,
    ['Vue Router  |  Pinia Store  |  Components  |  API Services',
     '15条路由 · 角色守卫    认证状态 · 用户信息    NavBar / QuestionCard / CaptchaInput',
     'auth.js  ·  student.js  ·  teacher.js      Axios 拦截器 + JWT Token 自动附加'],
    C_FE, fs=8.2)

ax.text(4, 8.28, 'HTTP 请求  →  http://localhost:8070',
        ha='center', fontsize=8.5, color='#00838F', fontweight='bold')
arr(ax, 4.0, 8.22, 4.0, 7.95)

# ════════════════════════════════════════════════════════
# 第三层：后端
# ════════════════════════════════════════════════════════
layer(ax, 6.0, 2.1, '后端层  (Flask · 端口 8070)', C_BE, label_color='#BF360C')

# 后端入口
box(ax, 4.0, 7.72, 4.2, 0.48,
    ['app.py  (Flask App · config.py · JWT · CORS)'], C_BE, fs=8.5)

arr(ax, 2.2, 7.48, 1.4, 7.15)
arr(ax, 4.0, 7.48, 4.0, 7.15)
arr(ax, 5.8, 7.48, 6.6, 7.15)

# 三大路由
box(ax, 1.4, 6.88, 2.0, 0.48,
    ['Routes: auth.py', '注册 / 登录 / 登出'], C_BE, fs=8.2)
box(ax, 4.0, 6.88, 2.2, 0.48,
    ['Routes: student.py', '11 个学生 API'], C_BE, fs=8.2)
box(ax, 6.6, 6.88, 2.0, 0.48,
    ['Routes: teacher.py', '6 个教师 API'], C_BE, fs=8.2)

arr(ax, 1.4, 6.64, 1.4, 6.3)
arr(ax, 4.0, 6.64, 4.0, 6.3)
arr(ax, 6.6, 6.64, 6.6, 6.3)

# Services + Utils
box(ax, 2.4, 6.08, 4.4, 0.48,
    ['Services:  auth · question · answer · report · extension · rag'], C_BE, fs=8.0)
box(ax, 6.6, 6.08, 2.0, 0.48,
    ['Utils:', 'jwt · deepseek · ollama'], C_BE, fs=8.2)

# ════════════════════════════════════════════════════════
# 第四层：AI 引擎
# ════════════════════════════════════════════════════════
layer(ax, 4.3, 1.65, 'AI 引擎层', C_AI, label_color='#4A148C')

arr(ax, 4.0, 6.0, 4.0, 5.72)

box(ax, 1.8, 5.35, 2.8, 0.82,
    ['DeepSeek API (云端)',
     'deepseek-chat 模型',
     '生成 HTML 学情报告 · 拓展推荐'],
    C_AI, fs=8.3)
box(ax, 6.2, 5.35, 2.8, 0.82,
    ['Ollama  (本地部署)',
     'qwen:7b 模型',
     'RAG 错题详细解析'],
    C_AI, fs=8.3)

arr(ax, 2.4, 6.0,  1.8, 5.77, lc='#6A1B9A')
arr(ax, 5.6, 6.08, 6.2, 5.77, lc='#6A1B9A')

# ════════════════════════════════════════════════════════
# 第五层：数据层
# ════════════════════════════════════════════════════════
layer(ax, 2.6, 1.65, '数据层  (SQLite)', C_DB, label_color='#1B5E20')

arr(ax, 4.0, 4.94, 4.0, 4.68)

box(ax, 4.0, 4.25, 7.3, 0.95,
    ['SQLite  ml_course.db',
     'users  ·  questions (150道)  ·  user_answers (UPSERT)',
     'knowledge_points  ·  errors  ·  diagnosis_rules  ·  extensions'],
    C_DB, fs=8.5)

arr(ax, 1.8, 4.94, 1.8, 3.38, lc='#2E7D32')
arr(ax, 4.0, 3.78, 4.0, 3.38, lc='#2E7D32')

# ════════════════════════════════════════════════════════
# 第六层：外部存储
# ════════════════════════════════════════════════════════
layer(ax, 1.0, 1.55, '外部存储', C_EXT, label_color='#F57F17')

box(ax, 1.8, 3.1, 3.0, 0.7,
    ['文件系统',
     'DB/stu_{user_id}/{timestamp}.html',
     '学情报告 HTML 持久化'], C_EXT, fs=8.3)
box(ax, 5.8, 3.1, 3.0, 0.7,
    ['浏览器 LocalStorage',
     'JWT Token 本地持久化',
     '页面刷新后自动恢复登录态'], C_EXT, fs=8.3)

arr(ax, 1.8, 2.75, 1.8, 2.38, lc='#F9A825')
arr(ax, 5.8, 3.78, 5.8, 2.38, lc='#F9A825')

# ── 底部数据流说明 ─────────────────────────────────────────────
ax.plot([0.2, 7.8], [0.95, 0.95], color='#bbb', lw=0.8)
ax.text(4, 0.78, '核心数据流', ha='center', fontsize=9, fontweight='bold', color='#333')
flows = [
    '答题:  前端提交  →  /api/student/submit  →  UPSERT user_answers  →  更新 attempt_count / wrong_count',
    '解析:  点击解析  →  /api/student/rag-analysis  →  查询知识点+错误+规则  →  Ollama 生成',
    '报告:  生成报告  →  /api/student/report/generate  →  DeepSeek HTML  →  写入文件系统',
]
for i, f in enumerate(flows):
    ax.text(0.25, 0.60 - i * 0.28, f, fontsize=7.5, color='#555')

plt.savefig('/home/shiki/26graduate/description/04_system_architecture.png',
            dpi=150, bbox_inches='tight', facecolor='white')
print('✓ 整体架构图已生成')
plt.close()
