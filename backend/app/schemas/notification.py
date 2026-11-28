"""通知与客服会话模型。"""
from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field

from app.schemas.common import ORMModel


class NotificationOut(ORMModel):
    id: int
    type: str
    title: str
    content: str
    order_id: Optional[int] = None
    is_read: bool
    created_at: datetime


class UnreadCount(BaseModel):
    count: int


class SupportSessionCreate(BaseModel):
    subject: str = Field(..., min_length=2, max_length=120)
    message: str = Field(..., min_length=2, max_length=1000)


class SupportMessageCreate(BaseModel):
    content: str = Field(..., min_length=1, max_length=1000)


class SupportMessageOut(ORMModel):
    id: int
    session_id: int
    sender_id: int
    sender_role: str
    sender_name: str = ""
    content: str
    created_at: datetime


class SupportSessionOut(ORMModel):
    id: int
    subject: str
    status: str
    status_label: str = ""
    customer_id: int
    customer_name: str = ""
    support_id: Optional[int] = None
    support_name: Optional[str] = None
    last_message: str = ""
    created_at: datetime
    updated_at: datetime
