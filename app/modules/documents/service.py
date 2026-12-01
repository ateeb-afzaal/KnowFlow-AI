from fastapi import HTTPException, UploadFile, status
from pypdf.errors import PdfReadError

from app.modules.documents.extraction import extract_text, split_text

MAX_FILE_SIZE = 5 * 1024 * 1024  # 5 MB

ALLOWED_TYPES = {
    ".pdf": "application/pdf",
    ".txt": "text/plain",
}


async def process_document_upload(file: UploadFile) -> tuple[bytes, str, list[str]]:
    filename = file.filename or ""

    extension = "." + filename.rsplit(".", 1)[-1].lower()

    if extension not in ALLOWED_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only PDF and TXT files are supported.",
        )

    content = await file.read(MAX_FILE_SIZE + 1)

    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            detail="File size must not exceed 5 MB.",
        )

    if not content:
        raise HTTPException(
            status_code=400,
            detail="Uploaded file is empty.",
        )

    if extension == ".pdf" and not content.startswith(b"%PDF-"):
        raise HTTPException(
            status_code=400,
            detail="Invalid PDF file.",
        )

    if extension == ".txt" and b"\x00" in content:
        raise HTTPException(
            status_code=400,
            detail="Invalid TXT file.",
        )

    try:
        text = extract_text(filename, content)
        chunks = split_text(text)
    except (ValueError, UnicodeError, PdfReadError) as exc:
        raise HTTPException(
            status_code=400,
            detail="Document could not be processed.",
        ) from exc

    return content, text, chunks