"""统计分析与导出。"""
from __future__ import annotations

import csv
import io
from datetime import datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.enums import ACTIVE_STATUSES, OrderStatus, Role, WorkStatus
from app.infrastructure.cache import get_cache
from app.models.notification import Notification
from app.models.order import Complaint, RepairOrder
from app.models.user import RepairStaff, User
from app.repositories.order import OrderRepository
from app.repositories.misc import AuditLogRepository
from app.repositories.user import StaffRepository
from app.schemas.order import OrderListItem
from app.services import operation_service, order_service

CACHE_PREFIX = "stats:dashboard"


def _growth(current: float, previous: float) -> float:
    if previous <= 0:
        return 0.0
    return round((current - previous) / previous * 100, 1)


def dashboard(db: Session) -> dict:
    cache = get_cache()
    cached = cache.get_json(CACHE_PREFIX)
    if cached:
        return cached

    repo = OrderRepository(db)
    today = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    since_30 = today - timedelta(days=30)
    prev_start = today - timedelta(days=60)

    total = repo.count_all()
    prev_total = repo.count_all(until=since_30)
    pending_review = repo.count_status([OrderStatus.PENDING_REVIEW.value])
    prev_pending = repo.count_status([OrderStatus.PENDING_REVIEW.value], until=since_30)
    processing = repo.count_status([s.value for s in ACTIVE_STATUSES])
    prev_processing = repo.count_status([s.value for s in ACTIVE_STATUSES], until=since_30)
    avg_hours = repo.avg_finish_hours(since=since_30)

    summary = {
        "total_orders": total,
        "pending_review": pending_review,
        "processing": processing,
        "avg_hours": avg_hours,
        "total_growth": _growth(total, prev_total),
        "pending_growth": _growth(pending_review, prev_pending),
        "processing_growth": _growth(processing, prev_processing),
        "avg_hours_growth": 0.0,
        "total_users": db.scalar(select(func.count()).select_from(User).where(User.role == Role.STUDENT.value)) or 0,
        "total_staff": db.scalar(select(func.count()).select_from(RepairStaff)) or 0,
        "open_complaints": db.scalar(
            select(func.count()).select_from(Complaint).where(Complaint.status == "open")
        ) or 0,
    }

    start = today - timedelta(days=6)
    created, finished = repo.daily_counts(start, today + timedelta(days=1))
    trend = []
    for offset in range(7):
        day = start + timedelta(days=offset)
        key = day.strftime("%Y-%m-%d")
        trend.append(
            {
                "date": key,
                "label": day.strftime("%m-%d"),
                "new_orders": created.get(key, 0),
                "done_orders": finished.get(key, 0),
            }
        )

    fault_distribution = [
        {"name": name, "value": count} for name, count in repo.fault_distribution(since=since_30)
    ]

    staff_workload = []
    workload_rows = repo.staff_workload(since=since_30)
    workload_map = {sid: (done, active) for sid, done, active in workload_rows}
    for staff in StaffRepository(db).list():
        done, active = workload_map.get(staff.id, (0, 0))
        staff_workload.append(
            {
                "staff_id": staff.id,
                "name": staff.user.real_name,
                "avatar": staff.user.avatar,
                "done": done,
                "active": active,
                "rating": round(staff.rating, 1),
            }
        )
    staff_workload.sort(key=lambda item: item["done"], reverse=True)

    pending = list(
        db.scalars(
            select(RepairOrder)
            .where(RepairOrder.status == OrderStatus.PENDING_REVIEW.value)
            .order_by(RepairOrder.id.desc())
            .limit(5)
        ).all()
    )

    data = {
        "summary": summary,
        "trend": trend,
        "fault_distribution": fault_distribution,
        "staff_workload": staff_workload[:6],
        "pending_orders": order_service.serialize_items(db, pending),
        "pending_operations": operation_service.recent_reminders(db, limit=3),
        "audit_alerts": [
            {
                "id": log.id,
                "title": "审计记录异常",
                "content": f"申请 {log.request_id} 执行结果：{log.operation_result}",
                "created_at": log.created_at.isoformat(),
            }
            for log in AuditLogRepository(db).recent(limit=20)
            if log.operation_result != "success"
        ][:3],
    }
    cache.set_json(CACHE_PREFIX, data, get_settings().cache_ttl_stats)
    return data


def user_summary(db: Session, user: User) -> dict:
    base = select(func.count()).select_from(RepairOrder).where(RepairOrder.user_id == user.id)
    total = db.scalar(base) or 0
    processing = db.scalar(
        base.where(RepairOrder.status.in_([s.value for s in ACTIVE_STATUSES]))
    ) or 0
    pending_confirm = db.scalar(base.where(RepairOrder.status == OrderStatus.PENDING_CONFIRM.value)) or 0
    completed = db.scalar(base.where(RepairOrder.status == OrderStatus.COMPLETED.value)) or 0
    unread = db.scalar(
        select(func.count())
        .select_from(Notification)
        .where(Notification.user_id == user.id, Notification.is_read.is_(False))
    ) or 0
    return {
        "total": total,
        "processing": processing,
        "pending_confirm": pending_confirm,
        "completed": completed,
        "unread_notifications": unread,
    }


def export_orders_csv(db: Session) -> str:
    rows = list(db.scalars(select(RepairOrder).order_by(RepairOrder.id.desc())).all())
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow([
        "工单编号", "报修人", "楼栋", "楼层", "房间", "故障分类", "故障描述",
        "紧急程度", "状态", "维修人员", "提交时间", "完成时间", "评分",
    ])
    for order in rows:
        reporter = db.get(User, order.user_id)
        staff_name = ""
        if order.repair_staff_id:
            staff = db.get(RepairStaff, order.repair_staff_id)
            if staff:
                staff_user = db.get(User, staff.user_id)
                staff_name = staff_user.real_name if staff_user else ""
        writer.writerow([
            order.order_no,
            reporter.real_name if reporter else "",
            order.building,
            order.floor,
            order.room,
            order.fault_category,
            order.fault_description.replace("\n", " "),
            order.urgency,
            OrderStatus(order.status).label if OrderStatus.has(order.status) else order.status,
            staff_name,
            order.submit_time.strftime("%Y-%m-%d %H:%M"),
            order.finish_time.strftime("%Y-%m-%d %H:%M") if order.finish_time else "",
            order.rating or "",
        ])
    return buffer.getvalue()
