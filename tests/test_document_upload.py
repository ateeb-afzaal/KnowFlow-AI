
from pathlib import Path
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.modules.documents import storage
from app.modules.documents.models import Document, DocumentChunk


@pytest.fixture
def upload_directory(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    directory = tmp_path / "uploads"
    directory.mkdir()

    monkeypatch.setattr(storage, "UPLOAD_DIR", directory)

    return directory


@pytest.fixture
def workspace_id(client: TestClient, auth_headers):
    response = client.post(
        "/workspaces",
        headers=auth_headers,
        json={
            "name": "Document Test Workspace",
            "description": "Testing secure uploads",
        },
    )

    assert response.status_code == 201
    return response.json()["id"]


def test_upload_requires_authentication(
    client: TestClient,
    workspace_id: int,
):
    response = client.post(
        f"/workspaces/{workspace_id}/documents",
        files={"file": ("notes.txt", b"Test document", "text/plain")},
    )

    assert response.status_code == 401


def test_upload_txt_success(
    client: TestClient,
    db_session: Session,
    auth_headers,
    workspace_id: int,
    upload_directory: Path,
):
    content = b"KnowFlow AI stores and retrieves project knowledge."

    response = client.post(
        f"/workspaces/{workspace_id}/documents",
        headers=auth_headers,
        files={"file": ("notes.txt", content, "text/plain")},
    )

    assert response.status_code == 201, response.text

    document_id = response.json()["id"]

    document = db_session.scalar(
        select(Document).where(Document.id == document_id)
    )

    stored_chunks = db_session.scalars(
    select(DocumentChunk)
    .where(DocumentChunk.document_id == response.json()["id"]    )
    .order_by(DocumentChunk.chunk_index)
    ).all()

    assert document is not None
    assert document.workspace_id == workspace_id
    assert document.filename == "notes.txt"
    assert document.file_size == len(content)

    saved_file = upload_directory / document.storage_id

    assert saved_file.exists()
    assert saved_file.read_bytes() == content
    assert len(stored_chunks) >= 1
    assert stored_chunks[0].chunk_index == 0
    assert "KnowFlow AI" in stored_chunks[0].content
    assert len(stored_chunks[0].embedding) == 384


def test_cannot_upload_to_other_users_workspace(
    client: TestClient,
    auth_headers,
    other_auth_headers,
    workspace_id: int,
    upload_directory: Path,
):
    response = client.post(
        f"/workspaces/{workspace_id}/documents",
        headers=other_auth_headers,
        files={"file": ("private.txt", b"Private notes", "text/plain")},
    )

    assert response.status_code == 404
    assert not any(
    path.is_file() and path.name != "email_checkpoint.log"
    for path in upload_directory.iterdir()
    )


def test_reject_unsupported_file(
    client: TestClient,
    auth_headers,
    workspace_id: int,
    upload_directory: Path,
):
    response = client.post(
        f"/workspaces/{workspace_id}/documents",
        headers=auth_headers,
        files={
            "file": (
                "malware.exe",
                b"Invalid file content",
                "application/octet-stream",
            )
        },
    )

    assert response.status_code == 400
    assert list(upload_directory.iterdir()) == []


def test_reject_invalid_pdf(
    client: TestClient,
    auth_headers,
    workspace_id: int,
    upload_directory: Path,
):
    response = client.post(
        f"/workspaces/{workspace_id}/documents",
        headers=auth_headers,
        files={
            "file": (
                "invalid.pdf",
                b"This is not a real PDF",
                "application/pdf",
            )
        },
    )

    assert response.status_code == 400
    assert list(upload_directory.iterdir()) == []


def test_reject_oversized_file(
    client: TestClient,
    auth_headers,
    workspace_id: int,
    upload_directory: Path,
):
    oversized_content = b"A" * (5 * 1024 * 1024 + 1)

    response = client.post(
        f"/workspaces/{workspace_id}/documents",
        headers=auth_headers,
        files={
            "file": (
                "large.txt",
                oversized_content,
                "text/plain",
            )
        },
    )

    assert response.status_code == 413
    assert list(upload_directory.iterdir()) == []


def test_upload_cleans_file_when_database_fails(
    client: TestClient,
    auth_headers,
    workspace_id: int,
    upload_directory: Path,
):
    with patch(
        "sqlalchemy.orm.Session.commit",
        side_effect=SQLAlchemyError("Simulated database failure"),
    ):
        response = client.post(
            f"/workspaces/{workspace_id}/documents",
            headers=auth_headers,
            files={
                "file": (
                    "failure.txt",
                    b"Test database failure cleanup.",
                    "text/plain",
                )
            },
        )

    assert response.status_code == 500
    assert list(upload_directory.iterdir()) == []


def test_embedding_failure_rolls_back_upload(
    client: TestClient,
    db_session: Session,
    auth_headers,
    workspace_id: int,
    upload_directory: Path,
):
    with patch(
        "app.modules.documents.router.save_document_chunks",
        side_effect=RuntimeError("Embedding generation failed"),
    ):
        response = client.post(
            f"/workspaces/{workspace_id}/documents",
            headers=auth_headers,
            files={
                "file": (
                    "embedding_failure.txt",
                    b"Testing embedding failure cleanup.",
                    "text/plain",
                )
            },
        )

    assert response.status_code == 500

    documents = db_session.scalars(
        select(Document).where(
            Document.workspace_id == workspace_id
        )
    ).all()

    assert documents == []
    assert list(upload_directory.iterdir()) == []
