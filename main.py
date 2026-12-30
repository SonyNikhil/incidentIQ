from fastapi import FastAPI

from typing import Annotated
from fastapi import Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from database import get_db
from schemas import IncidentCreate, IncidentRead, IncidentSummary, Status, DocumentCreate, DocumentRead, DocumentChunkRead
import repository
from schemas import GroundedQuestion, GroundedAnswerRead, GroundedSource
from semantic_retrieval import semantic_search
from grounded_answer import(
        build_context, generate_grounded_answer, GroundedAnswerInvalidOutput
)

from openai import APITimeoutError, OpenAIError
from pydantic import ValidationError
from langchain_core.exceptions import OutputParserException
from grounded_answer import GroundedAnswerUnavailable


from ai_summary import SummaryTimeout, SummaryInvalidOutput, SummaryUnavailable

from ai_summary import summarize_incident

from retrieval import build_chunks, search_chunks

app = FastAPI()
DbSession = Annotated[Session, Depends(get_db)]

@app.get("/health")
def health():
    return{"status": "ok"}


@app.get("/version")
def version():
    return {"version": "0.1.0"}


@app.get("/info")
def info():
    return {"name" : "IncidentIQ"}

@app.post("/incidents", response_model=IncidentRead, status_code = 201)
def create_incident(data: IncidentCreate, db: DbSession):
    if repository.get_service(db, data.service_id) is None:
        raise HTTPException(status_code=404, detail="Service not found")
    try:
        return repository.create_incident(db, data)
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Incident could not be saved")



@app.get("/incidents/{incident_id}", response_model=IncidentRead)
def get_incident(incident_id: int, db: DbSession):
    incident = repository.get_incident(db, incident_id)
    if incident is None:
        raise HTTPException(status_code=404, detail="Incident not found")
    return incident


@app.get("/incidents", response_model = list[IncidentRead])
def list_incidents(db: DbSession, limit: int = Query(default = 20, ge = 1, le = 100),
                   offset: int = Query(default = 0, ge = 0),
                   status: Status | None = None):

    return repository.list_incidents(db, limit, offset, status)


@app.post("/incidents/{incident_id}/summary", response_model=IncidentSummary)
def create_incident_summary(incident_id: int, db: DbSession):
    incident = repository.get_incident(db, incident_id)
    if incident is None:
        raise HTTPException(status_code=404, detail="Incident not found")
    try:
        return summarize_incident(incident)
    except SummaryTimeout:
        raise HTTPException(status_code= 504, detail = "Summary provider timed out")
    except SummaryInvalidOutput:
        raise HTTPException(status_code=502, detail="Invalid summary from provider")
    except SummaryUnavailable:
        raise HTTPException(status_code=503, detail="Summary provider unavailable")


@app.post("/applications/{application_id}/documents", response_model = DocumentRead, status_code=201)
def publish_document(application_id: int, data: DocumentCreate, db: DbSession):
    if repository.get_application(db, application_id) is None:
        raise HTTPException(status_code = 404, detail = "Application not Found")

    try:
        return repository.publish_document(db, application_id, data)
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code = 409, detail = " Document version conflict, please retry")
    




@app.get(
    "/applications/{application_id}/documents/search",
    response_model=list[DocumentChunkRead],
)
def search_documents(
    application_id: int,
    db: DbSession,
    query: str = Query(min_length=1, max_length=500),
    limit: int = Query(default=5, ge=1, le=10),
):
    if repository.get_application(db, application_id) is None:
        raise HTTPException(
            status_code=404,
            detail="Application not found",
        )

    return search_chunks(db, application_id, query, limit)


@app.post(
        "/applications/{application_id}/documents/answer",
        response_model=GroundedAnswerRead,
)
def answer_documents(application_id: int, data: GroundedQuestion, db: DbSession):
    if repository.get_application(db, application_id) is None:
        raise HTTPException(status_code=404, detail="Application not found")

    chunks = semantic_search(db, application_id, data.question)
    _, source_map = build_context(chunks)

    try:
        answer = generate_grounded_answer(data.question, chunks)
    except (APITimeoutError, TimeoutError):
        raise HTTPException(status_code=504, detail="Answer provider timed out")
    except (GroundedAnswerInvalidOutput, ValidationError, OutputParserException):
        raise HTTPException(status_code=502, detail="Invalid grounded answer")
    except (GroundedAnswerUnavailable, OpenAIError) as exc:
        print(type(exc).__name__, getattr(exc, "status_code", None), getattr(exc, "code", None))
        raise HTTPException(status_code=503, detail="Answer provider unavailable")

    sources = [
        GroundedSource(source_id=label, **source_map[label])
        for label in answer.citations
    ]

    return GroundedAnswerRead(**answer.model_dump(), sources=sources)
