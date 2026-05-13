"""
er_diagram.py - 绘制机器学习AI助教系统数据库 ER 图
输出: er_diagram.png
"""

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyBboxPatch

plt.rcParams['font.family'] = 'WenQuanYi Micro Hei'
plt.rcParams['axes.unicode_minus'] = False

# ── 画布 ────────────────────────────────────────────────────
fig, ax = plt.subplots(figsize=(20, 14))
ax.set_xlim(0, 20)
ax.set_ylim(0, 14)
ax.axis('off')

BG = '#f8fafc'
fig.patch.set_facecolor(BG)
ax.set_facecolor(BG)

# ── 颜色方案 ────────────────────────────────────────────────
C_CORE   = '#4f46e5'   # 核心业务表
C_KG     = '#059669'   # 知识图谱表
C_CACHE  = '#d97706'   # 缓存/交互表
C_HEADER = '#1e293b'   # 表头深色
LINE_C   = '#64748b'

# ══════════════════════════════════════════════════════════════
# 工具函数
# ══════════════════════════════════════════════════════════════
def draw_entity(ax, x, y, w, title, fields, color, title_h=0.46):
    """
    绘制一个实体表格（UML 风格）
    fields: list of (field_name, type_str, is_pk, is_fk)
    返回表格底部 y 坐标
    """
    row_h = 0.34
    total_h = title_h + len(fields) * row_h + 0.08

    # 外边框
    outer = FancyBboxPatch((x, y - total_h), w, total_h,
                           boxstyle="round,pad=0.04",
                           facecolor='white', edgecolor=color, linewidth=1.8)
    ax.add_patch(outer)

    # 表头
    header = FancyBboxPatch((x, y - title_h), w, title_h,
                            boxstyle="square,pad=0",
                            facecolor=color, edgecolor='none')
    ax.add_patch(header)
    ax.text(x + w / 2, y - title_h / 2, title,
            ha='center', va='center', fontsize=9.5,
            color='white', fontweight='bold')

    # 分隔线
    sep_y = y - title_h
    ax.plot([x, x + w], [sep_y, sep_y], color=color, lw=1.2)

    # 字段行
    for i, (fname, ftype, is_pk, is_fk) in enumerate(fields):
        fy = sep_y - (i + 0.5) * row_h - 0.04
        # 交替行底色
        if i % 2 == 0:
            row_rect = FancyBboxPatch((x + 0.02, fy - row_h / 2 + 0.01),
                                     w - 0.04, row_h - 0.02,
                                     boxstyle="square,pad=0",
                                     facecolor='#f1f5f9', edgecolor='none', alpha=0.6)
            ax.add_patch(row_rect)

        # PK / FK 标记
        prefix = ''
        pfx_color = '#6b7280'
        if is_pk:
            prefix = 'PK'
            pfx_color = '#dc2626'
        elif is_fk:
            prefix = 'FK'
            pfx_color = '#2563eb'

        if prefix:
            ax.text(x + 0.14, fy, prefix, ha='center', va='center',
                    fontsize=6.5, color=pfx_color, fontweight='bold',
                    bbox=dict(boxstyle='round,pad=0.12', facecolor='white',
                              edgecolor=pfx_color, linewidth=0.7, alpha=0.85))

        # 字段名
        ax.text(x + 0.35, fy, fname,
                ha='left', va='center', fontsize=8.2, color='#1e293b')
        # 字段类型
        ax.text(x + w - 0.1, fy, ftype,
                ha='right', va='center', fontsize=7.2, color='#64748b',
                style='italic')

    return y - total_h


