"""认证与用户相关模型。"""
from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field, field_validator

from app.schemas.common import ORMModel

USERNAME_PATTERN = r"^[A-Za-z0-9_]{4,20}$"


class RegisterRequest(BaseModel):
    username: str = Field(..., pattern=USERNAME_PATTERN, description="4-20 位字母、数字或下划线")
    password: str = Field(..., min_length=6, max_length=32)
    real_name: str = Field(..., min_length=1, max_length=20)
    phone: Optional[str] = Field(None, pattern=r"^1[3-9]\d{9}$")

    @field_validator("password")
    @classmethod
    def password_bytes(cls, value: str) -> str:
        if len(value.encode("utf-8")) > 72:
            raise ValueError("密码过长")
        return value


class LoginRequest(BaseModel):
    username: str = Field(..., min_length=3, max_length=32)
    password: str = Field(..., min_length=1, max_length=64)


class UserOut(ORMModel):
    id: int
    username: str
    real_name: str
    phone: Optional[str] = None
    email: Optional[str] = None
    role: str
    role_label: str = ""
    status: str
    status_label: str = ""
    avatar: Optional[str] = None
    created_at: Optional[datetime] = None


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserOut


class UserUpdate(BaseModel):
    real_name: Optional[str] = Field(None, min_length=1, max_length=20)
    phone: Optional[str] = Field(None, pattern=r"^1[3-9]\d{9}$")
    email: Optional[str] = Field(None, max_length=64)
    avatar: Optional[str] = Field(None, max_length=255)


class PasswordChange(BaseModel):
    old_password: str = Field(..., min_length=1, max_length=64)
    new_password: str = Field(..., min_length=6, max_length=32)


class ResetPassword(BaseModel):
    new_password: str = Field(..., min_length=6, max_length=32)


class UserCreate(BaseModel):
    """管理员创建账号（维修人员 / 客服 / 管理员）。"""

    username: str = Field(..., pattern=USERNAME_PATTERN)
    password: str = Field(..., min_length=6, max_length=32)
    real_name: str = Field(..., min_length=1, max_length=20)
    phone: Optional[str] = Field(None, pattern=r"^1[3-9]\d{9}$")
    role: str
    skill_type: Optional[str] = Field(None, max_length=100)
    service_area: Optional[str] = Field(None, max_length=100)


class UserStatusUpdate(BaseModel):
    status: str

    @field_validator("status")
    @classmethod
    def check(cls, value: str) -> str:
        if value not in ("active", "disabled"):
            raise ValueError("状态只能是 active 或 disabled")
        return value


class StaffOut(ORMModel):
    id: int
    user_id: int
    real_name: str = ""
    phone: Optional[str] = None
    username: str = ""
    skill_type: str
    work_status: str
    work_status_label: str = ""
    rating: float
    completed_count: int
    service_area: Optional[str] = None
    active_orders: int = 0


class StaffUpdate(BaseModel):
    skill_type: Optional[str] = Field(None, max_length=100)
    work_status: Optional[str] = None
    service_area: Optional[str] = Field(None, max_length=100)
    rating: Optional[float] = Field(None, ge=0, le=5)
