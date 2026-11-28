"""LangGraph 智能客服状态定义（开发文档 §5.3）。"""
from __future__ import annotations

from typing import Any, TypedDict


class AgentState(TypedDict, total=False):
    # 身份与会话
    user_id: int
    user_name: str
    session_id: str
    message: str
    history: list[dict[str, str]]

    # 理解结果
    intent: str
    intent_label: str
    llm_entities: dict[str, Any]

    # 报修信息
    facility_id: int | None
    building: str | None
    floor: str | None
    room: str | None
    facility_name: str | None
    fault_description: str | None
    fault_category: str | None
    urgency: str | None
    images: list[str]
    missing_fields: list[str]
    completion: int
    suggestion: str | None
    repair_suggestion: str | None

    # 检索
    retrieved_knowledge: list[dict[str, Any]]
    knowledge_category: str | None

    # 输出
    stage: str
    reply: str
    draft: dict[str, Any]
    quick_replies: list[str]
    order_id: int | None
    order_no: str | None
    handoff: bool
