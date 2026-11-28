"""人工客服代客操作：申请 → 客户授权 → 执行 → 审计。

安全约束（开发文档 §4.13）：
1. 授权与具体操作、操作对象、参数快照绑定，不能扩大为长期授权；
2. 授权有有效期，客户可随时撤销；
3. 执行时必须逐项校验，任一不满足即拒绝并留痕；
4. 客服不能借此绕过审核、派单等管理员权限。
"""
from __future__ import annotations

import hashlib
import json
import secrets
from datetime import datetime, timedelta
from typing import Any, Sequence

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.enums import OperationStatus, OperationType, OrderStatus, Role, UserStatus
from app.core.exceptions import AppError, AuthError, ConflictError, ErrCode, NotFoundError, PermissionDenied
from app.models.base import now
from app.models.operation import OperationAuditLog, OperationAuthorization, OperationRequest
from app.models.order import RepairOrder
from app.models.user import User
from app.repositories.misc import AuditLogRepository, OperationRepository
from app.repositories.user import UserRepository
from app.schemas.agent import RepairDraft
from app.schemas.operation import OperationRequestCreate
from app.schemas.order import OrderCreate, OrderUpdate
from app.services import order_service
from app.services.notification_service import notify, notify_many

#: 授权有效期（分钟）
AUTH_TTL_MINUTES = 30

REQUIRED_PARAMS: dict[str, tuple[str, ...]] = {
    OperationType.CREATE_REPAIR.value: ("building", "fault_category", "fault_description"),
    OperationType.UPDATE_ORDER.value: (),
    OperationType.SUPPLEMENT_ORDER.value: ("content",),
    OperationType.QUERY_ORDER.value: (),
}

PARAM_LABELS = {
    "building": "报修楼栋",
    "floor": "楼层",
    "room": "房间",
    "facility_id": "设施",
    "fault_category": "故障分类",
    "fault_description": "故障描述",
    "urgency": "紧急程度",
    "content": "补充说明",
    "images": "现场照片",
}


def _params_hash(params: dict[str, Any]) -> str:
    raw = json.dumps(params, ensure_ascii=False, sort_keys=True, default=str)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _summary(params: dict[str, Any]) -> list[dict[str, str]]:
    items = []
    for key, value in params.items():
        if value in (None, "", [], {}):
            continue
        label = PARAM_LABELS.get(key, key)
        if isinstance(value, list):
            value = f"{len(value)} 张"
        items.append({"label": label, "value": str(value)})
    return items


def _target_title(db: Session, request: OperationRequest) -> str:
    if request.target_id:
        order = db.get(RepairOrder, request.target_id)
        if order:
            return f"{order.order_no} · {order.building} {order.room}"
        return f"工单 #{request.target_id}"
    params = request.operation_params or {}
    if params.get("building"):
        return f"{params.get('building')} {params.get('room', '')}".strip()
    return "—"


def _serialize(db: Session, request: OperationRequest, user: User) -> dict:
    auth = request.authorization
    expired = bool(auth and auth.expires_at and auth.expires_at < now())
    item = {
        "id": request.id,
        "request_no": request.request_no,
        "customer_id": request.customer_id,
        "customer_name": request.customer.real_name if request.customer else "",
        "operator_id": request.operator_id,
        "operator_name": request.operator.real_name if request.operator else "",
        "operation_type": request.operation_type,
        "operation_label": request.operation_label,
        "target_id": request.target_id,
        "target_title": _target_title(db, request),
        "operation_params": request.operation_params or {},
        "params_summary": _summary(request.operation_params or {}),
        "reason": request.reason,
        "status": request.status,
        "status_label": OperationStatus(request.status).label if OperationStatus.has(request.status) else request.status,
        "execution_result": request.execution_result,
        "authorized_at": request.authorized_at,
        "executed_at": request.executed_at,
        "expires_at": auth.expires_at if auth else None,
        "expired": expired,
        "created_at": request.created_at,
        "can": {
            "authorize": user.id == request.customer_id
            and request.status == OperationStatus.PENDING.value,
            "reject": user.id == request.customer_id
            and request.status == OperationStatus.PENDING.value,
            "revoke": user.id == request.customer_id
            and request.status == OperationStatus.AUTHORIZED.value
            and not expired,
            "execute": request.status == OperationStatus.AUTHORIZED.value
            and not expired
            and (user.id == request.operator_id or user.role == Role.ADMIN.value),
        },
    }
    return item


