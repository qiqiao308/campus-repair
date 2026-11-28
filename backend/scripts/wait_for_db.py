"""等待 MySQL 就绪（容器启动编排用）。"""
from __future__ import annotations

import sys
import time

import pymysql

from app.core.config import get_settings


def main() -> int:
    settings = get_settings()
    for attempt in range(1, 61):
        try:
            conn = pymysql.connect(
                host=settings.db_host,
                port=settings.db_port,
                user=settings.db_user,
                password=settings.db_password.get_secret_value(),
                connect_timeout=3,
            )
            conn.close()
            print(f"[wait_for_db] MySQL 就绪（第 {attempt} 次尝试）")
            return 0
        except Exception as exc:  # noqa: BLE001 - 启动阶段需要容忍所有连接异常
            print(f"[wait_for_db] 等待 MySQL… {attempt}/60 ({exc})")
            time.sleep(2)
    print("[wait_for_db] MySQL 在 120 秒内未就绪", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
