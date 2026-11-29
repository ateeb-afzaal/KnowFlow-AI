import os
from pathlib import Path
from sqlalchemy.engine import make_url
from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.db.database import get_db
from app.core import email as email_module
from sqlalchemy.orm import Session

PROJECT_ROOT = Path(__file__).resolve().parent.parent

load_dotenv(PROJECT_ROOT / ".env.test", override=False)

TEST_DATABASE_URL = os.getenv("TEST_DATABASE_URL")

if not TEST_DATABASE_URL:
    raise RuntimeError(
        "TEST_DATABASE_URL is missing from .env.test"
    )

database_name = make_url(TEST_DATABASE_URL).database

if database_name != "knowflow_test_db":
    raise RuntimeError(
        "Tests must use knowflow_test_db"
    )

test_engine = create_engine(
    TEST_DATABASE_URL,
    pool_pre_ping=True
)

TestingSessionLocal = sessionmaker(
    bind=test_engine,
    autoflush=False,
    expire_on_commit=False
)

@pytest.fixture(autouse=True)
def isolate_welcome_email_log(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(
        email_module,
        "DEFAULT_EMAIL_LOG_PATH",
        tmp_path / "email_checkpoint.log",
    )


@pytest.fixture
def db_session():
    connection = test_engine.connect()
    transaction = connection.begin()

    db = Session(
        bind=connection,
        join_transaction_mode="create_savepoint",
        expire_on_commit=False
    )

    try:
        yield db
    finally:
        db.close()
        transaction.rollback()
        connection.close()





@pytest.fixture
def client(db_session):
    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.pop(get_db, None)


def register_and_login(client: TestClient, username: str, email: str) -> dict[str, str]:
    register_response = client.post(
        "/users/register",
        json={
            "name": "Test User",
            "username": username,
            "email": email,
            "password": "Password123",
        },
    )
    assert register_response.status_code == 201, register_response.text

    login_response = client.post(
        "/users/login",
        json={
            "username": username,
            "password": "Password123",
        },
    )
    assert login_response.status_code == 200, login_response.text

    token = login_response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def auth_headers(client: TestClient) -> dict[str, str]:
    return register_and_login(
        client,
        "workspace_owner",
        "owner@example.com",
    )


@pytest.fixture
def other_auth_headers(client: TestClient) -> dict[str, str]:
    return register_and_login(
        client,
        "workspace_other",
        "other@example.com",
    )
