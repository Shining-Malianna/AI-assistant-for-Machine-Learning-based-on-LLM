#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""前端架构图  A4 宽度 (8.27 x 11.69 英寸)"""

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
    """在 (cx,cy) 为中心绘制圆角矩形，lines 从上往下均匀排列在框内。"""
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

def band(ax, y_bot, h, color, alpha=0.12):
    ax.add_patch(Rectangle((0.1, y_bot), 7.8, h,
                            facecolor=color, edgecolor='none', alpha=alpha))

# ── 颜色 ──────────────────────────────────────────────────────
C_ENTRY  = '#FFD54F'
C_ROUTER = '#FFB74D'
C_VIEW   = '#80DEEA'
C_STATE  = '#A5D6A7'
C_COMP   = '#CE93D8'
C_API    = '#90CAF9'
C_HTTP   = '#FFCC80'
C_FLASK  = '#CFD8DC'
C_DB     = '#C8E6C9'

# ── 标题 ──────────────────────────────────────────────────────
ax.text(4, 10.6, '前端架构图  (Vue 3 + Vite)',
        ha='center', va='center', fontsize=14, fontweight='bold',
        bbox=dict(boxstyle='round,pad=0.45', facecolor='#BBDEFB', alpha=0.9))

# ── 入口 ──────────────────────────────────────────────────────
box(ax, 4.0, 9.8, 3.2, 0.6, ['main.js  (应用入口)'], C_ENTRY)

arr(ax, 4.0, 9.5, 4.0, 9.25)

# ── Router ────────────────────────────────────────────────────
box(ax, 4.0, 8.9, 4.5, 0.6,
    ['Vue Router  (15条路由 · 角色守卫)'], C_ROUTER)

arr(ax, 2.2, 8.6, 1.5, 8.15)
arr(ax, 4.0, 8.6, 4.0, 8.05)
arr(ax, 5.8, 8.6, 6.5, 8.15)

# ── 中间三列 ──────────────────────────────────────────────────
band(ax, 6.85, 1.4, '#80DEEA')

box(ax, 1.5, 7.5, 2.0, 1.2,
    ['Pinia Store', '状态管理', 'auth.js  认证状态', 'user.js  用户信息'],
    C_STATE, fs=8.5)

box(ax, 4.0, 7.45, 2.5, 1.3,
    ['Views  视图层',
     '学生端 (7个页面)',
     '教师端 (4个页面)'],
    C_VIEW, fs=8.8)

box(ax, 6.5, 7.5, 2.0, 1.2,
    ['Components', '可复用组件',
     'NavBar · QuestionCard',
     'CaptchaInput'],
    C_COMP, fs=8.5)

arr(ax, 4.0, 6.8, 4.0, 6.55)

# ── API Services ──────────────────────────────────────────────
box(ax, 4.0, 6.15, 6.0, 0.7,
    ['API Services Layer',
     'auth.js  ·  student.js  ·  teacher.js  ·  index.js'],
    C_API, fs=8.8)

arr(ax, 4.0, 5.8, 4.0, 5.55)

# ── HTTP ──────────────────────────────────────────────────────
box(ax, 4.0, 5.2, 5.5, 0.65,
    ['HTTP 通信  (Axios 拦截器 + JWT Token)',
     '请求目标: http://localhost:8070'],
    C_HTTP, fs=8.8)

arr(ax, 4.0, 4.87, 4.0, 4.65)

# ── Flask 后端 (外部参考) ─────────────────────────────────────
box(ax, 4.0, 4.3, 4.5, 0.65,
    ['Flask 后端 API  (端口 8070)',
     '/api/auth  ·  /api/student  ·  /api/teacher'],
    C_FLASK, fs=8.8)

arr(ax, 4.0, 3.97, 4.0, 3.75)

# ── SQLite ────────────────────────────────────────────────────
box(ax, 4.0, 3.42, 3.8, 0.65,
    ['SQLite 数据库  (ml_course.db)',
     '7张表 · 150道题 · 15章节'],
    C_DB, fs=8.8)

# ── 技术栈说明 ────────────────────────────────────────────────
ax.plot([0.2, 7.8], [2.8, 2.8], color='#bbb', lw=1)
ax.text(4, 2.6, '技术栈', ha='center', fontsize=10, fontweight='bold', color='#333')

tech = [
    ('Vue 3',     '渐进式前端框架，组件化开发'),
    ('Pinia',     '轻量级状态管理，替代 Vuex'),
    ('Vite',      '极速构建工具，毫秒级热更新'),
    ('Vue Router','客户端路由，15条规则 + 角色守卫'),
    ('Axios',     'HTTP 客户端，自动附加 JWT Token'),
    ('ECharts',   '教师端数据可视化，章节统计柱状图'),
]
for i, (name, desc) in enumerate(tech):
    col = 0.3 if i < 3 else 4.3
    row = i % 3
    ax.text(col,      2.25 - row * 0.42, name, fontsize=8.5,
            fontweight='bold', color='#1565C0')
    ax.text(col+0.85, 2.25 - row * 0.42, desc, fontsize=8.2, color='#444')

plt.savefig('/home/shiki/26graduate/description/01_frontend_architecture.png',
            dpi=150, bbox_inches='tight', facecolor='white')
print('✓ 前端架构图已生成')
plt.close()
