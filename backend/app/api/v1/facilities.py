"""校园设施与楼栋接口。"""
from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import AdminUser, PageParams, get_current_user
from app.infrastructure.database import get_db
from app.models.user import User
from app.schemas.common import MessageResponse, Page
from app.schemas.facility import (
    BuildingCreate,
    BuildingOut,
    BuildingUpdate,
    FacilityCreate,
    FacilityOptions,
    FacilityOut,
    FacilityUpdate,
)
from app.services import facility_service

router = APIRouter(tags=["设施"])


@router.get("/facilities", response_model=Page[FacilityOut], summary="设施列表")
def list_facilities(
    category: str | None = Query(None),
    building: str | None = Query(None),
    status: str | None = Query(None),
    keyword: str | None = Query(None),
    pager: PageParams = Depends(),
    _: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    items, total = facility_service.list_facilities(
        db, category=category, building=building, status=status, keyword=keyword,
        page=pager.page, size=pager.size,
    )
    return {"items": items, "total": total, "page": pager.page, "size": pager.size}


@router.get("/facilities/options", response_model=FacilityOptions, summary="筛选选项（缓存）")
def options(_: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return facility_service.get_options(db)


@router.get("/facilities/{facility_id}", response_model=FacilityOut, summary="设施详情")
def get_facility(facility_id: int, _: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return facility_service.get_facility(db, facility_id)


@router.post("/facilities", response_model=FacilityOut, summary="新增设施（管理员）")
def create_facility(payload: FacilityCreate, _: User = AdminUser, db: Session = Depends(get_db)):
    return facility_service.create_facility(db, payload)


@router.put("/facilities/{facility_id}", response_model=FacilityOut, summary="修改设施（管理员）")
def update_facility(facility_id: int, payload: FacilityUpdate, _: User = AdminUser,
                    db: Session = Depends(get_db)):
    return facility_service.update_facility(db, facility_id, payload)


@router.delete("/facilities/{facility_id}", response_model=MessageResponse, summary="停用设施（管理员）")
def delete_facility(facility_id: int, _: User = AdminUser, db: Session = Depends(get_db)):
    facility_service.delete_facility(db, facility_id)
    return {"message": "设施已停用"}


# ---------------- 楼栋 / 位置 ----------------
@router.get("/buildings", response_model=list[BuildingOut], summary="楼栋列表")
def list_buildings(_: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return facility_service.list_buildings(db)


@router.post("/buildings", response_model=BuildingOut, summary="新增楼栋（管理员）")
def create_building(payload: BuildingCreate, _: User = AdminUser, db: Session = Depends(get_db)):
    return facility_service.create_building(db, payload)


@router.put("/buildings/{building_id}", response_model=BuildingOut, summary="修改楼栋（管理员）")
def update_building(building_id: int, payload: BuildingUpdate, _: User = AdminUser,
                    db: Session = Depends(get_db)):
    item = facility_service.update_building(db, building_id, payload)
    rows = facility_service.list_buildings(db)
    return next((row for row in rows if row["id"] == item.id), {})


@router.delete("/buildings/{building_id}", response_model=MessageResponse, summary="删除楼栋（管理员）")
def delete_building(building_id: int, _: User = AdminUser, db: Session = Depends(get_db)):
    facility_service.delete_building(db, building_id)
    return {"message": "楼栋已删除"}
