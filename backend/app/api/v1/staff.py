"""维修人员管理接口。"""
from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import AdminUser, require_roles
from app.core.enums import Role
from app.infrastructure.database import get_db
from app.models.user import User
from app.schemas.user import StaffOut, StaffUpdate
from app.services import user_service

router = APIRouter(prefix="/repair-staff", tags=["维修人员"])

StaffSelf = Depends(require_roles(Role.REPAIRER.value))


@router.get("", response_model=list[StaffOut], summary="维修人员列表")
def list_staff(_: User = AdminUser, db: Session = Depends(get_db)):
    return user_service.list_staff(db)


@router.get("/me", response_model=StaffOut, summary="我的维修档案")
def my_profile(user: User = StaffSelf, db: Session = Depends(get_db)):
    rows = user_service.list_staff(db)
    row = next((item for item in rows if item["user_id"] == user.id), None)
    if not row:
        from app.core.exceptions import NotFoundError

        raise NotFoundError("当前账号未绑定维修人员档案")
    return row


@router.post("/me/status", response_model=StaffOut, summary="切换在岗状态")
def update_my_status(work_status: str = Query(..., pattern="^(on_duty|off_duty|busy)$"),
                     user: User = StaffSelf, db: Session = Depends(get_db)):
    rows = user_service.list_staff(db)
    row = next((item for item in rows if item["user_id"] == user.id), None)
    if not row:
        from app.core.exceptions import NotFoundError

        raise NotFoundError("当前账号未绑定维修人员档案")
    user_service.update_staff(db, row["id"], StaffUpdate(work_status=work_status))
    return next(item for item in user_service.list_staff(db) if item["id"] == row["id"])


@router.get("/recommend", summary="派单建议（按技能与负载）")
def recommend(category: str = Query(..., min_length=2), _: User = AdminUser,
              db: Session = Depends(get_db)):
    return user_service.recommend_staff(db, category)


@router.put("/{staff_id}", response_model=StaffOut, summary="维护技能与工作状态")
def update_staff(staff_id: int, payload: StaffUpdate, _: User = AdminUser,
                 db: Session = Depends(get_db)):
    staff = user_service.update_staff(db, staff_id, payload)
    rows = user_service.list_staff(db)
    return next((row for row in rows if row["id"] == staff.id), {})
