
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.modules.documents.rag import RAGServiceError


def test_ask_requires_authentication(client: TestClient):
    response = client.post(
        "/workspaces/1/ask",
        json={"question": "What is machine learning?"},
    )

    assert response.status_code == 401


def test_cannot_ask_other_users_workspace(
    client: TestClient,
    auth_headers,
    other_auth_headers,
):
    response = client.post(
        "/workspaces",
        headers=other_auth_headers,
        json={"name": "Private RAG Workspace"},
    )

    assert response.status_code == 201
    other_workspace_id = response.json()["id"]

    ask_response = client.post(
        f"/workspaces/{other_workspace_id}/ask",
        headers=auth_headers,
        json={"question": "What information is stored here?"},
    )

    assert ask_response.status_code == 404
    assert ask_response.json()["detail"] == "Workspace not found"

def test_ask_returns_answer_with_sources(
    client: TestClient,
    auth_headers,
):
    workspace_response = client.post(
        "/workspaces",
        headers=auth_headers,
        json={"name": "RAG Answer Test"},
    )

    assert workspace_response.status_code == 201
    workspace_id = workspace_response.json()["id"]

    mock_result = {
        "answer": "Machine learning is a branch of AI. [1]",
        "sources": [
            {
                "document_id": 5,
                "filename": "ai_notes.txt",
                "chunk_id": 10,
            }
        ],
    }

    with patch(
        "app.modules.documents.router.answer_document_question",
        return_value=mock_result,
    ) as mock_answer:
        response = client.post(
            f"/workspaces/{workspace_id}/ask",
            headers=auth_headers,
            json={
                "question": "What is machine learning?",
            },
        )

    assert response.status_code == 200

    data = response.json()

    assert data["answer"] == "Machine learning is a branch of AI. [1]"
    assert len(data["sources"]) == 1
    assert data["sources"][0]["filename"] == "ai_notes.txt"
    assert data["sources"][0]["document_id"] == 5
    assert data["sources"][0]["chunk_id"] == 10

    mock_answer.assert_called_once_with(
        db=mock_answer.call_args.kwargs["db"],
        workspace_id=workspace_id,
        question="What is machine learning?",
    )

def test_ask_returns_no_document_message(
    client: TestClient,
    auth_headers,
):
    workspace_response = client.post(
        "/workspaces",
        headers=auth_headers,
        json={"name": "Empty RAG Workspace"},
    )

    assert workspace_response.status_code == 201
    workspace_id = workspace_response.json()["id"]

    with patch(
        "app.modules.documents.rag.search_document_chunks",
        return_value=[],
    ):
        response = client.post(
            f"/workspaces/{workspace_id}/ask",
            headers=auth_headers,
            json={
                "question": "What is machine learning?",
            },
        )

    assert response.status_code == 200

    data = response.json()

    assert data["answer"] == (
        "No document content was found to answer this question."
    )
    assert data["sources"] == []


def test_ask_returns_503_when_groq_fails(
    client: TestClient,
    auth_headers,
):
    workspace_response = client.post(
        "/workspaces",
        headers=auth_headers,
        json={"name": "Groq Error Test"},
    )

    assert workspace_response.status_code == 201
    workspace_id = workspace_response.json()["id"]

    with patch(
        "app.modules.documents.router.answer_document_question",
        side_effect=RAGServiceError("Groq unavailable"),
    ):
        response = client.post(
            f"/workspaces/{workspace_id}/ask",
            headers=auth_headers,
            json={"question": "What is machine learning?"},
        )

    assert response.status_code == 503
    assert response.json() == {
        "detail": "The AI service is temporarily unavailable."
    }
