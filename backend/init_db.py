"""
init_db.py - 数据库初始化/修复脚本
修复 questions_teacher 视图的 BUG（旧视图引用了不存在的 id 列）
首次部署前必须单独运行一次: python init_db.py
"""
import sqlite3
import sys
import os

DB_PATH = os.getenv("DB_PATH", os.path.join(os.path.dirname(__file__), "..", "DB", "ml_course.db"))

# 修复 questions_teacher 视图的 SQL
# 问题：旧视图使用了不存在的 `id` 列名（应为 `question_id`），且缺少多个字段
FIX_TEACHER_VIEW = """
DROP VIEW IF EXISTS questions_teacher;
CREATE VIEW questions_teacher AS
SELECT
    question_id,
    chapter,
    knowledge_point,
    question_text,
    options,
    correct_answer,
    difficulty,
    tags,
    attempt_count,
    wrong_count
FROM questions;
"""

def main():
    if not os.path.exists(DB_PATH):
        print(f"[ERROR] 数据库文件不存在: {DB_PATH}")
        sys.exit(1)

    conn = sqlite3.connect(DB_PATH)
    try:
        # 执行修复脚本
        conn.executescript(FIX_TEACHER_VIEW)
        conn.commit()
        print("[OK] questions_teacher 视图修复完成")

        # 验证修复结果
        cur = conn.execute(
            "SELECT question_id, chapter, attempt_count, wrong_count "
            "FROM questions_teacher LIMIT 3"
        )
        rows = cur.fetchall()
        if rows:
            print(f"[OK] 视图验证通过，示例数据:")
            for row in rows:
                print(f"  question_id={row[0]}, chapter={row[1]}, "
                      f"attempt_count={row[2]}, wrong_count={row[3]}")
        else:
            print("[WARN] 视图创建成功但无数据（数据库可能为空）")

        # 统计各表数据量
        tables = ["questions", "knowledge_points", "errors",
                  "diagnosis_rules", "extensions", "user_answers", "users"]
        print("\n[INFO] 数据库各表记录数:")
        for table in tables:
            try:
                count = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
                print(f"  {table}: {count} 条")
            except Exception as e:
                print(f"  {table}: 查询失败 - {e}")

    except Exception as e:
        print(f"[ERROR] 初始化失败: {e}")
        sys.exit(1)
    finally:
        conn.close()

    print("\n[OK] 数据库初始化完成，可以启动后端服务")

if __name__ == "__main__":
    main()
