from sqlalchemy import Text, String, ForeignKey, CheckConstraint
from sqlalchemy.orm import Mapped, mapped_column

from database import Base
from sqlalchemy import UniqueConstraint, JSON

class Incident(Base):
    __tablename__ = "incidents"

    __table_args__ = (
        CheckConstraint(
            "status IN ('open', 'closed', 'in_progress', 'pending', 'pending_customer', 'cancelled')",
            name="ck_incidents_status",
        ),
        CheckConstraint(
            "severity IN ('low', 'medium', 'high', 'critical')",
            name="ck_incidents_severity",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key = True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    severity: Mapped[str] = mapped_column(String(20), nullable = False)
    status: Mapped[str] = mapped_column(String(20), nullable = False, default = "open")
    service_id: Mapped[int] = mapped_column(ForeignKey("services.id"), nullable = False)




class Service(Base):
    __tablename__ = "services"

    id: Mapped[int] = mapped_column(primary_key = True)
    name: Mapped[str] = mapped_column(String(100), nullable = False)
    application_id: Mapped[int] = mapped_column(ForeignKey("applications.id"), nullable = False)

class Application(Base):
    __tablename__ = "applications"

    id: Mapped[int] = mapped_column(primary_key = True)
    name: Mapped[str] = mapped_column(String(200), nullable = False)



class Document(Base):
    __tablename__ = "documents"

    __table_args__ = (
        CheckConstraint(
            "status IN('active', 'superseded')",
            name = "ck_documents_status",
        ),
        UniqueConstraint("version", "application_id", "name", name = "uq_documents_version_application_name"),

    )

    id: Mapped[int] = mapped_column(primary_key = True)
    name:Mapped[str] = mapped_column(String(100), nullable = False)
    description: Mapped[str] = mapped_column(Text, nullable = False)
    application_id: Mapped[int] = mapped_column(ForeignKey("applications.id"), nullable = False)
    version: Mapped[int] = mapped_column(nullable = False, default = 1)
    status: Mapped[str] = mapped_column(String(20), nullable = False, default = "active")
    content: Mapped[str] = mapped_column(Text, nullable = False)


class DocumentChunk(Base):
    __tablename__ = "document_chunks"


    __table_args__ = ( UniqueConstraint(
                        "document_id", "chunk_index",
                        name = "uq_document_chunks_document_index",
    ),
    )

    id: Mapped[int] = mapped_column(primary_key= True)
    document_id: Mapped[int] = mapped_column(ForeignKey("documents.id", ondelete= "CASCADE"),
                                      nullable= False,)

    chunk_index: Mapped[int] = mapped_column(nullable = False)
    content: Mapped[str] = mapped_column(Text, nullable = False)
    embedding: Mapped[list[float]] = mapped_column(JSON, nullable=False)
