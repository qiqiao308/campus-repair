"""站内通知接口。"""
from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import PageParams, get_current_user
from app.infrastructure.database import get_db
from app.models.notification import Notification
from app.models.user import User
from app.repositories.misc import NotificationRepository
from app.schemas.common import MessageResponse, Page
from app.schemas.notification import NotificationOut, UnreadCount

router = APIRouter(prefix="/notifications", tags=["通知"])


@router.get("", response_model=Page[NotificationOut], summary="通知列表")
def list_notifications(
    unread_only: bool = Query(False),
    pager: PageParams = Depends(),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows, total = NotificationRepository(db).list_for_user(
        user.id, unread_only=unread_only, page=pager.page, size=pager.size
    )
    return {"items": rows, "total": total, "page": pager.page, "size": pager.size}


@router.get("/unread-count", response_model=UnreadCount, summary="未读数量")
def unread_count(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return {"count": NotificationRepository(db).unread_count(user.id)}


@router.post("/{notification_id}/read", response_model=MessageResponse, summary="标记已读")
def mark_read(notification_id: int, user: User = Depends(get_current_user),
              db: Session = Depends(get_db)):
    item = db.get(Notification, notification_id)
    if item and item.user_id == user.id:
        item.is_read = True
        db.commit()
    return {"message": "已标记为已读"}


@router.post("/read-all", response_model=MessageResponse, summary="全部已读")
def mark_all_read(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    db.query(Notification).filter(
        Notification.user_id == user.id, Notification.is_read.is_(False)
    ).update({Notification.is_read: True})
    db.commit()
    return {"message": "已全部标记为已读"}
