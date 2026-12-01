from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.documents.embeddings import generate_embeddings
from app.modules.documents.models import Document, DocumentChunk


def search_document_chunks(
    db: Session,
    workspace_id: int,
    query: str,
    limit: int = 5,
    max_distance: float | None = None,
) -> list[DocumentChunk]:
    if not query.strip():
        raise ValueError("Search query cannot be empty")

    if not 1 <= limit <= 20:
        raise ValueError("Limit must be between 1 and 20")

    query_embedding = generate_embeddings([query])[0]
    distance = DocumentChunk.embedding.cosine_distance(query_embedding)

    stmt = (
        select(DocumentChunk)
        .join(Document, DocumentChunk.document_id == Document.id)
        .where(Document.workspace_id == workspace_id)
    )

    if max_distance is not None:
        if not 0 <= max_distance <= 2:
            raise ValueError("max_distance must be between 0 and 2")

        stmt = stmt.where(distance <= max_distance)

    stmt = stmt.order_by(distance).limit(limit)

    return list(db.scalars(stmt).all())