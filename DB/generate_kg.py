#!/usr/bin/env python3
# generate_kg.py
# 使用 DeepSeek API 生成机器学习课程知识图谱并写入 ml_course.db

import sqlite3
import json
import os
import time
import re
from openai import OpenAI

# ── 配置 ──────────────────────────────────────────────────────────────────────
API_KEY  = os.getenv("DEEPSEEK_API_KEY", "")
BASE_URL = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com")
MODEL    = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")

DB_PATH  = os.getenv("DB_PATH", os.path.expanduser("~/ml_course.db"))

CHAPTERS = [
    "线性回归",
    "Logistic回归",
    "线性判别分析",
    "神经网络与脑科学",
    "误差反向传递算法",
    "深度学习",
    "MindSpore",
    "支持向量机",
    "机器学习模型评估",
    "贝叶斯分类器",
    "网络机器学习",
    "集成学习",
    "聚类",
    "主成分分析和非负矩阵分析",
    "机器学习相关理论",
]

import httpx

# 清除可能导致 socks 代理错误的环境变量
for _var in ("ALL_PROXY", "all_proxy", "HTTP_PROXY", "http_proxy", "HTTPS_PROXY", "https_proxy"):
    os.environ.pop(_var, None)

client = OpenAI(
    api_key=API_KEY,
    base_url=BASE_URL,
    http_client=httpx.Client(trust_env=False),
)

# ── 数据库 ────────────────────────────────────────────────────────────────────
def get_conn():
    return sqlite3.connect(DB_PATH)

def ensure_tables():
    conn = get_conn()
    c = conn.cursor()
    c.executescript("""
    CREATE TABLE IF NOT EXISTS questions (
        question_id   TEXT PRIMARY KEY,
        chapter       TEXT,
        knowledge_point TEXT,
        question_text TEXT,
        options       TEXT,
        correct_answer TEXT,
        difficulty    TEXT,
        tags          TEXT
    );
    CREATE TABLE IF NOT EXISTS knowledge_points (
        kp_id       TEXT PRIMARY KEY,
        name        TEXT,
        chapter     TEXT,
        parent      TEXT,
        children    TEXT,
        description TEXT,
        related_kp  TEXT
    );
    CREATE TABLE IF NOT EXISTS errors (
        error_id    TEXT PRIMARY KEY,
        description TEXT,
        strategy    TEXT,
        related_kp  TEXT
    );
    CREATE TABLE IF NOT EXISTS diagnosis_rules (
        rule_id    TEXT PRIMARY KEY,
        criteria   TEXT,
        analysis   TEXT,
        suggestion TEXT
    );
    CREATE TABLE IF NOT EXISTS extensions (
        kp_id      TEXT PRIMARY KEY,
        next_steps TEXT,
        reading    TEXT,
        practice   TEXT
    );
    CREATE TABLE IF NOT EXISTS user_answers (
        user_id     TEXT,
        question_id TEXT,
        answer      TEXT,
        correct     INTEGER,
        timestamp   TEXT,
        PRIMARY KEY(user_id, question_id)
    );
    """)
    conn.commit()
    conn.close()

# ── LLM 调用 ──────────────────────────────────────────────────────────────────
def chat(prompt: str, retries: int = 3) -> str:
    for attempt in range(retries):
        try:
            resp = client.chat.completions.create(
                model=MODEL,
                messages=[
                    {"role": "system", "content": "你是一位机器学习领域的专家教师，请严格按照要求的 JSON 格式输出，不要输出任何额外文字。"},
                    {"role": "user",   "content": prompt},
                ],
                temperature=0.7,
            )
            return resp.choices[0].message.content.strip()
        except Exception as e:
            print(f"  [重试 {attempt+1}/{retries}] 错误: {e}")
            time.sleep(3)
    raise RuntimeError("API 调用失败")

def extract_json(text: str):
    """从可能含 markdown 代码块的文本中提取 JSON。"""
    text = text.strip()
    # 去掉 ```json ... ``` 包裹
    text = re.sub(r"^```(?:json)?\s*", "", text)
    text = re.sub(r"\s*```$", "", text).strip()
    # 尝试直接解析
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    # 提取第一个完整的 JSON 数组或对象
    for start_char, end_char in [('[', ']'), ('{', '}')]:
        start = text.find(start_char)
        if start == -1:
            continue
        depth = 0
        in_str = False
        escape = False
        for i, ch in enumerate(text[start:], start):
            if escape:
                escape = False
                continue
            if ch == '\\' and in_str:
                escape = True
                continue
            if ch == '"':
                in_str = not in_str
                continue
            if in_str:
                continue
            if ch == start_char:
                depth += 1
            elif ch == end_char:
                depth -= 1
                if depth == 0:
                    try:
                        return json.loads(text[start:i+1])
                    except json.JSONDecodeError:
                        break
    raise ValueError(f"无法从响应中提取 JSON:\n{text[:300]}")

