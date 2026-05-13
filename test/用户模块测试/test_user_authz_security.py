#!/usr/bin/env python3
"""
用户模块安全与权限隔离测试脚本

覆盖项：
1. 权限隔离测试（核心）
   - 学生访问教师接口 -> 403
   - 教师访问学生接口 -> 记录系统行为（403 或 200）
   - 未登录访问受保护接口 -> 401
2. 安全性测试（基础）
   - SQL 注入（' OR 1=1 --）
   - Token 篡改（JWT 签名校验）

运行：
  python3 test/用户模块测试/test_user_authz_security.py
可选环境变量：
  BASE_URL=http://127.0.0.1:8070
"""

from __future__ import annotations

import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

BASE_URL = os.getenv("BASE_URL", "http://127.0.0.1:8070").rstrip("/")
TIMEOUT = 10


class TestResult:
    def __init__(self, name: str, passed: bool, detail: str):
        self.name = name
        self.passed = passed
        self.detail = detail


def request_json(
    method: str,
    path: str,
    payload: dict[str, Any] | None = None,
    token: str | None = None,
    query: dict[str, str] | None = None,
) -> tuple[int, dict[str, Any] | str | None]:
    url = f"{BASE_URL}{path}"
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


def fail_fast_if_backend_unreachable() -> None:
    code, _ = request_json("GET", "/api/health")
    if code != 200:
        print(f"[ERROR] 后端不可用：{BASE_URL}/api/health 返回 {code}")
        print("请先启动后端：cd backend && python3 app.py")
        sys.exit(2)


def make_test_ids() -> tuple[str, str, str]:
    # 学生ID必须7位，教师ID必须10位
    now = int(time.time())
    student_id = f"{now % 10_000_000:07d}"
    teacher_id = f"{(now * 37) % 10_000_000_000:010d}"
    password = "Passw0rd!"
    return student_id, teacher_id, password


def register_and_login(user_id: str, name: str, password: str, user_type: str) -> str:
    reg_code, reg_data = request_json(
        "POST",
        "/api/auth/register",
        payload={
            "user_id": user_id,
            "name": name,
            "password": password,
            "user_type": user_type,
        },
    )

    if reg_code not in (200, 201):
        raise RuntimeError(f"注册失败 user_id={user_id}, code={reg_code}, data={reg_data}")

    login_code, login_data = request_json(
        "POST",
        "/api/auth/login",
        payload={"user_id": user_id, "password": password},
    )

    if login_code != 200 or not isinstance(login_data, dict) or not login_data.get("token"):
        raise RuntimeError(f"登录失败 user_id={user_id}, code={login_code}, data={login_data}")

    return str(login_data["token"])


def tamper_jwt(token: str) -> str:
    # 简单篡改：替换最后一个字符，破坏签名
    if not token:
        return token
    last = token[-1]
    replacement = "a" if last != "a" else "b"
    return token[:-1] + replacement


def main() -> int:
    print(f"[INFO] BASE_URL = {BASE_URL}")
    fail_fast_if_backend_unreachable()

    student_id, teacher_id, password = make_test_ids()
    print(f"[INFO] 生成测试账号: 学生={student_id}, 教师={teacher_id}")

    try:
        student_token = register_and_login(student_id, "安全测试学生", password, "stu")
        teacher_token = register_and_login(teacher_id, "安全测试教师", password, "teacher")
    except Exception as e:
        print(f"[ERROR] 初始化测试账号失败: {e}")
        return 2

    results: list[TestResult] = []

    # 1) 学生访问教师接口 -> 403
    code, data = request_json("GET", "/api/teacher/questions", token=student_token)
    passed = code == 403
    results.append(
        TestResult(
            "权限隔离: 学生访问教师接口",
            passed,
            f"status={code}, success={data.get('success') if isinstance(data, dict) else data}",
        )
    )

    # 2) 教师访问学生接口 -> 记录系统行为（403 或 200）
    code, data = request_json("GET", "/api/student/chapters", token=teacher_token)
    passed = code in (200, 403)
    behavior = "允许访问" if code == 200 else "拒绝访问"
    results.append(
        TestResult(
            "权限隔离: 教师访问学生接口",
            passed,
            f"status={code} ({behavior}), message={data.get('message') if isinstance(data, dict) else data}",
        )
    )

    # 3) 未登录访问受保护接口 -> 401
    code1, data1 = request_json("GET", "/api/student/chapters")
    code2, data2 = request_json("GET", "/api/teacher/questions")
    passed = (code1 == 401 and code2 == 401)
    results.append(
        TestResult(
            "未登录拦截: 学生/教师受保护接口",
            passed,
            f"student_status={code1}, teacher_status={code2}, student_msg={data1.get('message') if isinstance(data1, dict) else data1}, teacher_msg={data2.get('message') if isinstance(data2, dict) else data2}",
        )
    )

    # 4) SQL 注入测试（登录接口）
    inj = "' OR 1=1 --"
    code, data = request_json(
        "POST",
        "/api/auth/login",
        payload={"user_id": inj, "password": "whatever123"},
    )
    injection_blocked = code in (400, 401) and not (
        isinstance(data, dict) and data.get("success") is True and data.get("token")
    )
    results.append(
        TestResult(
            "安全: SQL注入(登录)",
            injection_blocked,
            f"status={code}, response={data}",
        )
    )

    # 补充：SQL 注入字符串作为查询参数，不应触发 500
    code, data = request_json(
        "GET",
        "/api/teacher/questions",
        token=teacher_token,
        query={"keyword": inj},
    )
    passed = code == 200 and isinstance(data, dict) and data.get("success") is True
    results.append(
        TestResult(
            "安全: SQL注入(查询参数)",
            passed,
            f"status={code}, count={data.get('count') if isinstance(data, dict) else 'N/A'}",
        )
    )

    # 5) Token 篡改测试
    bad_token = tamper_jwt(student_token)
    code, data = request_json("GET", "/api/student/chapters", token=bad_token)
    passed = code == 401
    results.append(
        TestResult(
            "安全: Token篡改(JWT签名校验)",
            passed,
            f"status={code}, message={data.get('message') if isinstance(data, dict) else data}",
        )
    )

    # 输出结果
    print("\n===== 测试结果 =====")
    pass_count = 0
    for i, r in enumerate(results, start=1):
        status = "PASS" if r.passed else "FAIL"
        if r.passed:
            pass_count += 1
        print(f"{i}. [{status}] {r.name}")
        print(f"   -> {r.detail}")

    total = len(results)
    print(f"\nSummary: {pass_count}/{total} 通过")

    return 0 if pass_count == total else 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\n[INFO] 用户中断")
        sys.exit(130)
