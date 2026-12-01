from unittest.mock import patch
from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.modules.documents.models import Document, DocumentChunk


def test_search_requires_authentication(client: TestClient):
    response = client.post(
        "/workspaces/1/search",
        json={
            "query": "What is machine learning?",
            "limit": 5,
        },
    )

    assert response.status_code == 401

def test_cannot_search_other_users_workspace(
    client: TestClient,
    auth_headers,
    other_auth_headers,
):
    response = client.post(
        "/workspaces",
        headers=other_auth_headers,
        json={"name": "Private Search Workspace"},
    )

    assert response.status_code == 201
    other_workspace_id = response.json()["id"]

    search_response = client.post(
        f"/workspaces/{other_workspace_id}/search",
        headers=auth_headers,
        json={
            "query": "What is in this workspace?",
            "limit": 5,
        },
    )

    assert search_response.status_code == 404
    assert search_response.json()["detail"] == "Workspace not found"

def test_search_returns_document_chunks(
    client: TestClient,
    auth_headers,
):
    workspace_response = client.post(
        "/workspaces",
        headers=auth_headers,
        json={"name": "AI Search Workspace"},
    )

    assert workspace_response.status_code == 201
    workspace_id = workspace_response.json()["id"]

    with patch(
        "app.modules.documents.router.save_document_chunks"
    ):
        upload_response = client.post(
            f"/workspaces/{workspace_id}/documents",
            headers=auth_headers,
            files={
                "file": (
                    "ai_notes.txt",
                    b"Machine learning is a branch of artificial intelligence.",
                    "text/plain",
                )
            },
        )

    assert upload_response.status_code == 201

    with patch(
        "app.modules.documents.router.search_document_chunks"
    ) as mock_search:
        mock_search.return_value = []

        response = client.post(
            f"/workspaces/{workspace_id}/search",
            headers=auth_headers,
            json={
                "query": "What is machine learning?",
                "limit": 5,
            },
        )

    assert response.status_code == 200
    assert response.json() == []
    mock_search.assert_called_once()

def test_search_returns_real_database_results(
    client: TestClient,
    db_session: Session,
    auth_headers,
):
    workspace_response = client.post(
        "/workspaces",
        headers=auth_headers,
        json={"name": "Database Search Test"},
    )

    assert workspace_response.status_code == 201
    workspace_id = workspace_response.json()["id"]

    document = Document(
        workspace_id=workspace_id,
        filename="python_notes.txt",
        content_type="text/plain",
        file_size=100,
        storage_id=uuid4().hex,
    )

    db_session.add(document)
    db_session.flush()

    chunk = DocumentChunk(
        document_id=document.id,
        chunk_index=0,
        content="Python is widely used for machine learning.",
        embedding=[1.0] + [0.0] * 383,
    )

    db_session.add(chunk)
    db_session.flush()

    with patch(
        "app.modules.documents.retrieval.generate_embeddings",
        return_value=[[1.0] + [0.0] * 383],
    ):
        response = client.post(
            f"/workspaces/{workspace_id}/search",
            headers=auth_headers,
            json={
                "query": "What is Python used for?",
                "limit": 5,
            },
        )

    assert response.status_code == 200

    results = response.json()

    assert len(results) == 1
    assert results[0]["filename"] == "python_notes.txt"
    assert results[0]["document_id"] == document.id
    assert results[0]["chunk_id"] == chunk.id
    assert results[0]["chunk_index"] == 0
    assert "machine learning" in results[0]["content"]