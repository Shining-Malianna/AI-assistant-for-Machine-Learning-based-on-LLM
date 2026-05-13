"""
step1_prepare_data_v2.py - 高质量训练数据生成

策略：
  1. knowledge_points 表 → 多问法扩展（5个问题）+ 结构化教学输出（解释/推导/对比）
     每个知识点 1次API调用，返回约8条QA
  2. questions 表 → 题目讲解 + 每个错误选项原因
     每道题 1次API调用，返回4条QA
  3. errors 表 → 常见错误分析
     每条错误 1次API调用，返回1条QA

输出：train_data_v2.jsonl（预计 ~1300 条）

用法：
  python3 LoRA/step1_prepare_data_v2.py
  python3 LoRA/step1_prepare_data_v2.py --dry-run   # 只打印前3条prompt，不调用API
  python3 LoRA/step1_prepare_data_v2.py --resume    # 断点续传，跳过已生成的条目
"""

import argparse
import json
import os
import sqlite3
import sys
import time
from pathlib import Path

import httpx

# ── 配置 ─────────────────────────────────────────────────────────────────────
DB_PATH     = os.getenv("DB_PATH", os.path.join(os.path.dirname(__file__), "..", "DB", "ml_course.db"))
OUTPUT_PATH = os.path.join(os.path.dirname(__file__), "train_data_v2.jsonl")
PROGRESS_PATH = os.path.join(os.path.dirname(__file__), ".progress_v2.json")  # 断点记录

DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY", "")
DEEPSEEK_URL     = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com") + "/chat/completions"
DEEPSEEK_MODEL   = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")

RETRY_TIMES  = 3
RETRY_DELAY  = 5   # 秒
REQUEST_GAP  = 0.5 # 每次调用后的间隔（秒），避免频率限制


# ── DeepSeek API 调用 ─────────────────────────────────────────────────────────

def call_deepseek(system_prompt: str, user_prompt: str, temperature: float = 0.7) -> str:
    """调用 DeepSeek API，返回模型输出文本，失败时重试"""
    headers = {
        "Authorization": f"Bearer {DEEPSEEK_API_KEY}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": DEEPSEEK_MODEL,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user",   "content": user_prompt},
        ],
        "temperature": temperature,
        "max_tokens": 2048,
    }
    for attempt in range(1, RETRY_TIMES + 1):
        try:
            with httpx.Client(timeout=60.0) as client:
                resp = client.post(DEEPSEEK_URL, headers=headers, json=payload)
                resp.raise_for_status()
                return resp.json()["choices"][0]["message"]["content"].strip()
        except Exception as e:
            print(f"    [API错误 第{attempt}次] {e}", flush=True)
            if attempt < RETRY_TIMES:
                time.sleep(RETRY_DELAY)
    return ""


def parse_json_from_response(text: str) -> list | dict | None:
    """从模型输出中提取 JSON（兼容 markdown 代码块包裹）"""
    text = text.strip()
    if text.startswith("```"):
        lines = text.split("\n")
        # 去掉首尾 ``` 行
        text = "\n".join(lines[1:] if lines[0].startswith("```") else lines)
        if text.rstrip().endswith("```"):
            text = text.rstrip()[:-3]
    try:
        return json.loads(text.strip())
    except json.JSONDecodeError:
        return None


# ── 数据库加载 ────────────────────────────────────────────────────────────────

def load_db() -> tuple[list, list, list]:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row

    kps = [dict(r) for r in conn.execute(
        "SELECT name, chapter, description, detail FROM knowledge_points"
    ).fetchall()]

    questions = [dict(r) for r in conn.execute(
        "SELECT question_id, chapter, knowledge_point, question_text, options, correct_answer "
        "FROM questions WHERE question_text IS NOT NULL"
    ).fetchall()]
    for q in questions:
        try:
            q["options"] = json.loads(q["options"])
        except Exception:
            q["options"] = []

    errors = [dict(r) for r in conn.execute(
        "SELECT error_id, description, strategy, related_kp FROM errors"
    ).fetchall()]
    for e in errors:
        try:
            e["related_kp"] = json.loads(e["related_kp"]) if e["related_kp"] else []
        except Exception:
            e["related_kp"] = []

    conn.close()
    return kps, questions, errors


# ── 断点续传 ──────────────────────────────────────────────────────────────────

def load_progress() -> set:
    if Path(PROGRESS_PATH).exists():
        with open(PROGRESS_PATH) as f:
            return set(json.load(f).get("done", []))
    return set()


def save_progress(done: set):
    with open(PROGRESS_PATH, "w") as f:
        json.dump({"done": list(done)}, f)


# ── Part 1：knowledge_points 多问法扩展 ────────────────────────────────────────

KP_SYSTEM = (
    "你是一位机器学习课程的资深教师，擅长将复杂概念拆解为学生易懂的教学问答。"
    "输出必须是合法 JSON，不要有任何额外文字。"
)

