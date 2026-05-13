"""
任务一：数据库 → 微调数据
输出：train_data.jsonl
"""
import sqlite3
import json
import random

DB_PATH = "/home/shiki/26graduate/DB/ml_course.db"
OUTPUT_PATH = "/home/shiki/26graduate/LoRA/train_data.jsonl"

# 构造错误答案（选择题：随机选一个非正确选项）
def make_wrong_answer(correct_answer, options_json):
    try:
        options = json.loads(options_json)
        # options 形如 ["A. ...", "B. ...", ...]
        letters = [o[0] for o in options if o[0] != correct_answer]
        return random.choice(letters) if letters else "B"
    except Exception:
        wrong_map = {"A": "B", "B": "C", "C": "D", "D": "A"}
        return wrong_map.get(correct_answer, "B")

def main():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    samples = []

    # ── 类型1：概念解释（来自 knowledge_points）──────────────────────────
    cur.execute("SELECT name, chapter, description, detail FROM knowledge_points WHERE description IS NOT NULL")
    for name, chapter, description, detail in cur.fetchall():
        detail_text = detail if detail else description
        sample = {
            "instruction": "请解释机器学习中「" + name + "」这个知识点，要求结构清晰，面向本科生。",
            "input": "",
            "output": f"【知识点】{name}（章节：{chapter}）\n\n{detail_text}"
        }
        samples.append(sample)

    # ── 类型2：判题任务（来自 questions）────────────────────────────────
    cur.execute("""
        SELECT q.question_id, q.question_text, q.options, q.correct_answer,
               q.knowledge_point, q.chapter
        FROM questions q
        WHERE q.question_text IS NOT NULL AND q.correct_answer IS NOT NULL
    """)
    questions = cur.fetchall()

    for qid, qtext, options_json, correct, kp, chapter in questions:
        wrong = make_wrong_answer(correct, options_json)
        try:
            options = json.loads(options_json)
            options_str = "\n".join(options)
        except Exception:
            options_str = options_json or ""

        sample = {
            "instruction": "请判断以下学生答案是否正确，并分析原因。",
            "input": (
                f"题目：{qtext}\n"
                f"选项：\n{options_str}\n"
                f"学生答案：{wrong}"
            ),
            "output": (
                "【判断】错误。\n"
                f"【正确答案】{correct}\n"
                f"【错误分析】学生选择了 {wrong}，而正确答案是 {correct}。"
                f"该题考查知识点「{kp}」（{chapter}章节）。"
                f"选项 {wrong} 是常见的干扰项，需注意区分。"
            )
        }
        samples.append(sample)

    # ── 类型3：错题解析（questions + errors）────────────────────────────
    cur.execute("""
        SELECT q.question_text, q.options, q.correct_answer,
               q.knowledge_point, q.chapter,
               e.description, e.strategy
        FROM questions q
        LEFT JOIN errors e ON e.related_kp LIKE '%' || q.knowledge_point || '%'
        WHERE q.question_text IS NOT NULL
        LIMIT 150
    """)
    for qtext, options_json, correct, kp, chapter, err_desc, strategy in cur.fetchall():
        try:
            options = json.loads(options_json)
            options_str = "\n".join(options)
        except Exception:
            options_str = options_json or ""

        error_part = ""
        if err_desc:
            error_part = f"\n\n【常见错误】{err_desc}\n【纠错策略】{strategy or '注意理解核心概念。'}"

        sample = {
            "instruction": "请详细讲解以下题目，给出解题思路和标准解析。",
            "input": f"题目：{qtext}\n选项：\n{options_str}",
            "output": (
                f"【解题思路】\n本题考查「{kp}」（{chapter}章节）。\n\n"
                f"【标准答案】{correct}\n\n"
                f"【解析】逐项分析各选项，正确答案为 {correct}，"
                f"因为该选项符合{kp}的核心定义与性质。"
                f"{error_part}"
            )
        }
        samples.append(sample)

    conn.close()

    # 写出 JSONL
    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        for s in samples:
            f.write(json.dumps(s, ensure_ascii=False) + "\n")

    print(f"共生成 {len(samples)} 条训练样本 → {OUTPUT_PATH}")
    # 打印各类型数量
    print(f"  概念解释: {len([s for s in samples if '解释' in s['instruction']])}")
    print(f"  判题任务: {len([s for s in samples if '判断' in s['instruction']])}")
    print(f"  错题解析: {len([s for s in samples if '讲解' in s['instruction']])}")

if __name__ == "__main__":
    main()
