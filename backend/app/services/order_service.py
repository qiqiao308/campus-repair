"""工单业务：创建、审核、派单、维修、验收、评价、重开与投诉。

所有状态变更都在本层校验，前端与智能体都不能直接改状态。
"""
from __future__ import annotations

import secrets
from datetime import datetime, timedelta
from typing import Any, Sequence

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.enums import (
    CANCELLABLE_STATUSES,
    Role,
    FaultCategory,
    OrderStatus,
    RecordType,
    Urgency,
    WorkStatus,
)
from app.core.exceptions import AppError, ConflictError, NotFoundError, PermissionDenied
from app.infrastructure.cache import get_cache
from app.models.base import now
from app.models.notification import FileAttachment, Notification
from app.models.order import Complaint, RepairEvaluation, RepairOrder, RepairOrderLog, RepairRecord
from app.models.user import RepairStaff, User
from app.repositories.order import ComplaintRepository, OrderRepository
from app.repositories.user import StaffRepository, UserRepository
from app.schemas.order import (
    OrderCancel,
    OrderComplete,
    OrderCreate,
    OrderDispatch,
    OrderEvaluate,
    OrderProgress,
    OrderReopen,
    OrderReview,
    OrderUpdate,
)
from app.services.notification_service import notify, notify_many

PROGRESS_BY_STATUS = {
    OrderStatus.PENDING_REVIEW.value: 10,
    OrderStatus.PENDING_DISPATCH.value: 30,
    OrderStatus.PENDING_ACCEPT.value: 45,
    OrderStatus.PROCESSING.value: 65,
    OrderStatus.PENDING_CONFIRM.value: 90,
    OrderStatus.COMPLETED.value: 100,
    OrderStatus.REJECTED.value: 0,
    OrderStatus.CANCELLED.value: 0,
}

ACTION_LABELS = {
    "submit": "提交报修",
    "agent_submit": "智能客服代填提交",
    "update": "修改工单",
    "cancel": "取消工单",
    "review_approve": "审核通过",
    "review_reject": "审核驳回",
    "dispatch": "分派维修人员",
    "accept": "维修人员接单",
    "progress": "更新维修进度",
    "complete": "提交维修结果",
    "evaluate": "验收评价",
    "reopen": "申请重新处理",
    "complaint": "提交投诉",
    "complaint_handle": "处理投诉",
    "support_create": "客服代客创建工单",
}


# ---------------- 工具 ----------------
def _new_order_no(db: Session) -> str:
    prefix = now().strftime("%Y%m%d")
    for _ in range(10):
        candidate = f"WX{prefix}{secrets.randbelow(9000) + 1000}"
        if not db.scalar(select(RepairOrder.id).where(RepairOrder.order_no == candidate)):
            return candidate
    raise AppError("工单号生成失败，请重试")


def _log(db: Session, order: RepairOrder, operator: User | None, action: str,
         from_status: str | None = None, to_status: str | None = None, remark: str | None = None) -> None:
    db.add(
        RepairOrderLog(
            order_id=order.id,
            operator_id=operator.id if operator else None,
            operator_name=operator.real_name if operator else "系统",
            action=action,
            from_status=from_status,
            to_status=to_status,
            remark=remark,
        )
    )


def _invalidate_stats() -> None:
    get_cache().delete_prefix("stats:")


def _admin_ids(db: Session) -> list[int]:
    return [
        row for row in db.scalars(
            select(User.id).where(User.role == Role.ADMIN.value, User.status == "active")
        ).all()
    ]


def _attach_images(db: Session, user: User, order: RepairOrder, image_ids: Sequence[str]) -> list[str]:
    """校验图片归属并把附件挂到工单上，返回图片 ID 列表。"""
    if not image_ids:
        return order.images or []
    files = list(db.scalars(select(FileAttachment).where(FileAttachment.id.in_(list(image_ids)))).all())
    if len(files) != len(set(image_ids)):
        raise AppError("存在无效的图片附件")
    for file in files:
        if file.owner_id != user.id and user.role != Role.ADMIN.value:
            raise PermissionDenied("不能引用他人上传的图片")
        file.order_id = order.id
    return [file.id for file in files]


