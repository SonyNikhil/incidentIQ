from typing import Literal
from pydantic import BaseModel, ConfigDict, Field

Severity = Literal["low", "medium", "high", "critical"]
Status = Literal["open", "closed", "in_progress", "pending", "pending_customer", "cancelled"]

class IncidentCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    title: str = Field(min_length = 1, max_length = 200)
    description: str = Field(min_length = 1)
    severity: Severity
    status: Status = "open"
    service_id: int = Field(gt = 0)


class IncidentRead(IncidentCreate):
    id: int
    model_config = ConfigDict(from_attributes = True)


class IncidentSummary(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    summary: str = Field(min_length=1)
    unverified_questions: list[str] = Field(min_length =1)
    possible_impact: str = Field(min_length=1)
    next_steps: list[str] = Field(min_length=1)


class DocumentCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace = True, extra = "forbid")

    name: str = Field(min_length = 1, max_length = 100)
    description: str = Field(min_length = 1, max_length = 2000)
    content: str = Field(min_length = 1, max_length = 50000)


class DocumentRead(DocumentCreate):
    model_config = ConfigDict(from_attributes = True)

    id: int = Field(gt = 0)
    application_id: int = Field(gt = 0)
    version: int = Field(gt = 0)
    status: str = Field(Literal["active", "superseded"])


class DocumentChunkRead(BaseModel):
    document_id: int
    application_id: int
    document_name: str
    version: int
    chunk_index: int
    content: str
    score: float


class GroundedAnswer(BaseModel):
    answer: str
    status: Literal["answered", "insufficient_evidence", "conflicting_evidence"]
    citations: list[str]



class GroundedSource(BaseModel):
    source_id: str
    document_id: int
    name: str
    version: int
    chunk_index: int
    content: str


class GroundedAnswerRead(GroundedAnswer):
    sources: list[GroundedSource]


class GroundedQuestion(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra= "forbid")
    question: str = Field(min_length=1, max_length=500)