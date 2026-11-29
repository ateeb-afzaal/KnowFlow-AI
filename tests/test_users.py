from datetime import UTC, datetime, timedelta

from fastapi.testclient import TestClient
from jose import jwt

from app.core import email as email_module
from app.core.config import settings


def test_register_user_creates_user_and_logs_welcome_email(client: TestClient):
    response = client.post(
        "/users/register",
        json={
            "name": "  Alice\nSmith  ",
            "username": "  alice_smith  ",
            "email": "alice@example.com",
            "password": "Password123",
        },
    )

    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "Alice\nSmith"
    assert data["username"] == "alice_smith"
    assert data["email"] == "alice@example.com"
    assert "hashed_password" not in data

    log_contents = email_module.DEFAULT_EMAIL_LOG_PATH.read_text(encoding="utf-8")
    lines = log_contents.strip().splitlines()
    assert len(lines) == 1
    assert "To: alice@example.com | Welcome Alice Smith" in lines[0]


def test_register_duplicate_username_and_email_return_409(client: TestClient):
    payload = {
        "name": "Bob",
        "username": "bob_user",
        "email": "bob@example.com",
        "password": "Password123",
    }
    assert client.post("/users/register", json=payload).status_code == 201

    dup_username = client.post(
        "/users/register",
        json={**payload, "email": "bob2@example.com"},
    )
    assert dup_username.status_code == 409

    dup_email = client.post(
        "/users/register",
        json={**payload, "username": "bob_user_2"},
    )
    assert dup_email.status_code == 409


def test_login_and_get_current_user_profile(client: TestClient):
    client.post(
        "/users/register",
        json={
            "name": "Carol",
            "username": "carol_user",
            "email": "carol@example.com",
            "password": "Password123",
        },
    )

    bad_login = client.post(
        "/users/login",
        json={"username": "carol_user", "password": "WrongPassword"},
    )
    assert bad_login.status_code == 401

    login_response = client.post(
        "/users/login",
        json={"username": "carol_user", "password": "Password123"},
    )
    assert login_response.status_code == 200
    token = login_response.json()["access_token"]

    me_response = client.get(
        "/users/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert me_response.status_code == 200
    assert me_response.json()["username"] == "carol_user"


def test_users_me_rejects_missing_or_invalid_tokens(client: TestClient):
    assert client.get("/users/me").status_code == 401
    assert client.get(
        "/users/me",
        headers={"Authorization": "Bearer not-a-jwt"},
    ).status_code == 401

    token_without_exp = jwt.encode(
        {"sub": "1"},
        settings.JWT_SECRET_KEY,
        algorithm="HS256",
    )
    assert client.get(
        "/users/me",
        headers={"Authorization": f"Bearer {token_without_exp}"},
    ).status_code == 401

    expired_token = jwt.encode(
        {
            "sub": "1",
            "exp": datetime.now(UTC) - timedelta(minutes=5),
        },
        settings.JWT_SECRET_KEY,
        algorithm="HS256",
    )
    assert client.get(
        "/users/me",
        headers={"Authorization": f"Bearer {expired_token}"},
    ).status_code == 401

    wrong_secret_token = jwt.encode(
        {
            "sub": "1",
            "exp": datetime.now(UTC) + timedelta(minutes=5),
        },
        "wrong-secret-key",
        algorithm="HS256",
    )
    assert client.get(
        "/users/me",
        headers={"Authorization": f"Bearer {wrong_secret_token}"},
    ).status_code == 401

    missing_user_token = jwt.encode(
        {
            "sub": "999999",
            "exp": datetime.now(UTC) + timedelta(minutes=5),
        },
        settings.JWT_SECRET_KEY,
        algorithm="HS256",
    )
    assert client.get(
        "/users/me",
        headers={"Authorization": f"Bearer {missing_user_token}"},
    ).status_code == 401

