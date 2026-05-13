"""
routes/auth.py - 认证路由
提供用户注册、登录、登出接口
"""
from flask import Blueprint, request, jsonify
from services.auth_service import register_user, login_user
from utils.jwt_helper import generate_token
from utils.decorators import login_required

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/register", methods=["POST"])
def register():
    """
    POST /api/auth/register
    注册新用户
    请求体：{user_id, name, password, user_type}
    """
    data = request.get_json(silent=True) or {}
    user_id = str(data.get("user_id", "")).strip()
    name = str(data.get("name", "")).strip()
    password = str(data.get("password", ""))
    user_type = str(data.get("user_type", "")).strip().lower()

    success, message = register_user(user_id, name, password, user_type)

    if success:
        return jsonify({"success": True, "message": message}), 201
    else:
        return jsonify({"success": False, "message": message}), 400


@auth_bp.route("/login", methods=["POST"])
def login():
    """
    POST /api/auth/login
    用户登录，成功返回 JWT Token
    请求体：{user_id, password}
    响应：{success, message, token, user: {user_id, name, user_type}}
    """
    data = request.get_json(silent=True) or {}
    user_id = str(data.get("user_id", "")).strip()
    password = str(data.get("password", ""))

    success, message, user_info = login_user(user_id, password)

    if not success:
        return jsonify({"success": False, "message": message}), 401

    # 生成 JWT Token
    token = generate_token(
        user_info["user_id"],
        user_info["user_type"],
        user_info["name"]
    )

    return jsonify({
        "success": True,
        "message": message,
        "token": token,
        "user": user_info
    }), 200


@auth_bp.route("/logout", methods=["POST"])
@login_required
def logout():
    """
    POST /api/auth/logout
    登出（JWT 无状态，服务端无需操作，前端删除 Token 即可）
    """
    return jsonify({"success": True, "message": "已退出登录"}), 200