def _sync_images(db: Session, order: RepairOrder, image_ids: Sequence[str]) -> None:
    keep = set(image_ids)
    for file in db.scalars(select(FileAttachment).where(FileAttachment.order_id == order.id)).all():
        if file.id not in keep:
            file.order_id = None
    order.images = list(keep)


# ---------------- 序列化 ----------------
def _base_item(order: RepairOrder) -> dict:
    return {
        "id": order.id,
        "order_no": order.order_no,
        "building": order.building,
        "floor": order.floor,
        "room": order.room,
        "fault_category": order.fault_category,
        "fault_description": order.fault_description,
        "urgency": order.urgency,
        "urgency_label": Urgency(order.urgency).label if Urgency.has(order.urgency) else order.urgency,
        "status": order.status,
        "status_label": OrderStatus(order.status).label if OrderStatus.has(order.status) else order.status,
        "submit_time": order.submit_time,
        "appointment_time": order.appointment_time,
        "finish_time": order.finish_time,
        "images": order.images or [],
        "rating": order.rating,
        "reopen_count": order.reopen_count,
        "progress": PROGRESS_BY_STATUS.get(order.status, 0),
    }


def _staff_user(db: Session, order: RepairOrder) -> tuple[RepairStaff | None, User | None]:
    if not order.repair_staff_id:
        return None, None
    staff = db.get(RepairStaff, order.repair_staff_id)
    if not staff:
        return None, None
    return staff, db.get(User, staff.user_id)


def serialize_items(db: Session, orders: Sequence[RepairOrder]) -> list[dict]:
    """批量补全报修人与维修人员，避免 N+1 查询。"""
    user_ids = {order.user_id for order in orders}
    staff_ids = {order.repair_staff_id for order in orders if order.repair_staff_id}
    users = {u.id: u for u in db.scalars(select(User).where(User.id.in_(user_ids))).all()} if user_ids else {}
    staff_rows = (
        list(db.scalars(select(RepairStaff).where(RepairStaff.id.in_(staff_ids))).all()) if staff_ids else []
    )
    staff_users = (
        {u.id: u for u in db.scalars(select(User).where(User.id.in_({s.user_id for s in staff_rows}))).all()}
        if staff_rows else {}
    )
    staff_map = {s.id: staff_users.get(s.user_id) for s in staff_rows}

    items = []
    for order in orders:
        item = _base_item(order)
        reporter = users.get(order.user_id)
        staff_user = staff_map.get(order.repair_staff_id) if order.repair_staff_id else None
        item["reporter_name"] = reporter.real_name if reporter else ""
        item["staff_name"] = staff_user.real_name if staff_user else None
        items.append(item)
    return items


def _can_view(db: Session, order: RepairOrder, user: User) -> bool:
    if user.role == Role.ADMIN.value:
        return True
    if order.user_id == user.id:
        return True
    if user.role == Role.REPAIRER.value:
        staff = StaffRepository(db).get_by_user(user.id)
        return bool(staff and order.repair_staff_id == staff.id)
    if user.role == Role.SUPPORT.value:
        from app.models.operation import OperationRequest

        return bool(
            db.scalar(
                select(OperationRequest.id).where(
                    OperationRequest.operator_id == user.id,
                    OperationRequest.target_id == order.id,
                )
            )
        )
    return False


def can_view(db: Session, order: RepairOrder, user: User) -> bool:
    """供附件鉴权等场景复用的可见性判断。"""
    return _can_view(db, order, user)