def draw_relation(ax, x1, y1, x2, y2,
                  label='', card1='1', card2='N',
                  color=LINE_C, style='-'):
    """绘制关系连线（含基数标注）"""
    ax.annotate('', xy=(x2, y2), xytext=(x1, y1),
                arrowprops=dict(arrowstyle='-', color=color, lw=1.5,
                                connectionstyle='arc3,rad=0'))
    # 基数标注
    off = 0.18
    ax.text(x1 + (1 if x2 > x1 else -1) * off,
            y1 + (0.12 if y2 > y1 else -0.12),
            card1, fontsize=8, color=color, fontweight='bold', ha='center')
    ax.text(x2 - (1 if x2 > x1 else -1) * off,
            y2 - (0.12 if y2 > y1 else -0.12),
            card2, fontsize=8, color=color, fontweight='bold', ha='center')
    if label:
        mx = (x1 + x2) / 2
        my = (y1 + y2) / 2
        ax.text(mx, my + 0.15, label, fontsize=7.2, color=color,
                ha='center',
                bbox=dict(boxstyle='round,pad=0.18', facecolor='white',
                          edgecolor=color, alpha=0.8, linewidth=0.8))


# ══════════════════════════════════════════════════════════════
# 标题
# ══════════════════════════════════════════════════════════════
ax.text(10, 13.65, '机器学习课程 AI 助教系统 — 数据库 ER 图',
        ha='center', va='center', fontsize=16, fontweight='bold',
        color='#1e293b')

# ══════════════════════════════════════════════════════════════
# ① users 表  (左上)
# ══════════════════════════════════════════════════════════════
users_fields = [
    ('user_id',    'TEXT',    True,  False),
    ('name',       'TEXT',    False, False),
    ('password',   'TEXT',    False, False),
    ('user_type',  'TEXT',    False, False),
]
users_bot = draw_entity(ax, 0.3, 13.2, 3.2, 'users\n（用户账号）',
                        users_fields, C_CORE)
# users 中心锚点
u_cx = 0.3 + 3.2 / 2
u_cy = (13.2 + users_bot) / 2

# ══════════════════════════════════════════════════════════════
# ② questions 表  (中上)
# ══════════════════════════════════════════════════════════════
q_fields = [
    ('question_id',    'TEXT',    True,  False),
    ('chapter',        'TEXT',    False, False),
    ('knowledge_point','TEXT',    False, False),
    ('question_text',  'TEXT',    False, False),
    ('options',        'JSON[]',  False, False),
    ('correct_answer', 'TEXT',    False, False),
    ('difficulty',     'TEXT',    False, False),
    ('tags',           'JSON[]',  False, False),
    ('attempt_count',  'INTEGER', False, False),
    ('wrong_count',    'INTEGER', False, False),
]
q_bot = draw_entity(ax, 4.0, 13.2, 3.8, 'questions\n（题目库）',
                    q_fields, C_CORE)
q_cx = 4.0 + 3.8 / 2
q_cy = (13.2 + q_bot) / 2

# ══════════════════════════════════════════════════════════════
# ③ user_answers 表  (中右上)
# ══════════════════════════════════════════════════════════════
ua_fields = [
    ('user_id',     'TEXT (FK)',  False, True),
    ('question_id', 'TEXT (FK)',  False, True),
    ('answer',      'TEXT',       False, False),
    ('correct',     'INTEGER',    False, False),
    ('timestamp',   'TEXT',       False, False),
]
ua_bot = draw_entity(ax, 8.3, 13.2, 3.5, 'user_answers\n（答题记录）',
                     ua_fields, C_CORE)
ua_cx = 8.3 + 3.5 / 2
ua_cy = (13.2 + ua_bot) / 2

# PK 联合主键注释
ax.text(8.3 + 3.5 / 2, ua_bot - 0.12,
        'PK = (user_id, question_id)',
        ha='center', fontsize=6.8, color='#dc2626', style='italic')

# ══════════════════════════════════════════════════════════════
# ④ knowledge_points 表  (右上)
# ══════════════════════════════════════════════════════════════
kp_fields = [
    ('kp_id',      'TEXT',   True,  False),
    ('name',       'TEXT',   False, False),
    ('chapter',    'TEXT',   False, False),
    ('parent',     'TEXT',   False, False),
    ('children',   'JSON[]', False, False),
    ('description','TEXT',   False, False),
    ('detail',     'TEXT',   False, False),
    ('related_kp', 'JSON[]', False, False),
]
kp_bot = draw_entity(ax, 12.3, 13.2, 3.6, 'knowledge_points\n（知识图谱节点）',
                     kp_fields, C_KG)
kp_cx = 12.3 + 3.6 / 2
kp_cy = (13.2 + kp_bot) / 2

