from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest

from app.modules.documents.rag import answer_document_question


def test_rag_rejects_empty_question():
    db = MagicMock()

    with pytest.raises(ValueError, match="Question cannot be empty"):
        answer_document_question(
            db=db,
            workspace_id=1,
            question="   ",
        )


def test_rag_handles_no_documents():
    db = MagicMock()

    with patch(
        "app.modules.documents.rag.search_document_chunks",
        return_value=[],
    ) as mock_search:
        result = answer_document_question(
            db=db,
            workspace_id=1,
            question="What is machine learning?",
        )

    assert result.sources == []
    assert "No document content" in result.answer

    mock_search.assert_called_once_with(
        db=db,
        workspace_id=1,
        query="What is machine learning?",
        limit=5,
        max_distance=0.5,
    )


def test_rag_generates_answer_with_sources():
    db = MagicMock()

    document = SimpleNamespace(filename="ai_notes.txt")

    chunk = SimpleNamespace(
        id=10,
        document_id=5,
        content="Machine learning is a branch of AI.",
        document=document,
    )

    with (
        patch(
            "app.modules.documents.rag.search_document_chunks",
            return_value=[chunk],
        ),
        patch("app.modules.documents.rag.ChatGroq"),
        patch("app.modules.documents.rag.StrOutputParser"),
        patch(
            "app.modules.documents.rag.ChatPromptTemplate"
        ) as mock_prompt,
    ):
        mock_chain = MagicMock()

        mock_chain.invoke.return_value = (
            "Machine learning is a branch of AI. [1]"
        )
        first_chain = mock_prompt.from_messages.return_value.__or__.return_value
        first_chain.__or__.return_value = mock_chain

        result = answer_document_question(
            db=db,
            workspace_id=1,
            question="What is machine learning?",
        )

    assert result.answer == "Machine learning is a branch of AI. [1]"
    assert len(result.sources) == 1
    assert result.sources[0].document_id == 5
    assert result.sources[0].chunk_id == 10
    assert result.sources[0].filename == "ai_notes.txt"

def test_rag_returns_only_cited_sources():
    db = MagicMock()

    chunks = [
        SimpleNamespace(
            id=10,
            document_id=1,
            content="FastAPI is a Python web framework.",
            document=SimpleNamespace(filename="backend.txt"),
        ),
        SimpleNamespace(
            id=20,
            document_id=2,
            content="PostgreSQL is a relational database.",
            document=SimpleNamespace(filename="database.txt"),
        ),
    ]

    with (
        patch(
            "app.modules.documents.rag.search_document_chunks",
            return_value=chunks,
        ),
        patch("app.modules.documents.rag.ChatGroq"),
        patch("app.modules.documents.rag.StrOutputParser"),
        patch(
            "app.modules.documents.rag.ChatPromptTemplate"
        ) as mock_prompt,
    ):
        mock_chain = MagicMock()
        mock_chain.invoke.return_value = (
            "FastAPI is used for backend development. [1]"
        )

        first_chain = mock_prompt.from_messages.return_value.__or__.return_value
        first_chain.__or__.return_value = mock_chain

        result = answer_document_question(
            db=db,
            workspace_id=1,
            question="Which framework is used?",
        )

    assert result.answer == "FastAPI is used for backend development. [1]"
    assert len(result.sources) == 1
    assert result.sources[0].filename == "backend.txt"
    assert result.sources[0].chunk_id == 10