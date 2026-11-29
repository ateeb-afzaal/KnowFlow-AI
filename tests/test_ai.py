from unittest.mock import patch

from fastapi.testclient import TestClient

from app.core.dependencies import get_current_user
from app.main import app
from app.modules.ai.schemas import WorkspaceSuggestion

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



def test_workspace_suggestions_requires_authentication():
    response = client.post(
        "/ai/workspace-suggestions",
        json={"description": "Organize my Python backend projects"},
    )
    assert response.status_code == 401


def test_workspace_suggestions_success():
    app.dependency_overrides[get_current_user] = lambda: {"id": 1}

    mock_suggestion = WorkspaceSuggestion(
        workspace_name="Python Development",
        description="A workspace for organizing Python projects.",
        suggested_categories=["APIs", "Testing", "Documentation"],
    )

    try:
        with patch(
            "app.modules.ai.router.generate_workspace_suggestion",
            return_value=mock_suggestion,
        ):
            response = client.post(
                "/ai/workspace-suggestions",
                json={
                    "description": "Organize my Python backend projects"
                },
            )

        assert response.status_code == 200
        assert response.json()["suggestion"]["workspace_name"] == (
            "Python Development"
        )
        assert len(response.json()["suggestion"]["suggested_categories"]) == 3
    finally:
        app.dependency_overrides.pop(get_current_user, None)