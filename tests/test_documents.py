from unittest.mock import MagicMock, patch

import pytest

from app.modules.documents.extraction import extract_text, split_text


def test_extract_txt():
    content = b"KnowFlow AI stores knowledge."

    result = extract_text("sample.txt", content)

    assert result == "KnowFlow AI stores knowledge."


def test_reject_unsupported_file():
    with pytest.raises(ValueError, match="Unsupported file type"):
        extract_text("sample.docx", b"Some content")


def test_reject_empty_document():
    with pytest.raises(ValueError, match="no extractable text"):
        extract_text("empty.txt", b"   ")


def test_split_text():
    text = "KnowFlow AI stores knowledge. " * 100

    chunks = split_text(text)

    assert len(chunks) > 1
    assert all(len(chunk) <= 1000 for chunk in chunks)
    assert all(chunk.strip() for chunk in chunks)
def test_reject_pdf_over_50_pages():
    reader = MagicMock()
    reader.pages = [MagicMock() for _ in range(51)]

    with patch(
        "app.modules.documents.extraction.PdfReader",
        return_value=reader,
    ):
        with pytest.raises(ValueError, match="50-page limit"):
            extract_text("large.pdf", b"%PDF-1.4")


def test_reject_pdf_over_character_limit():
    reader = MagicMock()
    page = MagicMock()
    page.extract_text.return_value = "A" * 500_001
    reader.pages = [page]

    with patch(
        "app.modules.documents.extraction.PdfReader",
        return_value=reader,
    ):
        with pytest.raises(ValueError, match="extracted-text limit"):
            extract_text("large.pdf", b"%PDF-1.4")