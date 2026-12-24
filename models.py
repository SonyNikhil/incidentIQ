from sqlalchemy import Text, String, ForeignKey, CheckConstraint
from sqlalchemy.orm import Mapped, mapped_column

from database import Base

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

    id: Mapped[int] = mapped_column(primary_key = True)
    name:Mapped[str] = mapped_column(String(100), nullable = False)
    description: Mapped[str] = mapped_column(Text, nullable = False)
    application_id: Mapped[int] = mapped_column(ForeignKey("applications.id"), nullable = False)

