"""业务枚举：值用于数据库与接口传输，label 用于界面展示。"""
from __future__ import annotations

from enum import Enum
from typing import Any


class BaseEnum(str, Enum):
    def __str__(self) -> str:  # pragma: no cover - 便于日志
        return self.value

    @property
    def label(self) -> str:
        return LABELS.get(type(self), {}).get(self.value, self.value)

    @classmethod
    def options(cls) -> list[dict[str, str]]:
        labels = LABELS.get(cls, {})
        return [{"value": m.value, "label": labels.get(m.value, m.value)} for m in cls]

    @classmethod
    def has(cls, value: Any) -> bool:
        return isinstance(value, str) and value in cls._value2member_map_


class Role(BaseEnum):
    STUDENT = "student"
    REPAIRER = "repairer"
    SUPPORT = "support"
    ADMIN = "admin"


class UserStatus(BaseEnum):
    ACTIVE = "active"
    DISABLED = "disabled"


class WorkStatus(BaseEnum):
    ON_DUTY = "on_duty"
    OFF_DUTY = "off_duty"
    BUSY = "busy"


class OrderStatus(BaseEnum):
    """工单状态机（开发文档 §7）。"""

    PENDING_REVIEW = "pending_review"        # 待审核
    REJECTED = "rejected"                    # 审核驳回
    PENDING_DISPATCH = "pending_dispatch"    # 待派单
    PENDING_ACCEPT = "pending_accept"        # 待接单
    PROCESSING = "processing"                # 维修中
    PENDING_CONFIRM = "pending_confirm"      # 待验收
    COMPLETED = "completed"                  # 已完成
    CANCELLED = "cancelled"                  # 已取消


class Urgency(BaseEnum):
    LOW = "low"
    NORMAL = "normal"
    URGENT = "urgent"


class FaultCategory(BaseEnum):
    LIGHTING = "照明故障"
    WATER = "供水故障"
    DOOR_WINDOW = "门窗故障"
    ELECTRIC = "电器故障"
    NETWORK = "网络故障"
    HVAC = "空调故障"
    FURNITURE = "课桌椅故障"
    OTHER = "其他设施故障"


class FacilityStatus(BaseEnum):
    NORMAL = "normal"
    MAINTENANCE = "maintenance"
    DISABLED = "disabled"


class RecordType(BaseEnum):
    PROGRESS = "progress"
    RESULT = "result"
    REOPEN = "reopen"


class OperationType(BaseEnum):
    """代客操作类型（开发文档 §4.13.2）。"""

    CREATE_REPAIR = "create_repair"        # 协助提交报修
    UPDATE_ORDER = "update_order"          # 协助修改工单信息
    SUPPLEMENT_ORDER = "supplement_order"  # 协助补充报修信息
    QUERY_ORDER = "query_order"            # 协助查询工单


class OperationStatus(BaseEnum):
    PENDING = "pending"        # 待客户授权
    AUTHORIZED = "authorized"  # 已授权待执行
    REJECTED = "rejected"      # 客户拒绝
    REVOKED = "revoked"        # 客户撤销
    EXECUTED = "executed"      # 已执行
    EXPIRED = "expired"        # 授权过期
    FAILED = "failed"          # 执行失败


class SupportSessionStatus(BaseEnum):
    QUEUED = "queued"
    ACTIVE = "active"
    CLOSED = "closed"


class NotificationType(BaseEnum):
    ORDER = "order"
    DISPATCH = "dispatch"
    PROGRESS = "progress"
    EVALUATION = "evaluation"
    AUTHORIZATION = "authorization"
    SYSTEM = "system"


LABELS: dict[type, dict[str, str]] = {
    Role: {"student": "学生", "repairer": "维修人员", "support": "客服人员", "admin": "管理员"},
    UserStatus: {"active": "正常", "disabled": "已禁用"},
    WorkStatus: {"on_duty": "在岗", "off_duty": "离岗", "busy": "忙碌"},
    OrderStatus: {
        "pending_review": "待审核",
        "rejected": "审核驳回",
        "pending_dispatch": "待派单",
        "pending_accept": "待接单",
        "processing": "维修中",
        "pending_confirm": "待验收",
        "completed": "已完成",
        "cancelled": "已取消",
    },
    Urgency: {"low": "一般", "normal": "较急", "urgent": "紧急"},
    FacilityStatus: {"normal": "正常", "maintenance": "维修中", "disabled": "停用"},
    RecordType: {"progress": "维修进度", "result": "维修结果", "reopen": "重开处理"},
    OperationType: {
        "create_repair": "协助提交报修",
        "update_order": "协助修改工单",
        "supplement_order": "协助补充信息",
        "query_order": "协助查询工单",
    },
    OperationStatus: {
        "pending": "待客户授权",
        "authorized": "已授权待执行",
        "rejected": "客户已拒绝",
        "revoked": "客户已撤销",
        "executed": "已执行",
        "expired": "授权已过期",
        "failed": "执行失败",
    },
    SupportSessionStatus: {"queued": "排队中", "active": "沟通中", "closed": "已结束"},
}

#: 可在这些状态下取消
CANCELLABLE_STATUSES = (OrderStatus.PENDING_REVIEW, OrderStatus.PENDING_DISPATCH, OrderStatus.PENDING_ACCEPT)
#: 进行中（统计口径）
ACTIVE_STATUSES = (
    OrderStatus.PENDING_DISPATCH,
    OrderStatus.PENDING_ACCEPT,
    OrderStatus.PROCESSING,
    OrderStatus.PENDING_CONFIRM,
)