# ── 各类数据生成 ───────────────────────────────────────────────────────────────
def gen_questions(chapter: str, ch_idx: int):
    prompt = f"""
为机器学习课程章节「{chapter}」生成 10 道选择题，覆盖该章节核心知识点，难度均匀分布（easy/medium/hard）。
严格返回如下 JSON 数组，不要任何额外文字：
[
  {{
    "question_id": "q_{ch_idx}_1",
    "chapter": "{chapter}",
    "knowledge_point": "<该题对应的知识点名称>",
    "question_text": "<题目>",
    "options": ["A. ...", "B. ...", "C. ...", "D. ..."],
    "correct_answer": "<A/B/C/D>",
    "difficulty": "<easy/medium/hard>",
    "tags": ["<tag1>", "<tag2>"]
  }},
  ...共10条
]
"""
    raw = chat(prompt)
    data = extract_json(raw)
    # 确保 question_id 唯一
    for i, item in enumerate(data, 1):
        item["question_id"] = f"q_{ch_idx}_{i}"
        item["options"]     = json.dumps(item["options"],     ensure_ascii=False)
        item["tags"]        = json.dumps(item.get("tags", []), ensure_ascii=False)
    return data

def gen_knowledge_points(chapter: str, ch_idx: int):
    prompt = f"""
为机器学习课程章节「{chapter}」生成至少 5 个核心知识点。
严格返回如下 JSON 数组，不要任何额外文字：
[
  {{
    "kp_id": "kp_{ch_idx}_1",
    "name": "<知识点名称>",
    "chapter": "{chapter}",
    "parent": "<父知识点名称或null>",
    "children": ["<子知识点名称>", ...],
    "description": "<100字以内的描述>",
    "related_kp": ["<相关知识点名称>", ...]
  }},
  ...至少5条
]
"""
    raw = chat(prompt)
    data = extract_json(raw)
    for i, item in enumerate(data, 1):
        item["kp_id"]      = f"kp_{ch_idx}_{i}"
        item["children"]   = json.dumps(item.get("children",   []), ensure_ascii=False)
        item["related_kp"] = json.dumps(item.get("related_kp", []), ensure_ascii=False)
        if item.get("parent") is None:
            item["parent"] = None
    return data

def gen_errors(chapter: str, ch_idx: int):
    prompt = f"""
为机器学习课程章节「{chapter}」生成 4 种常见学习错误类型及应对策略。
严格返回如下 JSON 数组，不要任何额外文字：
[
  {{
    "error_id": "err_{ch_idx}_1",
    "description": "<错误描述>",
    "strategy": "<教学应对策略>",
    "related_kp": ["<相关知识点名称>", ...]
  }},
  ...共4条
]
"""
    raw = chat(prompt)
    data = extract_json(raw)
    for i, item in enumerate(data, 1):
        item["error_id"]   = f"err_{ch_idx}_{i}"
        item["related_kp"] = json.dumps(item.get("related_kp", []), ensure_ascii=False)
    return data

def gen_diagnosis_rules(chapter: str, ch_idx: int):
    prompt = f"""
为机器学习课程章节「{chapter}」生成 3 条学习诊断规则（根据答题情况判断掌握程度并给出建议）。
严格返回如下 JSON 数组，不要任何额外文字：
[
  {{
    "rule_id": "rule_{ch_idx}_1",
    "criteria": "<判断条件，如：错题率>=0.6>",
    "analysis": "<诊断分析>",
    "suggestion": "<学习建议>"
  }},
  ...共3条
]
"""
    raw = chat(prompt)
    data = extract_json(raw)
    for i, item in enumerate(data, 1):
        item["rule_id"] = f"rule_{ch_idx}_{i}"
    return data

