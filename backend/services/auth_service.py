"""
services/auth_service.py - 用户认证服务
处理用户注册、登录逻辑，密码使用 werkzeug 安全哈希存储
"""
from werkzeug.security import generate_password_hash, check_password_hash
from models.db import get_db


def register_user(user_id: str, name: str, password: str,
                  user_type: str) -> tuple[bool, str]:
    """
    注册新用户
    Args:
        user_id: 用户ID（学生7位，教师10位，由数据库CHECK约束强制）
        name: 用户名（1-20字符）
        password: 明文密码（8-16字符）
        user_type: 'stu' 或 'teacher'
    Returns:
        (success: bool, message: str)
    """
    # 1. 参数校验
    if user_type not in ("stu", "teacher"):
        return False, "用户类型必须为 stu（学生）或 teacher（教师）"

    expected_len = 7 if user_type == "stu" else 10
    if len(user_id) != expected_len:
        return False, f"用户ID长度不符：{'学生' if user_type == 'stu' else '教师'}ID必须为{expected_len}位"

    if not name or len(name) > 20:
        return False, "用户名不能为空且不超过20个字符"

    if not (8 <= len(password) <= 16):
        return False, "密码长度必须为8~16位"

    db = get_db()

    # 2. 检查用户ID是否已存在
    existing = db.execute(
        "SELECT user_id FROM users WHERE user_id = ?", (user_id,)
    ).fetchone()
    if existing:
        return False, "该用户ID已被注册"

    # 3. 密码哈希存储
    hashed_password = generate_password_hash(password)

    # 4. 插入数据库
    try:
        db.execute(
            "INSERT INTO users (user_id, name, password, user_type) VALUES (?, ?, ?, ?)",
            (user_id, name, hashed_password, user_type)
        )
        db.commit()
        return True, "注册成功"
    except Exception as e:
        db.rollback()
        error_msg = str(e)
        if "CHECK constraint failed" in error_msg:
            return False, "用户ID格式不符合系统要求"
        if "UNIQUE constraint failed" in error_msg:
            return False, "该用户ID已被注册"
        return False, f"注册失败：{error_msg}"


def login_user(user_id: str, password: str) -> tuple[bool, str, dict | None]:
    """
    用户登录验证
    Args:
        user_id: 用户ID
        password: 明文密码
    Returns:
        (success: bool, message: str, user_info: dict | None)
        user_info 包含 user_id, name, user_type
    """
    if not user_id or not password:
        return False, "用户ID和密码不能为空", None

    db = get_db()
    row = db.execute(
        "SELECT user_id, name, password, user_type FROM users WHERE user_id = ?",
        (user_id,)
    ).fetchone()

    if row is None:
        return False, "用户不存在", None

    if not check_password_hash(row["password"], password):
        return False, "密码错误", None

    user_info = {
        "user_id": row["user_id"],
        "name": row["name"],
        "user_type": row["user_type"],
    }
    return True, "登录成功", user_info
