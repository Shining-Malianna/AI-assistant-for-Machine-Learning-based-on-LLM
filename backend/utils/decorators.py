"""
utils/decorators.py - 路由装饰器
提供三个装饰器：
  @login_required   - 验证 JWT，注入 g.user_id, g.user_type, g.user_name
  @student_required - 在登录验证基础上，限制仅学生可访问
  @teacher_required - 在登录验证基础上，限制仅教师可访问
"""
from functools import wraps
from flask import request, jsonify, g
import jwt as pyjwt
from utils.jwt_helper import decode_token


def login_required(f):
    """验证 JWT Token，将用户信息注入 Flask g 对象"""
    @wraps(f)
    def decorated(*args, **kwargs):
        # 从 Authorization header 提取 Token
        auth_header = request.headers.get("Authorization", "")
        if not auth_header.startswith("Bearer "):
            return jsonify({"success": False, "message": "未提供认证Token"}), 401

        token = auth_header[7:]  # 去掉 "Bearer " 前缀
        try:
            payload = decode_token(token)
            g.user_id = payload["user_id"]
            g.user_type = payload["user_type"]
            g.user_name = payload.get("name", "")
        except pyjwt.ExpiredSignatureError:
            return jsonify({"success": False, "message": "Token已过期，请重新登录"}), 401
        except pyjwt.InvalidTokenError:
            return jsonify({"success": False, "message": "无效的Token"}), 401

        return f(*args, **kwargs)
    return decorated


def student_required(f):
    """验证登录且用户类型为学生"""
    @wraps(f)
    @login_required
    def decorated(*args, **kwargs):
        if g.user_type != "stu":
            return jsonify({"success": False, "message": "权限不足：仅学生可访问"}), 403
        return f(*args, **kwargs)
    return decorated


def teacher_required(f):
    """验证登录且用户类型为教师"""
    @wraps(f)
    @login_required
    def decorated(*args, **kwargs):
        if g.user_type != "teacher":
            return jsonify({"success": False, "message": "权限不足：仅教师可访问"}), 403
        return f(*args, **kwargs)
    return decorated
