"""工单相关模型。"""
from __future__ import annotations

from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, Field, field_validator

from app.core.enums import FaultCategory, Urgency
from app.schemas.common import ORMModel


class OrderCreate(BaseModel):
    facility_id: Optional[int] = None
    building: str = Field(..., min_length=1, max_length=64)
    floor: str = Field("1", max_length=16)
    room: str = Field("", max_length=64)
    fault_category: str = Field(..., max_length=50)
    fault_description: str = Field(..., min_length=5, max_length=1000)
    urgency: str = Field(Urgency.NORMAL.value)
    images: list[str] = Field(default_factory=list, max_length=6)
    appointment_time: Optional[datetime] = None
    source: str = "web"

    @field_validator("fault_category")
    @classmethod
    def check_category(cls, value: str) -> str:
        if not FaultCategory.has(value):
            raise ValueError("未知的故障分类")
        return value

    @field_validator("urgency")
    @classmethod
    def check_urgency(cls, value: str) -> str:
        if not Urgency.has(value):
            raise ValueError("未知的紧急程度")
        return value


class OrderUpdate(BaseModel):
    fault_category: Optional[str] = None
    fault_description: Optional[str] = Field(None, min_length=5, max_length=1000)
    urgency: Optional[str] = None
    building: Optional[str] = Field(None, max_length=64)
    floor: Optional[str] = Field(None, max_length=16)
    room: Optional[str] = Field(None, max_length=64)
    images: Optional[list[str]] = None
    appointment_time: Optional[datetime] = None


class OrderCancel(BaseModel):
    reason: str = Field(..., min_length=2, max_length=200)


class OrderReview(BaseModel):
    approved: bool
    remark: Optional[str] = Field(None, max_length=200)


class OrderDispatch(BaseModel):
    staff_id: int
    remark: Optional[str] = Field(None, max_length=200)


class OrderProgress(BaseModel):
    content: str = Field(..., min_length=2, max_length=1000)
    images: list[str] = Field(default_factory=list, max_length=6)


class OrderComplete(BaseModel):
    content: str = Field(..., min_length=2, max_length=1000)
    images: list[str] = Field(default_factory=list, max_length=6)


class OrderEvaluate(BaseModel):
    rating: int = Field(..., ge=1, le=5)
    tags: list[str] = Field(default_factory=list, max_length=6)
    content: Optional[str] = Field(None, max_length=500)


class OrderReopen(BaseModel):
    reason: str = Field(..., min_length=2, max_length=300)


class ComplaintCreate(BaseModel):
    reason: str = Field(..., min_length=5, max_length=500)


class ComplaintHandle(BaseModel):
    result: str = Field(..., min_length=2, max_length=500)
    reopen: bool = False


class UserBrief(BaseModel):
    id: int
    real_name: str
    phone: Optional[str] = None
    username: str = ""


class StaffBrief(BaseModel):
    id: int
    user_id: int
    real_name: str
    phone: Optional[str] = None
    skill_type: str = ""
    work_status: str = ""


class RecordOut(ORMModel):
    id: int
    record_type: str
    content: str
    images: list[Any] = []
    staff_name: str = ""
    created_at: datetime


class LogOut(ORMModel):
    id: int
    action: str
    action_label: str = ""
    operator_name: str
    from_status: Optional[str] = None
    to_status: Optional[str] = None
    remark: Optional[str] = None
    created_at: datetime


class EvaluationOut(ORMModel):
    rating: int
    tags: list[Any] = []
    content: Optional[str] = None
    created_at: datetime


class OrderListItem(ORMModel):
    id: int
    order_no: str
    building: str
    floor: str
    room: str
    fault_category: str
    fault_description: str
    urgency: str
    urgency_label: str = ""
    status: str
    status_label: str = ""
    submit_time: datetime
    appointment_time: Optional[datetime] = None
    finish_time: Optional[datetime] = None
    images: list[Any] = []
    reporter_name: str = ""
    staff_name: Optional[str] = None
    rating: Optional[int] = None
    progress: int = 0
    reopen_count: int = 0


class OrderDetail(OrderListItem):
    user: Optional[UserBrief] = None
    staff: Optional[StaffBrief] = None
    facility_id: Optional[int] = None
    facility_name: Optional[str] = None
    source: str = "web"
    reject_reason: Optional[str] = None
    cancel_reason: Optional[str] = None
    finish_time: Optional[datetime] = None
    accept_time: Optional[datetime] = None
    records: list[RecordOut] = []
    logs: list[LogOut] = []
    evaluation: Optional[EvaluationOut] = None
    complaint: Optional[dict[str, Any]] = None
    can: dict[str, bool] = {}
