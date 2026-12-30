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
import ai_summary

from sqlalchemy import select
from models import Application, Document, DocumentChunk
from retrieval import split_text, embed_text, cosine_similarity

import main
from grounded_answer import generate_grounded_answer
from test_grounded_answer import FakeModel


from grounded_answer import GroundedAnswerInvalidOutput, GroundedAnswerUnavailable

@pytest.fixture
def incident_client(tmp_path, monkeypatch):

    monkeypatch.setenv("INCIDENTIQ_SUMMARY_PROVIDER", "mock")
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



def test_incident_summary(incident_client):
    client, service_id = incident_client
    created = client.post("/incidents", json={
        "title": "Checkout timeout",
        "description": "Payment requests fail",
        "severity": "high",
        "service_id": service_id,
    })
    assert created.status_code == 201
    incident_id = created.json()["id"]
    result = client.post(f"/incidents/{incident_id}/summary")
    assert result.status_code == 200
    assert result.json() == {
        "summary": "Reported incident: Checkout timeout",
        "possible_impact": "Impact is not yet verified.",
        "next_steps": ["Review the incident description", "Check relevant service logs"],
        "unverified_questions": ["What is the root cause?", "Has this happened before?"]
    }
    assert client.post("/incidents/999999/summary").status_code == 404


def create_test_incident(client, service_id):
    response = client.post("/incidents", json={
        "title": "Checkout timeout",
        "description": "synthetic report",
        "severity": "high",
        "service_id": service_id
    },)
    assert response.status_code == 201
    return response.json()["id"]

def test_invalid_summary_output(incident_client, monkeypatch):
    client, service_id = incident_client
    incident_id = create_test_incident(client, service_id)
    monkeypatch.setattr(ai_summary, "mock_summary", lambda incident: {"summary": "Only one field"})
    response = client.post(f"/incidents/{incident_id}/summary")
    assert response.status_code == 502
    assert response.json()["detail"] == "Invalid summary from provider"


def test_summary_timeout(incident_client, monkeypatch):
    client, service_id = incident_client
    incident_id = create_test_incident(client, service_id)

    def fake_timeout(incident):
        raise TimeoutError("simulated timeout")

    monkeypatch.setenv("INCIDENTIQ_SUMMARY_PROVIDER", "openai")
    monkeypatch.setattr(ai_summary, "openai_summary", fake_timeout)
    response = client.post(f"/incidents/{incident_id}/summary")
    assert response.status_code == 504
    assert response.json()["detail"] == "Summary provider timed out"


def test_summary_unavailable(incident_client, monkeypatch):
    client, service_id = incident_client
    incident_id = create_test_incident(client, service_id)
    monkeypatch.setenv("INCIDENTIQ_SUMMARY_PROVIDER", "unsupported")
    response = client.post(f"/incidents/{incident_id}/summary")
    assert response.status_code == 503
    assert response.json()["detail"] == "Summary provider unavailable"


