"""LangGraph 智能客服测试（规则引擎路径，无需外部模型）。"""
from __future__ import annotations

from app.agent import rules
from tests.conftest import create_order


def test_intent_detection():
    assert rules.detect_intent("宿舍水龙头一直漏水，想申请维修") == "repair"
    assert rules.detect_intent("我的报修处理到哪一步了") == "query"
    assert rules.detect_intent("报修流程是怎样的") == "knowledge"
    assert rules.detect_intent("我要转人工客服") == "human"
    assert rules.detect_intent("你好") == "greeting"


def test_fault_classification():
    assert rules.classify_fault("卫生间水龙头漏水关不紧") == "供水故障"
    assert rules.classify_fault("教室日光灯不亮") == "照明故障"
    assert rules.classify_fault("宿舍门锁打不开") == "门窗故障"
    assert rules.classify_fault("网口没有信号") == "网络故障"


def test_agent_asks_for_missing_location(student_client):
    response = student_client.post(
        "/api/v1/agent/chat", json={"message": "宿舍卫生间的水龙头一直漏水，关不紧，想申请维修。"}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["info"]["intent"] == "repair"
    assert data["info"]["stage"] == "collecting"
    assert "missing_fields" in data["info"]
    assert data["draft"]["fault_category"] == "供水故障"


def test_agent_multi_turn_and_confirm(student_client):
    first = student_client.post(
        "/api/v1/agent/chat", json={"message": "水龙头一直漏水，关不紧"}
    ).json()
    session_id = first["session_id"]
    second = student_client.post(
        "/api/v1/agent/chat", json={"session_id": session_id, "message": "学生公寓6栋 412"}
    ).json()
    assert second["info"]["stage"] == "confirm"
    assert second["draft"]["building"] == "学生公寓6栋"
    assert second["draft"]["room"] == "412"
    assert second["info"]["completion"] == 100

    created = student_client.post(
        "/api/v1/agent/repair/confirm",
        json={"session_id": session_id, "draft": second["draft"]},
    )
    assert created.status_code == 200, created.text
    assert created.json()["order_no"].startswith("WX")

    messages = student_client.get(f"/api/v1/agent/sessions/{session_id}").json()
    assert messages[-1]["payload"]["order_no"] == created.json()["order_no"]


def test_agent_query_only_own_orders(student_client, seed_users):
    from tests.conftest import make_client

    create_order(student_client, fault_description="林晓的工单，水龙头漏水。")
    response = student_client.post("/api/v1/agent/chat", json={"message": "我的报修到哪一步了？"})
    text = response.json()["reply"]
    assert "WX" in text

    with make_client("other") as other:
        other_response = other.post("/api/v1/agent/chat", json={"message": "我的报修到哪一步了？"})
        assert "WX" not in other_response.json()["reply"]


def test_agent_knowledge_answer(student_client):
    response = student_client.post("/api/v1/agent/chat", json={"message": "水龙头漏水怎么处理？"})
    data = response.json()
    assert data["info"]["intent"] == "knowledge"
    assert data["info"]["knowledge"]
    assert "关闭" in data["reply"]


def test_agent_human_handoff(student_client):
    response = student_client.post("/api/v1/agent/chat", json={"message": "我要转人工客服"})
    assert response.json()["info"]["stage"] == "handoff"


def test_session_isolation(student_client, seed_users):
    from tests.conftest import make_client

    session = student_client.post("/api/v1/agent/chat", json={"message": "你好"}).json()["session_id"]
    with make_client("other") as other:
        assert other.get(f"/api/v1/agent/sessions/{session}").status_code == 404


def test_confirm_requires_valid_draft(student_client):
    response = student_client.post(
        "/api/v1/agent/repair/confirm",
        json={"draft": {"building": "", "fault_description": "", "fault_category": ""}},
    )
    assert response.status_code == 400


def test_repairer_query_assigned_tasks(admin_client, student_client, repairer_client, seed_users):
    order = create_order(student_client)
    admin_client.post(f"/api/v1/repair-orders/{order['id']}/review", json={"approved": True})
    admin_client.post(
        f"/api/v1/repair-orders/{order['id']}/dispatch",
        json={"staff_id": seed_users["staff"].id},
    )
    data = repairer_client.post(
        "/api/v1/agent/chat", json={"message": "我的任务有哪些"}
    ).json()
    assert data["info"]["intent"] == "query"
    assert order["order_no"] in data["reply"]
    assert "任务" in data["reply"]


def test_support_query_guides_to_order_no(support_client):
    data = support_client.post("/api/v1/agent/chat", json={"message": "我的工单"}).json()
    assert data["info"]["intent"] == "query"
    assert "工单编号" in data["reply"]


def test_student_human_creates_session(student_client, support_client):
    data = student_client.post("/api/v1/agent/chat", json={"message": "我要转人工客服"}).json()
    assert data["info"]["stage"] == "handoff"
    assert data["support_session_id"]
    sessions = support_client.get("/api/v1/support/sessions").json()
    assert any(item["id"] == data["support_session_id"] for item in sessions)


def test_repairer_human_gets_guidance_without_session(repairer_client, support_client):
    before = len(support_client.get("/api/v1/support/sessions").json())
    data = repairer_client.post("/api/v1/agent/chat", json={"message": "转人工客服"}).json()
    assert "维修人员" in data["reply"]
    assert data["support_session_id"] is None
    after = len(support_client.get("/api/v1/support/sessions").json())
    assert after == before


def test_repairer_orders_phrase_maps_to_query(admin_client, student_client, repairer_client, seed_users):
    order = create_order(student_client)
    admin_client.post(f"/api/v1/repair-orders/{order['id']}/review", json={"approved": True})
    admin_client.post(
        f"/api/v1/repair-orders/{order['id']}/dispatch",
        json={"staff_id": seed_users["staff"].id},
    )
    data = repairer_client.post("/api/v1/agent/chat", json={"message": "我有维修订单"}).json()
    assert data["info"]["intent"] == "query"
    assert order["order_no"] in data["reply"]
