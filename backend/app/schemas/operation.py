"""代客操作接口模型。"""
from __future__ import annotations

from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, Field, model_validator

from app.core.enums import OperationType
from app.schemas.common import ORMModel


class OperationRequestCreate(BaseModel):
    customer_id: Optional[int] = None
    customer_username: Optional[str] = Field(None, max_length=32)
    operation_type: str
    target_id: Optional[int] = None
    params: dict[str, Any] = Field(default_factory=dict)
    reason: str = Field(..., min_length=4, max_length=500)

    @model_validator(mode="after")
    def check(self) -> "OperationRequestCreate":
        if not OperationType.has(self.operation_type):
            raise ValueError("不支持的代客操作类型")
        if not self.customer_id and not self.customer_username:
            raise ValueError("必须指定客户")
        if self.operation_type in (
            OperationType.UPDATE_ORDER.value,
            OperationType.SUPPLEMENT_ORDER.value,
            OperationType.QUERY_ORDER.value,
        ) and not self.target_id:
            raise ValueError("该操作必须指定工单")
        return self


class OperationAction(BaseModel):
    remark: Optional[str] = Field(None, max_length=200)


class OperationRequestOut(ORMModel):
    id: int
    request_no: str
    customer_id: int
    customer_name: str = ""
    operator_id: int
    operator_name: str = ""
    operation_type: str
    operation_label: str = ""
    target_id: Optional[int] = None
    target_title: str = ""
    operation_params: dict[str, Any] = {}
    params_summary: list[dict[str, str]] = []
    reason: str
    status: str
    status_label: str = ""
    execution_result: Optional[str] = None
    authorized_at: Optional[datetime] = None
    executed_at: Optional[datetime] = None
    expires_at: Optional[datetime] = None
    expired: bool = False
    created_at: datetime
    can: dict[str, bool] = {}


class AuditLogOut(ORMModel):
    id: int
    request_id: int
    request_no: str = ""
    operator_name: str = ""
    customer_name: str = ""
    operation_type: str
    operation_label: str = ""
    operation_result: str
    detail: Optional[str] = None
    before_data: Optional[dict[str, Any]] = None
    after_data: Optional[dict[str, Any]] = None
    created_at: datetime