def build_kp_prompt(kp: dict) -> str:
    detail = kp.get("detail") or kp.get("description") or ""
    return f"""知识点名称：{kp['name']}
所属章节：{kp['chapter']}
概述：{kp.get('description', '')}
详细内容：
{detail}

请基于以上内容，生成一批高质量的教学问答对，输出为 JSON 数组，每项格式：
{{"instruction": "问题", "input": "", "output": "详细回答"}}

必须包含以下类型，共8条：
1. 多问法扩展（5条）：从不同角度提问，如：
   - "什么是{kp['name']}？"
   - "{kp['name']}的基本思想是什么？"
   - "{kp['name']}用于解决什么问题？"
   - "{kp['name']}的数学表达式是什么？"
   - "{kp['name']}有哪些核心假设或前提条件？"
2. 结构化教学（3条）：
   - 解释型："请从本科生角度，系统解释{kp['name']}的核心概念。"
   - 推导型："请推导或说明{kp['name']}的关键公式/原理。"（如无公式则换为"优缺点分析"）
   - 对比型："{kp['name']}与相关概念有什么区别和联系？"

每条回答要结构清晰、面向本科生、长度在100-300字之间。
直接输出 JSON 数组，不要 markdown 包裹。"""


def process_kp(kp: dict, dry_run: bool) -> list[dict]:
    prompt = build_kp_prompt(kp)
    if dry_run:
        print(f"\n[KP DRY-RUN] {kp['name']}\n{prompt[:200]}...")
        return []

    print(f"  [KP] {kp['name']} ...", end=" ", flush=True)
    raw = call_deepseek(KP_SYSTEM, prompt, temperature=0.7)
    time.sleep(REQUEST_GAP)

    result = parse_json_from_response(raw)
    if not isinstance(result, list):
        print(f"解析失败，跳过")
        return []

    samples = []
    for item in result:
        if isinstance(item, dict) and item.get("instruction") and item.get("output"):
            samples.append({
                "instruction": item["instruction"],
                "input": item.get("input", ""),
                "output": item["output"],
            })
    print(f"生成 {len(samples)} 条")
    return samples


# ── Part 2：questions 题目讲解 + 错误选项分析 ──────────────────────────────────

Q_SYSTEM = (
    "你是机器学习课程的AI助教，专注于帮助学生理解选择题的解题思路和常见错误。"
    "输出必须是合法 JSON，不要有任何额外文字。"
)

def build_question_prompt(q: dict) -> str:
    opts = q["options"]
    opts_str = "\n".join(opts) if opts else ""
    correct = q["correct_answer"]
    # 找出所有错误选项的字母
    wrong_letters = [o[0] for o in opts if o[0] != correct and len(o) > 0]

    wrong_items = "\n".join(
        f'   - "为什么选项{w}是错误的？"' for w in wrong_letters
    )

    return f"""题目：{q['question_text']}
选项：
{opts_str}
正确答案：{correct}
所属章节：{q['chapter']}
考查知识点：{q['knowledge_point']}

请生成4条教学问答对，输出为 JSON 数组，每项格式：
{{"instruction": "问题", "input": "（可留空或填入题目背景）", "output": "详细回答"}}

必须包含：
1. 题目整体讲解（1条）：
   - instruction: "请讲解以下题目的解题思路和正确答案。"
   - input: 题目+选项的完整文本
   - output: 解题思路 + 为什么选{correct} + 该知识点的核心要点
2. 每个错误选项的错因分析（各1条，共{len(wrong_letters)}条，总4条含讲解）：
{wrong_items}
   - input: 题目文本
   - output: 该选项为什么错误，错在哪里，正确理解是什么

回答要有实质内容，不能只说"该选项不正确"，必须解释具体原因。
直接输出 JSON 数组。"""


def process_question(q: dict, dry_run: bool) -> list[dict]:
    prompt = build_question_prompt(q)
    if dry_run:
        print(f"\n[Q DRY-RUN] {q['question_id']}\n{prompt[:200]}...")
        return []

    print(f"  [Q] {q['question_id']} ...", end=" ", flush=True)
    raw = call_deepseek(Q_SYSTEM, prompt, temperature=0.5)
    time.sleep(REQUEST_GAP)

    result = parse_json_from_response(raw)
    if not isinstance(result, list):
        print("解析失败，跳过")
        return []

    samples = []
    for item in result:
        if isinstance(item, dict) and item.get("instruction") and item.get("output"):
            samples.append({
                "instruction": item["instruction"],
                "input": item.get("input", ""),
                "output": item["output"],
            })
    print(f"生成 {len(samples)} 条")
    return samples


# ── Part 3：errors 常见错误分析 ───────────────────────────────────────────────

ERR_SYSTEM = (
    "你是机器学习课程的AI助教，专注于帮助学生识别和纠正常见学习误区。"
    "输出必须是合法 JSON，不要有任何额外文字。"
)

