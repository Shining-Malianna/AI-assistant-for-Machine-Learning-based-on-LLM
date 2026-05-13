# create_db.py
import sqlite3
import json
from fastapi import FastAPI
from fastapi.responses import JSONResponse
import uvicorn
import os

# -------------------------------
# 1️⃣ 创建 SQLite 数据库和表
# -------------------------------
DB_DIR = os.path.expanduser("~/26graduate/DB")
DB_PATH = os.path.join(DB_DIR, "ml_course.db")

def create_tables():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # questions 表
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS questions (
        question_id TEXT PRIMARY KEY,
        chapter TEXT,
        knowledge_point TEXT,
        question_text TEXT,
        options TEXT,
        correct_answer TEXT,
        difficulty TEXT,
        tags TEXT
    )
    """)

    # knowledge_points 表
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS knowledge_points (
        kp_id TEXT PRIMARY KEY,
        name TEXT,
        chapter TEXT,
        parent TEXT,
        children TEXT,
        description TEXT,
        related_kp TEXT
    )
    """)

    # errors 表
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS errors (
        error_id TEXT PRIMARY KEY,
        description TEXT,
        strategy TEXT,
        related_kp TEXT
    )
    """)

    # diagnosis_rules 表
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS diagnosis_rules (
        rule_id TEXT PRIMARY KEY,
        criteria TEXT,
        analysis TEXT,
        suggestion TEXT
    )
    """)

    # extensions 表
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS extensions (
        kp_id TEXT PRIMARY KEY,
        next_steps TEXT,
        reading TEXT,
        practice TEXT
    )
    """)

    # user_answers 表
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS user_answers (
        user_id TEXT,
        question_id TEXT,
        answer TEXT,
        correct INTEGER,
        timestamp TEXT,
        PRIMARY KEY(user_id, question_id)
    )
    """)

    conn.commit()
    conn.close()
    print("✅ 数据库表创建完成")

# -------------------------------
# 2️⃣ 插入示例 JSON 数据
# -------------------------------
def insert_sample_data():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # 示例题目
    question = {
        "question_id": "q1",
        "chapter": "线性回归",
        "knowledge_point": "最小二乘法",
        "question_text": "线性回归目标是什么？",
        "options": json.dumps(["A", "B", "C", "D"]),
        "correct_answer": "B",
        "difficulty": "medium",
        "tags": json.dumps(["regression", "loss_function"])
    }
    cursor.execute("""
    INSERT OR REPLACE INTO questions 
    (question_id, chapter, knowledge_point, question_text, options, correct_answer, difficulty, tags)
    VALUES (:question_id, :chapter, :knowledge_point, :question_text, :options, :correct_answer, :difficulty, :tags)
    """, question)

    # 示例知识点
    kp = {
        "kp_id": "kp1",
        "name": "最小二乘法",
        "chapter": "线性回归",
        "parent": None,
        "children": json.dumps([]),
        "description": "线性回归中用于最小化误差平方和的方法",
        "related_kp": json.dumps(["梯度下降", "正则化"])
    }
    cursor.execute("""
    INSERT OR REPLACE INTO knowledge_points 
    (kp_id, name, chapter, parent, children, description, related_kp)
    VALUES (:kp_id, :name, :chapter, :parent, :children, :description, :related_kp)
    """, kp)

    # 示例错误类型
    error = {
        "error_id": "concept_error",
        "description": "学生对概念理解错误",
        "strategy": "提供通俗解释 + 举例",
        "related_kp": json.dumps(["最小二乘法", "梯度下降"])
    }
    cursor.execute("""
    INSERT OR REPLACE INTO errors
    (error_id, description, strategy, related_kp)
    VALUES (:error_id, :description, :strategy, :related_kp)
    """, error)

    # 示例诊断规则
    rule = {
        "rule_id": "rule1",
        "criteria": "错题数/总题数 >= 0.5",
        "analysis": "知识点薄弱",
        "suggestion": "加强练习 + 重读教材"
    }
    cursor.execute("""
    INSERT OR REPLACE INTO diagnosis_rules
    (rule_id, criteria, analysis, suggestion)
    VALUES (:rule_id, :criteria, :analysis, :suggestion)
    """, rule)

    # 示例拓展学习
    extension = {
        "kp_id": "kp1",
        "next_steps": json.dumps(["kp2", "kp3"]),
        "reading": json.dumps(["机器学习导论第3章", "线性代数基础复习"]),
        "practice": json.dumps(["线性回归习题集"])
    }
    cursor.execute("""
    INSERT OR REPLACE INTO extensions
    (kp_id, next_steps, reading, practice)
    VALUES (:kp_id, :next_steps, :reading, :practice)
    """, extension)

    conn.commit()
    conn.close()
    print("✅ 示例数据插入完成")

# -------------------------------
# 3️⃣ FastAPI 示例接口
# -------------------------------
app = FastAPI(title="ML Course KG API")

@app.get("/question/{question_id}")
def get_question(question_id: str):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM questions WHERE question_id=?", (question_id,))
    row = cursor.fetchone()
    conn.close()
    if row:
        return {
            "question_id": row[0],
            "chapter": row[1],
            "knowledge_point": row[2],
            "question_text": row[3],
            "options": json.loads(row[4]),
            "correct_answer": row[5],
            "difficulty": row[6],
            "tags": json.loads(row[7])
        }
    return JSONResponse(content={"error": "Question not found"}, status_code=404)

@app.get("/knowledge_point/{kp_id}")
def get_knowledge_point(kp_id: str):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM knowledge_points WHERE kp_id=?", (kp_id,))
    row = cursor.fetchone()
    conn.close()
    if row:
        return {
            "kp_id": row[0],
            "name": row[1],
            "chapter": row[2],
            "parent": row[3],
            "children": json.loads(row[4]),
            "description": row[5],
            "related_kp": json.loads(row[6])
        }
    return JSONResponse(content={"error": "Knowledge point not found"}, status_code=404)

# -------------------------------
# 主程序
# -------------------------------
if __name__ == "__main__":
    create_tables()
    insert_sample_data()
    print("🚀 启动 FastAPI 服务: http://127.0.0.1:8000")
    uvicorn.run(app, host="127.0.0.1", port=8000)