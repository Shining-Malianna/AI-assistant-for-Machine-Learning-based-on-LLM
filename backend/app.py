"""
app.py - Flask 应用入口
创建应用实例、配置 CORS、注册蓝图、启动服务
端口：8070
"""
import json
from flask import Flask, jsonify, request
from flask_cors import CORS
from models.db import close_db, get_db
from routes.auth import auth_bp
from routes.student import student_bp
from routes.teacher import teacher_bp
from config import HOST, PORT, DEBUG, CORS_ORIGINS


def create_app() -> Flask:
    """Flask 应用工厂函数"""
    app = Flask(__name__)

    # ── 跨域配置 ────────────────────────────────────────────────────────────
    # 允许前端开发服务器跨域访问 /api/* 接口
    CORS(
        app,
        resources={r"/api/*": {"origins": CORS_ORIGINS}},
        supports_credentials=False,  # JWT 无需 cookie，不需要 credentials
    )

    # ── 注册蓝图 ────────────────────────────────────────────────────────────
    app.register_blueprint(auth_bp, url_prefix="/api/auth")
    app.register_blueprint(student_bp, url_prefix="/api/student")
    app.register_blueprint(teacher_bp, url_prefix="/api/teacher")

    # ── 请求结束后关闭数据库连接 ────────────────────────────────────────────
    app.teardown_appcontext(close_db)

    # ── 健康检查接口 ────────────────────────────────────────────────────────
    @app.route("/api/health", methods=["GET"])
    def health():
        return {"status": "ok", "message": "ML课程管理系统后端运行正常"}

    # ── 知识图谱接口（无需登录，学生/教师共用）──────────────────────────────
    @app.route("/api/knowledge-graph", methods=["GET"])
    def knowledge_graph():
        db = get_db()
        rows = db.execute(
            "SELECT kp_id, name, chapter, parent, children, description, related_kp, detail FROM knowledge_points"
        ).fetchall()

        # 章节颜色映射（固定顺序，最多15章）
        chapter_colors = [
            "#5470c6", "#91cc75", "#fac858", "#ee6666", "#73c0de",
            "#3ba272", "#fc8452", "#9a60b4", "#ea7ccc", "#5470c6",
            "#91cc75", "#fac858", "#ee6666", "#73c0de", "#3ba272",
        ]
        chapters = []
        chapter_index = {}
        for row in rows:
            ch = row["chapter"]
            if ch not in chapter_index:
                chapter_index[ch] = len(chapters)
                chapters.append({"name": ch, "keyword": "chapter"})

        nodes = []
        edges = []
        seen_edges = set()

        for row in rows:
            color = chapter_colors[chapter_index[row["chapter"]] % len(chapter_colors)]
            nodes.append({
                "id": row["kp_id"],
                "name": row["name"],
                "chapter": row["chapter"],
                "description": row["description"] or "",
                "detail": row["detail"] or "",
                "category": chapter_index[row["chapter"]],
                "symbolSize": 30,
                "itemStyle": {"color": color},
            })

            # parent → self 边
            if row["parent"]:
                # 找 parent 节点的 kp_id（按 name 查）
                parent_row = db.execute(
                    "SELECT kp_id FROM knowledge_points WHERE name = ? AND chapter = ?",
                    (row["parent"], row["chapter"])
                ).fetchone()
                if parent_row:
                    eid = f"{parent_row['kp_id']}->{row['kp_id']}"
                    if eid not in seen_edges:
                        seen_edges.add(eid)
                        edges.append({"source": parent_row["kp_id"], "target": row["kp_id"], "type": "parent"})

            # related_kp 边（跨章节关联）
            try:
                related = json.loads(row["related_kp"] or "[]")
            except Exception:
                related = []
            for rel_name in related:
                rel_row = db.execute(
                    "SELECT kp_id FROM knowledge_points WHERE name = ?", (rel_name,)
                ).fetchone()
                if rel_row:
                    eid = tuple(sorted([row["kp_id"], rel_row["kp_id"]]))
                    if eid not in seen_edges:
                        seen_edges.add(eid)
                        edges.append({"source": row["kp_id"], "target": rel_row["kp_id"], "type": "related"})

        return jsonify({
            "success": True,
            "nodes": nodes,
            "edges": edges,
            "categories": chapters,
        })

    # ── 知识点热度 +1（需登录）────────────────────────────────────────────────
    @app.route("/api/knowledge-graph/click", methods=["POST"])
    def kp_click():
        from utils.decorators import login_required
        from flask import g

        # 手动验证 JWT
        auth_header = request.headers.get("Authorization", "")
        if not auth_header.startswith("Bearer "):
            return jsonify({"success": False, "message": "未登录"}), 401
        from utils.jwt_helper import decode_token
        import jwt as pyjwt
        try:
            payload = decode_token(auth_header[7:])
            user_id = payload["user_id"]
        except Exception:
            return jsonify({"success": False, "message": "Token无效"}), 401

        data = request.get_json(silent=True) or {}
        kp_id = str(data.get("kp_id", "")).strip()
        if not kp_id:
            return jsonify({"success": False, "message": "kp_id不能为空"}), 400

        db = get_db()
        db.execute(
            """
            INSERT INTO kp_clicks (kp_id, user_id, clicks)
            VALUES (?, ?, 1)
            ON CONFLICT(kp_id, user_id) DO UPDATE SET clicks = clicks + 1
            """,
            (kp_id, user_id)
        )
        db.commit()
        total = db.execute(
            "SELECT SUM(clicks) FROM kp_clicks WHERE kp_id = ?", (kp_id,)
        ).fetchone()[0] or 0
        return jsonify({"success": True, "total_clicks": total})

    # ── 热力图数据（教师专用）────────────────────────────────────────────────
    @app.route("/api/knowledge-graph/heatmap", methods=["GET"])
    def kp_heatmap():
        auth_header = request.headers.get("Authorization", "")
        if not auth_header.startswith("Bearer "):
            return jsonify({"success": False, "message": "未登录"}), 401
        from utils.jwt_helper import decode_token
        try:
            payload = decode_token(auth_header[7:])
            if payload.get("user_type") != "teacher":
                return jsonify({"success": False, "message": "权限不足"}), 403
        except Exception:
            return jsonify({"success": False, "message": "Token无效"}), 401

        db = get_db()
        # 汇总每个知识点的总点击数，JOIN knowledge_points 获取章节信息
        rows = db.execute(
            """
            SELECT kp.kp_id, kp.name, kp.chapter,
                   COALESCE(SUM(c.clicks), 0) AS total_clicks
            FROM knowledge_points kp
            LEFT JOIN kp_clicks c ON kp.kp_id = c.kp_id
            GROUP BY kp.kp_id
            ORDER BY kp.chapter, total_clicks DESC
            """
        ).fetchall()

        # 按章节聚合
        chapter_map = {}
        kp_list = []
        for r in rows:
            ch = r["chapter"]
            if ch not in chapter_map:
                chapter_map[ch] = {"chapter": ch, "total_clicks": 0, "kp_count": 0}
            chapter_map[ch]["total_clicks"] += r["total_clicks"]
            chapter_map[ch]["kp_count"] += 1
            kp_list.append({
                "kp_id": r["kp_id"],
                "name": r["name"],
                "chapter": ch,
                "clicks": r["total_clicks"],
            })

        chapters = sorted(chapter_map.values(), key=lambda x: x["total_clicks"], reverse=True)
        return jsonify({"success": True, "chapters": chapters, "kp_list": kp_list})

    return app


if __name__ == "__main__":
    app = create_app()
    print(f"[INFO] ML课程管理系统后端启动中...")
    print(f"[INFO] 服务地址: http://{HOST}:{PORT}")
    print(f"[INFO] 健康检查: http://localhost:{PORT}/api/health")
    app.run(host=HOST, port=PORT, debug=DEBUG)
