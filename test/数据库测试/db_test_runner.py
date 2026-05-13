#!/usr/bin/env python3
"""
数据库测试脚本（机器学习课程 AI 助教项目）

覆盖项：
1. 数据插入正确性（题目、答案）
2. 外键/逻辑关系正确性（章节 -> 知识点）
3. 大数据量查询性能
4. 错题记录是否正确累计

运行：
  python3 test/数据库测试/db_test_runner.py
可选环境变量：
  DB_PATH=./DB/ml_course.db
  PERF_REPEAT=5
  PERF_THRESHOLD_MS=1200
  PERF_SCALE=5000
"""

from __future__ import annotations

import json
import os
import sqlite3
import sys
import time
from dataclasses import dataclass
from typing import Any

DB_PATH = os.getenv("DB_PATH", os.path.join(os.path.dirname(__file__), "..", "..", "DB", "ml_course.db"))
PERF_REPEAT = int(os.getenv("PERF_REPEAT", "5"))
PERF_THRESHOLD_MS = float(os.getenv("PERF_THRESHOLD_MS", "1200"))
PERF_SCALE = int(os.getenv("PERF_SCALE", "5000"))


@dataclass
class CaseResult:
    name: str
    passed: bool
    detail: str


class DBTester:
    def __init__(self, db_path: str):
        self.db_path = db_path
        self.results: list[CaseResult] = []

    def add_result(self, name: str, passed: bool, detail: str) -> None:
        self.results.append(CaseResult(name, passed, detail))

    def connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def precheck(self) -> bool:
        if not os.path.exists(self.db_path):
            self.add_result("数据库文件存在", False, f"not found: {self.db_path}")
            return False

        required = {"questions", "knowledge_points", "user_answers", "users"}
        with self.connect() as conn:
            rows = conn.execute("SELECT name FROM sqlite_master WHERE type IN ('table','view')").fetchall()
            existing = {r["name"] for r in rows}

        missing = sorted(required - existing)
        ok = len(missing) == 0
        self.add_result("数据库结构完整", ok, f"missing={missing}" if missing else "ok")
        return ok

    def test_insert_correctness(self) -> None:
        """插入题目+答案后读回校验，并在末尾清理。"""
        ts = int(time.time())
        qid = f"q_test_{ts}"
        uid = f"{(ts * 13) % 10_000_000:07d}"  # 学生ID 7位

        question = {
            "question_id": qid,
            "chapter": "线性回归",
            "knowledge_point": "最小二乘法",
            "question_text": "[DB_TEST] 线性回归目标是什么？",
            "options": json.dumps(["最小化损失", "最大化损失", "随机选择", "无目标"], ensure_ascii=False),
            "correct_answer": "A",
            "difficulty": "easy",
            "tags": json.dumps(["db_test", "insert"], ensure_ascii=False),
            "attempt_count": 0,
            "wrong_count": 0,
        }

        cleanup_msgs = []
        with self.connect() as conn:
            try:
                conn.execute("BEGIN")

                # 临时用户（避免 user_answers 脏数据）
                conn.execute(
                    "INSERT INTO users (user_id, name, password, user_type) VALUES (?, ?, ?, ?)",
                    (uid, "DB测试用户", "dummy_hash", "stu"),
                )

                # 插入题目
                conn.execute(
                    """
                    INSERT INTO questions
                    (question_id, chapter, knowledge_point, question_text, options,
                     correct_answer, difficulty, tags, attempt_count, wrong_count)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        question["question_id"],
                        question["chapter"],
                        question["knowledge_point"],
                        question["question_text"],
                        question["options"],
                        question["correct_answer"],
                        question["difficulty"],
                        question["tags"],
                        question["attempt_count"],
                        question["wrong_count"],
                    ),
                )

                qrow = conn.execute(
                    "SELECT * FROM questions WHERE question_id = ?", (qid,)
                ).fetchone()

                question_ok = (
                    qrow is not None
                    and qrow["chapter"] == question["chapter"]
                    and qrow["knowledge_point"] == question["knowledge_point"]
                    and qrow["correct_answer"] == question["correct_answer"]
                    and qrow["difficulty"] == question["difficulty"]
                )
                self.add_result(
                    "数据插入：题目插入正确",
                    question_ok,
                    f"question_id={qid}, found={qrow is not None}",
                )

                # 插入答案
                conn.execute(
                    "INSERT INTO user_answers (user_id, question_id, answer, correct, timestamp) VALUES (?, ?, ?, ?, datetime('now'))",
                    (uid, qid, "A", 1),
                )
                arow = conn.execute(
                    "SELECT user_id, question_id, answer, correct FROM user_answers WHERE user_id = ? AND question_id = ?",
                    (uid, qid),
                ).fetchone()

                answer_ok = (
                    arow is not None
                    and arow["user_id"] == uid
                    and arow["question_id"] == qid
                    and arow["answer"] == "A"
                    and int(arow["correct"]) == 1
                )
                self.add_result(
                    "数据插入：答案插入正确",
                    answer_ok,
                    f"user_id={uid}, question_id={qid}, found={arow is not None}",
                )

            except Exception as e:
                self.add_result("数据插入：题目插入正确", False, f"exception={e}")
                self.add_result("数据插入：答案插入正确", False, f"exception={e}")
            finally:
                # 不污染业务数据
                conn.rollback()
                cleanup_msgs.append("rollback done")

        self.add_result("数据插入测试清理", True, "; ".join(cleanup_msgs))

    def test_logic_relationship(self) -> None:
        """逻辑关系：questions.chapter/knowledge_point 应可映射到 knowledge_points。"""
        with self.connect() as conn:
            # 1) 章节存在性：question.chapter 至少在 knowledge_points.chapter 中出现
            missing_chapter_rows = conn.execute(
                """
                SELECT DISTINCT q.chapter
                FROM questions q
                LEFT JOIN (SELECT DISTINCT chapter FROM knowledge_points) k
                  ON q.chapter = k.chapter
                WHERE k.chapter IS NULL
                """
            ).fetchall()

            # 2) 知识点映射：question.knowledge_point 至少能匹配到 knowledge_points.name
            missing_kp_rows = conn.execute(
                """
                SELECT q.question_id, q.chapter, q.knowledge_point
                FROM questions q
                LEFT JOIN knowledge_points k ON q.knowledge_point = k.name
                WHERE k.name IS NULL
                LIMIT 20
                """
            ).fetchall()

            # 3) 更严格：题目的 chapter 与对应 knowledge_point 的 chapter 应一致
            mismatch_rows = conn.execute(
                """
                SELECT q.question_id, q.chapter AS q_ch, q.knowledge_point, k.chapter AS kp_ch
                FROM questions q
                JOIN knowledge_points k ON q.knowledge_point = k.name
                WHERE q.chapter != k.chapter
                LIMIT 20
                """
            ).fetchall()

        self.add_result(
            "逻辑关系：章节可映射到知识点章节",
            len(missing_chapter_rows) == 0,
            f"missing_chapters={len(missing_chapter_rows)}",
        )
        self.add_result(
            "逻辑关系：题目知识点存在于知识点表",
            len(missing_kp_rows) == 0,
            f"missing_kp_samples={[dict(r) for r in missing_kp_rows[:3]]}",
        )
        self.add_result(
            "逻辑关系：题目章节与知识点章节一致",
            len(mismatch_rows) == 0,
            f"mismatch_samples={[dict(r) for r in mismatch_rows[:3]]}",
        )

    def test_query_performance(self) -> None:
        """大数据量查询性能：用递归 CTE 放大数据规模，测平均耗时。"""
        sql = f"""
        WITH RECURSIVE seq(x) AS (
            SELECT 1
            UNION ALL
            SELECT x + 1 FROM seq WHERE x < {PERF_SCALE}
        )
        SELECT q.chapter, COUNT(*) AS c
        FROM questions q
        JOIN seq ON 1 = 1
        GROUP BY q.chapter
        ORDER BY c DESC
        """

        costs_ms = []
        with self.connect() as conn:
            for _ in range(max(1, PERF_REPEAT)):
                t0 = time.perf_counter()
                _ = conn.execute(sql).fetchall()
                t1 = time.perf_counter()
                costs_ms.append((t1 - t0) * 1000.0)

        avg_ms = sum(costs_ms) / len(costs_ms)
        p95_ms = sorted(costs_ms)[int(len(costs_ms) * 0.95) - 1] if len(costs_ms) > 1 else costs_ms[0]
        passed = avg_ms <= PERF_THRESHOLD_MS

        self.add_result(
            "性能：大数据量查询平均耗时",
            passed,
            f"repeat={len(costs_ms)}, scale={PERF_SCALE}, avg_ms={avg_ms:.2f}, p95_ms={p95_ms:.2f}, threshold_ms={PERF_THRESHOLD_MS}",
        )

    def test_wrong_count_accumulation(self) -> None:
        """
        错题累计正确性：
        - 期望 attempt_count == user_answers 中该题的记录数
        - 期望 wrong_count   == user_answers 中该题 correct=0 的记录数
        """
        with self.connect() as conn:
            inconsistent = conn.execute(
                """
                SELECT q.question_id,
                       q.attempt_count,
                       q.wrong_count,
                       COALESCE(ua.total_rows, 0)  AS ua_total,
                       COALESCE(ua.wrong_rows, 0)  AS ua_wrong
                FROM questions q
                LEFT JOIN (
                    SELECT question_id,
                           COUNT(*) AS total_rows,
                           SUM(CASE WHEN correct = 0 THEN 1 ELSE 0 END) AS wrong_rows
                    FROM user_answers
                    GROUP BY question_id
                ) ua ON q.question_id = ua.question_id
                WHERE q.attempt_count != COALESCE(ua.total_rows, 0)
                   OR q.wrong_count   != COALESCE(ua.wrong_rows, 0)
                ORDER BY q.question_id
                LIMIT 20
                """
            ).fetchall()

            impossible = conn.execute(
                """
                SELECT question_id, attempt_count, wrong_count
                FROM questions
                WHERE wrong_count > attempt_count OR wrong_count < 0 OR attempt_count < 0
                LIMIT 20
                """
            ).fetchall()

        pass_acc = len(inconsistent) == 0
        pass_bounds = len(impossible) == 0

        self.add_result(
            "错题累计：统计与 user_answers 一致",
            pass_acc,
            f"inconsistent_count={len(inconsistent)}, samples={[dict(r) for r in inconsistent[:3]]}",
        )
        self.add_result(
            "错题累计：统计边界合法",
            pass_bounds,
            f"invalid_count={len(impossible)}, samples={[dict(r) for r in impossible[:3]]}",
        )

    def run(self) -> int:
        if not self.precheck():
            return 2

        self.test_insert_correctness()
        self.test_logic_relationship()
        self.test_query_performance()
        self.test_wrong_count_accumulation()

        passed = sum(1 for r in self.results if r.passed)
        total = len(self.results)

        print("\n===== 数据库测试报告 =====")
        for idx, r in enumerate(self.results, start=1):
            state = "PASS" if r.passed else "FAIL"
            print(f"{idx}. [{state}] {r.name}")
            print(f"   -> {r.detail}")

        print(f"\nSummary: {passed}/{total} 通过")
        return 0 if passed == total else 1


def main() -> int:
    print(f"[INFO] DB_PATH={DB_PATH}")
    print(f"[INFO] PERF_REPEAT={PERF_REPEAT}, PERF_SCALE={PERF_SCALE}, PERF_THRESHOLD_MS={PERF_THRESHOLD_MS}")

    tester = DBTester(DB_PATH)
    rc = tester.run()
    if rc == 2:
        print("[ERROR] 前置检查失败，请确认数据库文件路径和表结构")
    return rc


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\n[INFO] 用户中断")
        sys.exit(130)
