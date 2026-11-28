"""设施与楼栋数据访问。"""
from __future__ import annotations

from typing import Sequence

from sqlalchemy import func, or_, select

from app.models.facility import CampusBuilding, Facility
from app.repositories.base import BaseRepository


class FacilityRepository(BaseRepository[Facility]):
    model = Facility

    def list(
        self, *, category: str | None = None, building: str | None = None,
        status: str | None = None, keyword: str | None = None,
        page: int = 1, size: int = 10,
    ) -> tuple[Sequence[Facility], int]:
        stmt = select(Facility)
        if category:
            stmt = stmt.where(Facility.category == category)
        if building:
            stmt = stmt.where(Facility.building == building)
        if status:
            stmt = stmt.where(Facility.status == status)
        if keyword:
            like = f"%{keyword}%"
            stmt = stmt.where(
                or_(Facility.facility_name.like(like), Facility.location.like(like),
                    Facility.building.like(like))
            )
        stmt = stmt.order_by(Facility.id.desc())
        return self.paginate(stmt, page, size)

    def distinct_buildings(self) -> list[str]:
        return list(self.db.scalars(select(Facility.building).distinct().order_by(Facility.building)).all())

    def distinct_categories(self) -> list[str]:
        return list(self.db.scalars(select(Facility.category).distinct().order_by(Facility.category)).all())

    def count_by_status(self, status: str) -> int:
        return self.db.scalar(select(func.count()).select_from(Facility).where(Facility.status == status)) or 0

    def search(self, keyword: str, limit: int = 10) -> list[Facility]:
        like = f"%{keyword}%"
        stmt = (
            select(Facility)
            .where(or_(Facility.facility_name.like(like), Facility.building.like(like),
                       Facility.location.like(like)))
            .limit(limit)
        )
        return list(self.db.scalars(stmt).all())


class BuildingRepository(BaseRepository[CampusBuilding]):
    model = CampusBuilding

    def get_by_name(self, name: str) -> CampusBuilding | None:
        return self.db.scalar(select(CampusBuilding).where(CampusBuilding.name == name))

    def list_all(self) -> list[CampusBuilding]:
        return list(self.db.scalars(select(CampusBuilding).order_by(CampusBuilding.id)).all())

    def facility_counts(self) -> dict[str, int]:
        rows = self.db.execute(
            select(Facility.building, func.count()).group_by(Facility.building)
        ).all()
        return {name: count for name, count in rows}
