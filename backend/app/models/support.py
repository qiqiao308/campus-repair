"""人工客服会话：客户申请协助后由客服接入。"""
from __future__ import annotations

from datetime import datetime
from typing import Optional

from sqlalchemy import DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.enums import SupportSessionStatus
from app.models.base import Base, TimestampMixin, now
from app.models.user import User


class SupportSession(Base, TimestampMixin):
    __tablename__ = "support_session"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    customer_id: Mapped[int] = mapped_column(ForeignKey("user.id"), index=True, nullable=False)
    support_id: Mapped[Optional[int]] = mapped_column(ForeignKey("user.id"), index=True)
    status: Mapped[str] = mapped_column(
        String(16), default=SupportSessionStatus.QUEUED.value, nullable=False, index=True
    )
    subject: Mapped[str] = mapped_column(String(120), nullable=False)
    last_message: Mapped[str] = mapped_column(String(255), default="", nullable=False)

    customer: Mapped[User] = relationship(foreign_keys=[customer_id])
    supporter: Mapped[Optional[User]] = relationship(foreign_keys=[support_id])


class SupportMessage(Base):
    __tablename__ = "support_message"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    session_id: Mapped[int] = mapped_column(
        ForeignKey("support_session.id", ondelete="CASCADE"), index=True, nullable=False
    )
    sender_id: Mapped[int] = mapped_column(ForeignKey("user.id"), nullable=False)
    sender_role: Mapped[str] = mapped_column(String(16), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now, nullable=False)
