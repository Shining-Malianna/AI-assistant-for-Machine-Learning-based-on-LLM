#!/usr/bin/env python3
"""
系统并发处理表现测试脚本

目标：
1) 模拟并发用户请求，评估吞吐、成功率、延迟分位
2) 验证系统在并发场景下是否稳定返回 2xx

运行：
  python3 test/性能测试/concurrency_load_test.py

可选环境变量：
  BASE_URL=http://127.0.0.1:8070
  CONCURRENCY=20
  REQUESTS_PER_WORKER=20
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
from concurrent.futures import ThreadPoolExecutor, as_completed

BASE_URL = os.getenv("BASE_URL", "http://127.0.0.1:8070").rstrip("/")
CONCURRENCY = int(os.getenv("CONCURRENCY", "20"))
REQUESTS_PER_WORKER = int(os.getenv("REQUESTS_PER_WORKER", "20"))
TIMEOUT = float(os.getenv("TIMEOUT", "8"))


def request(path: str, token: str | None) -> tuple[int, float]:
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(f"{BASE_URL}{path}", headers=headers, method="GET")

    t0 = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            _ = resp.read()
            return resp.getcode(), (time.perf_counter() - t0) * 1000
    except urllib.error.HTTPError as e:
        _ = e.read()
        return e.code, (time.perf_counter() - t0) * 1000
    except urllib.error.URLError:
        return 0, (time.perf_counter() - t0) * 1000


def ensure_backend() -> bool:
    code, _ = request("/api/health", token=None)
    return code == 200


def register_and_login_student() -> str | None:
    sid = f"{int(time.time()) % 10_000_000:07d}"
    pwd = "Passw0rd!"

    payload = json.dumps(
        {
            "user_id": sid,
            "name": "并发测试学生",
            "password": pwd,
            "user_type": "stu",
        }
    ).encode("utf-8")

    reg_req = urllib.request.Request(
        f"{BASE_URL}/api/auth/register",
        headers={"Content-Type": "application/json"},
        data=payload,
        method="POST",
    )
    try:
        with urllib.request.urlopen(reg_req, timeout=TIMEOUT):
            pass
    except urllib.error.HTTPError as e:
        if e.code not in (200, 201):
            return None
    except urllib.error.URLError:
        return None

    login_payload = json.dumps({"user_id": sid, "password": pwd}).encode("utf-8")
    login_req = urllib.request.Request(
        f"{BASE_URL}/api/auth/login",
        headers={"Content-Type": "application/json"},
        data=login_payload,
        method="POST",
    )

    try:
        with urllib.request.urlopen(login_req, timeout=TIMEOUT) as resp:
            body = resp.read().decode("utf-8", errors="replace")
            data = json.loads(body)
            return data.get("token")
    except Exception:
        return None


def percentile(sorted_values: list[float], p: float) -> float:
    if not sorted_values:
        return 0.0
    idx = int((len(sorted_values) - 1) * p)
    return sorted_values[idx]


def worker(token: str, n: int) -> list[tuple[int, float]]:
    out: list[tuple[int, float]] = []
    for _ in range(n):
        out.append(request("/api/student/chapters", token=token))
    return out


def main() -> int:
    print(
        f"[INFO] BASE_URL={BASE_URL}, CONCURRENCY={CONCURRENCY}, "
        f"REQUESTS_PER_WORKER={REQUESTS_PER_WORKER}, TIMEOUT={TIMEOUT}"
    )

    if not ensure_backend():
        print("[ERROR] 后端不可达，请先启动 backend/app.py")
        return 2

    token = register_and_login_student()
    if not token:
        print("[ERROR] 无法准备测试账号或登录失败")
        return 2

    total_requests = max(1, CONCURRENCY) * max(1, REQUESTS_PER_WORKER)
    results: list[tuple[int, float]] = []

    t0 = time.perf_counter()
    with ThreadPoolExecutor(max_workers=max(1, CONCURRENCY)) as pool:
        futures = [pool.submit(worker, token, max(1, REQUESTS_PER_WORKER)) for _ in range(max(1, CONCURRENCY))]
        for f in as_completed(futures):
            results.extend(f.result())
    t1 = time.perf_counter()

    wall_s = t1 - t0
    codes = [r[0] for r in results]
    costs = [r[1] for r in results]
    ok = sum(1 for c in codes if 200 <= c < 300)
    err = total_requests - ok
    success_rate = ok / total_requests * 100.0
    rps = total_requests / wall_s if wall_s > 0 else 0.0

    s = sorted(costs)
    avg = statistics.mean(costs) if costs else 0.0
    med = statistics.median(costs) if costs else 0.0
    p90 = percentile(s, 0.90)
    p95 = percentile(s, 0.95)
    p99 = percentile(s, 0.99)

    print("\n[并发测试结果]")
    print(f"total_requests={total_requests}, success={ok}, failed={err}, success_rate={success_rate:.2f}%")
    print(f"wall_time={wall_s:.2f}s, throughput={rps:.2f} req/s")
    print(f"avg={avg:.2f} ms, median={med:.2f} ms, p90={p90:.2f} ms, p95={p95:.2f} ms, p99={p99:.2f} ms")

    passed = success_rate >= 99.0
    print("\nSummary:", "PASS" if passed else "FAIL")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
