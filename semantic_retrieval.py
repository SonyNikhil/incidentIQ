from functools import lru_cache
from uuid import uuid4

from langchain_chroma import Chroma
from sqlalchemy import select
from sqlalchemy.orm import Session


from local_embeddings import LocalEmbeddings
from models import DocumentChunk, Document


@lru_cache(maxsize=1)
def get_embeddings():
    return LocalEmbeddings()


def semantic_search( db: Session, application_id: int,
                    query: str, limit: int = 3,):

    statement = (select(DocumentChunk, Document)
                 .join(Document, DocumentChunk.document_id == Document.id)
                 .where(Document.application_id == application_id,
                        Document.status == "active",)
                .order_by(DocumentChunk.document_id, DocumentChunk.chunk_index)                 
                 )

    rows = db.execute(statement).all()

    if not rows:
        return []

    store = Chroma(
            collection_name = f"incidentiq_{uuid4().hex}",
            embedding_function= get_embeddings(),
    )

    try:
        store.add_texts(
            texts = [chunk.content for chunk, document in rows],
            ids = [str(chunk.id) for chunk, document in rows],
            metadatas= [
                {
                    "application_id": document.application_id,
                    "document_id": document.id,
                    "name": document.name,
                    "version": document.version,
                    "chunk_index": chunk.chunk_index,
                }

                for chunk, document in rows
            ],
        )

        results = store.similarity_search_with_score(query, k=limit)

        return [
            {
                **document.metadata,
                "content": document.page_content,
                "distance": float(distance),
            }

            for document, distance in results
        ]

    finally:
        store.delete_collection()



