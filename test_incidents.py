import os
import subprocess
import sys

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session

from database import get_db, enable_foreign_keys
from main import app
from seed import seed_demo


@pytest.fixture
def incident_client(tmp_path):
    url = f"sqlite:///{tmp_path / 'test.db'}"
    env = {**os.environ, "INCIDENTIQ_DATABASE_URL": url}
    subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        env=env,
        check=True,
    )
    test_engine = create_engine(url, connect_args={"check_same_thread": False})
    event.listen(test_engine, "connect", enable_foreign_keys)
    with Session(test_engine) as db:
        service_id = seed_demo(db)
        db.commit()

    def override_get_db():
        with Session(test_engine) as db:
            yield db

    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as client:
            yield client, service_id
    finally:
        app.dependency_overrides.pop(get_db, None)
        test_engine.dispose()


def test_create_and_read_incident(incident_client):
    client, service_id = incident_client
    response = client.post("/incidents", json={
        "title": "  Payment error  ",
        "description": "Checkout fails",
        "severity": "high",
        "service_id": service_id,
    })
    assert response.status_code == 201
    created = response.json()
    assert created["title"] == "Payment error"
    assert created["status"] == "open"
    read = client.get(f"/incidents/{created['id']}")
    assert read.status_code == 200
    assert read.json() == created


def test_invalid_incident(incident_client):
    client, service_id = incident_client
    data = {"title": "Test", "description": "Demo", "severity": "banana", "service_id": service_id}
    assert client.post("/incidents", json=data).status_code == 422
    data["severity"] = "high"
    data["service_id"] = 999999
    assert client.post("/incidents", json=data).status_code == 404
    assert client.get("/incidents").json() == []
    assert client.get("/incidents/999999").status_code == 404


def test_list_filter_and_pagination(incident_client):
    client, service_id = incident_client
    for title, status in [("A", "closed"), ("B", "open"), ("C", "open")]:
        result = client.post("/incidents", json={
            "title": title, "description": "Demo", "severity": "low",
            "status": status, "service_id": service_id,
        })
        assert result.status_code == 201
    assert len(client.get("/incidents").json()) == 3
    assert client.get("/incidents?status=pending").json() == []
    assert client.get("/incidents?status=open&limit=1&offset=0").json()[0]["title"] == "B"
    assert client.get("/incidents?status=open&limit=1&offset=1").json()[0]["title"] == "C"
    assert client.get("/incidents?status=banana").status_code == 422
    assert client.get("/incidents?limit=0").status_code == 422