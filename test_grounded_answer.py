import pytest
from schemas import GroundedAnswer
from grounded_answer import (
    generate_grounded_answer,
    GroundedAnswerInvalidOutput,
)

chunks = [{
    "name": "Payments Runbook",
    "version": 2,
    "content": "Payment API latency threshold is 2 seconds."
}]


class FakeModel:
    def __init__(self, citations, status = "answered"):
        self.citations = citations
        self.status = status

    def invoke(self, messages):
        return GroundedAnswer(
            answer="Test answer",
            status=self.status,
            citations=self.citations
        )


def test_valid_citation():
    result = generate_grounded_answer(
        "What is the latency threshold?",
        chunks,
        structured_model=FakeModel(["S1"])
    )
    assert result.citations == ["S1"]


def test_invalid_citation():
    with pytest.raises(GroundedAnswerInvalidOutput):
        generate_grounded_answer(
            "What is the latency threshold?",
            chunks,
            structured_model=FakeModel(["S9"])
        )


def test_empty_evidence():
    result = generate_grounded_answer("What is the threshold?", [])
    assert result.status == "insufficient_evidence"
    assert result.citations == []


def test_missing_citation():
    with pytest.raises(GroundedAnswerInvalidOutput):
        generate_grounded_answer("What is the threshold?", chunks,
                                 structured_model=FakeModel([]))


def test_conflict_requires_two_sources():
    with pytest.raises(GroundedAnswerInvalidOutput):
        generate_grounded_answer(
            "What is the threshold?", chunks,
            structured_model=FakeModel(["S1"], "conflicting_evidence")
        )


def test_two_sources():
    conflicting_chunks = chunks + [{
        "name": "Alternative Policy",
        "version": 1,
        "content": "Payment API latency threshold is 4 seconds."
    }]

    result = generate_grounded_answer(
        "What is the threshold?", conflicting_chunks,
        structured_model=FakeModel(["S1", "S2"], "conflicting_evidence")
    )
    assert result.status == "conflicting_evidence"
    assert result.citations == ["S1", "S2"]