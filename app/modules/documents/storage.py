from pathlib import Path
from uuid import uuid4

UPLOAD_DIR = Path("uploads")


def save_document(content: bytes) -> str:
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

    storage_id = uuid4().hex
    file_path = UPLOAD_DIR / storage_id

    with file_path.open("xb") as saved_file:
        saved_file.write(content)

    return storage_id


def delete_document(storage_id: str) -> None:
    file_path = UPLOAD_DIR / storage_id
    file_path.unlink(missing_ok=True)