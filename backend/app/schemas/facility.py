"""设施与楼栋模型。"""
from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field, field_validator

from app.schemas.common import ORMModel


class BuildingOut(ORMModel):
    id: int
    name: str
    campus_area: Optional[str] = None
    floors: int
    description: Optional[str] = None
    facility_count: int = 0
    created_at: Optional[datetime] = None


class BuildingCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=64)
    campus_area: Optional[str] = Field(None, max_length=64)
    floors: int = Field(6, ge=1, le=60)
    description: Optional[str] = Field(None, max_length=255)


class BuildingUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=64)
    campus_area: Optional[str] = Field(None, max_length=64)
    floors: Optional[int] = Field(None, ge=1, le=60)
    description: Optional[str] = Field(None, max_length=255)


class FacilityOut(ORMModel):
    id: int
    facility_name: str
    category: str
    building: str
    floor: str
    location: str
    status: str
    status_label: str = ""
    remark: Optional[str] = None
    created_at: Optional[datetime] = None


class FacilityCreate(BaseModel):
    facility_name: str = Field(..., min_length=1, max_length=100)
    category: str = Field(..., max_length=50)
    building: str = Field(..., min_length=1, max_length=64)
    floor: str = Field("1", max_length=16)
    location: str = Field(..., min_length=1, max_length=255)
    status: str = "normal"
    remark: Optional[str] = Field(None, max_length=255)

    @field_validator("status")
    @classmethod
    def check_status(cls, value: str) -> str:
        if value not in ("normal", "maintenance", "disabled"):
            raise ValueError("非法的设施状态")
        return value


class FacilityUpdate(BaseModel):
    facility_name: Optional[str] = Field(None, min_length=1, max_length=100)
    category: Optional[str] = Field(None, max_length=50)
    building: Optional[str] = Field(None, min_length=1, max_length=64)
    floor: Optional[str] = Field(None, max_length=16)
    location: Optional[str] = Field(None, min_length=1, max_length=255)
    status: Optional[str] = None
    remark: Optional[str] = Field(None, max_length=255)


class FacilityOptions(BaseModel):
    buildings: list[str]
    categories: list[str]
    statuses: list[dict[str, str]]
