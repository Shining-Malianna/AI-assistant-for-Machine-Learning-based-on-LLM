#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
数据库 ER 图 - 可视化展示 (修复版)
适配A4纸张尺寸 (210mm x 297mm)
"""

import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Rectangle
import numpy as np

# 设置中文字体（使用系统可用的字体）
plt.rcParams['font.sans-serif'] = ['Noto Sans CJK SC', 'WenQuanYi Micro Hei', 'AR PL UMing CN', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False

# A4纸张尺寸: 210mm x 297mm，转换为英寸 (DPI=100)
fig = plt.figure(figsize=(11, 14.8), dpi=100)
ax = fig.add_subplot(111)
ax.set_xlim(0, 10)
ax.set_ylim(0, 14)
ax.axis('off')

# 颜色方案
color_primary = '#FFE8E8'
color_secondary = '#E8F4F8'
color_junction = '#FFF4E6'

def draw_table_box(ax, x, y, width, height, table_name, fields, color='#FFE8E8'):
    """绘制数据库表"""
    # 表头
    header_box = FancyBboxPatch((x - width/2, y - height/2), width, 0.4,
                                boxstyle="round,pad=0.05",
                                edgecolor='#333', facecolor=color, linewidth=2.5)
    ax.add_patch(header_box)
    ax.text(x, y - height/2 + 0.2, table_name, ha='center', va='center',
            fontsize=10, fontweight='bold', color='#333')

    # 字段列表
    field_box = Rectangle((x - width/2, y - height/2 + 0.4), width, height - 0.4,
                         edgecolor='#333', facecolor='white', linewidth=1.5)
    ax.add_patch(field_box)

    field_y = y + height/2 - 0.5
    for field in fields:
        ax.text(x - width/2 + 0.1, field_y, field, fontsize=7.5,
               va='top', color='#333')
        field_y -= 0.25

def draw_relation(ax, x1, y1, x2, y2, label='1:N'):
    """绘制关系线"""
    arrow = FancyArrowPatch((x1, y1), (x2, y2),
                           arrowstyle='-', mutation_scale=15,
                           linewidth=1.5, color='#0066cc', linestyle='--')
    ax.add_patch(arrow)
    mid_x, mid_y = (x1 + x2) / 2, (y1 + y2) / 2
    ax.text(mid_x + 0.2, mid_y + 0.15, label, fontsize=7, color='#0066cc',
           bbox=dict(boxstyle='round,pad=0.3', facecolor='white', alpha=0.8))

# 标题
ax.text(5, 13.5, '数据库 ER 图 (SQLite)', ha='center', fontsize=16,
        fontweight='bold', bbox=dict(boxstyle='round', facecolor='#E3F2FD', alpha=0.8))

# ===== 表1: users (用户表) =====
users_fields = [
    'user_id (主键)',
    'password',
    'user_type (stu/teacher)',
    'created_at'
]
draw_table_box(ax, 1.2, 11.5, 1.8, 1.4, 'users', users_fields, '#FFE0B2')

# ===== 表2: questions (题目表) =====
questions_fields = [
    'question_id',
    'question_text',
    'options (JSON)',
    'correct_answer',
    'knowledge_point',
    'chapter',
    'difficulty',
    'attempt_count',
    'wrong_count'
]
draw_table_box(ax, 5, 10.5, 2, 2.3, 'questions', questions_fields, '#E8F4F8')

# ===== 表3: user_answers (答题记录) =====
user_answers_fields = [
    'answer_id',
    'user_id -> users',
    'question_id -> questions',
    'user_answer',
    'is_correct (0/1)',
    'submitted_at'
]
draw_table_box(ax, 8.8, 11.5, 1.9, 1.6, 'user_answers', user_answers_fields, '#FFE8E8')

# ===== 表4: knowledge_points (知识点) =====
knowledge_fields = [
    'kp_id',
    'name',
    'description',
    'detail',
    'parent',
    'children (JSON)',
    'related_kp (JSON)'
]
draw_table_box(ax, 1.5, 8, 2, 1.8, 'knowledge_points', knowledge_fields, '#E8F8E8')

# ===== 表5: errors (错误类型) =====
errors_fields = [
    'error_id',
    'description',
    'strategy',
    'related_kp (JSON)',
    '  -> 多个知识点'
]
draw_table_box(ax, 5, 8, 1.9, 1.6, 'errors', errors_fields, '#FFF4E6')

# ===== 表6: diagnosis_rules (诊断规则) =====
diagnosis_fields = [
    'rule_id',
    'criteria',
    'analysis',
    'suggestion'
]
draw_table_box(ax, 8.5, 8, 1.9, 1.2, 'diagnosis_rules', diagnosis_fields, '#F0E8FF')

# ===== 表7: extensions (拓展阅读) =====
extensions_fields = [
    'ext_id',
    'knowledge_point',
    'resource_title',
    'resource_url',
    'description'
]
draw_table_box(ax, 5, 5.5, 1.9, 1.3, 'extensions', extensions_fields, '#FFE0B2')

# ===== 关系箭头 =====
# user_answers -> users
draw_relation(ax, 2.1, 11.3, 1.3, 11.0, '1:N')

# user_answers -> questions
draw_relation(ax, 7.4, 11.3, 5.8, 10.7, '1:N')

# knowledge_points -> questions
draw_relation(ax, 2.5, 7.1, 4.2, 9.8, '1:N')

# errors -> knowledge_points
draw_relation(ax, 4.2, 8.8, 3.2, 8.8, 'N:M')

# diagnosis_rules -> errors
draw_relation(ax, 7.5, 8.5, 7.8, 8.3, '1:N')

# extensions -> knowledge_points
draw_relation(ax, 2.5, 7.0, 4.5, 6.2, '1:N')

# ===== 统计信息框 =====
ax.text(0.3, 4.5, '数据规模统计', fontsize=10, fontweight='bold',
       bbox=dict(boxstyle='round', facecolor='#FFF9C4', alpha=0.7))

stats = [
    '用户表: 学生 + 教师',
    '题目表: 150道题 (15章)',
    '答题记录: UPSERT去重',
    '知识点: 知识图谱关联',
    '错误诊断: 症状库 + 规则库',
    '拓展资源: 按知识点推荐'
]
for i, stat in enumerate(stats):
    ax.text(0.35, 4.15 - i*0.28, stat, fontsize=8, color='#333')

# ===== 关键设计说明 =====
ax.text(5.5, 4.5, '关键设计特点', fontsize=10, fontweight='bold',
       bbox=dict(boxstyle='round', facecolor='#FFF9C4', alpha=0.7))

designs = [
    'JSON字段存储数组',
    '(children, related_kp等)',
    '',
    'UPSERT逻辑',
    '(同学生同题只更新)',
    '',
    '知识图谱层级关系',
    '(parent/children JSON)',
    '',
    '多知识点关联',
    '(错误按related_kp)'
]
for i, design in enumerate(designs):
    if design:
        ax.text(5.6, 4.15 - i*0.22, design, fontsize=7.5, color='#333')

# ===== SQL 示例 =====
ax.text(0.3, 1.8, '核心 SQL 示例', fontsize=9, fontweight='bold')

sql_examples = [
    '1. 插入/更新答题: UPSERT',
    '   WHERE (user_id, question_id)',
    '',
    '2. 获取错题关联错误:',
    '   SELECT * FROM errors',
    '   WHERE related_kp LIKE',
    '',
    '3. 知识点查询:',
    '   WITH RECURSIVE kp_tree'
]
for i, sql in enumerate(sql_examples):
    ax.text(0.35, 1.5 - i*0.2, sql, fontsize=7, color='#555',
           bbox=dict(boxstyle='round,pad=0.2', facecolor='#F5F5F5', alpha=0.5))

# ===== 图例 =====
ax.text(0.3, -0.5, '图例: PK=主键  FK=外键', fontsize=8, fontweight='bold')

plt.tight_layout()
plt.savefig('/home/shiki/26graduate/description/03_database_er_diagram.png',
            dpi=150, bbox_inches='tight', facecolor='white', edgecolor='none')
print("✓ 数据库ER图已生成: 03_database_er_diagram.png")
plt.close()