def serialize_detail(db: Session, order: RepairOrder, user: User) -> dict:
    repo = OrderRepository(db)
    item = serialize_items(db, [order])[0]
    reporter = db.get(User, order.user_id)
    staff, staff_user = _staff_user(db, order)
    item.update(
        {
            "user": {
                "id": reporter.id,
                "real_name": reporter.real_name,
                "phone": reporter.phone,
                "username": reporter.username,
            } if reporter else None,
            "staff": {
                "id": staff.id,
                "user_id": staff.user_id,
                "real_name": staff_user.real_name if staff_user else "",
                "phone": staff_user.phone if staff_user else None,
                "skill_type": staff.skill_type,
                "work_status": staff.work_status,
            } if staff else None,
            "facility_id": order.facility_id,
            "facility_name": order.facility.facility_name if order.facility else None,
            "source": order.source,
            "reject_reason": order.reject_reason,
            "cancel_reason": order.cancel_reason,
            "finish_time": order.finish_time,
            "accept_time": order.accept_time,
        }
    )

    records = []
    staff_names = {}
    for record in repo.records(order.id):
        if record.staff_id and record.staff_id not in staff_names:
            row = db.get(RepairStaff, record.staff_id)
            staff_names[record.staff_id] = db.get(User, row.user_id).real_name if row else ""
        records.append(
            {
                "id": record.id,
                "record_type": record.record_type,
                "content": record.content,
                "images": record.images or [],
                "staff_name": staff_names.get(record.staff_id, ""),
                "created_at": record.created_at,
            }
        )
    item["records"] = records
    item["logs"] = [
        {
            "id": log.id,
            "action": log.action,
            "action_label": ACTION_LABELS.get(log.action, log.action),
            "operator_name": log.operator_name,
            "from_status": log.from_status,
            "to_status": log.to_status,
            "remark": log.remark,
            "created_at": log.created_at,
        }
        for log in repo.logs(order.id)
    ]
    evaluation = repo.evaluation(order.id)
    item["evaluation"] = (
        {
            "rating": evaluation.rating,
            "tags": evaluation.tags or [],
            "content": evaluation.content,
            "created_at": evaluation.created_at,
        }
        if evaluation else None
    )
    complaint = repo.complaint(order.id)
    item["complaint"] = (
        {
            "id": complaint.id,
            "reason": complaint.reason,
            "status": complaint.status,
            "handle_result": complaint.handle_result,
            "created_at": complaint.created_at,
        }
        if complaint else None
    )

    staff_of_user = StaffRepository(db).get_by_user(user.id) if user.role == Role.REPAIRER.value else None
    is_owner = order.user_id == user.id
    is_admin = user.role == Role.ADMIN.value
    is_assigned = bool(staff_of_user and order.repair_staff_id == staff_of_user.id)
    item["can"] = {
        "edit": (is_owner and order.status == OrderStatus.PENDING_REVIEW.value)
        or (is_admin and order.status in (OrderStatus.PENDING_REVIEW.value, OrderStatus.PENDING_DISPATCH.value)),
        "cancel": is_owner and order.status in [s.value for s in CANCELLABLE_STATUSES],
        "review": is_admin and order.status == OrderStatus.PENDING_REVIEW.value,
        "dispatch": is_admin and order.status in (OrderStatus.PENDING_DISPATCH.value, OrderStatus.PENDING_ACCEPT.value),
        "accept": is_assigned and order.status == OrderStatus.PENDING_ACCEPT.value,
        "progress": is_assigned and order.status == OrderStatus.PROCESSING.value,
        "complete": is_assigned and order.status == OrderStatus.PROCESSING.value,
        "evaluate": is_owner and order.status == OrderStatus.PENDING_CONFIRM.value,
        "reopen": is_owner and order.status in (OrderStatus.COMPLETED.value, OrderStatus.PENDING_CONFIRM.value),
        "complaint": is_owner and order.status in (
            OrderStatus.PROCESSING.value, OrderStatus.PENDING_CONFIRM.value,
            OrderStatus.COMPLETED.value, OrderStatus.REJECTED.value,
        ) and not (complaint and complaint.status == "open"),
        "create_operation": user.role == Role.SUPPORT.value,
    }
    return item


# ---------------- 查询 ----------------
def list_orders(db: Session, user: User, *, status: str | None = None, category: str | None = None,
                urgency: str | None = None, keyword: str | None = None,
                customer_id: int | None = None, staff_id: int | None = None,
                date_from: datetime | None = None, date_to: datetime | None = None,
                page: int = 1, size: int = 10) -> tuple[list[dict], int]:
    repo = OrderRepository(db)
    if user.role == Role.STUDENT.value:
        selector = {"user_id": user.id}
    elif user.role == Role.REPAIRER.value:
        staff = StaffRepository(db).get_by_user(user.id)
        if not staff:
            raise PermissionDenied("当前账号未绑定维修人员档案")
        selector = {"staff_id": staff.id}
    elif user.role == Role.SUPPORT.value:
        if not keyword:
            raise PermissionDenied("客服请通过工单编号查询客户工单")
        selector = {}
    else:
        selector = {"user_id": customer_id, "staff_id": staff_id}

    stmt = repo.build_query(
        status=status, category=category, urgency=urgency, keyword=keyword,
        date_from=date_from, date_to=date_to, **{k: v for k, v in selector.items() if v}
    )
    rows, total = repo.list(stmt, page, size)
    return serialize_items(db, rows), total


