#!/usr/bin/env python3
"""
按传统程序框图样式绘制三张流程图：
1) 用户认证流程图
2) 练习答题交互流程图
3) AI问答交互流程图

输出图片宽度固定为 A4 宽度（8.27 英寸）。
"""

from __future__ import annotations

import os
import tempfile
from dataclasses import dataclass
from pathlib import Path

# 避免 matplotlib 在不可写目录创建缓存告警
os.environ.setdefault("MPLCONFIGDIR", os.path.join(tempfile.gettempdir(), "matplotlib-cache"))

import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.patches import FancyBboxPatch, Polygon, Rectangle

A4_WIDTH_IN = 8.27
A4_HEIGHT_IN = 13.8
DPI = 300


@dataclass
class Node:
    id: str
    text: str
    x: float
    y: float
    kind: str = "process"  # terminal | process | decision | io
    w: float = 0.26
    h: float = 0.06


def setup_font() -> None:
    installed = {f.name for f in fm.fontManager.ttflist}
    candidates = [
        "Noto Sans CJK SC",
        "WenQuanYi Micro Hei",
        "WenQuanYi Zen Hei",
        "Droid Sans Fallback",
        "SimHei",
        "Microsoft YaHei",
    ]
    picked = [name for name in candidates if name in installed]
    if not picked:
        picked = ["DejaVu Sans"]

    plt.rcParams["font.sans-serif"] = picked + ["DejaVu Sans"]
    plt.rcParams["axes.unicode_minus"] = False


def draw_node(ax, n: Node) -> None:
    edge = "#1F2937"
    fill_map = {
        "terminal": "#DBEAFE",
        "process": "#E5E7EB",
        "decision": "#FEF3C7",
        "io": "#DCFCE7",
    }
    fill = fill_map.get(n.kind, "#E5E7EB")

    if n.kind == "terminal":
        patch = FancyBboxPatch(
            (n.x - n.w / 2, n.y - n.h / 2),
            n.w,
            n.h,
            boxstyle="round,pad=0.01,rounding_size=0.05",
            linewidth=1.3,
            edgecolor=edge,
            facecolor=fill,
            zorder=2,
        )
    elif n.kind == "decision":
        points = [
            (n.x, n.y + n.h / 2),
            (n.x + n.w / 2, n.y),
            (n.x, n.y - n.h / 2),
            (n.x - n.w / 2, n.y),
        ]
        patch = Polygon(points, closed=True, linewidth=1.3, edgecolor=edge, facecolor=fill, zorder=2)
    elif n.kind == "io":
        skew = n.w * 0.12
        points = [
            (n.x - n.w / 2 + skew, n.y + n.h / 2),
            (n.x + n.w / 2, n.y + n.h / 2),
            (n.x + n.w / 2 - skew, n.y - n.h / 2),
            (n.x - n.w / 2, n.y - n.h / 2),
        ]
        patch = Polygon(points, closed=True, linewidth=1.3, edgecolor=edge, facecolor=fill, zorder=2)
    else:
        patch = Rectangle(
            (n.x - n.w / 2, n.y - n.h / 2),
            n.w,
            n.h,
            linewidth=1.3,
            edgecolor=edge,
            facecolor=fill,
            zorder=2,
        )

    ax.add_patch(patch)
    ax.text(n.x, n.y, n.text, ha="center", va="center", fontsize=8.4, color="#111827", zorder=3)


def connect(ax, src: Node, dst: Node, label: str | None = None) -> None:
    dx = dst.x - src.x
    dy = dst.y - src.y

    if abs(dy) >= abs(dx):
        start = (src.x, src.y - src.h / 2) if dy < 0 else (src.x, src.y + src.h / 2)
        end = (dst.x, dst.y + dst.h / 2) if dy < 0 else (dst.x, dst.y - dst.h / 2)
    else:
        start = (src.x + src.w / 2, src.y) if dx > 0 else (src.x - src.w / 2, src.y)
        end = (dst.x - dst.w / 2, dst.y) if dx > 0 else (dst.x + dst.w / 2, dst.y)

    ax.annotate(
        "",
        xy=end,
        xytext=start,
        arrowprops=dict(arrowstyle="->", lw=1.2, color="#374151", shrinkA=2, shrinkB=2),
        zorder=1,
    )

    if label:
        mx = (start[0] + end[0]) / 2
        my = (start[1] + end[1]) / 2
        ax.text(mx, my + 0.017, label, fontsize=8, color="#374151", ha="center", va="bottom")


def render(title: str, nodes: list[Node], edges: list[tuple[str, str, str | None]], out_file: Path) -> None:
    fig, ax = plt.subplots(figsize=(A4_WIDTH_IN, A4_HEIGHT_IN), dpi=DPI)
    fig.set_size_inches(A4_WIDTH_IN, A4_HEIGHT_IN, forward=True)
    fig.patch.set_facecolor("white")
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    ax.text(0.5, 0.995, title, ha="center", va="top", fontsize=14, fontweight="bold", color="#0F172A")

    node_map = {n.id: n for n in nodes}
    for n in nodes:
        draw_node(ax, n)

    for s, d, lbl in edges:
        connect(ax, node_map[s], node_map[d], lbl)

    out_file.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_file, dpi=DPI, facecolor="white")
    plt.close(fig)


