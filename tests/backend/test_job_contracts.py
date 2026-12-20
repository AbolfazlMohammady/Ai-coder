import pytest
from pydantic import ValidationError
from app.jobs.contracts import JobSubmission, MAX_PAYLOAD_BYTES, payload_digest
from app.jobs.registry import get_handler, register_handler

def test_job_submission_rejects_unknown_task_and_extra_fields():
    with pytest.raises(ValidationError):
        JobSubmission(task_name="agent.run", payload={}, idempotency_key="key-123456")
    with pytest.raises(ValidationError):
        JobSubmission(task_name="knowledge.ingest", payload={}, idempotency_key="key-123456", ignored=True)

def test_job_payload_is_bounded_json_and_rejects_non_finite_numbers():
    with pytest.raises(ValidationError):
        JobSubmission(task_name="knowledge.ingest", payload={"text": "x" * MAX_PAYLOAD_BYTES}, idempotency_key="key-123456")
    with pytest.raises(ValidationError):
        JobSubmission(task_name="knowledge.ingest", payload={"score": float("nan")}, idempotency_key="key-123456")

def test_payload_digest_is_canonical():
    assert payload_digest("knowledge.ingest", {"source_id":"a","scope_id":"b"}) == payload_digest(
        "knowledge.ingest", {"scope_id":"b","source_id":"a"})

def test_handler_registration_is_explicit_and_idempotent():
    async def handler(payload, job_id): return {"ok": True}
    register_handler("test.contract", handler)
    assert get_handler("test.contract") is handler