def get_detail(db: Session, order_id: int, user: User) -> dict:
    order = db.get(RepairOrder, order_id)
    if not order:
        raise NotFoundError("工单不存在")
    if not _can_view(db, order, user):
        raise PermissionDenied("无权查看该工单")
    return serialize_detail(db, order, user)


def get_by_no(db: Session, order_no: str) -> RepairOrder:
    order = OrderRepository(db).get_by_no(order_no)
    if not order:
        raise NotFoundError("工单编号不存在")
    return order


# ---------------- 写操作 ----------------
def create_order(db: Session, payload: OrderCreate, user: User, *, source: str | None = None,
                 actor: User | None = None) -> RepairOrder:
    if user.role != Role.STUDENT.value:
        raise PermissionDenied("只有学生账号可以提交报修")
    order = RepairOrder(
        order_no=_new_order_no(db),
        user_id=user.id,
        facility_id=payload.facility_id,
        building=payload.building,
        floor=payload.floor,
        room=payload.room,
        fault_category=payload.fault_category,
        fault_description=payload.fault_description,
        urgency=payload.urgency,
        images=[],
        status=OrderStatus.PENDING_REVIEW.value,
        source=source or payload.source,
        appointment_time=payload.appointment_time,
        submit_time=now(),
    )
    db.add(order)
    db.flush()
    order.images = _attach_images(db, user, order, payload.images)

    operator = actor or user
    _log(db, order, operator, "submit" if source != "agent" else "agent_submit",
         None, order.status, payload.fault_description[:100])
    notify(
        db, user.id, "报修已提交",
        f"工单 {order.order_no} 已提交，等待管理员审核。",
        type="order", order_id=order.id,
    )
    for admin_id in _admin_ids(db):
        notify(db, admin_id, "有新的待审核工单",
               f"{user.real_name} 提交了 {order.building} 的{order.fault_category}报修。",
               type="order", order_id=order.id)
    db.commit()
    db.refresh(order)
    _invalidate_stats()
    return order


def update_order(db: Session, order_id: int, payload: OrderUpdate, user: User,
                 *, actor: User | None = None) -> RepairOrder:
    order = db.get(RepairOrder, order_id)
    if not order:
        raise NotFoundError("工单不存在")
    is_owner = order.user_id == user.id
    is_admin = user.role == Role.ADMIN.value
    if not (is_owner or is_admin):
        raise PermissionDenied()
    allowed = (
        order.status == OrderStatus.PENDING_REVIEW.value
        if is_owner
        else order.status in (OrderStatus.PENDING_REVIEW.value, OrderStatus.PENDING_DISPATCH.value)
    )
    if not allowed:
        raise ConflictError("当前状态不允许修改工单")
    data = payload.model_dump(exclude_unset=True)
    if "fault_category" in data and not FaultCategory.has(data["fault_category"]):
        raise AppError("未知的故障分类")
    if "urgency" in data and not Urgency.has(data["urgency"]):
        raise AppError("未知的紧急程度")
    images = data.pop("images", None)
    for key, value in data.items():
        if value is not None:
            setattr(order, key, value)
    if images is not None:
        _sync_images(db, order, images)
    _log(db, order, actor or user, "update", order.status, order.status, "修改报修信息")
    db.commit()
    db.refresh(order)
    return order


def cancel_order(db: Session, order_id: int, payload: OrderCancel, user: User) -> RepairOrder:
    order = db.get(RepairOrder, order_id)
    if not order:
        raise NotFoundError("工单不存在")
    if order.user_id != user.id and user.role != Role.ADMIN.value:
        raise PermissionDenied("只能取消自己的工单")
    if order.status not in [s.value for s in CANCELLABLE_STATUSES]:
        raise ConflictError("工单已进入维修环节，无法取消")
    before = order.status
    order.status = OrderStatus.CANCELLED.value
    order.cancel_reason = payload.reason
    _log(db, order, user, "cancel", before, order.status, payload.reason)
    if order.repair_staff_id:
        staff = db.get(RepairStaff, order.repair_staff_id)
        if staff:
            notify(db, staff.user_id, "工单已取消", f"工单 {order.order_no} 已被报修人取消。",
                   type="order", order_id=order.id)
    db.commit()
    db.refresh(order)
    _invalidate_stats()
    return order