def auth_flow(base: Path) -> None:
    nodes = [
        Node("start", "开始", 0.50, 0.86, "terminal", 0.18, 0.055),
        Node("input", "输入账号密码\nPOST /api/auth/login", 0.50, 0.76, "io", 0.34, 0.06),
        Node("check", "账号存在且\n密码正确?", 0.50, 0.64, "decision", 0.26, 0.10),
        Node("fail", "返回401\n登录失败", 0.78, 0.64, "process", 0.20, 0.06),
        Node("token", "生成JWT\n返回 token + user", 0.50, 0.52, "process", 0.30, 0.06),
        Node("store", "前端Pinia存储\ntoken和用户信息", 0.50, 0.41, "process", 0.30, 0.06),
        Node("guard", "后续请求附带\nBearer Token", 0.50, 0.30, "io", 0.30, 0.06),
        Node("role", "角色是否匹配\n@student/@teacher?", 0.50, 0.18, "decision", 0.28, 0.10),
        Node("forbid", "返回403\n拒绝访问", 0.78, 0.18, "process", 0.20, 0.06),
        Node("ok", "进入业务接口", 0.50, 0.10, "process", 0.22, 0.06),
        Node("end", "结束", 0.50, 0.03, "terminal", 0.18, 0.055),
    ]

    edges = [
        ("start", "input", None),
        ("input", "check", None),
        ("check", "token", "是"),
        ("check", "fail", "否"),
        ("token", "store", None),
        ("store", "guard", None),
        ("guard", "role", None),
        ("role", "ok", "是"),
        ("role", "forbid", "否"),
        ("ok", "end", None),
        ("fail", "end", None),
        ("forbid", "end", None),
    ]

    render("图4-2 用户认证流程图（传统程序框图）", nodes, edges, base / "图4-2_用户认证流程图.png")


def practice_flow(base: Path) -> None:
    nodes = [
        Node("start", "开始", 0.50, 0.86, "terminal", 0.18, 0.055),
        Node("select", "选择练习模式", 0.50, 0.76, "process", 0.24, 0.06),
        Node("mode", "章节练习?", 0.50, 0.66, "decision", 0.23, 0.10),
        Node("get_ch", "GET /questions/chapter/{chapter}", 0.25, 0.66, "io", 0.32, 0.06),
        Node("get_comp", "GET /questions/comprehensive", 0.75, 0.66, "io", 0.32, 0.06),
        Node("render", "加载题目并作答", 0.50, 0.54, "process", 0.26, 0.06),
        Node("submit", "提交答案\nPOST /student/submit", 0.50, 0.43, "io", 0.29, 0.06),
        Node("judge", "逐题判分 + UPSERT\nuser_answers", 0.50, 0.32, "process", 0.30, 0.06),
        Node("stats", "更新题目统计\nattempt_count/wrong_count", 0.50, 0.21, "process", 0.34, 0.06),
        Node("resp", "返回成绩与明细\nscore/results", 0.50, 0.10, "io", 0.28, 0.06),
        Node("end", "结束", 0.50, 0.02, "terminal", 0.18, 0.055),
    ]

    edges = [
        ("start", "select", None),
        ("select", "mode", None),
        ("mode", "get_ch", "是"),
        ("mode", "get_comp", "否"),
        ("get_ch", "render", None),
        ("get_comp", "render", None),
        ("render", "submit", None),
        ("submit", "judge", None),
        ("judge", "stats", None),
        ("stats", "resp", None),
        ("resp", "end", None),
    ]

    render("图4-3 练习答题交互流程图（传统程序框图）", nodes, edges, base / "图4-3_练习答题交互流程图.png")


def ai_chat_flow(base: Path) -> None:
    nodes = [
        Node("start", "开始", 0.50, 0.86, "terminal", 0.18, 0.055),
        Node("q", "输入问题\nPOST /student/chat", 0.50, 0.76, "io", 0.28, 0.06),
        Node("hist", "读取最近20条\nchat_history", 0.50, 0.66, "process", 0.26, 0.06),
        Node("mode", "mode = rag ?", 0.50, 0.56, "decision", 0.22, 0.10),
        Node("rag1", "检索 knowledge_points\nTop-K", 0.25, 0.56, "process", 0.28, 0.06),
        Node("rag2", "调用 Ollama qwen:7b\n生成回答", 0.25, 0.44, "process", 0.30, 0.06),
        Node("lora1", "懒加载 Qwen2-1.5B\n+ LoRA adapter", 0.75, 0.56, "process", 0.30, 0.06),
        Node("lora2", "拼接近3轮历史\n本地generate", 0.75, 0.44, "process", 0.28, 0.06),
        Node("resp", "返回 answer/mode/sources", 0.50, 0.31, "io", 0.30, 0.06),
        Node("save", "写入chat_history\n(user + assistant)", 0.50, 0.20, "process", 0.28, 0.06),
        Node("show", "前端展示回答", 0.50, 0.10, "process", 0.22, 0.06),
        Node("end", "结束", 0.50, 0.02, "terminal", 0.18, 0.055),
    ]

    edges = [
        ("start", "q", None),
        ("q", "hist", None),
        ("hist", "mode", None),
        ("mode", "rag1", "是"),
        ("mode", "lora1", "否"),
        ("rag1", "rag2", None),
        ("lora1", "lora2", None),
        ("rag2", "resp", None),
        ("lora2", "resp", None),
        ("resp", "save", None),
        ("save", "show", None),
        ("show", "end", None),
    ]

    render("图4-4 AI问答交互流程图（传统程序框图）", nodes, edges, base / "图4-4_AI问答交互流程图.png")


def main() -> None:
    setup_font()
    base = Path(__file__).resolve().parent
    auth_flow(base)
    practice_flow(base)
    ai_chat_flow(base)

    print("已生成3张流程图（传统程序框图）:")
    print(base / "图4-2_用户认证流程图.png")
    print(base / "图4-3_练习答题交互流程图.png")
    print(base / "图4-4_AI问答交互流程图.png")
    print(f"图片尺寸: {A4_WIDTH_IN} x {A4_HEIGHT_IN} in, DPI={DPI}")


if __name__ == "__main__":
    main()