# ══════════════════════════════════════════════════════════════
# ⑤ errors 表  (左下)
# ══════════════════════════════════════════════════════════════
err_fields = [
    ('error_id',   'TEXT',   True,  False),
    ('description','TEXT',   False, False),
    ('strategy',   'TEXT',   False, False),
    ('related_kp', 'JSON[]', False, False),
]
err_bot = draw_entity(ax, 0.3, 7.0, 3.2, 'errors\n（错误类型库）',
                      err_fields, C_KG)
err_cx = 0.3 + 3.2 / 2
err_cy = (7.0 + err_bot) / 2

# ══════════════════════════════════════════════════════════════
# ⑥ diagnosis_rules 表  (中左下)
# ══════════════════════════════════════════════════════════════
dr_fields = [
    ('rule_id',   'TEXT', True,  False),
    ('criteria',  'TEXT', False, False),
    ('analysis',  'TEXT', False, False),
    ('suggestion','TEXT', False, False),
]
dr_bot = draw_entity(ax, 3.8, 7.0, 3.5, 'diagnosis_rules\n（诊断规则）',
                     dr_fields, C_KG)
dr_cx = 3.8 + 3.5 / 2
dr_cy = (7.0 + dr_bot) / 2

# ══════════════════════════════════════════════════════════════
# ⑦ extensions 表  (中下)
# ══════════════════════════════════════════════════════════════
ext_fields = [
    ('kp_id',      'TEXT (FK)', False, True),
    ('next_steps', 'JSON[]',    False, False),
    ('reading',    'JSON[]',    False, False),
    ('practice',   'JSON[]',    False, False),
]
ext_bot = draw_entity(ax, 7.7, 7.0, 3.2, 'extensions\n（拓展学习资源）',
                      ext_fields, C_KG)
ext_cx = 7.7 + 3.2 / 2
ext_cy = (7.0 + ext_bot) / 2

# ══════════════════════════════════════════════════════════════
# ⑧ question_option_analysis 表  (右下中)
# ══════════════════════════════════════════════════════════════
qoa_fields = [
    ('question_id', 'TEXT (FK)', False, True),
    ('analysis',    'JSON',      False, False),
    ('created_at',  'TEXT',      False, False),
]
qoa_bot = draw_entity(ax, 11.2, 7.0, 3.8,
                      'question_option_analysis\n（选项分析缓存）',
                      qoa_fields, C_CACHE)
qoa_cx = 11.2 + 3.8 / 2
qoa_cy = (7.0 + qoa_bot) / 2

# ══════════════════════════════════════════════════════════════
# ⑨ chat_history 表  (右下)
# ══════════════════════════════════════════════════════════════
ch_fields = [
    ('id',         'INTEGER PK', True,  False),
    ('user_id',    'TEXT (FK)',   False, True),
    ('role',       'TEXT',        False, False),
    ('content',    'TEXT',        False, False),
    ('created_at', 'TEXT',        False, False),
]
ch_bot = draw_entity(ax, 15.3, 7.0, 3.8, 'chat_history\n（AI对话记录）',
                     ch_fields, C_CACHE)
ch_cx = 15.3 + 3.8 / 2
ch_cy = (7.0 + ch_bot) / 2

# ══════════════════════════════════════════════════════════════
# ⑩ kp_clicks 表  (最右下)
# ══════════════════════════════════════════════════════════════
kpc_fields = [
    ('kp_id',   'TEXT (FK)', False, True),
    ('user_id', 'TEXT (FK)', False, True),
    ('clicks',  'INTEGER',   False, False),
]
kpc_bot = draw_entity(ax, 15.3, 4.4, 3.8, 'kp_clicks\n（知识点热度）',
                      kpc_fields, C_CACHE)
kpc_cx = 15.3 + 3.8 / 2
kpc_cy = (4.4 + kpc_bot) / 2

# ══════════════════════════════════════════════════════════════
# 关系连线
# ══════════════════════════════════════════════════════════════

# users → user_answers  (1:N)
draw_relation(ax, u_cx, users_bot, ua_cx, 13.2,
              label='作答', card1='1', card2='N', color=C_CORE)