def review_order(db: Session, order_id: int, payload: OrderReview, admin: User) -> RepairOrder:
    order = db.get(RepairOrder, order_id)
    if not order:
        raise NotFoundError("工单不存在")
    if order.status != OrderStatus.PENDING_REVIEW.value:
        raise ConflictError("该工单不在待审核状态")
    before = order.status
    if payload.approved:
        order.status = OrderStatus.PENDING_DISPATCH.value
        _log(db, order, admin, "review_approve", before, order.status, payload.remark or "审核通过")
        notify(db, order.user_id, "报修审核通过",
               f"工单 {order.order_no} 已通过审核，等待派单。", type="order", order_id=order.id)
    else:
        order.status = OrderStatus.REJECTED.value
        order.reject_reason = payload.remark or "报修信息不符合要求"
        _log(db, order, admin, "review_reject", before, order.status, order.reject_reason)
        notify(db, order.user_id, "报修被驳回",
               f"工单 {order.order_no} 被驳回：{order.reject_reason}", type="order", order_id=order.id)
    db.commit()
    db.refresh(order)
    _invalidate_stats()
    return order


def dispatch_order(db: Session, order_id: int, payload: OrderDispatch, admin: User) -> RepairOrder:
    order = db.get(RepairOrder, order_id)
    if not order:
        raise NotFoundError("工单不存在")
    if order.status not in (OrderStatus.PENDING_DISPATCH.value, OrderStatus.PENDING_ACCEPT.value):
        raise ConflictError("该工单不允许派单")
    staff = db.get(RepairStaff, payload.staff_id)
    if not staff:
        raise NotFoundError("维修人员不存在")
    if staff.user.status != "active":
        raise AppError("该维修人员账号已停用")
    staff_user = db.get(User, staff.user_id)
    before = order.status
    order.repair_staff_id = staff.id
    order.status = OrderStatus.PENDING_ACCEPT.value
    order.dispatch_time = now()
    _log(db, order, admin, "dispatch", before, order.status,
         f"指派给 {staff_user.real_name}" + (f"（{payload.remark}）" if payload.remark else ""))
    notify(db, staff.user_id, "新的维修任务",
           f"工单 {order.order_no}（{order.building} {order.room}）已指派给你，请及时接单。",
           type="dispatch", order_id=order.id)
    notify(db, order.user_id, "已安排维修人员",
           f"工单 {order.order_no} 已派给 {staff_user.real_name}。", type="dispatch", order_id=order.id)
    db.commit()
    db.refresh(order)
    _invalidate_stats()
    return order


def accept_order(db: Session, order_id: int, user: User) -> RepairOrder:
    order = db.get(RepairOrder, order_id)
    if not order:
        raise NotFoundError("工单不存在")
    staff = StaffRepository(db).get_by_user(user.id)
    if not staff or order.repair_staff_id != staff.id:
        raise PermissionDenied("只能接收指派给自己的工单")
    if order.status != OrderStatus.PENDING_ACCEPT.value:
        raise ConflictError("该工单当前不可接单")
    before = order.status
    order.status = OrderStatus.PROCESSING.value
    order.accept_time = now()
    _log(db, order, user, "accept", before, order.status, "维修人员已接单")
    notify(db, order.user_id, "维修人员已接单",
           f"{user.real_name} 已接单，工单 {order.order_no} 开始维修。", type="progress", order_id=order.id)
    db.commit()
    db.refresh(order)
    _invalidate_stats()
    return order


def add_progress(db: Session, order_id: int, payload: OrderProgress, user: User) -> RepairOrder:
    order = db.get(RepairOrder, order_id)
    if not order:
        raise NotFoundError("工单不存在")
    staff = StaffRepository(db).get_by_user(user.id)
    if not staff or order.repair_staff_id != staff.id:
        raise PermissionDenied("只能操作指派给自己的工单")
    if order.status != OrderStatus.PROCESSING.value:
        raise ConflictError("只有维修中的工单可以更新进度")
    db.add(
        RepairRecord(
            order_id=order.id,
            staff_id=staff.id,
            record_type=RecordType.PROGRESS.value,
            content=payload.content,
            images=payload.images or [],
        )
    )
    _log(db, order, user, "progress", order.status, order.status, payload.content[:100])
    notify(db, order.user_id, "维修进度更新",
           f"工单 {order.order_no}：{payload.content[:60]}", type="progress", order_id=order.id)
    db.commit()
    db.refresh(order)
    return order


