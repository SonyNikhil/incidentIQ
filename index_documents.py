from sqlalchemy import select

from database import SessionLocal
from models import Document, DocumentChunk
from retrieval import build_chunks


def main():
    with SessionLocal() as db:
        documents = db.scalars(
            select(Document).where(Document.status == "active")
        )

        for document in documents:
            existing = db.scalar(
                select(DocumentChunk.id)
                .where(DocumentChunk.document_id == document.id)
                .limit(1)
            )

            if existing is None:
                db.add_all(build_chunks(document))

        db.commit()


if __name__ == "__main__":
    main()