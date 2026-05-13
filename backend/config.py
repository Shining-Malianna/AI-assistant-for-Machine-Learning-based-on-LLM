"""
config.py - 全局配置文件
敏感信息（API Key、JWT Secret、数据库路径等）通过环境变量配置。
可复制 .env.example 为 .env 并填入真实值，或直接设置系统环境变量。
"""
import os

# ── 数据库配置 ──────────────────────────────────────────────────────────────
DB_PATH = os.getenv("DB_PATH", "./ml_course.db")
REPORT_BASE_DIR = os.getenv("REPORT_BASE_DIR", "./reports")

# ── DeepSeek API 配置 ────────────────────────────────────────────────────────
DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY", "")
DEEPSEEK_BASE_URL = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com")
DEEPSEEK_MODEL = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")
DEEPSEEK_TIMEOUT = int(os.getenv("DEEPSEEK_TIMEOUT", "300"))
DEEPSEEK_MAX_RETRIES = int(os.getenv("DEEPSEEK_MAX_RETRIES", "3"))
DEEPSEEK_MAX_TOKENS = int(os.getenv("DEEPSEEK_MAX_TOKENS", "8192"))

# ── JWT 配置 ─────────────────────────────────────────────────────────────────
JWT_SECRET = os.getenv("JWT_SECRET", "change-me-in-production")
JWT_EXPIRE_DAYS = int(os.getenv("JWT_EXPIRE_DAYS", "7"))

# ── 服务器配置 ───────────────────────────────────────────────────────────────
PORT = int(os.getenv("PORT", "8070"))
HOST = os.getenv("HOST", "0.0.0.0")
DEBUG = os.getenv("DEBUG", "True").lower() in ("true", "1", "yes")

# ── 前端跨域白名单 ───────────────────────────────────────────────────────────
CORS_ORIGINS = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
]
