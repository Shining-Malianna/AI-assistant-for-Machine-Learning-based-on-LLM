#!/usr/bin/env bash
set -euo pipefail

BASE_URL="${BASE_URL:-http://127.0.0.1:8070}"
STU_ID="${STU_ID:-1234567}"
TEA_ID="${TEA_ID:-1234567890}"
PWD="${PWD:-Passw0rd!}"

echo "[1] health"
curl -sS "$BASE_URL/api/health" | sed 's/.*/&\n/'

echo "[2] register student/teacher (may fail if already exists)"
curl -sS -X POST "$BASE_URL/api/auth/register" -H 'Content-Type: application/json' \
  -d "{\"user_id\":\"$STU_ID\",\"name\":\"curl学生\",\"password\":\"$PWD\",\"user_type\":\"stu\"}" | sed 's/.*/&\n/'
curl -sS -X POST "$BASE_URL/api/auth/register" -H 'Content-Type: application/json' \
  -d "{\"user_id\":\"$TEA_ID\",\"name\":\"curl教师\",\"password\":\"$PWD\",\"user_type\":\"teacher\"}" | sed 's/.*/&\n/'

echo "[3] login"
STU_LOGIN=$(curl -sS -X POST "$BASE_URL/api/auth/login" -H 'Content-Type: application/json' \
  -d "{\"user_id\":\"$STU_ID\",\"password\":\"$PWD\"}")
TEA_LOGIN=$(curl -sS -X POST "$BASE_URL/api/auth/login" -H 'Content-Type: application/json' \
  -d "{\"user_id\":\"$TEA_ID\",\"password\":\"$PWD\"}")

STU_TOKEN=$(echo "$STU_LOGIN" | python3 -c 'import sys,json;print(json.load(sys.stdin).get("token",""))')
TEA_TOKEN=$(echo "$TEA_LOGIN" | python3 -c 'import sys,json;print(json.load(sys.stdin).get("token",""))')

echo "[4] authorized"
curl -sS "$BASE_URL/api/student/chapters" -H "Authorization: Bearer $STU_TOKEN" | sed 's/.*/&\n/'
curl -sS "$BASE_URL/api/teacher/questions" -H "Authorization: Bearer $TEA_TOKEN" | sed 's/.*/&\n/'

echo "[5] unauthorized"
curl -sS "$BASE_URL/api/student/chapters" | sed 's/.*/&\n/'
curl -sS "$BASE_URL/api/teacher/questions" -H "Authorization: Bearer $STU_TOKEN" | sed 's/.*/&\n/'

echo "[DONE] curl smoke finished"