def complete_order(db: Session, order_id: int, payload: OrderComplete, user: User) -> RepairOrder:
    order = db.get(RepairOrder, order_id)
    if not order:
        raise NotFoundError("工单不存在")
    staff = StaffRepository(db).get_by_user(user.id)
    if not staff or order.repair_staff_id != staff.id:
        raise PermissionDenied("只能操作指派给自己的工单")
    if order.status != OrderStatus.PROCESSING.value:
        raise ConflictError("只有维修中的工单可以提交结果")
    before = order.status
    db.add(
        RepairRecord(
            order_id=order.id,
            staff_id=staff.id,
            record_type=RecordType.RESULT.value,
            content=payload.content,
            images=payload.images or [],
        )
    )
    order.status = OrderStatus.PENDING_CONFIRM.value
    order.finish_time = now()
    _log(db, order, user, "complete", before, order.status, payload.content[:100])
    notify(db, order.user_id, "维修已完成，请验收",
           f"工单 {order.order_no} 已提交维修结果，请确认并评价。", type="evaluation", order_id=order.id)
    db.commit()
    db.refresh(order)
    _invalidate_stats()
    return order


def evaluate_order(db: Session, order_id: int, payload: OrderEvaluate, user: User) -> RepairOrder:
    order = db.get(RepairOrder, order_id)
    if not order:
        raise NotFoundError("工单不存在")
    if order.user_id != user.id:
        raise PermissionDenied("只能评价自己的工单")
    if order.status != OrderStatus.PENDING_CONFIRM.value:
        raise ConflictError("该工单当前不可验收")
    before = order.status
    order.status = OrderStatus.COMPLETED.value
    order.rating = payload.rating
    if not order.finish_time:
        order.finish_time = now()
    db.add(
        RepairEvaluation(
            order_id=order.id,
            user_id=user.id,
            staff_id=order.repair_staff_id,
            rating=payload.rating,
            tags=payload.tags,
            content=payload.content,
        )
    )
    _log(db, order, user, "evaluate", before, order.status, f"评价 {payload.rating} 星")

    if order.repair_staff_id:
        staff = db.get(RepairStaff, order.repair_staff_id)
        if staff:
            staff.completed_count += 1
            avg_rating = db.scalar(
                select(func.avg(RepairEvaluation.rating)).where(RepairEvaluation.staff_id == staff.id)
            )
            staff.rating = round(float(avg_rating or payload.rating), 2)
            staff_user = db.get(User, staff.user_id)
            if staff_user:
                notify(db, staff_user.id, "收到新的服务评价",
                       f"工单 {order.order_no} 获得 {payload.rating} 星评价。",
                       type="evaluation", order_id=order.id)
    db.commit()
    db.refresh(order)
    _invalidate_stats()
    return order


def reopen_order(db: Session, order_id: int, payload: OrderReopen, user: User) -> RepairOrder:
    order = db.get(RepairOrder, order_id)
    if not order:
        raise NotFoundError("工单不存在")
    if order.user_id != user.id:
        raise PermissionDenied("只能对自己的工单申请重开")
    if order.status not in (OrderStatus.COMPLETED.value, OrderStatus.PENDING_CONFIRM.value):
        raise ConflictError("当前状态不允许申请重开")
    before = order.status
    order.status = OrderStatus.PROCESSING.value
    order.reopen_count += 1
    order.finish_time = None
    _log(db, order, user, "reopen", before, order.status, payload.reason)
    db.add(
        RepairRecord(
            order_id=order.id,
            staff_id=order.repair_staff_id,
            record_type=RecordType.REOPEN.value,
            content=f"用户申请重新处理：{payload.reason}",
            images=[],
        )
    )
    notify_many(db, _admin_ids(db), "工单申请重开",
                f"工单 {order.order_no} 被申请重新处理：{payload.reason}", type="order", order_id=order.id)
    if order.repair_staff_id:
        staff = db.get(RepairStaff, order.repair_staff_id)
        if staff:
            notify(db, staff.user_id, "工单需要重新处理",
                   f"工单 {order.order_no}：{payload.reason}", type="order", order_id=order.id)
    db.commit()
    db.refresh(order)
    _invalidate_stats()
    return order


