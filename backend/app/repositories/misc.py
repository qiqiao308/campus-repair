"""代客操作、通知、客服会话与知识库数据访问。"""
from __future__ import annotations

from typing import Sequence

from sqlalchemy import func, or_, select
from sqlalchemy.orm import joinedload

from app.core.enums import OperationStatus
from app.models.agent import AgentMessage, AgentSession, RepairKnowledge
from app.models.notification import Notification
from app.models.operation import OperationAuditLog, OperationRequest
from app.models.support import SupportMessage, SupportSession
from app.repositories.base import BaseRepository


class OperationRepository(BaseRepository[OperationRequest]):
    model = OperationRequest

    def get_detail(self, request_id: int) -> OperationRequest | None:
        return self.db.scalar(
            select(OperationRequest)
            .options(
                joinedload(OperationRequest.customer),
                joinedload(OperationRequest.operator),
                joinedload(OperationRequest.authorization),
            )
            .where(OperationRequest.id == request_id)
        )

    def list(
        self, *, customer_id: int | None = None, operator_id: int | None = None,
        status: str | None = None, keyword: str | None = None,
        page: int = 1, size: int = 10,
    ) -> tuple[Sequence[OperationRequest], int]:
        stmt = select(OperationRequest).options(
            joinedload(OperationRequest.customer),
            joinedload(OperationRequest.operator),
            joinedload(OperationRequest.authorization),
        )
        if customer_id:
            stmt = stmt.where(OperationRequest.customer_id == customer_id)
        if operator_id:
            stmt = stmt.where(OperationRequest.operator_id == operator_id)
        if status:
            stmt = stmt.where(OperationRequest.status == status)
        if keyword:
            like = f"%{keyword}%"
            stmt = stmt.where(
                or_(OperationRequest.request_no.like(like), OperationRequest.reason.like(like))
            )
        stmt = stmt.order_by(OperationRequest.id.desc())
        return self.paginate(stmt, page, size)

    def pending_for_customer(self, customer_id: int) -> int:
        return self.db.scalar(
            select(func.count())
            .select_from(OperationRequest)
            .where(
                OperationRequest.customer_id == customer_id,
                OperationRequest.status == OperationStatus.PENDING.value,
            )
        ) or 0


class AuditLogRepository(BaseRepository[OperationAuditLog]):
    model = OperationAuditLog

    def list(self, *, page: int = 1, size: int = 10, request_id: int | None = None):
        stmt = select(OperationAuditLog).options(
            joinedload(OperationAuditLog.operator), joinedload(OperationAuditLog.customer)
        )
        if request_id:
            stmt = stmt.where(OperationAuditLog.request_id == request_id)
        stmt = stmt.order_by(OperationAuditLog.id.desc())
        return self.paginate(stmt, page, size)

    def recent(self, limit: int = 3) -> list[OperationAuditLog]:
        return list(
            self.db.scalars(select(OperationAuditLog).order_by(OperationAuditLog.id.desc()).limit(limit)).all()
        )


class NotificationRepository(BaseRepository[Notification]):
    model = Notification

    def list_for_user(self, user_id: int, *, unread_only: bool = False, page: int = 1, size: int = 10):
        stmt = select(Notification).where(Notification.user_id == user_id)
        if unread_only:
            stmt = stmt.where(Notification.is_read.is_(False))
        stmt = stmt.order_by(Notification.id.desc())
        return self.paginate(stmt, page, size)

    def unread_count(self, user_id: int) -> int:
        return self.db.scalar(
            select(func.count())
            .select_from(Notification)
            .where(Notification.user_id == user_id, Notification.is_read.is_(False))
        ) or 0


class AgentRepository(BaseRepository[AgentSession]):
    model = AgentSession

    def get_session(self, session_id: str, user_id: int | None = None) -> AgentSession | None:
        stmt = select(AgentSession).where(AgentSession.session_id == session_id)
        if user_id:
            stmt = stmt.where(AgentSession.user_id == user_id)
        return self.db.scalar(stmt)

    def list_sessions(self, user_id: int) -> list[AgentSession]:
        return list(
            self.db.scalars(
                select(AgentSession)
                .where(AgentSession.user_id == user_id, AgentSession.status == 1)
                .order_by(AgentSession.updated_at.desc())
            ).all()
        )

    def messages(self, session_id: str) -> list[AgentMessage]:
        return list(
            self.db.scalars(
                select(AgentMessage).where(AgentMessage.session_id == session_id).order_by(AgentMessage.id)
            ).all()
        )

    def knowledge_all(self) -> list[RepairKnowledge]:
        return list(self.db.scalars(select(RepairKnowledge).order_by(RepairKnowledge.id)).all())


class SupportRepository(BaseRepository[SupportSession]):
    model = SupportSession

    def get_detail(self, session_id: int) -> SupportSession | None:
        return self.db.scalar(
            select(SupportSession)
            .options(joinedload(SupportSession.customer), joinedload(SupportSession.supporter))
            .where(SupportSession.id == session_id)
        )

    def list(self, *, customer_id: int | None = None, support_id: int | None = None,
             status: str | None = None, page: int = 1, size: int = 20):
        stmt = select(SupportSession).options(
            joinedload(SupportSession.customer), joinedload(SupportSession.supporter)
        )
        if customer_id:
            stmt = stmt.where(SupportSession.customer_id == customer_id)
        if support_id:
            stmt = stmt.where(SupportSession.support_id == support_id)
        if status:
            stmt = stmt.where(SupportSession.status == status)
        stmt = stmt.order_by(SupportSession.updated_at.desc())
        return self.paginate(stmt, page, size)

    def messages(self, session_id: int) -> list[SupportMessage]:
        return list(
            self.db.scalars(
                select(SupportMessage)
                .where(SupportMessage.session_id == session_id)
                .order_by(SupportMessage.id)
            ).all()
        )
