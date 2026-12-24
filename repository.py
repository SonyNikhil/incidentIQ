from sqlalchemy import select
from sqlalchemy.orm import Session

from models import Incident, Service, Application, Document
from schemas import IncidentCreate, Status

def get_service(db: Session, service_id: int) -> Service | None:
    return db.get(Service, service_id)

def create_incident(db: Session, data: IncidentCreate) -> Incident:
    incident = Incident(**data.model_dump())
    db.add(incident)
    db.commit()
    db.refresh(incident)
    return incident

def get_incident(db: Session, incident_id: int) -> Incident | None:
    return db.get(Incident, incident_id)


def list_incidents(db: Session, limit: int, offset: int, status: Status | None = None) -> list[Incident]:

    statement = select(Incident)
    if status is not None:
        statement = statement.where(Incident.status == status)

    statement = statement.order_by(Incident.id).offset(offset).limit(limit)
    return list(db.scalars(statement))