# ---------------- 申请 ----------------
def create_request(db: Session, payload: OperationRequestCreate, operator: User) -> OperationRequest:
    if operator.role not in (Role.SUPPORT.value, Role.ADMIN.value):
        raise PermissionDenied("只有客服人员可以发起代客操作申请")

    customer = None
    if payload.customer_id:
        customer = db.get(User, payload.customer_id)
    elif payload.customer_username:
        customer = UserRepository(db).get_by_username(payload.customer_username)
    if not customer:
        raise NotFoundError("客户不存在")
    if customer.role != Role.STUDENT.value:
        raise AppError("代客操作仅面向学生客户")
    if customer.status != UserStatus.ACTIVE.value:
        raise AppError("该客户账号已停用")

    params = dict(payload.params or {})
    target_id = payload.target_id

    # 允许客服直接按工单编号指定对象，避免客服浏览客户全部数据
    order_no = params.pop("order_no", None)
    if order_no and not target_id:
        order = order_service.get_by_no(db, str(order_no))
        target_id = order.id
    if target_id:
        order = db.get(RepairOrder, target_id)
        if not order:
            raise NotFoundError("工单不存在")
        if order.user_id != customer.id:
            raise PermissionDenied("该工单不属于指定客户")
        params.setdefault("order_no", order.order_no)

    missing = [key for key in REQUIRED_PARAMS.get(payload.operation_type, ()) if not params.get(key)]
    if missing:
        labels = "、".join(PARAM_LABELS.get(k, k) for k in missing)
        raise AppError(f"缺少必要参数：{labels}")

    if payload.operation_type == OperationType.UPDATE_ORDER.value:
        if not params.get("fault_description") and not params.get("urgency") and not params.get("content"):
            raise AppError("请至少填写一项要修改的内容")
        if target_id:
            order = db.get(RepairOrder, target_id)
            if order and order.status != OrderStatus.PENDING_REVIEW.value:
                raise ConflictError("工单已进入处理流程，客服不能代为修改")

    if payload.operation_type == OperationType.CREATE_REPAIR.value:
        from app.core.enums import FaultCategory, Urgency

        if not FaultCategory.has(params.get("fault_category")):
            raise AppError("未知的故障分类")
        if params.get("urgency") and not Urgency.has(params["urgency"]):
            raise AppError("未知的紧急程度")

    # 同一客服对同一客户不宜堆积过多未处理申请
    pending_count = db.scalar(
        select(OperationRequest.id)
        .where(
            OperationRequest.operator_id == operator.id,
            OperationRequest.customer_id == customer.id,
            OperationRequest.status == OperationStatus.PENDING.value,
        )
        .limit(1)
    )
    if pending_count:
        raise ConflictError("该客户已有待授权申请，请等待客户处理后再发起")

    request = OperationRequest(
        request_no=f"OP{now().strftime('%Y%m%d')}{secrets.randbelow(9000) + 1000}",
        customer_id=customer.id,
        operator_id=operator.id,
        operation_type=payload.operation_type,
        target_id=target_id,
        operation_params=params,
        reason=payload.reason,
        status=OperationStatus.PENDING.value,
    )
    db.add(request)
    db.flush()
    notify(
        db, customer.id, "客服申请代您操作",
        f"{operator.real_name} 申请为您执行「{request.operation_label}」，请前往授权管理确认。",
        type="authorization", order_id=target_id if target_id else None,
    )
    db.commit()
    db.refresh(request)
    return request


