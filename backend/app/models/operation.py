"""代客操作申请、授权与审计。"""
from __future__ import annotations

from datetime import datetime
from typing import Any, Optional

from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.enums import OperationStatus
from app.models.base import Base, TimestampMixin, now
from app.models.user import User


class OperationRequest(Base, TimestampMixin):
    __tablename__ = "operation_request"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    request_no: Mapped[str] = mapped_column(String(32), unique=True, nullable=False)
    customer_id: Mapped[int] = mapped_column(ForeignKey("user.id"), index=True, nullable=False)
    operator_id: Mapped[int] = mapped_column(ForeignKey("user.id"), index=True, nullable=False)
    operation_type: Mapped[str] = mapped_column(String(32), nullable=False)
    target_id: Mapped[Optional[int]] = mapped_column(Integer)
    operation_params: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    reason: Mapped[str] = mapped_column(String(500), nullable=False)
    status: Mapped[str] = mapped_column(
        String(24), default=OperationStatus.PENDING.value, nullable=False, index=True
    )
    execution_result: Mapped[Optional[str]] = mapped_column(String(500))
    authorized_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    executed_at: Mapped[Optional[datetime]] = mapped_column(DateTime)

    customer: Mapped[User] = relationship(foreign_keys=[customer_id])
    operator: Mapped[User] = relationship(foreign_keys=[operator_id])
    authorization: Mapped[Optional["OperationAuthorization"]] = relationship(
        back_populates="request", uselist=False, cascade="all, delete-orphan"
    )

    @property
    def operation_label(self) -> str:
        from app.core.enums import OperationType

        return OperationType(self.operation_type).label if OperationType.has(self.operation_type) else self.operation_type


class OperationAuthorization(Base):
    __tablename__ = "operation_authorization"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    request_id: Mapped[int] = mapped_column(
        ForeignKey("operation_request.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    customer_id: Mapped[int] = mapped_column(ForeignKey("user.id"), nullable=False)
    authorized: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    scope: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    authorized_at: Mapped[datetime] = mapped_column(DateTime, default=now, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    revoked_at: Mapped[Optional[datetime]] = mapped_column(DateTime)

    request: Mapped[OperationRequest] = relationship(back_populates="authorization")


class OperationAuditLog(Base):
    __tablename__ = "operation_audit_log"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    request_id: Mapped[int] = mapped_column(ForeignKey("operation_request.id", ondelete="CASCADE"), index=True)
    operator_id: Mapped[int] = mapped_column(ForeignKey("user.id"), nullable=False)
    customer_id: Mapped[int] = mapped_column(ForeignKey("user.id"), nullable=False)
    operation_type: Mapped[str] = mapped_column(String(32), nullable=False)
    operation_result: Mapped[str] = mapped_column(String(32), nullable=False)  # success / failed / denied
    before_data: Mapped[Optional[dict[str, Any]]] = mapped_column(JSON)
    after_data: Mapped[Optional[dict[str, Any]]] = mapped_column(JSON)
    detail: Mapped[Optional[str]] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now, nullable=False)

    operator: Mapped[User] = relationship(foreign_keys=[operator_id])
    customer: Mapped[User] = relationship(foreign_keys=[customer_id])
