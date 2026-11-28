"""ORM 实体汇总：导入本包即可确保所有表注册到 Base.metadata。"""
from app.models.agent import AgentMessage, AgentSession, RepairKnowledge
from app.models.base import Base, TimestampMixin
from app.models.facility import CampusBuilding, Facility
from app.models.notification import FileAttachment, Notification
from app.models.operation import OperationAuditLog, OperationAuthorization, OperationRequest
from app.models.order import Complaint, RepairEvaluation, RepairOrder, RepairOrderLog, RepairRecord
from app.models.support import SupportMessage, SupportSession
from app.models.user import RefreshToken, RepairStaff, User

__all__ = [
    "Base",
    "TimestampMixin",
    "User",
    "RepairStaff",
    "RefreshToken",
    "CampusBuilding",
    "Facility",
    "RepairOrder",
    "RepairRecord",
    "RepairOrderLog",
    "RepairEvaluation",
    "Complaint",
    "Notification",
    "FileAttachment",
    "AgentSession",
    "AgentMessage",
    "RepairKnowledge",
    "OperationRequest",
    "OperationAuthorization",
    "OperationAuditLog",
    "SupportSession",
    "SupportMessage",
]
