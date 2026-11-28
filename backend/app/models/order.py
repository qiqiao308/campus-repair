"""报修工单、维修记录、流转日志、评价与投诉。"""
from __future__ import annotations

from datetime import datetime
from typing import Any, Optional

from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.enums import OrderStatus, Urgency
from app.models.base import Base, TimestampMixin, now
from app.models.facility import Facility
from app.models.user import RepairStaff, User


class RepairOrder(Base, TimestampMixin):
    __tablename__ = "repair_order"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    order_no: Mapped[str] = mapped_column(String(32), unique=True, nullable=False)
    user_id: Mapped[int] = mapped_column(ForeignKey("user.id"), nullable=False, index=True)
    facility_id: Mapped[Optional[int]] = mapped_column(ForeignKey("facility.id"))
    # 报修位置快照：设施信息变更后历史工单仍保留当时的报修位置
    building: Mapped[str] = mapped_column(String(64), nullable=False)
    floor: Mapped[str] = mapped_column(String(16), default="1", nullable=False)
    room: Mapped[str] = mapped_column(String(64), default="", nullable=False)
    fault_category: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    fault_description: Mapped[str] = mapped_column(Text, nullable=False)
    urgency: Mapped[str] = mapped_column(String(16), default=Urgency.NORMAL.value, nullable=False)
    images: Mapped[list[Any]] = mapped_column(JSON, default=list, nullable=False)
    repair_staff_id: Mapped[Optional[int]] = mapped_column(ForeignKey("repair_staff.id"), index=True)
    status: Mapped[str] = mapped_column(
        String(24), default=OrderStatus.PENDING_REVIEW.value, nullable=False, index=True
    )
    source: Mapped[str] = mapped_column(String(16), default="web", nullable=False)  # web / agent / support
    appointment_time: Mapped[Optional[datetime]] = mapped_column(DateTime)
    submit_time: Mapped[datetime] = mapped_column(DateTime, default=now, nullable=False)
    dispatch_time: Mapped[Optional[datetime]] = mapped_column(DateTime)
    accept_time: Mapped[Optional[datetime]] = mapped_column(DateTime)
    finish_time: Mapped[Optional[datetime]] = mapped_column(DateTime)
    rating: Mapped[Optional[int]] = mapped_column(Integer)
    reject_reason: Mapped[Optional[str]] = mapped_column(String(255))
    cancel_reason: Mapped[Optional[str]] = mapped_column(String(255))
    reopen_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    user: Mapped[User] = relationship(foreign_keys=[user_id])
    facility: Mapped[Optional[Facility]] = relationship()
    staff: Mapped[Optional[RepairStaff]] = relationship(foreign_keys=[repair_staff_id])


class RepairRecord(Base):
    __tablename__ = "repair_record"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("repair_order.id", ondelete="CASCADE"), index=True)
    staff_id: Mapped[Optional[int]] = mapped_column(ForeignKey("repair_staff.id"))
    record_type: Mapped[str] = mapped_column(String(16), default="progress", nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    images: Mapped[list[Any]] = mapped_column(JSON, default=list, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now, nullable=False)

    staff: Mapped[Optional[RepairStaff]] = relationship()


class RepairOrderLog(Base):
    __tablename__ = "repair_order_log"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("repair_order.id", ondelete="CASCADE"), index=True)
    operator_id: Mapped[Optional[int]] = mapped_column(ForeignKey("user.id"))
    operator_name: Mapped[str] = mapped_column(String(32), default="系统", nullable=False)
    action: Mapped[str] = mapped_column(String(32), nullable=False)
    from_status: Mapped[Optional[str]] = mapped_column(String(24))
    to_status: Mapped[Optional[str]] = mapped_column(String(24))
    remark: Mapped[Optional[str]] = mapped_column(String(500))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now, nullable=False)


class RepairEvaluation(Base):
    __tablename__ = "repair_evaluation"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("repair_order.id", ondelete="CASCADE"), unique=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("user.id"))
    staff_id: Mapped[Optional[int]] = mapped_column(ForeignKey("repair_staff.id"))
    rating: Mapped[int] = mapped_column(Integer, nullable=False)
    tags: Mapped[list[Any]] = mapped_column(JSON, default=list, nullable=False)
    content: Mapped[Optional[str]] = mapped_column(String(500))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now, nullable=False)


class Complaint(Base, TimestampMixin):
    __tablename__ = "complaint"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("repair_order.id", ondelete="CASCADE"), index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("user.id"))
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(16), default="open", nullable=False)  # open / handled
    handle_result: Mapped[Optional[str]] = mapped_column(String(500))
    handled_by: Mapped[Optional[int]] = mapped_column(ForeignKey("user.id"))
    handled_at: Mapped[Optional[datetime]] = mapped_column(DateTime)

    order: Mapped[RepairOrder] = relationship()
    user: Mapped[User] = relationship(foreign_keys=[user_id])
