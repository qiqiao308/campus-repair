"""Agent 工具集（开发文档 §5.4）。

工具统一通过业务服务访问数据，不直接拼 SQL、不绕过权限。
创建工单工具只在用户点击确认后由接口调用，Agent 不会自动建单。
"""
from __future__ import annotations

import re
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.agent import rules
from app.core.enums import OrderStatus, Urgency
from app.models.order import RepairOrder
from app.models.user import RepairStaff, User
from app.repositories.misc import AgentRepository


def classify_fault(message: str) -> str:
    return rules.classify_fault(message)


def extract_repair_info(message: str, known_buildings: list[str],
                        previous: dict[str, Any] | None = None) -> dict[str, Any]:
    """从自然语言中提取报修要素，并与上一轮结果合并（只覆盖非空字段）。"""
    data = dict(previous or {})
    facility, category = rules.detect_facility(message)
    building = rules.detect_building(message, known_buildings)
    floor = rules.detect_floor(message)
    room = rules.detect_room(message)

    if building:
        data["building"] = building
    if floor:
        data["floor"] = floor
    if room:
        data["room"] = room
    if facility:
        data["facility_name"] = facility
    if category:
        data["fault_category"] = category
    data["urgency"] = rules.detect_urgency(message) if rules.detect_urgency(message) != Urgency.NORMAL.value else data.get("urgency") or Urgency.NORMAL.value
    data["fault_description"] = rules.clean_description(message)
    return data


def search_repair_knowledge(db: Session, query: str, category: str | None = None,
                            limit: int = 2) -> list[dict[str, Any]]:
    """关键词打分检索；知识库优先于模型自由发挥。"""
    entries = AgentRepository(db).knowledge_all()
    tokens = {token for token in re.findall(r"[\u4e00-\u9fa5]{2,4}", query) if len(token) >= 2}
    scored: list[tuple[int, Any]] = []
    for entry in entries:
        score = 0
        for keyword in re.split(r"[,，、\s]+", entry.keywords or ""):
            if keyword and keyword in query:
                score += 3
        if category and entry.category == category:
            score += 2
        for token in tokens:
            if token in entry.title:
                score += 2
            elif token in entry.content:
                score += 1
        if score:
            scored.append((score, entry))
    scored.sort(key=lambda item: item[0], reverse=True)
    return [
        {"title": entry.title, "category": entry.category, "content": entry.content, "score": score}
        for score, entry in scored[:limit]
    ]


def query_repair_orders(db: Session, user: User, limit: int = 5) -> dict[str, Any]:
    """按角色查询工单：学生查自己报修的，维修人员查指派给自己的任务。

    只接受当前登录用户，越权数据不会出现在结果里。
    """

    def brief(order: RepairOrder, reporter: str = "") -> dict[str, Any]:
        return {
            "id": order.id,
            "order_no": order.order_no,
            "status": order.status,
            "status_label": OrderStatus(order.status).label if OrderStatus.has(order.status) else order.status,
            "location": f"{order.building} {order.room}".strip(),
            "fault_category": order.fault_category,
            "reporter_name": reporter,
            "submit_time": order.submit_time.strftime("%m-%d %H:%M"),
        }

    if user.role == "repairer":
        staff = db.scalar(select(RepairStaff).where(RepairStaff.user_id == user.id))
        if not staff:
            return {"scope": "assigned", "orders": []}
        rows = db.scalars(
            select(RepairOrder)
            .where(RepairOrder.repair_staff_id == staff.id)
            .order_by(RepairOrder.id.desc())
            .limit(limit)
        ).all()
        orders = []
        for order in rows:
            reporter = db.get(User, order.user_id)
            orders.append(brief(order, reporter.real_name if reporter else ""))
        return {"scope": "assigned", "orders": orders}

    rows = db.scalars(
        select(RepairOrder)
        .where(RepairOrder.user_id == user.id)
        .order_by(RepairOrder.id.desc())
        .limit(limit)
    ).all()
    return {"scope": "reported", "orders": [brief(order) for order in rows]}


def query_order_detail(db: Session, user: User, order_no: str) -> dict[str, Any] | None:
    order = db.scalar(select(RepairOrder).where(RepairOrder.order_no == order_no.strip()))
    if not order:
        return None
    if order.user_id != user.id and user.role not in ("admin", "support"):
        return None
    return {
        "order_no": order.order_no,
        "status": OrderStatus(order.status).label if OrderStatus.has(order.status) else order.status,
        "location": f"{order.building} {order.room}".strip(),
        "fault_category": order.fault_category,
        "fault_description": order.fault_description,
        "submit_time": order.submit_time.strftime("%Y-%m-%d %H:%M"),
        "finish_time": order.finish_time.strftime("%Y-%m-%d %H:%M") if order.finish_time else None,
    }


def build_draft(state: dict[str, Any]) -> dict[str, Any]:
    category = state.get("fault_category") or ""
    return {
        "facility_id": state.get("facility_id"),
        "facility_name": state.get("facility_name"),
        "building": state.get("building") or "",
        "floor": state.get("floor") or "",
        "room": state.get("room") or "",
        "fault_category": category,
        "fault_description": state.get("fault_description") or "",
        "urgency": state.get("urgency") or Urgency.NORMAL.value,
        "images": state.get("images") or [],
        "suggestion": state.get("suggestion"),
    }


def compute_completion(state: dict[str, Any]) -> tuple[int, list[str]]:
    missing: list[str] = []
    score = 0
    if state.get("building"):
        score += 25
    else:
        missing.append("楼栋")
    if state.get("room") or state.get("floor"):
        score += 15
    else:
        missing.append("房间号")
    if state.get("fault_description"):
        score += 30
    else:
        missing.append("故障描述")
    if state.get("fault_category"):
        score += 20
    else:
        missing.append("故障分类")
    if state.get("urgency"):
        score += 10
    return min(score, 100), missing
