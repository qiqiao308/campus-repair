"""校园建筑与设施。"""
from __future__ import annotations

from typing import Optional

from sqlalchemy import Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.enums import FacilityStatus
from app.models.base import Base, TimestampMixin


class CampusBuilding(Base, TimestampMixin):
    __tablename__ = "campus_building"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    campus_area: Mapped[Optional[str]] = mapped_column(String(64))
    floors: Mapped[int] = mapped_column(Integer, default=6, nullable=False)
    description: Mapped[Optional[str]] = mapped_column(String(255))


class Facility(Base, TimestampMixin):
    __tablename__ = "facility"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    facility_name: Mapped[str] = mapped_column(String(100), nullable=False)
    category: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    building: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    floor: Mapped[str] = mapped_column(String(16), default="1", nullable=False)
    location: Mapped[str] = mapped_column(String(255), nullable=False)
    status: Mapped[str] = mapped_column(String(16), default=FacilityStatus.NORMAL.value, nullable=False)
    remark: Mapped[Optional[str]] = mapped_column(String(255))
