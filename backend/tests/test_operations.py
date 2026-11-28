"""代客操作授权、执行与审计测试。"""
from __future__ import annotations

from datetime import datetime, timedelta

from app.models import OperationAuditLog, OperationRequest
from tests.conftest import make_client


def _create_request(support_client, customer_id: int, **overrides) -> dict:
    payload = {
        "customer_id": customer_id,
        "operation_type": "create_repair",
        "reason": "客户不熟悉表单，电话授权协助提交",
        "params": {
            "building": "学生公寓6栋",
            "floor": "4",
            "room": "415",
            "fault_category": "供水故障",
            "fault_description": "水龙头持续漏水，关不紧。",
            "urgency": "normal",
        },
    }
    payload.update(overrides)
    response = support_client.post("/api/v1/operation-requests", json=payload)
    assert response.status_code == 200, response.text
    return response.json()


def test_execute_requires_authorization(support_client, seed_users):
    request = _create_request(support_client, seed_users["student"].id)
    blocked = support_client.post(f"/api/v1/operation-requests/{request['id']}/execute")
    assert blocked.status_code == 409
    assert "授权" in blocked.json()["message"]


def test_full_authorized_flow(support_client, student_client, admin_client, seed_users, db):
    request = _create_request(support_client, seed_users["student"].id)
    assert request["status"] == "pending"

    authorized = student_client.post(f"/api/v1/operation-requests/{request['id']}/authorize")
    assert authorized.status_code == 200
    assert authorized.json()["status"] == "authorized"
    assert authorized.json()["expires_at"]

    executed = support_client.post(f"/api/v1/operation-requests/{request['id']}/execute")
    assert executed.status_code == 200, executed.text
    body = executed.json()
    assert body["status"] == "executed"
    assert body["execution_result"].startswith("已为客户创建工单 WX")

    # 一次性授权：不能重复执行
    again = support_client.post(f"/api/v1/operation-requests/{request['id']}/execute")
    assert again.status_code == 409

    audits = admin_client.get("/api/v1/operation-audit-logs").json()
    assert audits["total"] == 1
    assert audits["items"][0]["operation_result"] == "success"
    assert audits["items"][0]["before_data"] == {} or audits["items"][0]["before_data"] is not None


def test_customer_can_reject(support_client, student_client, seed_users):
    order = student_client.post(
        "/api/v1/repair-orders",
        json={"building": "学生公寓6栋", "room": "412", "fault_category": "供水故障",
              "fault_description": "测试拒绝授权用的工单，水龙头漏水。"},
    ).json()
    request = _create_request(support_client, seed_users["student"].id, operation_type="query_order",
                              target_id=order["id"], params={})
    rejected = student_client.post(
        f"/api/v1/operation-requests/{request['id']}/reject", json={"remark": "我自己查"}
    )
    assert rejected.status_code == 200
    assert rejected.json()["status"] == "rejected"


def test_only_customer_can_authorize(support_client, student_client, seed_users):
    request = _create_request(support_client, seed_users["student"].id)
    with make_client("other") as other:
        response = other.post(f"/api/v1/operation-requests/{request['id']}/authorize")
        assert response.status_code == 403


def test_revoke_blocks_execution(support_client, student_client, seed_users):
    request = _create_request(support_client, seed_users["student"].id)
    student_client.post(f"/api/v1/operation-requests/{request['id']}/authorize")
    revoked = student_client.post(f"/api/v1/operation-requests/{request['id']}/revoke")
    assert revoked.status_code == 200
    assert revoked.json()["status"] == "revoked"
    blocked = support_client.post(f"/api/v1/operation-requests/{request['id']}/execute")
    assert blocked.status_code == 409


def test_expired_authorization(support_client, student_client, seed_users, db):
    request = _create_request(support_client, seed_users["student"].id)
    student_client.post(f"/api/v1/operation-requests/{request['id']}/authorize")

    row = db.query(OperationRequest).filter(OperationRequest.id == request["id"]).first()
    row.authorization.expires_at = datetime.now() - timedelta(minutes=1)
    db.commit()

    blocked = support_client.post(f"/api/v1/operation-requests/{request['id']}/execute")
    assert blocked.status_code == 409
    db.expire_all()
    assert db.query(OperationRequest).filter(OperationRequest.id == request["id"]).first().status == "expired"


def test_param_tampering_is_rejected(support_client, student_client, seed_users, db):
    request = _create_request(support_client, seed_users["student"].id)
    student_client.post(f"/api/v1/operation-requests/{request['id']}/authorize")

    row = db.query(OperationRequest).filter(OperationRequest.id == request["id"]).first()
    params = dict(row.operation_params)
    params["fault_description"] = "授权后被篡改的描述"
    row.operation_params = params
    db.commit()

    blocked = support_client.post(f"/api/v1/operation-requests/{request['id']}/execute")
    assert blocked.status_code == 403
    assert "授权" in blocked.json()["message"]


def test_support_cannot_request_for_non_student(support_client, seed_users):
    response = support_client.post(
        "/api/v1/operation-requests",
        json={
            "customer_id": seed_users["repairer"].id,
            "operation_type": "query_order",
            "target_id": 1,
            "reason": "测试非学生客户",
            "params": {},
        },
    )
    assert response.status_code == 400


def test_duplicate_pending_request_blocked(support_client, seed_users):
    _create_request(support_client, seed_users["student"].id)
    second = support_client.post(
        "/api/v1/operation-requests",
        json={
            "customer_id": seed_users["student"].id,
            "operation_type": "create_repair",
            "reason": "重复申请",
            "params": {"building": "学生公寓6栋", "fault_category": "供水故障", "fault_description": "测试"},
        },
    )
    assert second.status_code == 409


def test_operation_audit_requires_admin(support_client, seed_users):
    assert support_client.get("/api/v1/operation-audit-logs").status_code == 403
