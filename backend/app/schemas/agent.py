"""智能客服接口模型。"""
from __future__ import annotations

from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, Field

from app.schemas.common import ORMModel


class ChatRequest(BaseModel):
    session_id: Optional[str] = Field(None, max_length=32)
    message: str = Field(..., min_length=1, max_length=1000)


class RepairDraft(BaseModel):
    facility_id: Optional[int] = None
    facility_name: Optional[str] = None
    building: str = ""
    floor: str = ""
    room: str = ""
    fault_category: str = ""
    fault_description: str = ""
    urgency: str = "normal"
    images: list[str] = Field(default_factory=list)
    suggestion: Optional[str] = None


class ExtractedInfo(BaseModel):
    intent: str = "unknown"
    intent_label: str = ""
    stage: str = "idle"
    completion: int = 0
    missing_fields: list[str] = Field(default_factory=list)
    fault_category: Optional[str] = None
    facility_name: Optional[str] = None
    location: Optional[str] = None
    urgency: Optional[str] = None
    suggestion: Optional[str] = None
    knowledge: list[dict[str, Any]] = Field(default_factory=list)


class ChatResponse(BaseModel):
    session_id: str
    reply: str
    info: ExtractedInfo
    draft: Optional[RepairDraft] = None
    quick_replies: list[str] = Field(default_factory=list)
    order_no: Optional[str] = None
    order_id: Optional[int] = None
    support_session_id: Optional[int] = None


class SessionOut(ORMModel):
    session_id: str
    title: str
    status: int
    last_message: str = ""
    created_at: datetime
    updated_at: datetime


class MessageOut(ORMModel):
    id: int
    role: str
    content: str
    payload: Optional[dict[str, Any]] = None
    created_at: datetime


class RepairConfirmRequest(BaseModel):
    session_id: Optional[str] = None
    draft: RepairDraft
    appointment_time: Optional[datetime] = None


class KnowledgeCreate(BaseModel):
    title: str = Field(..., min_length=2, max_length=120)
    category: str = Field("通用", max_length=50)
    keywords: str = Field("", max_length=255)
    content: str = Field(..., min_length=5, max_length=2000)
