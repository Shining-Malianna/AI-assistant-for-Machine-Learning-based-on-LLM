"""
utils/jwt_helper.py - JWT 工具函数
使用 PyJWT 库生成和验证 Token
"""
import jwt
from datetime import datetime, timedelta, timezone
from config import JWT_SECRET, JWT_EXPIRE_DAYS


def generate_token(user_id: str, user_type: str, name: str) -> str:
    """
    生成 JWT Token
    Args:
        user_id: 用户ID
        user_type: 用户类型 ('stu' | 'teacher')
        name: 用户名（存入payload，避免前端重复请求）
    Returns:
        JWT Token 字符串
    """
    payload = {
        "user_id": user_id,
        "user_type": user_type,
        "name": name,
        "exp": datetime.now(timezone.utc) + timedelta(days=JWT_EXPIRE_DAYS),
        "iat": datetime.now(timezone.utc),
    }
    return jwt.encode(payload, JWT_SECRET, algorithm="HS256")


def decode_token(token: str) -> dict:
    """
    解码并验证 JWT Token
    Args:
        token: JWT Token 字符串
    Returns:
        Payload dict，包含 user_id、user_type、name
    Raises:
        jwt.ExpiredSignatureError: Token 已过期
        jwt.InvalidTokenError: Token 无效
    """
    return jwt.decode(token, JWT_SECRET, algorithms=["HS256"])
