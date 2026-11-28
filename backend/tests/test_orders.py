"""工单状态机与权限测试。"""
from __future__ import annotations

from tests.conftest import create_order


def _approve_and_dispatch(admin_client, student_client, staff_id):
    order = create_order(student_client)
    admin_client.post(f"/api/v1/repair-orders/{order['id']}/review", json={"approved": True})
    dispatched = admin_client.post(
        f"/api/v1/repair-orders/{order['id']}/dispatch", json={"staff_id": staff_id}
    )
    assert dispatched.status_code == 200, dispatched.text
    return order


def test_full_order_lifecycle(admin_client, student_client, repairer_client, seed_users):
    order = _approve_and_dispatch(admin_client, student_client, seed_users["staff"].id)
    oid = order["id"]

    accepted = repairer_client.post(f"/api/v1/repair-orders/{oid}/accept")
    assert accepted.status_code == 200 and accepted.json()["status"] == "processing"

    progress = repairer_client.post(
        f"/api/v1/repair-orders/{oid}/progress", json={"content": "已到现场检查", "images": []}
    )
    assert progress.status_code == 200
    assert len(progress.json()["records"]) == 1

    completed = repairer_client.post(
        f"/api/v1/repair-orders/{oid}/complete", json={"content": "更换阀芯", "images": []}
    )
    assert completed.json()["status"] == "pending_confirm"

    evaluated = student_client.post(
        f"/api/v1/repair-orders/{oid}/evaluate", json={"rating": 5, "tags": ["响应及时"], "content": "很快"}
    )
    assert evaluated.status_code == 200
    body = evaluated.json()
    assert body["status"] == "completed"
    assert body["rating"] == 5
    assert body["evaluation"]["rating"] == 5
    # 状态流转日志完整
    actions = [log["action"] for log in body["logs"]]
    assert actions == ["submit", "review_approve", "dispatch", "accept", "progress", "complete", "evaluate"]


def test_cannot_skip_review(student_client, admin_client):
    order = create_order(student_client)
    response = admin_client.post(
        f"/api/v1/repair-orders/{order['id']}/dispatch", json={"staff_id": 1}
    )
    assert response.status_code == 409


def test_only_owner_can_view_order(student_client, seed_users):
    from tests.conftest import make_client

    order = create_order(student_client)
    with make_client("other") as other:
        response = other.get(f"/api/v1/repair-orders/{order['id']}")
        assert response.status_code == 403


def test_cancel_only_before_repair_starts(student_client, admin_client, repairer_client, seed_users):
    order = create_order(student_client)
    cancelled = student_client.post(
        f"/api/v1/repair-orders/{order['id']}/cancel", json={"reason": "问题已自行处理"}
    )
    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == "cancelled"

    other_order = _approve_and_dispatch(admin_client, student_client, seed_users["staff"].id)
    repairer_client.post(f"/api/v1/repair-orders/{other_order['id']}/accept")
    blocked = student_client.post(
        f"/api/v1/repair-orders/{other_order['id']}/cancel", json={"reason": "不想修了"}
    )
    assert blocked.status_code == 409


def test_review_reject_sets_reason(student_client, admin_client):
    order = create_order(student_client)
    response = admin_client.post(
        f"/api/v1/repair-orders/{order['id']}/review",
        json={"approved": False, "remark": "位置描述不完整"},
    )
    assert response.status_code == 200
    assert response.json()["status"] == "rejected"
    assert response.json()["reject_reason"] == "位置描述不完整"


def test_complaint_and_reopen(student_client, admin_client, repairer_client, seed_users):
    order = _approve_and_dispatch(admin_client, student_client, seed_users["staff"].id)
    oid = order["id"]
    repairer_client.post(f"/api/v1/repair-orders/{oid}/accept")
    repairer_client.post(f"/api/v1/repair-orders/{oid}/complete", json={"content": "已处理"})
    student_client.post(f"/api/v1/repair-orders/{oid}/evaluate", json={"rating": 3, "tags": []})

    complaint = student_client.post(
        f"/api/v1/repair-orders/{oid}/complaint", json={"reason": "第二天又出现同样问题"}
    )
    assert complaint.status_code == 200
    listing = admin_client.get("/api/v1/complaints").json()
    assert listing["total"] == 1

    handled = admin_client.post(
        f"/api/v1/complaints/{listing['items'][0]['id']}/handle",
        json={"result": "已安排返修", "reopen": True},
    )
    assert handled.status_code == 200
    detail = student_client.get(f"/api/v1/repair-orders/{oid}").json()
    assert detail["status"] == "processing"
    assert detail["reopen_count"] == 1


def test_repairer_cannot_handle_other_staff_order(admin_client, student_client, seed_users, db):
    from app.core.security import hash_password
    from app.models import RepairStaff, User
    from tests.conftest import make_client

    other = User(username="repairer2", password_hash=hash_password("test-pass-123"),
                 real_name="李国强", role="repairer", status="active")
    db.add(other)
    db.flush()
    db.add(RepairStaff(user_id=other.id, skill_type="电器维修", work_status="on_duty"))
    db.commit()

    order = _approve_and_dispatch(admin_client, student_client, seed_users["staff"].id)
    with make_client("repairer2") as client:
        response = client.post(f"/api/v1/repair-orders/{order['id']}/accept")
        assert response.status_code == 403
