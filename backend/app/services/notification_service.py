"""站内消息通知。"""
from __future__ import annotations

from sqlalchemy.orm import Session

from app.core.enums import NotificationType
from app.models.notification import Notification


def notify(
    db: Session, user_id: int, title: str, content: str = "",
    *, type: str = NotificationType.SYSTEM.value, order_id: int | None = None,
    commit: bool = False,
) -> Notification:
    item = Notification(
        user_id=user_id,
        type=type,
        title=title,
        content=content,
        order_id=order_id,
    )
    db.add(item)
    if commit:
        db.commit()
    return item


def notify_many(db: Session, user_ids: list[int], title: str, content: str = "",
                *, type: str = NotificationType.SYSTEM.value, order_id: int | None = None) -> None:
    for uid in user_ids:
        notify(db, uid, title, content, type=type, order_id=order_id)
