#!/usr/bin/env python3
"""
API 接口工程化测试脚本

覆盖维度：
1) 功能正确性
   - 正确请求 -> 200 + JSON结构
   - 错误参数 -> 400
   - 未授权/越权 -> 401/403
2) 数据一致性
   - 提交答案后，user_answers / questions 统计与接口返回一致
   - 查询 history 与数据库记录一致
3) 接口幂等性
   - 重复提交同一题同一答案不产生重复记录，不重复累加统计

运行方式：
  python3 test/API接口测试/api_test_runner.py
可选环境变量：
  BASE_URL=http://127.0.0.1:8070
  DB_PATH=./DB/ml_course.db
"""

from __future__ import annotations

import json
import os
import sqlite3
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from typing import Any

BASE_URL = os.getenv("BASE_URL", "http://127.0.0.1:8070").rstrip("/")
DB_PATH = os.getenv("DB_PATH", os.path.join(os.path.dirname(__file__), "..", "..", "DB", "ml_course.db"))
TIMEOUT = 12


@dataclass
class TestCase:
    name: str
    passed: bool
    detail: str


class ApiTester:
    def __init__(self, base_url: str, db_path: str):
        self.base_url = base_url
        self.db_path = db_path
        self.results: list[TestCase] = []
        self.student_token: str | None = None
        self.teacher_token: str | None = None
        self.student_id: str | None = None
        self.teacher_id: str | None = None
        self.password = "Passw0rd!"

    def add_result(self, name: str, passed: bool, detail: str) -> None:
        self.results.append(TestCase(name=name, passed=passed, detail=detail))

    def request_json(
        self,
        method: str,
        path: str,
        payload: dict[str, Any] | None = None,
        token: str | None = None,
        query: dict[str, str] | None = None,
    ) -> tuple[int, dict[str, Any] | str | None]:
        url = f"{self.base_url}{path}"
        if query:
            url += "?" + urllib.parse.urlencode(query)

        body = None
        headers = {"Content-Type": "application/json"}
        if payload is not None:
            body = json.dumps(payload).encode("utf-8")
        if token:
            headers["Authorization"] = f"Bearer {token}"

        req = urllib.request.Request(url, data=body, headers=headers, method=method)

        try:
            with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
                raw = resp.read().decode("utf-8", errors="replace")
                try:
                    data = json.loads(raw) if raw else None
                except json.JSONDecodeError:
                    data = raw
                return resp.getcode(), data
        except urllib.error.HTTPError as e:
            raw = e.read().decode("utf-8", errors="replace")
            try:
                data = json.loads(raw) if raw else None
            except json.JSONDecodeError:
                data = raw
            return e.code, data
        except urllib.error.URLError as e:
            return 0, {"error": f"connect_error: {e.reason}"}

    def db_connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def backend_ready(self) -> bool:
        code, data = self.request_json("GET", "/api/health")
        ok = code == 200 and isinstance(data, dict) and data.get("status") == "ok"
        self.add_result(
            "健康检查 /api/health",
            ok,
            f"status={code}, body={data}",
        )
        return ok

    def prepare_users(self) -> bool:
        now = int(time.time())
        self.student_id = f"{now % 10_000_000:07d}"
        self.teacher_id = f"{(now * 97) % 10_000_000_000:010d}"

        # 注册学生
        reg_code, reg_data = self.request_json(
            "POST",
            "/api/auth/register",
            payload={
                "user_id": self.student_id,
                "name": "API测试学生",
                "password": self.password,
                "user_type": "stu",
            },
        )
        reg_student_ok = reg_code in (200, 201)
        self.add_result(
            "注册学生账号",
            reg_student_ok,
            f"status={reg_code}, body={reg_data}",
        )
        if not reg_student_ok:
            return False

        # 注册教师
        reg_code, reg_data = self.request_json(
            "POST",
            "/api/auth/register",
            payload={
                "user_id": self.teacher_id,
                "name": "API测试教师",
                "password": self.password,
                "user_type": "teacher",
            },
        )
        reg_teacher_ok = reg_code in (200, 201)
        self.add_result(
            "注册教师账号",
            reg_teacher_ok,
            f"status={reg_code}, body={reg_data}",
        )
        if not reg_teacher_ok:
            return False

        # 登录学生
        code, data = self.request_json(
            "POST",
            "/api/auth/login",
            payload={"user_id": self.student_id, "password": self.password},
        )
        stu_login_ok = code == 200 and isinstance(data, dict) and bool(data.get("token"))
        self.add_result(
            "学生登录",
            stu_login_ok,
            f"status={code}, has_token={bool(data.get('token')) if isinstance(data, dict) else False}",
        )
        if not stu_login_ok:
            return False
        self.student_token = str(data["token"])

        # 登录教师
        code, data = self.request_json(
            "POST",
            "/api/auth/login",
            payload={"user_id": self.teacher_id, "password": self.password},
        )
        teacher_login_ok = code == 200 and isinstance(data, dict) and bool(data.get("token"))
        self.add_result(
            "教师登录",
            teacher_login_ok,
            f"status={code}, has_token={bool(data.get('token')) if isinstance(data, dict) else False}",
        )
        if not teacher_login_ok:
            return False
        self.teacher_token = str(data["token"])
        return True

    def test_functionality_auth(self) -> None:
        # 正确请求 -> 200 + JSON
        code, data = self.request_json("GET", "/api/student/chapters", token=self.student_token)
        ok = (
            code == 200
            and isinstance(data, dict)
            and data.get("success") is True
            and isinstance(data.get("chapters"), list)
            and len(data.get("chapters", [])) > 0
        )
        self.add_result("学生章节查询（正确请求）", ok, f"status={code}, count={len(data.get('chapters', [])) if isinstance(data, dict) else 'N/A'}")

        code, data = self.request_json("GET", "/api/teacher/questions", token=self.teacher_token)
        ok = code == 200 and isinstance(data, dict) and data.get("success") is True and isinstance(data.get("questions"), list)
        self.add_result("教师题库查询（正确请求）", ok, f"status={code}, count={data.get('count') if isinstance(data, dict) else 'N/A'}")

        # 错误参数 -> 400
        code, data = self.request_json("POST", "/api/student/submit", token=self.student_token, payload={"answers": []})
        ok = code == 400
        self.add_result("提交答案错误参数（空answers）", ok, f"status={code}, body={data}")

        code, data = self.request_json("POST", "/api/student/analysis", token=self.student_token, payload={"question_ids": []})
        ok = code == 400
        self.add_result("解析接口错误参数（空question_ids）", ok, f"status={code}, body={data}")

        # 未授权 / 越权
        code, data = self.request_json("GET", "/api/student/chapters")
        ok = code == 401
        self.add_result("未授权访问学生接口", ok, f"status={code}, body={data}")

        code, data = self.request_json("GET", "/api/teacher/questions")
        ok = code == 401
        self.add_result("未授权访问教师接口", ok, f"status={code}, body={data}")

        code, data = self.request_json("GET", "/api/teacher/questions", token=self.student_token)
        ok = code == 403
        self.add_result("越权访问：学生->教师接口", ok, f"status={code}, body={data}")

        code, data = self.request_json("GET", "/api/student/chapters", token=self.teacher_token)
        ok = code in (200, 403)
        self.add_result("越权访问：教师->学生接口（按设计记录）", ok, f"status={code}, body={data}")

    def pick_question(self) -> tuple[str, str]:
        with self.db_connect() as conn:
            row = conn.execute(
                "SELECT question_id, correct_answer FROM questions ORDER BY question_id LIMIT 1"
            ).fetchone()
            if row is None:
                raise RuntimeError("questions 表为空，无法执行数据一致性测试")
            return str(row["question_id"]), str(row["correct_answer"])

    @staticmethod
    def make_wrong_answer(correct_answer: str) -> str:
        candidates = ["A", "B", "C", "D"]
        for c in candidates:
            if c != correct_answer:
                return c
        return "Z"

    def test_consistency_and_idempotency(self) -> None:
        assert self.student_id is not None

        qid, correct = self.pick_question()
        wrong = self.make_wrong_answer(correct)

        with self.db_connect() as conn:
            before_ua = conn.execute(
                "SELECT answer, correct FROM user_answers WHERE user_id=? AND question_id=?",
                (self.student_id, qid),
            ).fetchone()
            before_q = conn.execute(
                "SELECT attempt_count, wrong_count FROM questions WHERE question_id=?",
                (qid,),
            ).fetchone()

            if before_q is None:
                self.add_result("准备数据一致性测试", False, f"question {qid} 不存在")
                return

            before_attempt = int(before_q["attempt_count"])
            before_wrong = int(before_q["wrong_count"])
            before_has_ua = before_ua is not None

        if before_has_ua:
            # 理论上新用户不会发生；保底跳过
            self.add_result(
                "准备数据一致性测试",
                False,
                f"测试账号已存在该题记录 user={self.student_id}, qid={qid}，请重试",
            )
            return

        # 第一次提交（错误答案）
        code, data = self.request_json(
            "POST",
            "/api/student/submit",
            token=self.student_token,
            payload={"answers": [{"question_id": qid, "answer": wrong}]},
        )
        submit_ok = code == 200 and isinstance(data, dict) and data.get("success") is True
        self.add_result("提交答案（首次）", submit_ok, f"status={code}, body={data}")

        with self.db_connect() as conn:
            ua1 = conn.execute(
                "SELECT answer, correct FROM user_answers WHERE user_id=? AND question_id=?",
                (self.student_id, qid),
            ).fetchone()
            q1 = conn.execute(
                "SELECT attempt_count, wrong_count FROM questions WHERE question_id=?",
                (qid,),
            ).fetchone()

        ua_inserted_ok = ua1 is not None and ua1["answer"] == wrong and int(ua1["correct"]) == 0
        q_stats_ok = (
            q1 is not None
            and int(q1["attempt_count"]) == before_attempt + 1
            and int(q1["wrong_count"]) == before_wrong + 1
        )
        self.add_result(
            "数据一致性：首次提交写入 user_answers",
            ua_inserted_ok,
            f"ua={dict(ua1) if ua1 else None}",
        )
        self.add_result(
            "数据一致性：首次提交更新 questions 统计",
            q_stats_ok,
            f"before=({before_attempt},{before_wrong}), after=({q1['attempt_count'] if q1 else None},{q1['wrong_count'] if q1 else None})",
        )

        # history 与 DB 一致
        code, data = self.request_json("GET", "/api/student/history", token=self.student_token)
        history_ok = False
        if code == 200 and isinstance(data, dict) and data.get("success") is True:
            history = data.get("history", [])
            match = [h for h in history if h.get("question_id") == qid]
            if match:
                history_ok = (match[0].get("answer") == wrong) and (match[0].get("correct") is False)
        self.add_result("数据一致性：history 与 DB 记录一致", history_ok, f"status={code}, found_qid={history_ok}")

        # 幂等性：重复提交同一答案
        code, data = self.request_json(
            "POST",
            "/api/student/submit",
            token=self.student_token,
            payload={"answers": [{"question_id": qid, "answer": wrong}]},
        )
        repeat_submit_ok = code == 200 and isinstance(data, dict) and data.get("success") is True
        self.add_result("重复提交（同答案）请求成功", repeat_submit_ok, f"status={code}, body={data}")

        with self.db_connect() as conn:
            ua_count = conn.execute(
                "SELECT COUNT(*) AS c FROM user_answers WHERE user_id=? AND question_id=?",
                (self.student_id, qid),
            ).fetchone()["c"]
            q2 = conn.execute(
                "SELECT attempt_count, wrong_count FROM questions WHERE question_id=?",
                (qid,),
            ).fetchone()

        no_duplicate = int(ua_count) == 1
        stats_idempotent = (
            q2 is not None
            and int(q2["attempt_count"]) == int(q1["attempt_count"])
            and int(q2["wrong_count"]) == int(q1["wrong_count"])
        )
        self.add_result("接口幂等性：user_answers 不重复", no_duplicate, f"user_answers.count={ua_count}")
        self.add_result(
            "接口幂等性：questions 统计不重复累加",
            stats_idempotent,
            f"after_first=({q1['attempt_count'] if q1 else None},{q1['wrong_count'] if q1 else None}), after_repeat=({q2['attempt_count'] if q2 else None},{q2['wrong_count'] if q2 else None})",
        )

    def run(self) -> int:
        if not self.backend_ready():
            return 2

        if not self.prepare_users():
            return 2

        self.test_functionality_auth()
        self.test_consistency_and_idempotency()

        passed = sum(1 for r in self.results if r.passed)
        total = len(self.results)

        print("\n===== API 测试报告 =====")
        for idx, r in enumerate(self.results, start=1):
            status = "PASS" if r.passed else "FAIL"
            print(f"{idx}. [{status}] {r.name}")
            print(f"   -> {r.detail}")

        print(f"\nSummary: {passed}/{total} 通过")
        return 0 if passed == total else 1


def main() -> int:
    print(f"[INFO] BASE_URL={BASE_URL}")
    print(f"[INFO] DB_PATH={DB_PATH}")
    tester = ApiTester(BASE_URL, DB_PATH)
    rc = tester.run()
    if rc == 2:
        print("[ERROR] 前置条件不足：请确认后端服务已启动且数据库路径正确")
    return rc


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\n[INFO] 用户中断")
        sys.exit(130)
