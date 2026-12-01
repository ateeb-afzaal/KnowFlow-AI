from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.modules.documents.models import Document, DocumentChunk
from app.modules.documents.retrieval import search_document_chunks


@pytest.fixture
def workspace_id(
    client: TestClient,
    auth_headers,
) -> int:
    response = client.post(
        "/workspaces",
        headers=auth_headers,
        json={
            "name": "Retrieval Test Workspace",
        },
    )

    assert response.status_code == 201
    return response.json()["id"]

def test_semantic_search_returns_closest_chunk(
    db_session: Session,
    workspace_id: int,
):
    document = Document(
        workspace_id=workspace_id,
        filename="search_test.txt",
        content_type="text/plain",
        file_size=100,
        storage_id="retrieval-test-001",
    )
    db_session.add(document)
    db_session.flush()

    db_session.add_all([
        DocumentChunk(
            document_id=document.id,
            chunk_index=0,
            content="Python machine learning",
            embedding=[1.0] + [0.0] * 383,
        ),
        DocumentChunk(
            document_id=document.id,
            chunk_index=1,
            content="Cooking recipes",
            embedding=[0.0, 1.0] + [0.0] * 382,
        ),
    ])
    db_session.flush()

    with patch(
        "app.modules.documents.retrieval.generate_embeddings",
        return_value=[[1.0] + [0.0] * 383],
    ):
        results = search_document_chunks(
            db=db_session,
            workspace_id=workspace_id,
            query="machine learning",
            limit=2,
        )

    assert len(results) == 2
    assert results[0].content == "Python machine learning"
    assert results[1].content == "Cooking recipes"


def test_semantic_search_rejects_empty_query(db_session: Session):
    with pytest.raises(ValueError, match="Search query cannot be empty"):
        search_document_chunks(
            db=db_session,
            workspace_id=1,
            query="   ",
        )


def test_semantic_search_rejects_invalid_limit(db_session: Session):
    with pytest.raises(ValueError, match="Limit must be between 1 and 20"):
        search_document_chunks(
            db=db_session,
            workspace_id=1,
            query="Python",
            limit=25,
        )


def test_semantic_search_isolated_by_workspace(
    client: TestClient,
    db_session: Session,
    auth_headers,
    other_auth_headers,
):
    own_response = client.post(
        "/workspaces",
        headers=auth_headers,
        json={"name": "My Search Workspace"},
    )

    other_response = client.post(
        "/workspaces",
        headers=other_auth_headers,
        json={"name": "Other Search Workspace"},
    )

    assert own_response.status_code == 201
    assert other_response.status_code == 201

    own_workspace_id = own_response.json()["id"]
    other_workspace_id = other_response.json()["id"]

    own_document = Document(
        workspace_id=own_workspace_id,
        filename="own.txt",
        content_type="text/plain",
        file_size=20,
        storage_id="retrieval-isolation-own",
    )

    other_document = Document(
        workspace_id=other_workspace_id,
        filename="private.txt",
        content_type="text/plain",
        file_size=20,
        storage_id="retrieval-isolation-other",
    )

    db_session.add_all([own_document, other_document])
    db_session.flush()

    db_session.add_all([
        DocumentChunk(
            document_id=own_document.id,
            chunk_index=0,
            content="My workspace content",
            embedding=[1.0] + [0.0] * 383,
        ),
        DocumentChunk(
            document_id=other_document.id,
            chunk_index=0,
            content="Other user's private content",
            embedding=[1.0] + [0.0] * 383,
        ),
    ])
    db_session.flush()

    with patch(
        "app.modules.documents.retrieval.generate_embeddings",
        return_value=[[1.0] + [0.0] * 383],
    ):
        results = search_document_chunks(
            db=db_session,
            workspace_id=own_workspace_id,
            query="workspace content",
        )

    assert len(results) == 1
    assert results[0].content == "My workspace content"
    assert results[0].document_id == own_document.id


def test_search_rejects_invalid_distance(db_session):
    with patch(
        "app.modules.documents.retrieval.generate_embeddings",
        return_value=[[1.0] + [0.0] * 383],
    ):
        for invalid_distance in (-0.1, 2.1):
            with pytest.raises(
                ValueError,
                match="max_distance must be between 0 and 2",
            ):
                search_document_chunks(
                    db=db_session,
                    workspace_id=1,
                    query="test question",
                    max_distance=invalid_distance,
                )

def test_semantic_search_filters_distant_embeddings(
    db_session,
    workspace_id,
):
    from unittest.mock import patch
    from uuid import uuid4

    from app.modules.documents.models import Document, DocumentChunk

    document = Document(
        workspace_id=workspace_id,
        filename="relevance_test.txt",
        content_type="text/plain",
        file_size=100,
        storage_id=uuid4().hex,
    )

    db_session.add(document)
    db_session.flush()

    relevant_chunk = DocumentChunk(
        document_id=document.id,
        chunk_index=0,
        content="Python is used for machine learning.",
        embedding=[1.0] + [0.0] * 383,
    )

    irrelevant_chunk = DocumentChunk(
        document_id=document.id,
        chunk_index=1,
        content="Completely unrelated information.",
        embedding=[0.0, 1.0] + [0.0] * 382,
    )

    db_session.add_all([relevant_chunk, irrelevant_chunk])
    db_session.flush()

    with patch(
        "app.modules.documents.retrieval.generate_embeddings",
        return_value=[[1.0] + [0.0] * 383],
    ):
        results = search_document_chunks(
            db=db_session,
            workspace_id=workspace_id,
            query="What is Python used for?",
            max_distance=0.5,
        )

    returned_ids = {chunk.id for chunk in results}

    assert relevant_chunk.id in returned_ids
    assert irrelevant_chunk.id not in returned_ids