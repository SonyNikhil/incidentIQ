import hashlib
import math
import re
from sqlalchemy import select
from sqlalchemy.orm import Session


from models import Document, DocumentChunk

VECTOR_SIZE = 512

def split_text(content: str,chunk_size: int = 80,overlap: int = 20,) -> list[str]: 

    if chunk_size <=0 or not 0 <= overlap<chunk_size:
        raise ValueError("invalid chunk size or overlap")

    words = content.split()
    chunks = []
    step = chunk_size - overlap

    for start in range(0, len(words), step):

        chunk = words[start:start + chunk_size]
        chunks.append(" ".join(chunk))

        if start + chunk_size >= len(words):
            break


    return chunks

def embed_text(content: str) -> list[float]:
    vector = [0.0] * VECTOR_SIZE
    tokens = re.findall(r"\w+", content.casefold())

    for token in tokens:
        digest = hashlib.blake2b(
            token.encode("utf-8"), digest_size=8
        ).digest()

        index = int.from_bytes(digest, "big") % VECTOR_SIZE
        vector[index] += 1.0

    length = math.sqrt(sum(value ** 2 for value in vector))

    if length == 0:
        return vector

    return [value / length for value in vector]


def cosine_similarity(
    left: list[float], right: list[float]
) -> float:
    if len(left) != len(right):
        raise ValueError("Vector dimensions must match")

    return sum(a * b for a, b in zip(left, right))


def build_chunks(document: Document) -> list[DocumentChunk]:
    return [
        DocumentChunk(
            document_id=document.id,
            chunk_index=index,
            content=chunk,
            embedding=embed_text(chunk),
        )
        for index, chunk in enumerate(split_text(document.content))
    ]
    


def search_chunks(
    db: Session,
    application_id: int,
    query: str,
    limit: int = 5,
) -> list[dict]:
    query_vector = embed_text(query)

    statement = (
        select(DocumentChunk, Document)
        .join(Document, DocumentChunk.document_id == Document.id)
        .where(
            Document.application_id == application_id,
            Document.status == "active",
        )
    )

    results = []

    for chunk, document in db.execute(statement):
        score = cosine_similarity(
            query_vector, chunk.embedding
        )

        if score > 0:
            results.append({
                "document_id": document.id,
                "application_id": document.application_id,
                "document_name": document.name,
                "version": document.version,
                "chunk_index": chunk.chunk_index,
                "content": chunk.content,
                "score": score,
            })

    results.sort(
        key=lambda item: (
            -item["score"],
            item["document_id"],
            item["chunk_index"],
        )
    )

    return results[:limit]