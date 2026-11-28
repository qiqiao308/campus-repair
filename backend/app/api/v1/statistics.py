"""统计分析接口。"""
from __future__ import annotations

from datetime import datetime
from urllib.parse import quote

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.api.deps import AdminUser, get_current_user
from app.infrastructure.database import get_db
from app.models.user import User
from app.schemas.statistics import DashboardResponse, UserSummary
from app.services import stats_service

router = APIRouter(prefix="/statistics", tags=["统计"])


@router.get("/dashboard", response_model=DashboardResponse, summary="管理端数据概览")
def dashboard(_: User = AdminUser, db: Session = Depends(get_db)):
    return stats_service.dashboard(db)


@router.get("/my-summary", response_model=UserSummary, summary="客户端个人统计")
def my_summary(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return stats_service.user_summary(db, user)


@router.get("/export", summary="导出工单数据（CSV）")
def export_orders(_: User = AdminUser, db: Session = Depends(get_db)):
    content = "\ufeff" + stats_service.export_orders_csv(db)
    filename = f"repair-orders-{datetime.now().strftime('%Y%m%d%H%M')}.csv"
    headers = {"Content-Disposition": f"attachment; filename*=UTF-8''{quote(filename)}"}
    return StreamingResponse(iter([content]), media_type="text/csv; charset=utf-8", headers=headers)
