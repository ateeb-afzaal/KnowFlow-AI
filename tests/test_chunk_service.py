from unittest.mock import MagicMock, patch

import pytest

from app.modules.documents.chunk_service import save_document_chunks


def test_save_document_chunks():
    db = MagicMock()

    chunks = [
        "Artificial intelligence is transforming technology.",
        "Machine learning allows systems to learn from data.",
    ]

    mock_embeddings = [
        [0.1] * 384,
        [0.2] * 384,
    ]

    with patch(
        "app.modules.documents.chunk_service.generate_embeddings",
        return_value=mock_embeddings,
    ):
        result = save_document_chunks(
            db=db,
            document_id=1,
            chunks=chunks,
        )

    assert len(result) == 2

    assert result[0].document_id == 1
    assert result[0].chunk_index == 0
    assert result[0].content == chunks[0]
    assert len(result[0].embedding) == 384

    assert result[1].chunk_index == 1
    assert result[1].content == chunks[1]

    assert db.add.call_count == 2
    db.flush.assert_called_once()
    db.commit.assert_not_called()


def test_empty_chunks():
    db = MagicMock()

    result = save_document_chunks(
        db=db,
        document_id=1,
        chunks=[],
    )

    assert result == []
    db.add.assert_not_called()
    db.flush.assert_not_called()


def test_embedding_count_mismatch():
    db = MagicMock()

    chunks = ["First chunk", "Second chunk"]

    with patch(
        "app.modules.documents.chunk_service.generate_embeddings",
        return_value=[[0.1] * 384],
    ):
        with pytest.raises(
            ValueError,
            match="Embedding count does not match chunk count",
        ):
            save_document_chunks(
                db=db,
                document_id=1,
                chunks=chunks,
            )

    db.add.assert_not_called()
    db.flush.assert_not_called()