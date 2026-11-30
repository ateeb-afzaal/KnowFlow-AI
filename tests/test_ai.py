from unittest.mock import MagicMock, patch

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

def test_langchain_chat_success():
    app.dependency_overrides[get_current_user] = lambda: {"id": 1}

    mock_chain = MagicMock()
    mock_chain.invoke.return_value = "LangChain test response"

    try:
        with patch(
            "app.modules.ai.router.create_chat_chain",
            return_value=mock_chain,
        ):
            response = client.post(
                "/ai/langchain-chat",
                json={"message": "What is LangChain?"},
            )

        assert response.status_code == 200
        assert response.json() == {
            "response": "LangChain test response"
        }
        mock_chain.invoke.assert_called_once_with(
            {"question": "What is LangChain?"}
        )
    finally:
        app.dependency_overrides.pop(get_current_user, None)



def test_langchain_chat_requires_authentication():
    response = client.post(
        "/ai/langchain-chat",
        json={"message": "Hello"},
    )

    assert response.status_code == 401

def test_langchain_workspace_suggestions_requires_authentication():
    response = client.post(
        "/ai/langchain-workspace-suggestions",
        json={"description": "Organize my machine learning research"},
    )
    assert response.status_code == 401


def test_langchain_workspace_suggestions_success():
    app.dependency_overrides[get_current_user] = lambda: {"id": 1}

    mock_chain = MagicMock()
    mock_chain.invoke.return_value = WorkspaceSuggestion(
        workspace_name="ML Research Hub",
        description="A workspace for organizing machine learning projects.",
        suggested_categories=["Datasets", "Research Papers"],
    )

    try:
        with patch(
            "app.modules.ai.router.create_workspace_suggestion_chain",
            return_value=mock_chain,
        ):
            response = client.post(
                "/ai/langchain-workspace-suggestions",
                json={"description": "Organize my machine learning research"},
            )

        assert response.status_code == 200
        assert response.json()["suggestion"]["workspace_name"] == (
            "ML Research Hub"
        )
        mock_chain.invoke.assert_called_once_with(
            {"description": "Organize my machine learning research"}
        )
    finally:
        app.dependency_overrides.pop(get_current_user, None)