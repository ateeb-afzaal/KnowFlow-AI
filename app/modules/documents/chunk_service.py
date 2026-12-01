from sqlalchemy.orm import Session

from app.modules.documents.embeddings import generate_embeddings
from app.modules.documents.models import DocumentChunk


def save_document_chunks(
    db: Session,
    document_id: int,
    chunks: list[str],
) -> list[DocumentChunk]:
    if not chunks:
        return []

    embeddings = generate_embeddings(chunks)

    if len(embeddings) != len(chunks):
        raise ValueError("Embedding count does not match chunk count")

    document_chunks = []

    for index, (content, embedding) in enumerate(
        zip(chunks, embeddings, strict=True)
    ):
        document_chunk = DocumentChunk(
            document_id=document_id,
            chunk_index=index,
            content=content,
            embedding=embedding,
        )

        db.add(document_chunk)
        document_chunks.append(document_chunk)

    db.flush()

    return document_chunks
