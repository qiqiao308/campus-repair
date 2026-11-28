"""枚举与字典接口：前端下拉框与标签统一从后端获取。"""
from __future__ import annotations

from fastapi import APIRouter

from app.core.enums import (
    FaultCategory,
    FacilityStatus,
    OperationStatus,
    OperationType,
    OrderStatus,
    RecordType,
    Role,
    SupportSessionStatus,
    Urgency,
    WorkStatus,
)

router = APIRouter(prefix="/meta", tags=["元数据"])


@router.get("/enums", summary="业务枚举字典")
def enums():
    return {
        "roles": Role.options(),
        "order_statuses": OrderStatus.options(),
        "urgencies": Urgency.options(),
        "fault_categories": FaultCategory.options(),
        "facility_statuses": FacilityStatus.options(),
        "work_statuses": WorkStatus.options(),
        "operation_types": OperationType.options(),
        "operation_statuses": OperationStatus.options(),
        "record_types": RecordType.options(),
        "support_statuses": SupportSessionStatus.options(),
        "evaluation_tags": ["响应及时", "服务专业", "态度友好", "维修彻底", "沟通顺畅"],
    }
