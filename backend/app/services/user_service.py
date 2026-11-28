"""用户与维修人员业务逻辑。"""
from __future__ import annotations

from typing import Sequence

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.enums import OrderStatus, Role, UserStatus, WorkStatus
from app.core.exceptions import AppError, ConflictError, NotFoundError, PermissionDenied
from app.core.security import hash_password, verify_password
from app.models.order import RepairOrder
from app.models.user import RepairStaff, User
from app.repositories.user import StaffRepository, UserRepository
from app.schemas.user import PasswordChange, StaffUpdate, UserCreate, UserUpdate


def to_user_out(user: User) -> dict:
    return {
        "id": user.id,
        "username": user.username,
        "real_name": user.real_name,
        "phone": user.phone,
        "email": user.email,
        "role": user.role,
        "role_label": Role(user.role).label if Role.has(user.role) else user.role,
        "status": user.status,
        "status_label": UserStatus(user.status).label if UserStatus.has(user.status) else user.status,
        "avatar": user.avatar,
        "created_at": user.created_at,
    }


def register(db: Session, username: str, password: str, real_name: str, phone: str | None) -> User:
    repo = UserRepository(db)
    if repo.get_by_username(username):
        raise ConflictError("用户名已被注册")
    user = User(
        username=username,
        password_hash=hash_password(password),
        real_name=real_name,
        phone=phone,
        role=Role.STUDENT.value,
        status=UserStatus.ACTIVE.value,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def create_user(db: Session, payload: UserCreate) -> User:
    if payload.role not in (Role.REPAIRER.value, Role.SUPPORT.value, Role.ADMIN.value, Role.STUDENT.value):
        raise AppError("不支持的用户角色")
    repo = UserRepository(db)
    if repo.get_by_username(payload.username):
        raise ConflictError("用户名已存在")
    user = User(
        username=payload.username,
        password_hash=hash_password(payload.password),
        real_name=payload.real_name,
        phone=payload.phone,
        role=payload.role,
        status=UserStatus.ACTIVE.value,
    )
    db.add(user)
    db.flush()
    if payload.role == Role.REPAIRER.value:
        db.add(
            RepairStaff(
                user_id=user.id,
                skill_type=payload.skill_type or "综合维修",
                work_status=WorkStatus.ON_DUTY.value,
                service_area=payload.service_area,
            )
        )
    db.commit()
    db.refresh(user)
    return user


def list_users(db: Session, *, role: str | None, keyword: str | None, status: str | None,
               page: int, size: int) -> tuple[Sequence[User], int]:
    return UserRepository(db).list(role=role, keyword=keyword, status=status, page=page, size=size)


def update_profile(db: Session, user: User, payload: UserUpdate) -> User:
    data = payload.model_dump(exclude_unset=True)
    for key, value in data.items():
        setattr(user, key, value)
    db.commit()
    db.refresh(user)
    return user


def change_password(db: Session, user: User, payload: PasswordChange) -> None:
    if not verify_password(payload.old_password, user.password_hash):
        raise AppError("原密码不正确")
    if payload.old_password == payload.new_password:
        raise AppError("新密码不能与原密码相同")
    user.password_hash = hash_password(payload.new_password)
    db.commit()


def set_status(db: Session, user_id: int, status: str, operator: User) -> User:
    user = db.get(User, user_id)
    if not user:
        raise NotFoundError("用户不存在")
    if user.id == operator.id:
        raise PermissionDenied("不能修改自己的账号状态")
    if user.role == Role.ADMIN.value:
        raise PermissionDenied("不能直接停用管理员账号")
    user.status = status
    db.commit()
    db.refresh(user)
    return user


def reset_password(db: Session, user_id: int, new_password: str) -> None:
    user = db.get(User, user_id)
    if not user:
        raise NotFoundError("用户不存在")
    user.password_hash = hash_password(new_password)
    db.commit()


def list_staff(db: Session) -> list[dict]:
    staff_repo = StaffRepository(db)
    staff_list = staff_repo.list()
    active_rows = db.execute(
        select(RepairOrder.repair_staff_id, func.count())
        .where(
            RepairOrder.repair_staff_id.is_not(None),
            RepairOrder.status.in_([
                OrderStatus.PENDING_ACCEPT.value,
                OrderStatus.PROCESSING.value,
                OrderStatus.PENDING_CONFIRM.value,
            ]),
        )
        .group_by(RepairOrder.repair_staff_id)
    ).all()
    active_map = {sid: count for sid, count in active_rows}

    result = []
    for staff in staff_list:
        result.append(
            {
                "id": staff.id,
                "user_id": staff.user_id,
                "username": staff.user.username,
                "real_name": staff.user.real_name,
                "phone": staff.user.phone,
                "skill_type": staff.skill_type,
                "work_status": staff.work_status,
                "work_status_label": WorkStatus(staff.work_status).label,
                "rating": round(staff.rating, 1),
                "completed_count": staff.completed_count,
                "service_area": staff.service_area,
                "active_orders": active_map.get(staff.id, 0),
            }
        )
    # 在岗优先、进行中任务少的优先
    result.sort(key=lambda item: (item["work_status"] != WorkStatus.ON_DUTY.value, item["active_orders"]))
    return result


def update_staff(db: Session, staff_id: int, payload: StaffUpdate) -> RepairStaff:
    staff = db.get(RepairStaff, staff_id)
    if not staff:
        raise NotFoundError("维修人员不存在")
    data = payload.model_dump(exclude_unset=True)
    if "work_status" in data and data["work_status"] is not None:
        if not WorkStatus.has(data["work_status"]):
            raise AppError("非法的工作状态")
    for key, value in data.items():
        if value is not None:
            setattr(staff, key, value)
    db.commit()
    db.refresh(staff)
    return staff


def get_staff_by_user(db: Session, user_id: int) -> RepairStaff | None:
    return StaffRepository(db).get_by_user(user_id)


def recommend_staff(db: Session, fault_category: str, limit: int = 3) -> list[dict]:
    """按技能匹配与当前负载给出派单建议（仅建议，最终由管理员决定）。"""
    staff_list = list_staff(db)
    keywords = {
        "照明故障": ("电", "照明", "综合"),
        "供水故障": ("水", "管道", "综合"),
        "门窗故障": ("木", "门窗", "综合"),
        "电器故障": ("电", "电器", "综合"),
        "网络故障": ("网络", "弱电", "综合"),
        "空调故障": ("空调", "制冷", "综合"),
        "课桌椅故障": ("木", "家具", "综合"),
        "其他设施故障": ("综合",),
    }.get(fault_category, ("综合",))

    def score(item: dict) -> tuple:
        matched = 0 if any(k in item["skill_type"] for k in keywords) else 1
        return (matched, item["work_status"] != WorkStatus.ON_DUTY.value, item["active_orders"], -item["rating"])

    return sorted(staff_list, key=score)[:limit]