# questions → user_answers  (1:N)
draw_relation(ax, q_cx + 0.3, q_bot, ua_cx - 0.3, 13.2,
              label='包含答题', card1='1', card2='N', color=C_CORE)

# knowledge_points → questions  (关联 knowledge_point 字段，1:N)
ax.annotate('', xy=(q_cx + 1.5, 13.2 - 0.8), xytext=(kp_cx - 1.5, kp_bot + 0.1),
            arrowprops=dict(arrowstyle='-', color=C_KG, lw=1.5,
                            connectionstyle='arc3,rad=0.18'))
ax.text(10.1, 11.4, '1', fontsize=8, color=C_KG, fontweight='bold')
ax.text(7.3, 11.1, 'N', fontsize=8, color=C_KG, fontweight='bold')
ax.text(8.8, 11.65, '知识点归属', fontsize=7.2, color=C_KG, ha='center',
        bbox=dict(boxstyle='round,pad=0.18', facecolor='white',
                  edgecolor=C_KG, alpha=0.8, linewidth=0.8))

# knowledge_points → extensions  (1:1)
draw_relation(ax, kp_cx - 0.5, kp_bot, ext_cx + 0.5, 7.0,
              label='拓展资源', card1='1', card2='1', color=C_KG)

# knowledge_points → errors  (通过 related_kp JSON 关联，逻辑关系)
ax.annotate('', xy=(err_cx + 0.5, 7.0), xytext=(kp_cx - 1.8, kp_bot + 0.1),
            arrowprops=dict(arrowstyle='-', color='#94a3b8', lw=1.2,
                            linestyle='dashed',
                            connectionstyle='arc3,rad=0.35'))
ax.text(6.2, 9.5, '错误关联\n(JSON逻辑)', fontsize=7, color='#94a3b8',
        ha='center', style='italic')

# questions → question_option_analysis  (1:1 缓存)
draw_relation(ax, q_cx + 1.5, q_bot, qoa_cx - 0.3, 7.0,
              label='选项分析缓存', card1='1', card2='0..1', color=C_CACHE)

# users → chat_history  (1:N)
draw_relation(ax, u_cx + 0.3, users_bot, ch_cx - 0.5, 7.0,
              label='对话记录', card1='1', card2='N', color=C_CACHE)

# users → kp_clicks  (1:N)
draw_relation(ax, u_cx + 1.4, users_bot, kpc_cx - 1.0, 4.4,
              label='点击热度', card1='1', card2='N', color=C_CACHE)

# knowledge_points → kp_clicks  (1:N)
draw_relation(ax, kp_cx + 0.2, kp_bot, kpc_cx + 0.2, 4.4,
              label='节点热度', card1='1', card2='N', color=C_CACHE)

# ══════════════════════════════════════════════════════════════
# 底部图例
# ══════════════════════════════════════════════════════════════
legend_data = [
    (C_CORE,  '核心业务表（users / questions / user_answers）'),
    (C_KG,    '知识图谱表（knowledge_points / errors / diagnosis_rules / extensions）'),
    (C_CACHE, 'AI缓存 & 交互记录表（question_option_analysis / chat_history / kp_clicks）'),
]
for i, (c, label) in enumerate(legend_data):
    px = 0.4 + i * 6.5
    ax.add_patch(mpatches.Rectangle((px, 0.45), 0.38, 0.28,
                                    facecolor=c, alpha=0.88, edgecolor='none'))
    ax.text(px + 0.55, 0.59, label,
            fontsize=8.2, va='center', color='#1e293b')

# PK/FK 图例
ax.text(0.4, 0.18,
        'PK = 主键    FK = 外键    JSON[] = JSON 数组字段    虚线 = 逻辑关联（非外键约束）',
        fontsize=7.5, color='#475569')

ax.text(19.7, 0.1, 'ML AI 助教系统',
        fontsize=7, color='#94a3b8', ha='right', va='bottom', style='italic')

plt.tight_layout(pad=0.3)
plt.savefig('/home/shiki/26graduate/description/er_diagram.png',
            dpi=180, bbox_inches='tight', facecolor=BG)
print('已保存: er_diagram.png')
