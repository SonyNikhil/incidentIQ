from sqlalchemy import select
from database import SessionLocal
from models import Application, Service, Document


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
                                                Document.description == "This is a payment test document for the Demo Commerce application."
                                                ))

    if document is None:
        document = Document(name = "Payments Runbook", application_id = app.id, description = "This is a payment test document for the Demo Commerce application.")
        db.add(document)
        db.flush()

    return service.id


if __name__ == "__main__":
    with SessionLocal() as db:
        service_id = seed_demo(db)
        db.commit()
        print(f"Demo data ready. Service ID: {service_id}")