# ---------------- 查询 ----------------
def list_requests(db: Session, user: User, *, scope: str = "auto", status: str | None = None,
                  page: int = 1, size: int = 10) -> tuple[list[dict], int]:
    repo = OperationRepository(db)
    customer_id = operator_id = None
    if user.role == Role.STUDENT.value:
        customer_id = user.id
    elif user.role == Role.SUPPORT.value:
        operator_id = user.id
    elif user.role == Role.ADMIN.value:
        customer_id = None
        operator_id = user.id if scope == "mine" else None
    else:
        raise PermissionDenied("无权查看代客操作记录")
    rows, total = repo.list(customer_id=customer_id, operator_id=operator_id, status=status, page=page, size=size)
    return [_serialize(db, row, user) for row in rows], total


def get_request(db: Session, request_id: int, user: User) -> dict:
    request = OperationRepository(db).get_detail(request_id)
    if not request:
        raise NotFoundError("代客操作申请不存在")
    if user.role not in (Role.ADMIN.value,) and user.id not in (request.customer_id, request.operator_id):
        raise PermissionDenied()
    return _serialize(db, request, user)


def pending_count(db: Session, user: User) -> int:
    if user.role != Role.STUDENT.value:
        return 0
    return OperationRepository(db).pending_for_customer(user.id)


# ---------------- 客户授权 ----------------
def authorize(db: Session, request_id: int, user: User) -> OperationRequest:
    request = OperationRepository(db).get_detail(request_id)
    if not request:
        raise NotFoundError("代客操作申请不存在")
    if request.customer_id != user.id:
        raise PermissionDenied("只有客户本人可以授权")
    if request.status == OperationStatus.AUTHORIZED.value:
        raise ConflictError("该申请已授权")
    if request.status != OperationStatus.PENDING.value:
        raise ConflictError("该申请当前不可授权")

    expires_at = now() + timedelta(minutes=AUTH_TTL_MINUTES)
    scope = {
        "operation_type": request.operation_type,
        "target_id": request.target_id,
        "params_hash": _params_hash(request.operation_params or {}),
        "one_time": True,
    }
    if request.authorization:
        request.authorization.authorized = True
        request.authorization.scope = scope
        request.authorization.authorized_at = now()
        request.authorization.expires_at = expires_at
        request.authorization.revoked_at = None
    else:
        db.add(
            OperationAuthorization(
                request_id=request.id,
                customer_id=user.id,
                authorized=True,
                scope=scope,
                authorized_at=now(),
                expires_at=expires_at,
            )
        )
    request.status = OperationStatus.AUTHORIZED.value
    request.authorized_at = now()
    notify(
        db, request.operator_id, "客户已授权代客操作",
        f"申请 {request.request_no}（{request.operation_label}）已获客户授权，请在有效期内执行。",
        type="authorization", order_id=request.target_id,
    )
    db.commit()
    db.refresh(request)
    return request


def reject(db: Session, request_id: int, user: User, remark: str | None = None) -> OperationRequest:
    request = OperationRepository(db).get_detail(request_id)
    if not request:
        raise NotFoundError("代客操作申请不存在")
    if request.customer_id != user.id:
        raise PermissionDenied("只有客户本人可以拒绝")
    if request.status != OperationStatus.PENDING.value:
        raise ConflictError("该申请当前不可拒绝")
    request.status = OperationStatus.REJECTED.value
    db.add(
        OperationAuthorization(
            request_id=request.id,
            customer_id=user.id,
            authorized=False,
            scope={},
            authorized_at=now(),
            expires_at=now(),
        )
    )
    notify(
        db, request.operator_id, "客户拒绝了代客操作",
        f"申请 {request.request_no} 被拒绝" + (f"：{remark}" if remark else "。"),
        type="authorization", order_id=request.target_id,
    )
    db.commit()
    db.refresh(request)
    return request


def revoke(db: Session, request_id: int, user: User) -> OperationRequest:
    request = OperationRepository(db).get_detail(request_id)
    if not request:
        raise NotFoundError("代客操作申请不存在")
    if request.customer_id != user.id:
        raise PermissionDenied("只有客户本人可以撤销授权")
    if request.status != OperationStatus.AUTHORIZED.value:
        raise ConflictError("该申请当前没有可撤销的授权")
    request.status = OperationStatus.REVOKED.value
    if request.authorization:
        request.authorization.revoked_at = now()
    notify(
        db, request.operator_id, "客户撤销了授权",
        f"申请 {request.request_no} 的授权已被客户撤销，请停止操作。",
        type="authorization", order_id=request.target_id,
    )
    db.commit()
    db.refresh(request)
    return request


