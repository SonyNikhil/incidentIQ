from sqlalchemy import select
from database import SessionLocal
from models import Application, Service, Document

from retrieval import build_chunks


def seed_demo(db):
    app = db.scalar(select(Application).where(Application.name == "Demo Commerce"))
    if app is None:
        app = Application(name="Demo Commerce")
        db.add(app)
        db.flush()

    service = db.scalar(
        select(Service).where(
            Service.name == "Payments API",
            Service.application_id == app.id,
        )
    )
    if service is None:
        service = Service(name="Payments API", application_id=app.id)
        db.add(service)
        db.flush()

    document = db.scalar(select(Document).where(Document.name == "Payments Runbook", 
                                                Document.application_id == app.id,
                                                Document.version == 1
                                                ))

    if document is None:
        document = Document(name = "Payments Runbook", application_id = app.id, description = "This is a payment test document for the Demo Commerce application.", version = 1,
                            status = "active", content=(
    "Payment API runbook (synthetic). "
    "The latency threshold is 3 seconds. "
    "Check current latency, error rate and recent deployments. "
    "Escalate to the Payments API on-call engineer if the issue persists."),
    )
        db.add(document)
        db.flush()
        db.add_all(build_chunks(document))

    return service.id


if __name__ == "__main__":
    with SessionLocal() as db:
        service_id = seed_demo(db)
        db.commit()
        print(f"Demo data ready. Service ID: {service_id}")


