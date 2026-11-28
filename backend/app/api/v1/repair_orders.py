"""报修工单接口（开发文档 §8.2）。"""
from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import AdminUser, PageParams, get_current_user
from app.infrastructure.database import get_db
from app.models.user import User
from app.schemas.common import MessageResponse, Page
from app.schemas.order import (
    ComplaintCreate,
    ComplaintHandle,
    OrderCancel,
    OrderComplete,
    OrderCreate,
    OrderDetail,
    OrderDispatch,
    OrderEvaluate,
    OrderListItem,
    OrderProgress,
    OrderReopen,
    OrderReview,
    OrderUpdate,
)
from app.services import order_service

router = APIRouter(tags=["工单"])


@router.post("/repair-orders", response_model=OrderDetail, summary="提交报修")
def create_order(payload: OrderCreate, user: User = Depends(get_current_user),
                 db: Session = Depends(get_db)):
    order = order_service.create_order(db, payload, user)
    return order_service.serialize_detail(db, order, user)


@router.get("/repair-orders", response_model=Page[OrderListItem], summary="工单列表")
def list_orders(
    status: str | None = Query(None),
    category: str | None = Query(None),
    urgency: str | None = Query(None),
    keyword: str | None = Query(None),
    customer_id: int | None = Query(None, description="管理员按报修人筛选"),
    staff_id: int | None = Query(None, description="管理员按维修人员筛选"),
    date_from: datetime | None = Query(None),
    date_to: datetime | None = Query(None),
    pager: PageParams = Depends(),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    items, total = order_service.list_orders(
        db, user, status=status, category=category, urgency=urgency, keyword=keyword,
        customer_id=customer_id, staff_id=staff_id, date_from=date_from, date_to=date_to,
        page=pager.page, size=pager.size,
    )
    return {"items": items, "total": total, "page": pager.page, "size": pager.size}


@router.get("/repair-orders/{order_id}", response_model=OrderDetail, summary="工单详情")
def get_order(order_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return order_service.get_detail(db, order_id, user)


@router.put("/repair-orders/{order_id}", response_model=OrderDetail, summary="修改工单")
def update_order(order_id: int, payload: OrderUpdate, user: User = Depends(get_current_user),
                 db: Session = Depends(get_db)):
    order = order_service.update_order(db, order_id, payload, user)
    return order_service.serialize_detail(db, order, user)


@router.post("/repair-orders/{order_id}/cancel", response_model=OrderDetail, summary="取消工单")
def cancel_order(order_id: int, payload: OrderCancel, user: User = Depends(get_current_user),
                 db: Session = Depends(get_db)):
    order = order_service.cancel_order(db, order_id, payload, user)
    return order_service.serialize_detail(db, order, user)


@router.post("/repair-orders/{order_id}/review", response_model=OrderDetail, summary="审核工单（管理员）")
def review_order(order_id: int, payload: OrderReview, admin: User = AdminUser,
                 db: Session = Depends(get_db)):
    order = order_service.review_order(db, order_id, payload, admin)
    return order_service.serialize_detail(db, order, admin)


@router.post("/repair-orders/{order_id}/dispatch", response_model=OrderDetail, summary="派单（管理员）")
def dispatch_order(order_id: int, payload: OrderDispatch, admin: User = AdminUser,
                   db: Session = Depends(get_db)):
    order = order_service.dispatch_order(db, order_id, payload, admin)
    return order_service.serialize_detail(db, order, admin)


@router.post("/repair-orders/{order_id}/accept", response_model=OrderDetail, summary="接单（维修人员）")
def accept_order(order_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    order = order_service.accept_order(db, order_id, user)
    return order_service.serialize_detail(db, order, user)


@router.post("/repair-orders/{order_id}/progress", response_model=OrderDetail, summary="更新维修进度")
def add_progress(order_id: int, payload: OrderProgress, user: User = Depends(get_current_user),
                 db: Session = Depends(get_db)):
    order = order_service.add_progress(db, order_id, payload, user)
    return order_service.serialize_detail(db, order, user)


@router.post("/repair-orders/{order_id}/complete", response_model=OrderDetail, summary="提交维修结果")
def complete_order(order_id: int, payload: OrderComplete, user: User = Depends(get_current_user),
                   db: Session = Depends(get_db)):
    order = order_service.complete_order(db, order_id, payload, user)
    return order_service.serialize_detail(db, order, user)


@router.post("/repair-orders/{order_id}/evaluate", response_model=OrderDetail, summary="验收评价")
def evaluate_order(order_id: int, payload: OrderEvaluate, user: User = Depends(get_current_user),
                   db: Session = Depends(get_db)):
    order = order_service.evaluate_order(db, order_id, payload, user)
    return order_service.serialize_detail(db, order, user)


@router.post("/repair-orders/{order_id}/reopen", response_model=OrderDetail, summary="申请重开")
def reopen_order(order_id: int, payload: OrderReopen, user: User = Depends(get_current_user),
                 db: Session = Depends(get_db)):
    order = order_service.reopen_order(db, order_id, payload, user)
    return order_service.serialize_detail(db, order, user)


@router.post("/repair-orders/{order_id}/complaint", response_model=MessageResponse, summary="提交投诉")
def create_complaint(order_id: int, payload: ComplaintCreate, user: User = Depends(get_current_user),
                     db: Session = Depends(get_db)):
    order_service.create_complaint(db, order_id, payload.reason, user)
    return {"message": "投诉已提交，管理员会尽快处理"}


@router.get("/complaints", summary="投诉列表（管理员）")
def list_complaints(status: str | None = Query(None), pager: PageParams = Depends(),
                    _: User = AdminUser, db: Session = Depends(get_db)):
    items, total = order_service.list_complaints(db, status=status, page=pager.page, size=pager.size)
    return {"items": items, "total": total, "page": pager.page, "size": pager.size}


@router.post("/complaints/{complaint_id}/handle", response_model=MessageResponse, summary="处理投诉")
def handle_complaint(complaint_id: int, payload: ComplaintHandle, admin: User = AdminUser,
                     db: Session = Depends(get_db)):
    order_service.handle_complaint(db, complaint_id, payload.result, payload.reopen, admin)
    return {"message": "投诉已处理"}

@router.get("/operation-logs", summary="业务操作日志（管理员）")
def list_logs(action: str | None = Query(None), pager: PageParams = Depends(),
              _: User = AdminUser, db: Session = Depends(get_db)):
    items, total = order_service.list_order_logs(db, page=pager.page, size=pager.size, action=action)
    return {"items": items, "total": total, "page": pager.page, "size": pager.size}
