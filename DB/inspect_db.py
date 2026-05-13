#!/usr/bin/env python3
"""
inspect_db.py - 输出 ml_course.db 的数据库结构
"""
import sqlite3
import json
import os

DB_PATH = os.getenv("DB_PATH", os.path.join(os.path.dirname(__file__), "ml_course.db"))


def inspect_database():
    """检查并输出数据库结构"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # 获取所有表名
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")
    tables = cursor.fetchall()

    print("=" * 80)
    print(f"数据库: {DB_PATH}")
    print("=" * 80)
    print()

    for (table_name,) in tables:
        print(f"\n📋 表: {table_name}")
        print("-" * 80)

        # 获取表的字段信息
        cursor.execute(f"PRAGMA table_info({table_name})")
        columns = cursor.fetchall()

        # 获取表的行数
        cursor.execute(f"SELECT COUNT(*) FROM {table_name}")
        row_count = cursor.fetchone()[0]

        print(f"行数: {row_count}")
        print()
        print("字段信息:")
        print(f"{'字段名':<20} {'类型':<15} {'非空':<8} {'默认值':<15} {'主键':<8}")
        print("-" * 80)

        for col_id, col_name, col_type, not_null, default_val, pk in columns:
            not_null_str = "✓" if not_null else ""
            pk_str = "✓" if pk else ""
            default_str = str(default_val) if default_val else ""
            print(f"{col_name:<20} {col_type:<15} {not_null_str:<8} {default_str:<15} {pk_str:<8}")

        # 获取主键和索引信息
        cursor.execute(f"PRAGMA index_list({table_name})")
        indexes = cursor.fetchall()

        if indexes:
            print()
            print("索引:")
            for idx_seq, idx_name, unique, origin, partial in indexes:
                unique_str = "UNIQUE" if unique else "非唯一"
                print(f"  - {idx_name} ({unique_str})")

        print()

    # 获取所有视图
    cursor.execute("SELECT name FROM sqlite_master WHERE type='view' ORDER BY name")
    views = cursor.fetchall()

    if views:
        print("\n" + "=" * 80)
        print("📊 视图列表")
        print("=" * 80)
        for (view_name,) in views:
            print(f"  - {view_name}")
            cursor.execute(f"SELECT sql FROM sqlite_master WHERE type='view' AND name=?", (view_name,))
            sql = cursor.fetchone()[0]
            print(f"    SQL: {sql[:100]}...")
            print()

    conn.close()

    print("=" * 80)
    print("✓ 数据库结构检查完成")
    print("=" * 80)


if __name__ == "__main__":
    inspect_database()
