"""设施与楼栋业务逻辑（含缓存）。"""
from __future__ import annotations

from typing import Sequence

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.enums import FacilityStatus
from app.core.exceptions import ConflictError, NotFoundError
from app.infrastructure.cache import get_cache
from app.models.facility import CampusBuilding, Facility
from app.repositories.facility import BuildingRepository, FacilityRepository
from app.schemas.facility import BuildingCreate, BuildingUpdate, FacilityCreate, FacilityUpdate

CACHE_KEY_OPTIONS = "facility:options"


def _to_out(item: Facility) -> dict:
    return {
        "id": item.id,
        "facility_name": item.facility_name,
        "category": item.category,
        "building": item.building,
        "floor": item.floor,
        "location": item.location,
        "status": item.status,
        "status_label": FacilityStatus(item.status).label if FacilityStatus.has(item.status) else item.status,
        "remark": item.remark,
        "created_at": item.created_at,
    }


def list_facilities(db: Session, *, category: str | None, building: str | None, status: str | None,
                    keyword: str | None, page: int, size: int) -> tuple[list[dict], int]:
    rows, total = FacilityRepository(db).list(
        category=category, building=building, status=status, keyword=keyword, page=page, size=size
    )
    return [_to_out(row) for row in rows], total


def get_facility(db: Session, facility_id: int) -> dict:
    item = db.get(Facility, facility_id)
    if not item:
        raise NotFoundError("设施不存在")
    return _to_out(item)


def create_facility(db: Session, payload: FacilityCreate) -> dict:
    item = Facility(facility_name=payload.facility_name, category=payload.category,
                    building=payload.building, floor=payload.floor, location=payload.location,
                    status=payload.status, remark=payload.remark)
    db.add(item)
    db.commit()
    db.refresh(item)
    get_cache().delete(CACHE_KEY_OPTIONS)
    return _to_out(item)


def update_facility(db: Session, facility_id: int, payload: FacilityUpdate) -> dict:
    item = db.get(Facility, facility_id)
    if not item:
        raise NotFoundError("设施不存在")
    for key, value in payload.model_dump(exclude_unset=True).items():
        if value is not None:
            setattr(item, key, value)
    db.commit()
    db.refresh(item)
    get_cache().delete(CACHE_KEY_OPTIONS)
    return _to_out(item)


def delete_facility(db: Session, facility_id: int) -> None:
    item = db.get(Facility, facility_id)
    if not item:
        raise NotFoundError("设施不存在")
    # 软删除：历史工单仍引用该设施
    item.status = FacilityStatus.DISABLED.value
    db.commit()
    get_cache().delete(CACHE_KEY_OPTIONS)


def get_options(db: Session) -> dict:
    cache = get_cache()
    cached = cache.get_json(CACHE_KEY_OPTIONS)
    if cached:
        return cached
    repo = FacilityRepository(db)
    data = {
        "buildings": repo.distinct_buildings(),
        "categories": repo.distinct_categories(),
        "statuses": FacilityStatus.options(),
    }
    cache.set_json(CACHE_KEY_OPTIONS, data, get_settings().cache_ttl_facility)
    return data


# ---------------- 楼栋 ----------------
def list_buildings(db: Session) -> list[dict]:
    repo = BuildingRepository(db)
    counts = repo.facility_counts()
    return [
        {
            "id": item.id,
            "name": item.name,
            "campus_area": item.campus_area,
            "floors": item.floors,
            "description": item.description,
            "facility_count": counts.get(item.name, 0),
            "created_at": item.created_at,
        }
        for item in repo.list_all()
    ]


def create_building(db: Session, payload: BuildingCreate) -> CampusBuilding:
    repo = BuildingRepository(db)
    if repo.get_by_name(payload.name):
        raise ConflictError("楼栋名称已存在")
    item = CampusBuilding(**payload.model_dump())
    db.add(item)
    db.commit()
    db.refresh(item)
    get_cache().delete(CACHE_KEY_OPTIONS)
    return item


def update_building(db: Session, building_id: int, payload: BuildingUpdate) -> CampusBuilding:
    item = db.get(CampusBuilding, building_id)
    if not item:
        raise NotFoundError("楼栋不存在")
    data = payload.model_dump(exclude_unset=True)
    if data.get("name") and data["name"] != item.name:
        if BuildingRepository(db).get_by_name(data["name"]):
            raise ConflictError("楼栋名称已存在")
        old_name = item.name
        # 名称变更同步到设施表，避免位置管理脱节
        db.query(Facility).filter(Facility.building == old_name).update({Facility.building: data["name"]})
    for key, value in data.items():
        if value is not None:
            setattr(item, key, value)
    db.commit()
    db.refresh(item)
    get_cache().delete(CACHE_KEY_OPTIONS)
    return item


def delete_building(db: Session, building_id: int) -> None:
    item = db.get(CampusBuilding, building_id)
    if not item:
        raise NotFoundError("楼栋不存在")
    count = db.query(Facility).filter(Facility.building == item.name, Facility.status != "disabled").count()
    if count:
        raise ConflictError(f"该楼栋下仍有 {count} 个在册设施，请先迁移或停用")
    db.delete(item)
    db.commit()
    get_cache().delete(CACHE_KEY_OPTIONS)
