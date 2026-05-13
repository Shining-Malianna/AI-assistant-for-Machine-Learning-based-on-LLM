#!/usr/bin/env python3
"""
generate_details.py
为 knowledge_points 表的每个知识点调用 DeepSeek 生成 detail 详细解释，
写入 detail 列。支持断点续跑（已有 detail 的跳过）。
"""

import sqlite3
import os
import time
import httpx
from openai import OpenAI

# ── 配置 ──────────────────────────────────────────────────────────────────────
API_KEY  = os.getenv("DEEPSEEK_API_KEY", "")
BASE_URL = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com")
MODEL    = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")
DB_PATH  = os.getenv("DB_PATH", os.path.expanduser("~/ml_course.db"))

# 清除代理环境变量
for _var in ("ALL_PROXY", "all_proxy", "HTTP_PROXY", "http_proxy", "HTTPS_PROXY", "https_proxy"):
    os.environ.pop(_var, None)

client = OpenAI(
    api_key=API_KEY,
    base_url=BASE_URL,
    http_client=httpx.Client(trust_env=False, timeout=120),
)

SYSTEM_PROMPT = """你是一位机器学习课程的资深教师，擅长用清晰、生动的方式讲解知识点。
请用中文对给定的机器学习知识点进行详细解释，要求：
1. 先用1-2句话说明核心思想
2. 给出关键公式（用 LaTeX 格式，行内公式用 $...$，块公式用 $$...$$）
3. 结合一个直觉性的例子或类比加深理解
4. 指出该知识点的常见误区或注意事项（如果有）
5. 长度控制在300-500字，使用 Markdown 格式（加粗重点、有序/无序列表）
只输出 Markdown 内容，不要加任何多余前缀。"""


def generate_detail(kp_id: str, name: str, chapter: str, description: str) -> str:
    prompt = f"""知识点：{name}
所属章节：{chapter}
简介：{description}

请按要求生成详细解释。"""

    for attempt in range(3):
        try:
            resp = client.chat.completions.create(
                model=MODEL,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": prompt},
                ],
                temperature=0.5,
                max_tokens=1500,
            )
            return resp.choices[0].message.content.strip()
        except Exception as e:
            print(f"  [重试 {attempt+1}/3] {e}")
            if attempt < 2:
                time.sleep(2 ** attempt)
    raise RuntimeError(f"生成失败: {kp_id}")


def main():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    rows = cur.execute(
        "SELECT kp_id, name, chapter, description FROM knowledge_points ORDER BY kp_id"
    ).fetchall()

    total = len(rows)
    done = 0
    skipped = 0

    for i, row in enumerate(rows, 1):
        kp_id = row["kp_id"]
        # 检查是否已有 detail（断点续跑）
        existing = cur.execute(
            "SELECT detail FROM knowledge_points WHERE kp_id=?", (kp_id,)
        ).fetchone()["detail"]

        if existing:
            print(f"[{i}/{total}] 跳过（已有）: {row['name']}")
            skipped += 1
            continue

        print(f"[{i}/{total}] 生成: {row['name']} ({row['chapter']})")
        try:
            detail = generate_detail(kp_id, row["name"], row["chapter"], row["description"] or "")
            cur.execute(
                "UPDATE knowledge_points SET detail=? WHERE kp_id=?",
                (detail, kp_id)
            )
            conn.commit()
            done += 1
            print(f"  ✓ 完成（{len(detail)} 字）")
        except Exception as e:
            print(f"  ✗ 失败: {e}")

        # 避免频率限制
        time.sleep(0.5)

    conn.close()
    print(f"\n完成！新生成 {done} 条，跳过 {skipped} 条，共 {total} 条。")


if __name__ == "__main__":
    main()