def build_error_prompt(err: dict) -> str:
    kps = "、".join(err["related_kp"]) if err["related_kp"] else "（未指定）"
    return f"""常见错误描述：{err['description']}
纠正策略：{err['strategy']}
相关知识点：{kps}

请生成1条以"学生常犯错误"为切入点的教学问答，格式：
{{"instruction": "学生常犯错误：[简短描述错误]，为什么错？", "input": "", "output": "详细解释错误原因 + 正确理解 + 纠正方法"}}

instruction 要简洁（20字以内），output 要有教学深度（150-250字）。
直接输出单个 JSON 对象（不是数组）。"""


def process_error(err: dict, dry_run: bool) -> list[dict]:
    prompt = build_error_prompt(err)
    if dry_run:
        print(f"\n[ERR DRY-RUN] {err['error_id']}\n{prompt[:200]}...")
        return []

    print(f"  [ERR] {err['error_id']} ...", end=" ", flush=True)
    raw = call_deepseek(ERR_SYSTEM, prompt, temperature=0.6)
    time.sleep(REQUEST_GAP)

    result = parse_json_from_response(raw)
    if isinstance(result, list) and result:
        result = result[0]
    if not isinstance(result, dict) or not result.get("instruction") or not result.get("output"):
        print("解析失败，跳过")
        return []

    print(f"生成 1 条")
    return [{
        "instruction": result["instruction"],
        "input": result.get("input", ""),
        "output": result["output"],
    }]


# ── 主流程 ────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true", help="不调用API，只打印前3条prompt")
    parser.add_argument("--resume",  action="store_true", help="断点续传，跳过已完成的条目")
    args = parser.parse_args()

    dry_run = args.dry_run
    resume  = args.resume

    kps, questions, errors = load_db()
    print(f"加载数据：{len(kps)} 知识点 / {len(questions)} 题目 / {len(errors)} 错误记录")
    print(f"预计API调用：{len(kps) + len(questions) + len(errors)} 次，样本约 {len(kps)*8 + len(questions)*4 + len(errors)} 条\n")

    done = load_progress() if resume else set()
    all_samples = []

    # 如果是 resume 模式，先读取已有输出
    if resume and Path(OUTPUT_PATH).exists():
        with open(OUTPUT_PATH) as f:
            for line in f:
                if line.strip():
                    all_samples.append(json.loads(line))
        print(f"[续传] 已有 {len(all_samples)} 条，跳过已完成 {len(done)} 个任务\n")

    out_file = open(OUTPUT_PATH, "a" if resume else "w", encoding="utf-8")

    def write_samples(samples: list[dict]):
        for s in samples:
            out_file.write(json.dumps(s, ensure_ascii=False) + "\n")
        out_file.flush()
        all_samples.extend(samples)

    dry_count = 0

    # ── Part 1：knowledge_points ─────────────────────────────────────────────
    print("=" * 60)
    print(f"Part 1: knowledge_points（{len(kps)} 条）")
    print("=" * 60)
    for kp in kps:
        key = f"kp:{kp['name']}"
        if key in done:
            continue
        if dry_run and dry_count >= 3:
            break
        samples = process_kp(kp, dry_run)
        if not dry_run:
            write_samples(samples)
            done.add(key)
            save_progress(done)
        dry_count += 1

    # ── Part 2：questions ────────────────────────────────────────────────────
    print()
    print("=" * 60)
    print(f"Part 2: questions（{len(questions)} 条）")
    print("=" * 60)
    dry_count = 0
    for q in questions:
        key = f"q:{q['question_id']}"
        if key in done:
            continue
        if dry_run and dry_count >= 3:
            break
        samples = process_question(q, dry_run)
        if not dry_run:
            write_samples(samples)
            done.add(key)
            save_progress(done)
        dry_count += 1

    # ── Part 3：errors ───────────────────────────────────────────────────────
    print()
    print("=" * 60)
    print(f"Part 3: errors（{len(errors)} 条）")
    print("=" * 60)
    dry_count = 0
    for err in errors:
        key = f"err:{err['error_id']}"
        if key in done:
            continue
        if dry_run and dry_count >= 3:
            break
        samples = process_error(err, dry_run)
        if not dry_run:
            write_samples(samples)
            done.add(key)
            save_progress(done)
        dry_count += 1

    out_file.close()

    if not dry_run:
        print()
        print("=" * 60)
        print(f"完成！共生成 {len(all_samples)} 条训练样本")
        print(f"输出文件：{OUTPUT_PATH}")
        # 打印分类统计
        kp_n = sum(1 for s in all_samples if any(k in s["instruction"] for k in ["什么是", "基本思想", "用于解决", "数学表达", "假设", "系统解释", "推导", "区别"]))
        print(f"  知识点相关: ~{kp_n} 条")
        print(f"  题目讲解相关: ~{len(all_samples) - kp_n} 条")
        if Path(PROGRESS_PATH).exists():
            os.remove(PROGRESS_PATH)
            print(f"（已清理断点文件）")


if __name__ == "__main__":
    main()
