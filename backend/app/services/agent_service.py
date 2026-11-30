"""智能客服业务编排：会话持久化、上下文缓存、报修确认建单。"""
from __future__ import annotations

import secrets
from datetime import datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.agent.graph import build_graph
from app.agent.llm import get_llm
from app.agent.nodes import AgentNodes
from app.core.config import get_settings
from app.core.enums import FaultCategory, OrderStatus, Role, Urgency
from app.core.exceptions import AppError, NotFoundError, PermissionDenied
from app.infrastructure.cache import get_cache
from app.models.agent import AgentMessage, AgentSession
from app.models.facility import Facility
from app.models.user import User
from app.repositories.misc import AgentRepository
from app.schemas.agent import ExtractedInfo, RepairDraft, RepairConfirmRequest
from app.schemas.order import OrderCreate
from app.services import order_service

CTX_TTL = 1800


def _ctx_key(session_id: str) -> str:
    return f"agent:ctx:{session_id}"


def _get_or_create_session(db: Session, user: User, session_id: str | None, message: str) -> AgentSession:
    repo = AgentRepository(db)
    if session_id:
        session = repo.get_session(session_id, user.id)
        if not session:
            raise NotFoundError("会话不存在")
        if session.status == 0:
            session.status = 1
        return session
    session = AgentSession(
        session_id=secrets.token_hex(8),
        user_id=user.id,
        title=message[:24] or "新的会话",
        status=1,
    )
    db.add(session)
    db.flush()
    return session


def _history(db: Session, session_id: str, limit: int = 6) -> list[dict[str, str]]:
    rows = list(
        db.scalars(
            select(AgentMessage)
            .where(AgentMessage.session_id == session_id)
            .order_by(AgentMessage.id.desc())
            .limit(limit)
        ).all()
    )
    rows.reverse()
    return [{"role": "assistant" if row.role == "assistant" else "user", "content": row.content} for row in rows]


def _buildings(db: Session) -> list[str]:
    names = list(db.scalars(select(Facility.building).distinct().order_by(Facility.building)).all())
    return [str(name) for name in names if name]


def chat(db: Session, user: User, message: str, session_id: str | None = None) -> dict[str, Any]:
    session = _get_or_create_session(db, user, session_id, message)
    db.add(AgentMessage(session_id=session.session_id, role="user", content=message, created_at=datetime.now()))

    ctx = get_cache().get_json(_ctx_key(session.session_id)) or {}
    draft_context = ctx.get("draft") or {}

    nodes = AgentNodes(db, user, _buildings(db), get_llm())
    graph = build_graph(nodes)
    initial: dict[str, Any] = {
        "user_id": user.id,
        "user_name": user.real_name,
        "session_id": session.session_id,
        "message": message,
        "history": _history(db, session.session_id),
        "images": draft_context.get("images") or [],
    }
    # 把上一轮已收集的报修信息带入本轮，实现多轮补全
    for key in ("building", "floor", "room", "facility_name", "fault_category", "fault_description", "urgency"):
        if draft_context.get(key):
            initial[key] = draft_context[key]

    result = graph.invoke(initial)

    # 学生选择"转人工"时真正创建（或复用）客服会话，避免只回一句空提示
    support_session_id: int | None = None
    if result.get("intent") == "human" and user.role == Role.STUDENT.value:
        from app.models.support import SupportSession
        from app.services import support_service

        existing = db.scalar(
            select(SupportSession)
            .where(
                SupportSession.customer_id == user.id,
                SupportSession.status != "closed",
            )
            .order_by(SupportSession.id.desc())
        )
        if existing:
            support_session_id = existing.id
            support_service.send_message(db, existing.id, user, message)
        else:
            created_session = support_service.create_session(
                db, user, (message.strip()[:40] or "人工客服申请"), message
            )
            support_session_id = created_session.id

    info = ExtractedInfo(
        intent=result.get("intent", "knowledge"),
        intent_label=result.get("intent_label", ""),
        stage=result.get("stage", "answered"),
        completion=result.get("completion", 0),
        missing_fields=result.get("missing_fields", []),
        fault_category=result.get("fault_category"),
        facility_name=result.get("facility_name"),
        location=" ".join(filter(None, [result.get("building"), result.get("room")])) or None,
        urgency=result.get("urgency"),
        suggestion=result.get("suggestion"),
        knowledge=[
            {"title": item["title"], "content": item["content"]}
            for item in (result.get("retrieved_knowledge") or [])
        ],
    )
    draft = result.get("draft")
    payload = {
        "info": info.model_dump(),
        "draft": draft,
        "quick_replies": result.get("quick_replies") or [],
        "handoff": bool(result.get("handoff")),
        "support_session_id": support_session_id,
    }

    db.add(
        AgentMessage(
            session_id=session.session_id,
            role="assistant",
            content=result.get("reply", ""),
            payload=payload,
            created_at=datetime.now(),
        )
    )
    session.title = session.title or message[:24]
    session.updated_at = datetime.now()
    db.commit()

    # 只在报修流程中保留上下文，避免污染其它意图
    if result.get("intent") == "repair" and draft:
        get_cache().set_json(
            _ctx_key(session.session_id),
            {"draft": draft, "updated_at": datetime.now().isoformat()},
            get_settings().agent_session_ttl_seconds,
        )
    elif result.get("intent") != "repair":
        get_cache().delete(_ctx_key(session.session_id))

    return {
        "session_id": session.session_id,
        "reply": result.get("reply", ""),
        "info": info,
        "draft": RepairDraft(**draft) if draft else None,
        "quick_replies": result.get("quick_replies") or [],
        "order_no": None,
        "order_id": None,
        "support_session_id": support_session_id,
    }


