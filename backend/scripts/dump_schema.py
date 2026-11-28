"""导出建表 SQL（scripts/init.sql），便于课程提交与人工建库。

用法：python -m scripts.dump_schema
"""
from __future__ import annotations

from pathlib import Path

from sqlalchemy.dialects import mysql
from sqlalchemy.schema import CreateTable

from app.core.config import get_settings
from app.models import Base

HEADER = """-- ============================================================
-- 校园设施报修系统 数据库初始化脚本（MySQL 8.0）
-- 由 SQLAlchemy 模型自动导出，与后端 create_all 保持一致
-- 用法：mysql -u root -p < init.sql
-- ============================================================

CREATE DATABASE IF NOT EXISTS `{db}` DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE `{db}`;
SET NAMES utf8mb4;
SET FOREIGN_KEY_CHECKS = 0;
"""


def main() -> None:
    settings = get_settings()
    dialect = mysql.dialect()
    lines = [HEADER.format(db=settings.db_name)]

    for table in reversed(Base.metadata.sorted_tables):
        lines.append(f"DROP TABLE IF EXISTS `{table.name}`;")
    lines.append("")

    for table in Base.metadata.sorted_tables:
        ddl = str(CreateTable(table).compile(dialect=dialect)).strip()
        lines.append(f"{ddl};")
        lines.append("")

    lines.append("SET FOREIGN_KEY_CHECKS = 1;")
    lines.append("")
    lines.append("-- 表结构创建完成后，运行 python -m scripts.init_db 写入演示数据。")

    target = Path(__file__).resolve().parent / "init.sql"
    target.write_text("\n".join(lines), encoding="utf-8")
    print(f"[dump_schema] 已生成 {target}（{len(Base.metadata.sorted_tables)} 张表）")


if __name__ == "__main__":
    main()
