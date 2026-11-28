"""v1 路由汇总。"""
from fastapi import APIRouter

from app.api.v1 import (
    agent,
    auth,
    facilities,
    files,
    health,
    meta,
    notifications,
    operations,
    repair_orders,
    staff,
    statistics,
    support,
    users,
)

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(meta.router)
api_router.include_router(auth.router)
api_router.include_router(users.router)
api_router.include_router(staff.router)
api_router.include_router(facilities.router)
api_router.include_router(repair_orders.router)
api_router.include_router(agent.router)
api_router.include_router(operations.router)
api_router.include_router(support.router)
api_router.include_router(notifications.router)
api_router.include_router(statistics.router)
api_router.include_router(files.router)
