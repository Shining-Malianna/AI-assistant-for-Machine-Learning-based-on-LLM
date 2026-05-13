#!/usr/bin/env python3
"""
系统响应性能测试脚本

目标：
1) 测试公共接口响应时间（/api/health）
2) 测试鉴权接口响应时间（/api/student/chapters）

运行：
  python3 test/性能测试/response_performance_test.py

可选环境变量：
  BASE_URL=http://127.0.0.1:8070
  REPEAT=50
  WARMUP=5
  TIMEOUT=8
"""

from __future__ import annotations

import json
import os
import statistics
import sys
import time
import urllib.error
import urllib.request

BASE_URL = os.getenv("BASE_URL", "http://127.0.0.1:8070").rstrip("/")
REPEAT = int(os.getenv("REPEAT", "50"))
WARMUP = int(os.getenv("WARMUP", "5"))
TIMEOUT = float(os.getenv("TIMEOUT", "8"))


def req(method: str, path: str, payload: dict | None = None, token: str | None = None) -> tuple[int, str, float]:
    url = f"{BASE_URL}{path}"
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    body = None
    if payload is not None:
        body = json.dumps(payload).encode("utf-8")

    request = urllib.request.Request(url, data=body, headers=headers, method=method)
    t0 = time.perf_counter()
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT) as resp:
            content = resp.read().decode("utf-8", errors="replace")
            cost_ms = (time.perf_counter() - t0) * 1000
            return resp.getcode(), content, cost_ms
    except urllib.error.HTTPError as e:
        content = e.read().decode("utf-8", errors="replace")
        cost_ms = (time.perf_counter() - t0) * 1000
        return e.code, content, cost_ms
    except urllib.error.URLError as e:
        cost_ms = (time.perf_counter() - t0) * 1000
        return 0, f"connect_error: {e.reason}", cost_ms


def percentile(sorted_values: list[float], p: float) -> float:
    if not sorted_values:
        return 0.0
    idx = int((len(sorted_values) - 1) * p)
    return sorted_values[idx]


def summarize(case: str, codes: list[int], costs: list[float]) -> None:
    ok = sum(1 for c in codes if 200 <= c < 300)
    total = len(codes)
    sr = (ok / total * 100.0) if total else 0.0
    s = sorted(costs)
    avg = statistics.mean(costs) if costs else 0.0
    med = statistics.median(costs) if costs else 0.0
    p90 = percentile(s, 0.90)
    p95 = percentile(s, 0.95)
    p99 = percentile(s, 0.99)
    print(f"\n[{case}]")
    print(f"requests={total}, success={ok}, success_rate={sr:.2f}%")
    print(f"avg={avg:.2f} ms, median={med:.2f} ms, p90={p90:.2f} ms, p95={p95:.2f} ms, p99={p99:.2f} ms")


def ensure_backend() -> bool:
    code, body, _ = req("GET", "/api/health")
    return code == 200 and '"status"' in body


def register_and_login_student() -> str | None:
    now = int(time.time())
    sid = f"{now % 10_000_000:07d}"
    pwd = "Passw0rd!"

    code, _, _ = req(
        "POST",
        "/api/auth/register",
        payload={
            "user_id": sid,
            "name": "性能测试学生",
            "password": pwd,
            "user_type": "stu",
        },
    )
    if code not in (200, 201):
        return None

    code, body, _ = req("POST", "/api/auth/login", payload={"user_id": sid, "password": pwd})
    if code != 200:
        return None
    try:
        data = json.loads(body)
        return data.get("token")
    except Exception:
        return None


def run_case(path: str, token: str | None) -> tuple[list[int], list[float]]:
    for _ in range(max(0, WARMUP)):
        req("GET", path, token=token)

    codes: list[int] = []
    costs: list[float] = []
    for _ in range(max(1, REPEAT)):
        code, _, cost = req("GET", path, token=token)
        codes.append(code)
        costs.append(cost)
    return codes, costs


def main() -> int:
    print(f"[INFO] BASE_URL={BASE_URL}, REPEAT={REPEAT}, WARMUP={WARMUP}, TIMEOUT={TIMEOUT}")

    if not ensure_backend():
        print("[ERROR] 后端不可达，请先启动 backend/app.py")
        return 2

    public_codes, public_costs = run_case("/api/health", token=None)
    summarize("公共接口 /api/health", public_codes, public_costs)

    token = register_and_login_student()
    if not token:
        print("\n[WARN] 学生登录准备失败，跳过鉴权接口性能测试")
        return 1

    auth_codes, auth_costs = run_case("/api/student/chapters", token=token)
    summarize("鉴权接口 /api/student/chapters", auth_codes, auth_costs)

    ok = all(200 <= c < 300 for c in public_codes) and all(200 <= c < 300 for c in auth_codes)
    print("\nSummary:", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