def gen_extensions(chapter: str, ch_idx: int, kp_ids: list):
    prompt = f"""
为机器学习课程章节「{chapter}」生成至少 3 条拓展学习资源，每条对应一个知识点。
严格返回如下 JSON 数组，不要任何额外文字：
[
  {{
    "kp_id": "<对应知识点ID，从列表 {kp_ids} 中选取>",
    "next_steps": ["<下一步学习的知识点>", ...],
    "reading": ["<推荐书目或论文，至少2条>", ...],
    "practice": ["<实践项目或练习>", ...]
  }},
  ...至少3条，kp_id 不重复
]
"""
    raw = chat(prompt)
    data = extract_json(raw)
    # 确保 kp_id 在已有列表中，否则顺序分配
    used = set()
    result = []
    for i, item in enumerate(data):
        if item["kp_id"] not in kp_ids or item["kp_id"] in used:
            item["kp_id"] = kp_ids[i % len(kp_ids)]
        if item["kp_id"] in used:
            continue
        used.add(item["kp_id"])
        item["next_steps"] = json.dumps(item.get("next_steps", []), ensure_ascii=False)
        item["reading"]    = json.dumps(item.get("reading",    []), ensure_ascii=False)
        item["practice"]   = json.dumps(item.get("practice",   []), ensure_ascii=False)
        result.append(item)
    return result

# ── 写库 ──────────────────────────────────────────────────────────────────────
def insert_questions(conn, rows):
    c = conn.cursor()
    for r in rows:
        c.execute("""
        INSERT OR REPLACE INTO questions
        (question_id, chapter, knowledge_point, question_text, options, correct_answer, difficulty, tags)
        VALUES (:question_id, :chapter, :knowledge_point, :question_text, :options, :correct_answer, :difficulty, :tags)
        """, r)

def insert_knowledge_points(conn, rows):
    c = conn.cursor()
    for r in rows:
        c.execute("""
        INSERT OR REPLACE INTO knowledge_points
        (kp_id, name, chapter, parent, children, description, related_kp)
        VALUES (:kp_id, :name, :chapter, :parent, :children, :description, :related_kp)
        """, r)

def insert_errors(conn, rows):
    c = conn.cursor()
    for r in rows:
        c.execute("""
        INSERT OR REPLACE INTO errors
        (error_id, description, strategy, related_kp)
        VALUES (:error_id, :description, :strategy, :related_kp)
        """, r)

def insert_diagnosis_rules(conn, rows):
    c = conn.cursor()
    for r in rows:
        c.execute("""
        INSERT OR REPLACE INTO diagnosis_rules
        (rule_id, criteria, analysis, suggestion)
        VALUES (:rule_id, :criteria, :analysis, :suggestion)
        """, r)

def insert_extensions(conn, rows):
    c = conn.cursor()
    for r in rows:
        c.execute("""
        INSERT OR REPLACE INTO extensions
        (kp_id, next_steps, reading, practice)
        VALUES (:kp_id, :next_steps, :reading, :practice)
        """, r)

# ── 主流程 ────────────────────────────────────────────────────────────────────
def main():
    ensure_tables()
    conn = get_conn()

    for ch_idx, chapter in enumerate(CHAPTERS, 1):
        print(f"\n{'='*60}")
        print(f"[{ch_idx}/{len(CHAPTERS)}] 正在处理章节: {chapter}")

        print("  → 生成 questions ...")
        questions = gen_questions(chapter, ch_idx)
        insert_questions(conn, questions)
        conn.commit()
        print(f"     ✓ {len(questions)} 道题目")

        print("  → 生成 knowledge_points ...")
        kps = gen_knowledge_points(chapter, ch_idx)
        insert_knowledge_points(conn, kps)
        conn.commit()
        kp_ids = [k["kp_id"] for k in kps]
        print(f"     ✓ {len(kps)} 个知识点")

        print("  → 生成 errors ...")
        errors = gen_errors(chapter, ch_idx)
        insert_errors(conn, errors)
        conn.commit()
        print(f"     ✓ {len(errors)} 条错误类型")

        print("  → 生成 diagnosis_rules ...")
        rules = gen_diagnosis_rules(chapter, ch_idx)
        insert_diagnosis_rules(conn, rules)
        conn.commit()
        print(f"     ✓ {len(rules)} 条诊断规则")

        print("  → 生成 extensions ...")
        exts = gen_extensions(chapter, ch_idx, kp_ids)
        insert_extensions(conn, exts)
        conn.commit()
        print(f"     ✓ {len(exts)} 条拓展资源")

        time.sleep(1)  # 避免触发速率限制

    conn.close()
    print(f"\n{'='*60}")
    print(f"✅ 全部 {len(CHAPTERS)} 章节知识图谱已写入: {DB_PATH}")

if __name__ == "__main__":
    main()
