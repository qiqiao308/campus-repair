"""认证与权限测试。"""
from __future__ import annotations

from tests.conftest import TEST_PASSWORD, make_client


def test_login_success_and_me(anon_client, seed_users):
    response = anon_client.post("/api/v1/auth/login", json={"username": "student", "password": TEST_PASSWORD})
    assert response.status_code == 200
    data = response.json()
    assert data["user"]["role"] == "student"
    assert data["access_token"]
    # 刷新令牌通过 HttpOnly Cookie 下发，响应体不返回
    assert "refresh_token" not in data
    assert anon_client.cookies.get("cr_refresh")

    me = anon_client.get("/api/v1/users/me", headers={"Authorization": f"Bearer {data['access_token']}"})
    assert me.status_code == 200
    assert me.json()["real_name"] == "林晓"


def test_login_wrong_password(anon_client, seed_users):
    response = anon_client.post("/api/v1/auth/login", json={"username": "student", "password": "bad-pass"})
    assert response.status_code == 401
    assert response.json()["code"] == 40100


def test_refresh_rotates_token(anon_client, seed_users):
    anon_client.post("/api/v1/auth/login", json={"username": "student", "password": TEST_PASSWORD})
    old_cookie = anon_client.cookies.get("cr_refresh")
    refreshed = anon_client.post("/api/v1/auth/refresh")
    assert refreshed.status_code == 200
    new_cookie = anon_client.cookies.get("cr_refresh")
    assert new_cookie and new_cookie != old_cookie

    # 旧刷新令牌已被轮换，不能再使用
    replay = anon_client.post("/api/v1/auth/refresh", cookies={"cr_refresh": old_cookie})
    assert replay.status_code == 401


def test_disabled_user_cannot_login(anon_client, seed_users, db):
    from app.models import User

    user = db.query(User).filter(User.username == "student").first()
    user.status = "disabled"
    db.commit()
    response = anon_client.post("/api/v1/auth/login", json={"username": "student", "password": TEST_PASSWORD})
    assert response.status_code == 403


def test_student_cannot_access_admin_api(student_client):
    assert student_client.get("/api/v1/users").status_code == 403
    assert student_client.get("/api/v1/statistics/dashboard").status_code == 403


def test_admin_can_list_users(admin_client):
    response = admin_client.get("/api/v1/users")
    assert response.status_code == 200
    assert response.json()["total"] >= 5


def test_repairer_cannot_create_order(repairer_client):
    response = repairer_client.post(
        "/api/v1/repair-orders",
        json={
            "building": "学生公寓6栋", "room": "412", "fault_category": "供水故障",
            "fault_description": "测试越权创建工单",
        },
    )
    # 维修人员没有报修入口：由业务服务拒绝
    assert response.status_code in (403, 400)


def test_password_change_requires_old_password(student_client):
    bad = student_client.post(
        "/api/v1/users/me/password",
        json={"old_password": "wrong", "new_password": "new-pass-123"},
    )
    assert bad.status_code == 400
    ok = student_client.post(
        "/api/v1/users/me/password",
        json={"old_password": TEST_PASSWORD, "new_password": "new-pass-123"},
    )
    assert ok.status_code == 200
