"""用户相关接口。"""
from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import AdminUser, PageParams, SupportUser, get_current_user
from app.core.enums import Role
from app.infrastructure.database import get_db
from app.models.user import User
from app.schemas.common import MessageResponse, Page
from app.schemas.user import (
    PasswordChange,
    ResetPassword,
    UserCreate,
    UserOut,
    UserStatusUpdate,
    UserUpdate,
)
from app.services import user_service

router = APIRouter(prefix="/users", tags=["用户"])


@router.get("/me", response_model=UserOut, summary="获取当前用户信息")
def get_me(user: User = Depends(get_current_user)):
    return user_service.to_user_out(user)


@router.put("/me", response_model=UserOut, summary="修改个人信息")
def update_me(payload: UserUpdate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    updated = user_service.update_profile(db, user, payload)
    return user_service.to_user_out(updated)


@router.post("/me/password", response_model=MessageResponse, summary="修改密码")
def change_password(payload: PasswordChange, user: User = Depends(get_current_user),
                    db: Session = Depends(get_db)):
    user_service.change_password(db, user, payload)
    return {"message": "密码修改成功，请重新登录"}


@router.get("", response_model=Page[UserOut], summary="用户列表（管理员）")
def list_users(
    role: str | None = Query(None, description="按角色筛选"),
    keyword: str | None = Query(None, description="用户名/姓名/手机号"),
    status: str | None = Query(None),
    pager: PageParams = Depends(),
    _: User = AdminUser,
    db: Session = Depends(get_db),
):
    rows, total = user_service.list_users(
        db, role=role, keyword=keyword, status=status, page=pager.page, size=pager.size
    )
    return {"items": [user_service.to_user_out(row) for row in rows], "total": total,
            "page": pager.page, "size": pager.size}


@router.post("", response_model=UserOut, summary="创建账号（管理员）")
def create_user(payload: UserCreate, _: User = AdminUser, db: Session = Depends(get_db)):
    user = user_service.create_user(db, payload)
    return user_service.to_user_out(user)


@router.put("/{user_id}/status", response_model=UserOut, summary="启用/停用账号（管理员）")
def update_status(user_id: int, payload: UserStatusUpdate, admin: User = AdminUser,
                  db: Session = Depends(get_db)):
    user = user_service.set_status(db, user_id, payload.status, admin)
    return user_service.to_user_out(user)


@router.post("/{user_id}/reset-password", response_model=MessageResponse, summary="重置密码（管理员）")
def reset_password(user_id: int, payload: ResetPassword, _: User = AdminUser,
                   db: Session = Depends(get_db)):
    user_service.reset_password(db, user_id, payload.new_password)
    return {"message": "密码已重置"}


@router.get("/lookup", summary="按用户名查找客户（客服/管理员）")
def lookup(keyword: str = Query(..., min_length=2), _: User = SupportUser,
           db: Session = Depends(get_db)):
    rows, _total = user_service.list_users(
        db, role=Role.STUDENT.value, keyword=keyword, status=None, page=1, size=8
    )
    return [
        {
            "id": row.id,
            "username": row.username,
            "real_name": row.real_name,
            "phone": row.phone[:3] + "****" + row.phone[-4:] if row.phone and len(row.phone) >= 7 else None,
        }
        for row in rows
    ]