def create_complaint(db: Session, order_id: int, reason: str, user: User) -> Complaint:
    order = db.get(RepairOrder, order_id)
    if not order:
        raise NotFoundError("工单不存在")
    if order.user_id != user.id:
        raise PermissionDenied("只能投诉自己的工单")
    existing = OrderRepository(db).complaint(order.id)
    if existing and existing.status == "open":
        raise ConflictError("该工单已有待处理的投诉")
    complaint = Complaint(order_id=order.id, user_id=user.id, reason=reason, status="open")
    db.add(complaint)
    _log(db, order, user, "complaint", order.status, order.status, reason[:100])
    notify_many(db, _admin_ids(db), "收到新的投诉",
                f"工单 {order.order_no} 收到投诉：{reason[:60]}", type="order", order_id=order.id)
    db.commit()
    db.refresh(complaint)
    return complaint


def handle_complaint(db: Session, complaint_id: int, result: str, reopen: bool, admin: User) -> Complaint:
    complaint = db.get(Complaint, complaint_id)
    if not complaint:
        raise NotFoundError("投诉不存在")
    if complaint.status == "handled":
        raise ConflictError("该投诉已处理")
    complaint.status = "handled"
    complaint.handle_result = result
    complaint.handled_by = admin.id
    complaint.handled_at = now()
    order = db.get(RepairOrder, complaint.order_id)
    if order:
        _log(db, order, admin, "complaint_handle", order.status, order.status, result[:100])
        notify(db, complaint.user_id, "投诉已处理",
               f"工单 {order.order_no} 的投诉已处理：{result[:60]}", type="order", order_id=order.id)
        if reopen and order.status in (OrderStatus.COMPLETED.value, OrderStatus.PENDING_CONFIRM.value):
            before = order.status
            order.status = OrderStatus.PROCESSING.value
            order.reopen_count += 1
            order.finish_time = None
            _log(db, order, admin, "reopen", before, order.status, f"投诉处理决定重开：{result[:80]}")
            if order.repair_staff_id:
                staff = db.get(RepairStaff, order.repair_staff_id)
                if staff:
                    notify(db, staff.user_id, "工单需要重新处理",
                           f"工单 {order.order_no} 因投诉被重新开启。", type="order", order_id=order.id)
    db.commit()
    db.refresh(complaint)
    _invalidate_stats()
    return complaint


def list_complaints(db: Session, *, status: str | None, page: int, size: int) -> tuple[list[dict], int]:
    rows, total = ComplaintRepository(db).list(status=status, page=page, size=size)
    result = []
    for item in rows:
        order = db.get(RepairOrder, item.order_id)
        user = db.get(User, item.user_id)
        result.append(
            {
                "id": item.id,
                "order_id": item.order_id,
                "order_no": order.order_no if order else "",
                "building": order.building if order else "",
                "user_name": user.real_name if user else "",
                "reason": item.reason,
                "status": item.status,
                "handle_result": item.handle_result,
                "created_at": item.created_at,
                "handled_at": item.handled_at,
            }
        )
    return result, total

def list_order_logs(db: Session, *, page: int = 1, size: int = 20,
                    action: str | None = None) -> tuple[list[dict], int]:
    """管理员查看全站业务操作日志。"""
    from app.models.order import RepairOrderLog

    stmt = select(RepairOrderLog)
    if action:
        stmt = stmt.where(RepairOrderLog.action == action)
    repo = OrderRepository(db)
    rows, total = repo.paginate(stmt.order_by(RepairOrderLog.id.desc()), page, size)
    result = []
    for log in rows:
        order = db.get(RepairOrder, log.order_id)
        result.append(
            {
                "id": log.id,
                "order_id": log.order_id,
                "order_no": order.order_no if order else "",
                "action": log.action,
                "action_label": ACTION_LABELS.get(log.action, log.action),
                "operator_name": log.operator_name,
                "from_status": log.from_status,
                "to_status": log.to_status,
                "remark": log.remark,
                "created_at": log.created_at,
            }
        )
    return result, total