def test_document_publish_versions(incident_client, tmp_path):
    client, service_id = incident_client
    response = client.post("/applications/1/documents", json={
        "name": "Latency Policy",
        "description": "Syntheic latency runbook",
        "content": "Payment API latency threshold is 3 seconds"
    })
    assert response.status_code == 201
    assert response.json()["version"] == 1
    assert response.json()["status"] == "active"

    second_response = client.post("/applications/1/documents",
                                  json={
                                      "name": "Latency Policy",
                                      "description": "Synthetic latency runbook",
                                      "content": "Payment API latency threshold is 2 seconds",

                                  },
                                )

    assert second_response.status_code == 201
    assert second_response.json()["version"] == 2
    assert second_response.json()["status"] == "active"
    assert second_response.json()["id"] != response.json()["id"]


    old_id = response.json()["id"]
    new_id = second_response.json()["id"]

    engine = create_engine(f"sqlite:///{tmp_path / 'test.db'}")

    try:
        with Session(engine) as db:
            old = db.get(Document, old_id)
            new = db.get(Document, new_id)

            assert old.status == "superseded"
            assert new.status == "active"
            assert "3 seconds" in old.content

            old_chunks = list(db.scalars(
                select(DocumentChunk).where(
                    DocumentChunk.document_id == old_id
                )
            ))
            assert len(old_chunks) > 0

            other_app = Application(name="Other Commerce")
            db.add(other_app)
            db.commit()
            db.refresh(other_app)
            other_app_id = other_app.id

    finally:
        engine.dispose()

    other = client.post(
        f"/applications/{other_app_id}/documents",
        json={
            "name": "Latency Policy",
            "description": "Synthetic policy for another app",
            "content": "Payment API latency threshold is 9 seconds.",
        },
    )

    assert other.status_code == 201
    assert other.json()["version"] == 1

    search = client.get(
        "/applications/1/documents/search",
        params={"query": "payment API latency threshold", "limit": 10},
    )

    assert search.status_code == 200

    hits = search.json()

    assert len(hits) > 0
    assert all(hit["application_id"] == 1 for hit in hits)
    assert all(hit["document_id"] != old_id for hit in hits)
    assert all(
        hit["document_id"] != other.json()["id"]
        for hit in hits
    )

    current_policy = [
        hit for hit in hits
        if hit["document_name"] == "Latency Policy"
    ]

    assert current_policy
    assert all(hit["version"] == 2 for hit in current_policy)
    assert any("2 seconds" in hit["content"] for hit in current_policy)



def test_document_validation(incident_client):
    client, service_id = incident_client

    data = {
        "name": "Latency Policy",
        "description": "Synthetic policy",
        "content": "Payment latency threshold is 2 seconds.",
    }

    assert client.post(
        "/applications/999999/documents", json=data
    ).status_code == 404

    invalid_data = {**data, "content": "   "}

    assert client.post(
        "/applications/1/documents", json=invalid_data
    ).status_code == 422

    assert client.get(
        "/applications/999999/documents/search",
        params={"query": "latency"},
    ).status_code == 404

    assert client.get(
        "/applications/1/documents/search",
        params={"query": "latency", "limit": 0},
    ).status_code == 422



def test_chunks_and_similarity():
    assert split_text("A B C D E F G H", 4, 1) == [
        "A B C D",
        "D E F G",
        "G H",
    ]

    vector = embed_text("payment latency")
    same = embed_text("payment latency")
    different = embed_text("database storage")

    assert len(vector) == 512
    assert cosine_similarity(vector, same) == pytest.approx(1.0)
    assert cosine_similarity(vector, same) > cosine_similarity(
        vector, different
    )


def test_grounded_answer_endpoint(incident_client, monkeypatch):
    client, _ = incident_client

    chunk = {
        "document_id": 2,
        "name": "Payments Runbook",
        "version": 2,
        "chunk_index": 0,
        "content": "Payment API latency threshold is 2 seconds."
    }

    monkeypatch.setattr(main, "semantic_search", lambda *args: [chunk])

    def fake_generate(question, chunks):
        return generate_grounded_answer(
            question, chunks, structured_model=FakeModel(["S1"])
        )

    monkeypatch.setattr(main, "generate_grounded_answer", fake_generate)

    response = client.post(
        "/applications/1/documents/answer",
        json={"question": "What is the payment latency threshold?"}
    )

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["status"] == "answered"
    assert body["citations"] == ["S1"]
    assert body["sources"] == [{"source_id": "S1", **chunk}]





@pytest.mark.parametrize("error, expected_status", [
    (GroundedAnswerInvalidOutput("Invalid citation"), 502),
    (GroundedAnswerUnavailable("Provider unavailable"), 503),
    (TimeoutError("Timed out"), 504),
])
def test_grounded_answer_provider_errors(incident_client, monkeypatch, error, expected_status):
    client, _ = incident_client
    monkeypatch.setattr(main, "semantic_search", lambda *args: [])

    def fail_generate(*args):
        raise error

    monkeypatch.setattr(main, "generate_grounded_answer", fail_generate)
    response = client.post(
        "/applications/1/documents/answer",
        json={"question": "What is the latency threshold?"}
    )
    assert response.status_code == expected_status, response.text