"""健康检查。"""
from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.infrastructure.cache import get_cache
from app.infrastructure.database import get_db

router = APIRouter(tags=["健康检查"])


@router.get("/health", summary="存活探针")
def health():
    return {"status": "ok", "version": get_settings().app_version}


@router.get("/ready", summary="就绪探针：数据库与缓存")
def ready(db: Session = Depends(get_db)):
    db_ok = True
    try:
        db.execute(text("SELECT 1"))
    except Exception:
        db_ok = False
    cache = get_cache()
    redis_ok = cache.ping()
    return {
        "status": "ok" if db_ok else "degraded",
        "database": db_ok,
        "redis": redis_ok,
        "cache_backend": "redis" if redis_ok else "memory",
    }
