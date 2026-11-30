"""pytest 公共夹具：独立测试库 + 事务级建表 + 多角色客户端。"""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

from app.core.config import get_settings
from app.core.security import hash_password
from app.infrastructure.database import get_db
from app.main import app
from app.models import Base, CampusBuilding, Facility, RepairKnowledge, RepairStaff, User

settings = get_settings()
TEST_DB = settings.test_db_name
engine = create_engine(settings.mysql_url(TEST_DB), pool_pre_ping=True, future=True)
TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

TEST_PASSWORD = "test-pass-123"
PASSWORD_HASH = hash_password(TEST_PASSWORD)


def _create_database() -> None:
    server = create_engine(settings.server_url, future=True, isolation_level="AUTOCOMMIT")
    try:
        with server.connect() as conn:
            conn.execute(
                text(
                    f"CREATE DATABASE IF NOT EXISTS `{TEST_DB}` "
                    "DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
                )
            )
    finally:
        server.dispose()


@pytest.fixture(scope="session", autouse=True)
def disable_llm():
    """测试固定走规则引擎，避免外部模型带来的不确定性与网络依赖。"""
    from pydantic import SecretStr

    from app.agent import llm
    from app.core.config import get_settings

    get_settings().llm_api_key = SecretStr("")
    llm._client = None
    yield
    llm._client = None


@pytest.fixture(scope="session", autouse=True)
def prepare_database():
    _create_database()
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


@pytest.fixture(autouse=True)
def clean_tables():
    with engine.begin() as conn:
        conn.execute(text("SET FOREIGN_KEY_CHECKS=0"))
        for table in reversed(Base.metadata.sorted_tables):
            conn.execute(table.delete())
        conn.execute(text("SET FOREIGN_KEY_CHECKS=1"))
    yield


@pytest.fixture()
def db():
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture()
def seed_users(db):
    admin = User(username="admin", password_hash=PASSWORD_HASH, real_name="周敏", role="admin", status="active")
    student = User(username="student", password_hash=PASSWORD_HASH, real_name="林晓", phone="13800005678",
                   role="student", status="active")
    other_student = User(username="other", password_hash=PASSWORD_HASH, real_name="张生", role="student", status="active")
    repairer = User(username="repairer", password_hash=PASSWORD_HASH, real_name="王建国", role="repairer", status="active")
    support = User(username="support", password_hash=PASSWORD_HASH, real_name="苏晓", role="support", status="active")
    db.add_all([admin, student, other_student, repairer, support])
    db.flush()
    staff = RepairStaff(user_id=repairer.id, skill_type="水电维修", work_status="on_duty")
    db.add(staff)
    db.add(CampusBuilding(name="学生公寓6栋", campus_area="生活区", floors=6))
    db.add(Facility(facility_name="卫生间水龙头", category="供水设施", building="学生公寓6栋",
                    floor="4", location="412 卫生间"))
    db.add(RepairKnowledge(
        title="水龙头漏水怎么处理", category="供水故障", keywords="水龙头,漏水,关不紧",
        content="先关闭进水阀门，避免积水扩大，随后提交报修并注明是否持续漏水。",
    ))
    db.commit()
    return {
        "admin": admin, "student": student, "other": other_student,
        "repairer": repairer, "support": support, "staff": staff,
    }


def _override_get_db():
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()


app.dependency_overrides[get_db] = _override_get_db


@pytest.fixture()
def anon_client():
    with TestClient(app) as client:
        yield client


def make_client(username: str) -> TestClient:
    client = TestClient(app)
    response = client.post("/api/v1/auth/login", json={"username": username, "password": TEST_PASSWORD})
    assert response.status_code == 200, response.text
    client.headers.update({"Authorization": f"Bearer {response.json()['access_token']}"})
    return client


@pytest.fixture()
def admin_client(seed_users):
    with make_client("admin") as client:
        yield client


@pytest.fixture()
def student_client(seed_users):
    with make_client("student") as client:
        yield client


@pytest.fixture()
def repairer_client(seed_users):
    with make_client("repairer") as client:
        yield client


@pytest.fixture()
def support_client(seed_users):
    with make_client("support") as client:
        yield client


def create_order(client: TestClient, **overrides) -> dict:
    payload = {
        "building": "学生公寓6栋",
        "floor": "4",
        "room": "412",
        "fault_category": "供水故障",
        "fault_description": "水龙头持续漏水，关不紧。",
        "urgency": "urgent",
    }
    payload.update(overrides)
    response = client.post("/api/v1/repair-orders", json=payload)
    assert response.status_code == 200, response.text
    return response.json()
