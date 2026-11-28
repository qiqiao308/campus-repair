"""代客操作接口（开发文档 §8.4）。"""
from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import AdminUser, PageParams, SupportUser, get_current_user
from app.infrastructure.database import get_db
from app.models.user import User
from app.schemas.common import Page
from app.schemas.operation import AuditLogOut, OperationAction, OperationRequestCreate, OperationRequestOut
from app.services import operation_service

router = APIRouter(tags=["代客操作"])


@router.post("/operation-requests", response_model=OperationRequestOut, summary="客服发起代操作申请")
def create_request(payload: OperationRequestCreate, support: User = SupportUser,
                   db: Session = Depends(get_db)):
    request = operation_service.create_request(db, payload, support)
    return operation_service.get_request(db, request.id, support)


@router.get("/operation-requests", response_model=Page[OperationRequestOut], summary="代操作申请列表")
def list_requests(
    status: str | None = Query(None),
    scope: str = Query("auto", description="管理员可用 all/mine"),
    pager: PageParams = Depends(),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    items, total = operation_service.list_requests(
        db, user, scope=scope, status=status, page=pager.page, size=pager.size
    )
    return {"items": items, "total": total, "page": pager.page, "size": pager.size}


@router.get("/operation-requests/pending-count", summary="待授权数量（客户）")
def pending_count(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return {"count": operation_service.pending_count(db, user)}


@router.get("/operation-requests/{request_id}", response_model=OperationRequestOut, summary="申请详情")
def get_request(request_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return operation_service.get_request(db, request_id, user)


@router.post("/operation-requests/{request_id}/authorize", response_model=OperationRequestOut,
             summary="客户同意授权")
def authorize(request_id: int, payload: OperationAction | None = None,
              user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    request = operation_service.authorize(db, request_id, user)
    return operation_service.get_request(db, request.id, user)


@router.post("/operation-requests/{request_id}/reject", response_model=OperationRequestOut,
             summary="客户拒绝授权")
def reject(request_id: int, payload: OperationAction | None = None,
           user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    request = operation_service.reject(db, request_id, user, payload.remark if payload else None)
    return operation_service.get_request(db, request.id, user)


@router.post("/operation-requests/{request_id}/revoke", response_model=OperationRequestOut,
             summary="客户撤销授权")
def revoke(request_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    request = operation_service.revoke(db, request_id, user)
    return operation_service.get_request(db, request.id, user)


@router.post("/operation-requests/{request_id}/execute", response_model=OperationRequestOut,
             summary="客服执行已授权操作")
def execute(request_id: int, support: User = SupportUser, db: Session = Depends(get_db)):
    return operation_service.execute(db, request_id, support)


@router.get("/operation-audit-logs", response_model=Page[AuditLogOut], summary="操作审计记录（管理员）")
def audit_logs(pager: PageParams = Depends(), _: User = AdminUser, db: Session = Depends(get_db)):
    items, total = operation_service.list_audit_logs(db, page=pager.page, size=pager.size)
    return {"items": items, "total": total, "page": pager.page, "size": pager.size}