# ---------------- 执行 ----------------
def _audit(db: Session, request: OperationRequest, result: str, detail: str | None,
           before: dict | None = None, after: dict | None = None) -> None:
    db.add(
        OperationAuditLog(
            request_id=request.id,
            operator_id=request.operator_id,
            customer_id=request.customer_id,
            operation_type=request.operation_type,
            operation_result=result,
            before_data=before,
            after_data=after,
            detail=detail,
        )
    )


def execute(db: Session, request_id: int, operator: User) -> dict:
    request = OperationRepository(db).get_detail(request_id)
    if not request:
        raise NotFoundError("代客操作申请不存在")
    if operator.role not in (Role.SUPPORT.value, Role.ADMIN.value):
        raise PermissionDenied("只有客服人员可以执行代客操作")
    if operator.id != request.operator_id and operator.role != Role.ADMIN.value:
        raise PermissionDenied("只能执行自己发起的代客操作")

    # 1. 申请状态
    if request.status == OperationStatus.EXPIRED.value:
        raise ConflictError("授权已过期，请重新发起申请")
    if request.status == OperationStatus.EXECUTED.value:
        raise ConflictError("该授权已使用，不能重复执行")
    if request.status != OperationStatus.AUTHORIZED.value:
        raise ConflictError("该申请尚未获得客户授权")

    # 2. 授权记录
    auth = request.authorization
    if not auth or not auth.authorized:
        raise PermissionDenied("缺少有效的客户授权")
    if auth.revoked_at is not None:
        raise ConflictError("客户已撤销授权")
    if auth.expires_at <= now():
        request.status = OperationStatus.EXPIRED.value
        _audit(db, request, "denied", "授权已过期")
        db.commit()
        raise ConflictError("授权已过期，请重新发起申请")

    # 3. 校验授权范围与参数快照
    scope = auth.scope or {}
    if scope.get("operation_type") != request.operation_type:
        raise PermissionDenied("操作类型与授权范围不一致")
    if scope.get("target_id") != request.target_id:
        raise PermissionDenied("操作对象与授权范围不一致")
    if scope.get("params_hash") != _params_hash(request.operation_params or {}):
        raise PermissionDenied("操作参数在授权后发生变化，已拒绝执行")

    customer = db.get(User, request.customer_id)
    if not customer or customer.status != UserStatus.ACTIVE.value:
        raise ConflictError("客户账号状态异常")

    before_data: dict[str, Any] = {}
    after_data: dict[str, Any] = {}
    result_message = ""

    try:
        if request.operation_type == OperationType.CREATE_REPAIR.value:
            params = request.operation_params
            order = order_service.create_order(
                db,
                OrderCreate(
                    facility_id=params.get("facility_id"),
                    building=params["building"],
                    floor=str(params.get("floor") or "1"),
                    room=str(params.get("room") or ""),
                    fault_category=params["fault_category"],
                    fault_description=params["fault_description"],
                    urgency=params.get("urgency") or "normal",
                    images=params.get("images") or [],
                ),
                customer,
                source="support",
                actor=operator,
            )
            result_message = f"已为客户创建工单 {order.order_no}"

        elif request.operation_type == OperationType.UPDATE_ORDER.value:
            order = db.get(RepairOrder, request.target_id)
            if not order:
                raise NotFoundError("工单不存在")
            before_data = {
                "order_no": order.order_no,
                "fault_description": order.fault_description,
                "urgency": order.urgency,
                "status": order.status,
            }
            payload = OrderUpdate(
                fault_description=request.operation_params.get("fault_description"),
                urgency=request.operation_params.get("urgency"),
            )
            order_service.update_order(db, order.id, payload, customer, actor=operator)
            after_data = {
                "order_no": order.order_no,
                "fault_description": order.fault_description,
                "urgency": order.urgency,
                "status": order.status,
            }
            result_message = f"已协助修改工单 {order.order_no}"

        elif request.operation_type == OperationType.SUPPLEMENT_ORDER.value:
            order = db.get(RepairOrder, request.target_id)
            if not order:
                raise NotFoundError("工单不存在")
            before_data = {"order_no": order.order_no, "fault_description": order.fault_description}
            content = request.operation_params.get("content", "")
            order_service.update_order(
                db, order.id,
                OrderUpdate(fault_description=f"{order.fault_description}\n补充：{content}"[:1000]),
                customer, actor=operator,
            )
            after_data = {"order_no": order.order_no, "fault_description": order.fault_description}
            result_message = f"已为工单 {order.order_no} 补充说明"

        elif request.operation_type == OperationType.QUERY_ORDER.value:
            order = db.get(RepairOrder, request.target_id)
            if not order:
                raise NotFoundError("工单不存在")
            before_data = {"order_no": order.order_no}
            after_data = {
                "order_no": order.order_no,
                "status": order.status,
                "status_label": OrderStatus(order.status).label,
                "staff_name": None,
                "finish_time": order.finish_time.isoformat() if order.finish_time else None,
            }
            if order.repair_staff_id:
                from app.models.user import RepairStaff

                staff = db.get(RepairStaff, order.repair_staff_id)
                if staff:
                    staff_user = db.get(User, staff.user_id)
                    after_data["staff_name"] = staff_user.real_name if staff_user else None
            result_message = f"已查询工单 {order.order_no}：{after_data['status_label']}"
        else:
            raise AppError("不支持的代客操作类型")
    except (AppError, NotFoundError, PermissionDenied) as exc:
        db.rollback()
        # 业务失败：记录失败审计并保留申请状态供客服重试
        request = OperationRepository(db).get_detail(request_id)
        request.status = OperationStatus.FAILED.value
        request.execution_result = str(exc)
        _audit(db, request, "failed", str(exc), before_data, after_data)
        notify(db, request.customer_id, "代客操作执行失败",
               f"申请 {request.request_no}：{exc}", type="authorization", order_id=request.target_id)
        db.commit()
        raise

    request = OperationRepository(db).get_detail(request_id)
    request.status = OperationStatus.EXECUTED.value
    request.executed_at = now()
    request.execution_result = result_message
    if request.authorization:
        request.authorization.revoked_at = now()  # 一次性授权，执行后立即失效
    _audit(db, request, "success", result_message, before_data, after_data)
    notify(db, request.customer_id, "代客操作已完成",
           f"{result_message}（由客服 {operator.real_name} 在您的授权下执行）",
           type="authorization", order_id=request.target_id)
    db.commit()
    return _serialize(db, request, operator)


