from sqlalchemy import select
from sqlalchemy.orm import Session

from models import Incident, Service, Application, Document
from schemas import IncidentCreate, Status, DocumentCreate 

from retrieval import build_chunks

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


def get_application(db: Session, application_id: int) -> Application | None: 
    return db.get(Application, application_id)

def publish_document(db: Session, Application_id: int, data: DocumentCreate) -> Document:

    statement = select(Document).where(Document.application_id == Application_id, Document.name == data.name).order_by(Document.version.desc()).limit(1)

    latest = db.scalar(statement)

    next_version = 1
    if latest is not None:
        next_version = latest.version + 1
        latest.status = "superseded"

    document = Document(application_id = Application_id, name = data.name, description = data.description, 
                        content = data.content, version = next_version, status = "active")


    db.add(document)
    db.flush()

    db.add_all(build_chunks(document))
    db.commit()
    db.refresh(document)
    return document

