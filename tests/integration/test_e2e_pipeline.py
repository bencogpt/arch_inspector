import json
from pathlib import Path

import pytest

from agent_architect.adr import ADRGenerator
from agent_architect.evaluator import FakeComplianceAssessor
from agent_architect.publisher import FilesystemPublisher
from agent_architect.queue import IngestionEvent
from agent_architect.skills import load_skills_library
from agent_architect.worker import Pipeline


@pytest.fixture
def library():
    return load_skills_library(Path(__file__).resolve().parents[2] / "skills" / "v1")


@pytest.fixture
def pipeline(library, tmp_path):
    return Pipeline(
        library=library,
        assessor=FakeComplianceAssessor(),
        generator=ADRGenerator(),
        publisher=FilesystemPublisher(root=tmp_path),
    )


def _event(ingestion_id: str, payload: dict) -> IngestionEvent:
    return IngestionEvent(
        ingestion_id=ingestion_id,
        source="gitlab",
        payload=json.dumps(payload).encode(),
        received_at="2026-05-20T00:00:00+00:00",
    )


async def test_compliant_pr_yields_accepted_adr_in_filesystem(pipeline, tmp_path):
    result = await pipeline.handle(
        _event(
            "test-1",
            {
                "title": "Add receipts on PostgreSQL",
                "description": "PostgreSQL-backed receipts service with versioned API.",
                "changes": [
                    "services/receipts/handler.py",
                    "api/v1/receipts.yaml",
                ],
                "labels": ["architectural"],
            },
        )
    )
    assert result is not None
    assert result["outcome"] == "evaluated"
    assert result["adr_status"] == "ACCEPTED"
    assert result["violation_count"] == 0
    adr_file = tmp_path / "adrs" / f"{result['adr_id']}.md"
    assert adr_file.exists()
    text = adr_file.read_text()
    assert "## Compliance Confirmation" in text
    assert "ACCEPTED" in text
    assert "Violation Notice" not in text


async def test_critical_violation_yields_blocked_adr_and_register_row(
    pipeline, tmp_path
):
    result = await pipeline.handle(
        _event(
            "test-2",
            {
                "title": "Use Oracle for billing",
                "description": "Oracle DB selected; stores customer PII directly.",
                "changes": ["services/billing/handler.py", "migrations/0099.sql"],
                "labels": ["architectural"],
            },
        )
    )
    assert result["adr_status"] == "BLOCKED"
    assert result["violation_count"] >= 1
    text = (tmp_path / "adrs" / f"{result['adr_id']}.md").read_text()
    assert "BLOCKED" in text
    assert "## Violation Notice" in text
    assert "CRITICAL" in text
    register = (tmp_path / "register.md").read_text()
    assert result["adr_id"] in register
    assert "OPEN_BLOCKED" in register


async def test_major_violation_yields_violation_pending(pipeline, tmp_path):
    result = await pipeline.handle(
        _event(
            "test-3",
            {
                "title": "New endpoint on PostgreSQL",
                "description": "PostgreSQL service exposing /billing API.",
                "changes": ["services/foo/handler.py", "api/foo.yaml"],
                "labels": ["architectural"],
            },
        )
    )
    assert result["adr_status"] == "VIOLATION_PENDING"
    assert result["violation_count"] >= 1


async def test_routine_pr_skipped_no_adr(pipeline, tmp_path):
    result = await pipeline.handle(
        _event(
            "test-4",
            {
                "title": "Fix typo",
                "description": "",
                "changes": ["docs/readme.md"],
                "labels": [],
            },
        )
    )
    assert result == {"ingestion_id": "test-4", "outcome": "routine"}
    assert not any((tmp_path / "adrs").glob("*.md"))


async def test_invalid_payload_returns_none(pipeline):
    bad = IngestionEvent(
        ingestion_id="test-5",
        source="gitlab",
        payload=b"not-json-at-all",
        received_at="2026-05-20T00:00:00+00:00",
    )
    assert await pipeline.handle(bad) is None