def list_audit_logs(db: Session, *, page: int = 1, size: int = 10) -> tuple[list[dict], int]:
    rows, total = AuditLogRepository(db).list(page=page, size=size)
    result = []
    for row in rows:
        request = db.get(OperationRequest, row.request_id)
        result.append(
            {
                "id": row.id,
                "request_id": row.request_id,
                "request_no": request.request_no if request else "",
                "operator_name": row.operator.real_name if row.operator else "",
                "customer_name": row.customer.real_name if row.customer else "",
                "operation_type": row.operation_type,
                "operation_label": OperationType(row.operation_type).label
                if OperationType.has(row.operation_type) else row.operation_type,
                "operation_result": row.operation_result,
                "detail": row.detail,
                "before_data": row.before_data,
                "after_data": row.after_data,
                "created_at": row.created_at,
            }
        )
    return result, total


def recent_reminders(db: Session, limit: int = 3) -> list[dict]:
    """管理员首页的授权提醒。"""
    rows = list(
        db.scalars(
            select(OperationRequest)
            .where(OperationRequest.status.in_([
                OperationStatus.PENDING.value, OperationStatus.AUTHORIZED.value,
            ]))
            .order_by(OperationRequest.id.desc())
            .limit(limit)
        ).all()
    )
    return [_serialize(db, row, row.operator) for row in rows]
