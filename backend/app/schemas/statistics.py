"""统计分析模型。"""
from __future__ import annotations

from typing import Optional

from pydantic import BaseModel

from app.schemas.order import OrderListItem


class SummaryCard(BaseModel):
    total_orders: int
    pending_review: int
    processing: int
    avg_hours: float
    total_growth: float = 0.0
    pending_growth: float = 0.0
    processing_growth: float = 0.0
    avg_hours_growth: float = 0.0
    total_users: int = 0
    total_staff: int = 0
    open_complaints: int = 0


class TrendPoint(BaseModel):
    date: str
    label: str
    new_orders: int
    done_orders: int


class FaultSlice(BaseModel):
    name: str
    value: int


class StaffWorkload(BaseModel):
    staff_id: int
    name: str
    avatar: Optional[str] = None
    done: int
    active: int
    rating: float


class DashboardResponse(BaseModel):
    summary: SummaryCard
    trend: list[TrendPoint]
    fault_distribution: list[FaultSlice]
    staff_workload: list[StaffWorkload]
    pending_orders: list[OrderListItem]
    pending_operations: list[dict]
    audit_alerts: list[dict]


class UserSummary(BaseModel):
    """客户端首页统计。"""

    total: int
    processing: int
    pending_confirm: int
    completed: int
    unread_notifications: int = 0
