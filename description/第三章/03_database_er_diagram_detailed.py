#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
数据库 ER 图 (两个 A4 上下连)
坐标系：matplotlib y 轴向上为正
draw_table 参数 top = 矩形顶边 y，表头在顶部，字段从上往下（y 递减）排列
"""

import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Rectangle

plt.rcParams['font.sans-serif'] = ['Noto Sans CJK SC', 'WenQuanYi Micro Hei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False

fig = plt.figure(figsize=(11, 29.6), dpi=100)
ax  = fig.add_subplot(111)
ax.set_xlim(0, 10)
ax.set_ylim(0, 28)
ax.axis('off')

# ── 尺寸常量 ──────────────────────────────────────
HEADER_H   = 0.50   # 表头色块高度
FIELD_STEP = 0.52   # 每行字段占高
FIELD_PAD  = 0.12   # 字段区顶部与底部内边距

def table_height(n):
    return HEADER_H + FIELD_PAD + n * FIELD_STEP + FIELD_PAD

# ── draw_table ────────────────────────────────────
# cx   : 矩形水平中心 x
# top  : 矩形顶边 y（最高点）
# 返回 : 矩形底边 y（最低点）
def draw_table(ax, cx, top, width, name, fields, color):
    n      = len(fields)
    h      = table_height(n)
    bot    = top - h          # 底边 y = 顶边 - 总高
    left   = cx - width / 2
    right  = cx + width / 2

    # 表头色块：左下角 = (left, top - HEADER_H)，高度 = HEADER_H
    # → 上边 = top，下边 = top - HEADER_H  ✓（在矩形顶部）
    ax.add_patch(FancyBboxPatch(
        (left, top - HEADER_H), width, HEADER_H,
        boxstyle="round,pad=0.04",
        edgecolor='#333', facecolor=color, linewidth=2
    ))
    ax.text(cx, top - HEADER_H / 2, name,
            ha='center', va='center', fontsize=10, fontweight='bold', color='#222')

    # 字段区白色背景：左下角 = (left, bot)，高度 = h - HEADER_H
    # → 上边 = bot + (h - HEADER_H) = top - HEADER_H  ✓（紧接表头下方）
    ax.add_patch(Rectangle(
        (left, bot), width, h - HEADER_H,
        edgecolor='#333', facecolor='white', linewidth=2
    ))

    # 字段文字：从 top - HEADER_H 向下排列
    # 第 i 行（0-indexed）的中心 y = top - HEADER_H - FIELD_PAD - (i + 0.5) * FIELD_STEP
    for i, field in enumerate(fields):
        fy = top - HEADER_H - FIELD_PAD - (i + 0.5) * FIELD_STEP
        ax.text(left + 0.12, fy, field,
                ha='left', va='center', fontsize=8.5, color='#333')
        # 每行之间细分隔线（在该行底边）
        sep_y = top - HEADER_H - FIELD_PAD - (i + 1) * FIELD_STEP
        if i < n - 1:
            ax.plot([left, right], [sep_y, sep_y], color='#ddd', linewidth=0.5)

    return bot   # 返回底边 y，供外部连线使用

# ── 关系连线 ──────────────────────────────────────
def rel(ax, x1, y1, x2, y2, label, lx=0.12, ly=0.12):
    ax.annotate('', xy=(x2, y2), xytext=(x1, y1),
                arrowprops=dict(arrowstyle='-', color='#0055cc',
                                linestyle='dashed', lw=1.6))
    mx = (x1 + x2) / 2 + lx
    my = (y1 + y2) / 2 + ly
    ax.text(mx, my, label, fontsize=8, color='#0055cc',
            bbox=dict(boxstyle='round,pad=0.25', facecolor='white',
                      edgecolor='#0055cc', alpha=0.9))

# ═══════════════════════════════════════════════════
#  标题
# ═══════════════════════════════════════════════════
ax.text(5, 27.5, '数据库 ER 图  (SQLite · ml_course.db)',
        ha='center', va='center', fontsize=16, fontweight='bold',
        bbox=dict(boxstyle='round,pad=0.5', facecolor='#BBDEFB', alpha=0.9))

# ═══════════════════════════════════════════════════
#  第一行：users | questions | user_answers
# ═══════════════════════════════════════════════════
ROW1_TOP = 26.2

bot_users = draw_table(ax, 1.3, ROW1_TOP, 2.2, 'users', [
    'user_id       PK  INTEGER',
    'password          TEXT',
    'user_type         TEXT',
    'created_at        DATETIME',
], '#FFD180')

bot_questions = draw_table(ax, 5.0, ROW1_TOP, 2.8, 'questions', [
    'question_id   PK  INTEGER',
    'question_text     TEXT',
    'options           JSON',
    'correct_answer    TEXT',
    'knowledge_point   TEXT',
    'chapter           INTEGER',
    'difficulty        INTEGER',
    'attempt_count     INTEGER',
    'wrong_count       INTEGER',
], '#B3E5FC')

bot_ua = draw_table(ax, 8.7, ROW1_TOP, 2.2, 'user_answers', [
    'answer_id     PK  INTEGER',
    'user_id       FK  INTEGER',
    'question_id   FK  INTEGER',
    'user_answer       TEXT',
    'is_correct        INTEGER',
    'submitted_at      DATETIME',
], '#FFCDD2')

# ═══════════════════════════════════════════════════
#  第二行：knowledge_points | errors | diagnosis_rules
# ═══════════════════════════════════════════════════
GAP1    = 1.8
ROW2_TOP = bot_questions - GAP1   # 以第一行最低点为基准

bot_kp = draw_table(ax, 1.3, ROW2_TOP, 2.4, 'knowledge_points', [
    'kp_id         PK  INTEGER',
    'name              TEXT',
    'description       TEXT',
    'detail            TEXT',
    'parent            TEXT',
    'children          JSON',
    'related_kp        JSON',
], '#C8E6C9')

bot_errors = draw_table(ax, 5.0, ROW2_TOP, 2.8, 'errors', [
    'error_id      PK  INTEGER',
    'description       TEXT',
    'strategy          TEXT',
    'related_kp        JSON',
], '#FFE0B2')

bot_dr = draw_table(ax, 8.7, ROW2_TOP, 2.2, 'diagnosis_rules', [
    'rule_id       PK  INTEGER',
    'criteria          TEXT',
    'analysis          TEXT',
    'suggestion        TEXT',
], '#E1BEE7')

# ═══════════════════════════════════════════════════
#  第三行：extensions
# ═══════════════════════════════════════════════════
GAP2     = 1.8
ROW3_TOP = bot_kp - GAP2

bot_ext = draw_table(ax, 1.3, ROW3_TOP, 2.6, 'extensions', [
    'ext_id        PK  INTEGER',
    'knowledge_point   TEXT',
    'resource_title    TEXT',
    'resource_url      TEXT',
    'description       TEXT',
], '#FFF9C4')

# ═══════════════════════════════════════════════════
#  关系连线
# ═══════════════════════════════════════════════════

# users (右) → user_answers (左)：1:N
rel(ax, 1.3 + 1.1, (ROW1_TOP + bot_users)/2,
        8.7 - 1.1, (ROW1_TOP + bot_ua)/2, '1:N', 0.1, 0.15)

# questions (右) → user_answers (左)：1:N
rel(ax, 5.0 + 1.4, (ROW1_TOP + bot_questions)/2,
        8.7 - 1.1, (ROW1_TOP + bot_ua)/2, '1:N', 0.1, -0.25)

# questions (左) → knowledge_points (顶)：N:1（knowledge_point 字段）
rel(ax, 5.0 - 1.4, ROW1_TOP - table_height(9) * 0.5,
        1.3 + 1.2, ROW2_TOP, 'N:1', 0.1, 0.1)

# errors (左) → knowledge_points (右)：N:M（related_kp JSON）
rel(ax, 5.0 - 1.4, (ROW2_TOP + bot_errors)/2,
        1.3 + 1.2, (ROW2_TOP + bot_kp)/2, 'N:M', 0.1, 0.12)

# diagnosis_rules (左) → errors (右)：N:1
rel(ax, 8.7 - 1.1, (ROW2_TOP + bot_dr)/2,
        5.0 + 1.4, (ROW2_TOP + bot_errors)/2, 'N:1', 0.1, 0.12)

# extensions (顶) → knowledge_points (底)：N:1
rel(ax, 1.3 - 0.5, ROW3_TOP,
        1.3 - 0.5, bot_kp, 'N:1', 0.18, 0.1)

# ═══════════════════════════════════════════════════
#  图例与说明（下半区域）
# ═══════════════════════════════════════════════════
LEG_TOP = bot_ext - 1.0

ax.text(5, LEG_TOP, '图例与设计说明',
        ha='center', fontsize=12, fontweight='bold', color='#333')

# 颜色图例
color_items = [
    ('#FFD180', 'users           用户认证表'),
    ('#B3E5FC', 'questions       题目库 (150道)'),
    ('#FFCDD2', 'user_answers    答题记录 (UPSERT)'),
    ('#C8E6C9', 'knowledge_points 知识图谱节点'),
    ('#FFE0B2', 'errors          错误类型库'),
    ('#E1BEE7', 'diagnosis_rules 诊断规则库'),
    ('#FFF9C4', 'extensions      拓展阅读资源'),
]
for i, (c, txt) in enumerate(color_items):
    bx = 0.5 if i < 4 else 5.5
    by = LEG_TOP - 0.65 - (i % 4) * 0.55
    ax.add_patch(Rectangle((bx, by - 0.17), 0.35, 0.34,
                            facecolor=c, edgecolor='#333', linewidth=1.2))
    ax.text(bx + 0.48, by, txt, va='center', fontsize=9, color='#333')

# 设计说明文字
notes_top = LEG_TOP - 3.0
ax.plot([0.4, 9.6], [notes_top + 0.3, notes_top + 0.3], color='#bbb', lw=1)
ax.text(5, notes_top, '关键设计说明', ha='center', fontsize=11,
        fontweight='bold', color='#333')

notes = [
    ('PK / FK',
     'PK = Primary Key 主键，唯一标识每条记录；FK = Foreign Key 外键，引用其他表主键'),
    ('JSON 字段',
     'questions.options、knowledge_points.children/related_kp、errors.related_kp\n'
     '均以 JSON 数组存储多值数据，实现灵活的多对多关联'),
    ('UPSERT 逻辑',
     'user_answers 表对 (user_id, question_id) 使用 UPSERT：\n'
     '同一学生重做同一题时只更新 attempt_count / wrong_count，不插入新行'),
    ('知识图谱',
     'knowledge_points.parent 存父节点名，children 存子节点 JSON 数组，\n'
     'related_kp 存横向关联节点，构成层次 + 网状知识图谱'),
]
for i, (title, desc) in enumerate(notes):
    ny = notes_top - 0.7 - i * 1.35
    ax.text(0.5, ny, title, fontsize=9.5, fontweight='bold', color='#1565C0')
    ax.text(0.5, ny - 0.42, desc, fontsize=8.5, color='#444',
            linespacing=1.5)

plt.savefig('/home/shiki/26graduate/description/03_database_er_diagram_detailed.png',
            dpi=150, bbox_inches='tight', facecolor='white', edgecolor='none')
print('✓ ER 图已生成: 03_database_er_diagram_detailed.png')
plt.close()
