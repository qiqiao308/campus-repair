"""人工客服会话业务。"""
from __future__ import annotations

from datetime import datetime
from typing import Sequence

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.enums import Role, SupportSessionStatus
from app.core.exceptions import ConflictError, NotFoundError, PermissionDenied
from app.models.support import SupportMessage, SupportSession
from app.models.user import User
from app.repositories.misc import SupportRepository
from app.services.notification_service import notify


def _serialize(session: SupportSession) -> dict:
    return {
        "id": session.id,
        "subject": session.subject,
        "status": session.status,
        "status_label": SupportSessionStatus(session.status).label,
        "customer_id": session.customer_id,
        "customer_name": session.customer.real_name if session.customer else "",
        "support_id": session.support_id,
        "support_name": session.supporter.real_name if session.supporter else None,
        "last_message": session.last_message,
        "created_at": session.created_at,
        "updated_at": session.updated_at,
    }


def create_session(db: Session, customer: User, subject: str, message: str) -> SupportSession:
    session = SupportSession(
        customer_id=customer.id,
        subject=subject,
        status=SupportSessionStatus.QUEUED.value,
        last_message=message[:120],
    )
    db.add(session)
    db.flush()
    db.add(
        SupportMessage(
            session_id=session.id,
            sender_id=customer.id,
            sender_role=customer.role,
            content=message,
        )
    )
    for uid in db.scalars(
        select(User.id).where(User.role == Role.SUPPORT.value, User.status == "active")
    ).all():
        notify(db, uid, "新的客服咨询", f"{customer.real_name}：{subject}", type="system")
    db.commit()
    db.refresh(session)
    return session


def list_sessions(db: Session, user: User, status: str | None) -> list[dict]:
    repo = SupportRepository(db)
    if user.role == Role.STUDENT.value:
        rows, _ = repo.list(customer_id=user.id, status=status, page=1, size=50)
    elif user.role == Role.SUPPORT.value:
        rows, _ = repo.list(status=status, page=1, size=80)
        rows = sorted(rows, key=lambda item: (item.status == SupportSessionStatus.CLOSED.value, -item.id))
    elif user.role == Role.ADMIN.value:
        rows, _ = repo.list(status=status, page=1, size=80)
    else:
        raise PermissionDenied()
    return [_serialize(row) for row in rows]


def _get(db: Session, session_id: int, user: User) -> SupportSession:
    session = SupportRepository(db).get_detail(session_id)
    if not session:
        raise NotFoundError("会话不存在")
    if user.role == Role.STUDENT.value and session.customer_id != user.id:
        raise PermissionDenied()
    if user.role == Role.REPAIRER.value:
        raise PermissionDenied()
    return session


def get_detail(db: Session, session_id: int, user: User) -> dict:
    session = _get(db, session_id, user)
    repo = SupportRepository(db)
    messages = []
    for row in repo.messages(session_id):
        sender = db.get(User, row.sender_id)
        messages.append(
            {
                "id": row.id,
                "session_id": row.session_id,
                "sender_id": row.sender_id,
                "sender_role": row.sender_role,
                "sender_name": sender.real_name if sender else "",
                "content": row.content,
                "created_at": row.created_at,
            }
        )
    data = _serialize(session)
    data["messages"] = messages
    data["can_reply"] = (
        user.role in (Role.SUPPORT.value, Role.ADMIN.value) and session.status != SupportSessionStatus.CLOSED.value
    ) or (user.id == session.customer_id and session.status != SupportSessionStatus.CLOSED.value)
    return data


def send_message(db: Session, session_id: int, user: User, content: str) -> dict:
    session = _get(db, session_id, user)
    if session.status == SupportSessionStatus.CLOSED.value:
        raise ConflictError("会话已结束，无法继续发送消息")
    if user.role == Role.SUPPORT.value and session.support_id is None:
        session.support_id = user.id
        session.status = SupportSessionStatus.ACTIVE.value
    message = SupportMessage(
        session_id=session.id,
        sender_id=user.id,
        sender_role=user.role,
        content=content,
    )
    db.add(message)
    session.last_message = content[:120]
    session.updated_at = datetime.now()

    if user.id == session.customer_id and session.support_id:
        notify(db, session.support_id, "客户回复了咨询", content[:80], type="system")
    elif user.role in (Role.SUPPORT.value, Role.ADMIN.value):
        notify(db, session.customer_id, "客服回复了你", content[:80], type="system")
    db.commit()
    db.refresh(message)
    return {
        "id": message.id,
        "session_id": message.session_id,
        "sender_id": message.sender_id,
        "sender_role": message.sender_role,
        "sender_name": user.real_name,
        "content": message.content,
        "created_at": message.created_at,
    }


def claim(db: Session, session_id: int, support: User) -> dict:
    session = _get(db, session_id, support)
    if session.status == SupportSessionStatus.CLOSED.value:
        raise ConflictError("会话已结束")
    if session.support_id and session.support_id != support.id:
        raise ConflictError("该会话已被其他客服接入")
    session.support_id = support.id
    session.status = SupportSessionStatus.ACTIVE.value
    db.add(
        SupportMessage(
            session_id=session.id,
            sender_id=support.id,
            sender_role=support.role,
            content=f"客服 {support.real_name} 已接入，请描述你遇到的问题。",
        )
    )
    notify(db, session.customer_id, "客服已接入", f"{support.real_name} 正在为你服务。", type="system")
    db.commit()
    return _serialize(session)


def close(db: Session, session_id: int, user: User) -> dict:
    session = _get(db, session_id, user)
    session.status = SupportSessionStatus.CLOSED.value
    db.commit()
    return _serialize(session)
