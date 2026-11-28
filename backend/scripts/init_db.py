"""一键初始化数据库：建库 → 建表 → 演示数据。

用法：
    python -m scripts.init_db          # 建库建表 + 演示数据
    python -m scripts.init_db --drop   # 先删后建（谨慎）
"""
from __future__ import annotations

import argparse

from sqlalchemy import text

from app.core.config import get_settings
from app.infrastructure.database import create_all, create_database_if_missing, engine
from scripts.seed_data import seed


def main() -> None:
    parser = argparse.ArgumentParser(description="初始化校园设施报修系统数据库")
    parser.add_argument("--drop", action="store_true", help="先删除所有表再重建")
    args = parser.parse_args()

    settings = get_settings()
    print(f"[init] 目标数据库：{settings.db_host}:{settings.db_port}/{settings.db_name}")
    create_database_if_missing()
    if args.drop:
        from app.models import Base

        Base.metadata.drop_all(bind=engine)
        print("[init] 已删除旧表")
    create_all()
    with engine.connect() as conn:
        tables = conn.execute(text("SHOW TABLES")).fetchall()
    print(f"[init] 表结构就绪，共 {len(tables)} 张表")
    seed()


if __name__ == "__main__":
    main()
