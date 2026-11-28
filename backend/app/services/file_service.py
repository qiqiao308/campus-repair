"""图片附件上传与鉴权访问。"""
from __future__ import annotations

import uuid

from sqlalchemy.orm import Session

from app.core.enums import Role
from app.core.exceptions import NotFoundError, PermissionDenied
from app.infrastructure.storage import resolve_path, save_image
from app.models.notification import FileAttachment
from app.models.order import RepairOrder
from app.models.user import User
from app.services import order_service


def upload(db: Session, user: User, content: bytes, content_type: str, filename: str) -> dict:
    meta = save_image(content, content_type)
    attachment = FileAttachment(
        id=uuid.uuid4().hex,
        owner_id=user.id,
        filename=filename[:120] or meta["filename"],
        path=str(meta["relative_path"]),
        mime=str(meta["mime"]),
        size=int(meta["size"]),
    )
    db.add(attachment)
    db.commit()
    db.refresh(attachment)
    return {
        "id": attachment.id,
        "url": f"/api/v1/files/{attachment.id}",
        "size": attachment.size,
        "mime": attachment.mime,
    }


def get_for_user(db: Session, file_id: str, user: User) -> tuple:
    attachment = db.get(FileAttachment, file_id)
    if not attachment:
        raise NotFoundError("附件不存在")

    # 客服不享受无条件访问：只有与工单产生代客操作关系时才可查看现场照片
    allowed = attachment.owner_id == user.id or user.role == Role.ADMIN.value
    if not allowed and attachment.order_id:
        order = db.get(RepairOrder, attachment.order_id)
        allowed = bool(order and order_service.can_view(db, order, user))
    if not allowed:
        raise PermissionDenied("无权访问该附件")

    return attachment, resolve_path(attachment.path)