def confirm_repair(db: Session, user: User, payload: RepairConfirmRequest) -> dict[str, Any]:
    if user.role != Role.STUDENT.value:
        raise PermissionDenied("当前账号不是学生，无法提交报修；请使用学生账号体验智能报修")
    draft = payload.draft
    if not draft.building:
        raise AppError("缺少报修楼栋")
    if not draft.fault_description:
        raise AppError("缺少故障描述")
    if not draft.fault_category or not FaultCategory.has(draft.fault_category):
        raise AppError("缺少有效的故障分类")

    facility_id = draft.facility_id
    if not facility_id and draft.facility_name:
        facility = db.scalar(
            select(Facility).where(
                Facility.facility_name == draft.facility_name,
                Facility.building == draft.building,
            )
        )
        facility_id = facility.id if facility else None

    order = order_service.create_order(
        db,
        OrderCreate(
            facility_id=facility_id,
            building=draft.building,
            floor=draft.floor or "1",
            room=draft.room or "",
            fault_category=draft.fault_category,
            fault_description=draft.fault_description,
            urgency=draft.urgency if Urgency.has(draft.urgency) else Urgency.NORMAL.value,
            images=draft.images or [],
            appointment_time=payload.appointment_time,
        ),
        user,
        source="agent",
    )

    if payload.session_id:
        get_cache().delete(_ctx_key(payload.session_id))
        db.add(
            AgentMessage(
                session_id=payload.session_id,
                role="assistant",
                content=f"已为你提交工单 {order.order_no}，管理员审核后会安排维修人员，你可以在「我的工单」跟踪进度。",
                payload={"order_no": order.order_no, "order_id": order.id, "stage": "created"},
                created_at=datetime.now(),
            )
        )
        db.commit()

    return {"order_id": order.id, "order_no": order.order_no, "status": order.status}


def list_sessions(db: Session, user: User) -> list[dict[str, Any]]:
    sessions = AgentRepository(db).list_sessions(user.id)
    result = []
    for session in sessions:
        last = db.scalar(
            select(AgentMessage.content)
            .where(AgentMessage.session_id == session.session_id)
            .order_by(AgentMessage.id.desc())
            .limit(1)
        )
        result.append(
            {
                "session_id": session.session_id,
                "title": session.title,
                "status": session.status,
                "last_message": (last or "")[:60],
                "created_at": session.created_at,
                "updated_at": session.updated_at,
            }
        )
    return result


def get_messages(db: Session, user: User, session_id: str) -> list[dict[str, Any]]:
    session = AgentRepository(db).get_session(session_id, user.id)
    if not session:
        raise NotFoundError("会话不存在")
    return [
        {
            "id": row.id,
            "role": row.role,
            "content": row.content,
            "payload": row.payload,
            "created_at": row.created_at,
        }
        for row in AgentRepository(db).messages(session_id)
    ]


def close_session(db: Session, user: User, session_id: str) -> None:
    session = AgentRepository(db).get_session(session_id, user.id)
    if not session:
        raise NotFoundError("会话不存在")
    session.status = 0
    db.commit()
    get_cache().delete(_ctx_key(session_id))
