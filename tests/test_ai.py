from unittest.mock import patch

from fastapi.testclient import TestClient

from app.core.dependencies import get_current_user
from app.main import app

client = TestClient(app)


def test_ai_chat_requires_authentication():
    response = client.post("/ai/chat", json={"message": "Hello"})
    assert response.status_code == 401



def test_ai_chat_success():
    app.dependency_overrides[get_current_user] = lambda: {"id": 1}

    try:
        with patch(
            "app.modules.ai.router.generate_response",
            return_value="Hello from KnowFlow AI!",
        ):
            response = client.post(
                "/ai/chat",
                json={"message": "Hello"},
            )

        assert response.status_code == 200
        assert response.json() == {
            "response": "Hello from KnowFlow AI!"
        }
    finally:
        app.dependency_overrides.pop(get_current_user, None)