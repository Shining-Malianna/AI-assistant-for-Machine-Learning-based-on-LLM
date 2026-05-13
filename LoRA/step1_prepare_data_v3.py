"""
step1_prepare_data_v3.py - 基于 knowledge_points 表的 name + detail 生成一问一答训练数据

策略：
  直接将 knowledge_points.name 作为问题（多问法），knowledge_points.detail 作为回答，
  无需调用外部 API，保证回答内容详细、准确、结构清晰。

每个知识点生成以下问法（3条）：
  1. "请详细解释[name]。"
  2. "什么是[name]？请结合核心思想和关键公式进行说明。"
  3. "[name]的核心内容是什么？"

输出：train_data_v3.jsonl（82条知识点 × 3 = 246条）

用法：
  python3 LoRA/step1_prepare_data_v3.py
  python3 LoRA/step1_prepare_data_v3.py --preview   # 预览前3条，不写文件
"""

import argparse
import json
import re
import sqlite3
from pathlib import Path

# ── 配置 ─────────────────────────────────────────────────────────────────────
DB_PATH     = "/home/shiki/26graduate/DB/ml_course.db"
OUTPUT_PATH = "/home/shiki/26graduate/LoRA/train_data_v3.jsonl"


def clean_detail(detail: str) -> str:
    """清理 detail 字段：去除多余空行，保留 Markdown 结构"""
    if not detail:
        return ""
    # 将连续3个以上空行压缩为2个
    detail = re.sub(r'\n{3,}', '\n\n', detail.strip())
    return detail


def build_qa_pairs(name: str, detail: str) -> list[dict]:
    """
    为单个知识点生成3条问答对，直接使用 detail 作为答案。
    问法覆盖：基础定义、核心内容、综合解释。
    """
    answer = clean_detail(detail)
    if not answer:
        return []

    questions = [
        f"请详细解释{name}。",
        f"什么是{name}？请结合核心思想和关键公式进行说明。",
        f"{name}的核心内容是什么？",
    ]

    pairs = []
    for q in questions:
        pairs.append({
            "instruction": q,
            "input": "",
            "output": answer,
        })
    return pairs


def load_knowledge_points() -> list[dict]:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    rows = conn.execute(
        "SELECT name, detail FROM knowledge_points WHERE detail IS NOT NULL AND detail != ''"
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--preview", action="store_true", help="预览前3条数据，不写文件")
    args = parser.parse_args()

    kps = load_knowledge_points()
    print(f"加载知识点：{len(kps)} 条（均含 detail）")

    all_samples = []
    for kp in kps:
        pairs = build_qa_pairs(kp["name"], kp["detail"])
        all_samples.extend(pairs)

    print(f"生成训练样本：{len(all_samples)} 条（{len(kps)} 知识点 × 3 问法）")

    if args.preview:
        print("\n── 前3条预览 ──────────────────────────────────────────────")
        for i, s in enumerate(all_samples[:3]):
            print(f"\n[{i+1}] instruction: {s['instruction']}")
            print(f"    output前200字: {s['output'][:200]}...")
        print("\n（预览模式，不写文件）")
        return

    out_path = Path(OUTPUT_PATH)
    with open(out_path, "w", encoding="utf-8") as f:
        for s in all_samples:
            f.write(json.dumps(s, ensure_ascii=False) + "\n")

    print(f"\n输出文件：{OUTPUT_PATH}")
    print(f"文件大小：{out_path.stat().st_size / 1024:.1f} KB")

    # 统计 output 长度分布
    lengths = [len(s["output"]) for s in all_samples]
    print(f"回答长度：最短 {min(lengths)} 字符 / 平均 {sum(lengths)//len(lengths)} 字符 / 最长 {max(lengths)} 字符")


if __name__ == "__main__":
    main()
