from pathlib import Path

import pytest

from agent_architect.evaluator import (
    DecisionContext,
    FakeComplianceAssessor,
    OverallCompliance,
    PracticeOutcome,
    Severity,
)
from agent_architect.skills import load_skills_library


@pytest.fixture
def library():
    return load_skills_library(Path(__file__).resolve().parents[2] / "skills" / "v1")


def _ctx(**overrides) -> DecisionContext:
    base = dict(
        source="GITLAB_PR",
        title="",
        description="",
        changed_files=(),
        labels=(),
    )
    base.update(overrides)
    return DecisionContext(**base)


def test_fully_compliant_context_yields_compliant(library):
    result = FakeComplianceAssessor().assess(
        _ctx(
            title="New service on PostgreSQL",
            description="PostgreSQL backend with versioned API.",
            changed_files=("services/foo/handler.py", "api/v1/foo.yaml"),
        ),
        library,
    )
    assert result.overall == OverallCompliance.COMPLIANT
    assert result.highest_severity is None
    assert all(p.outcome != PracticeOutcome.VIOLATED for p in result.practices)


def test_non_approved_dbms_flagged_critical(library):
    result = FakeComplianceAssessor().assess(
        _ctx(
            title="Use Oracle DB",
            description="Oracle for new service.",
            changed_files=("services/foo/handler.py",),
        ),
        library,
    )
    assert result.highest_severity == Severity.CRITICAL
    violations = [p for p in result.practices if p.practice_id == "dbms-001"]
    assert violations[0].outcome == PracticeOutcome.VIOLATED
    assert violations[0].severity == Severity.CRITICAL


def test_unversioned_api_flagged_major(library):
    result = FakeComplianceAssessor().assess(
        _ctx(
            title="Add new endpoint on PostgreSQL",
            description="PostgreSQL backed; new endpoints.",
            changed_files=("services/foo/handler.py", "api/foo.yaml"),
        ),
        library,
    )
    api_violations = [p for p in result.practices if p.practice_id == "api-001"]
    assert api_violations[0].outcome == PracticeOutcome.VIOLATED
    assert api_violations[0].severity == Severity.MAJOR


def test_pii_without_encryption_flagged_critical(library):
    result = FakeComplianceAssessor().assess(
        _ctx(
            title="Store user PII data on PostgreSQL",
            description="Persist customer PII.",
        ),
        library,
    )
    pii_violations = [
        p
        for p in result.practices
        if p.practice_id == "dbms-002" and p.outcome == PracticeOutcome.VIOLATED
    ]
    assert len(pii_violations) == 1


def test_skills_library_version_recorded(library):
    result = FakeComplianceAssessor().assess(
        _ctx(title="ok", changed_files=("services/foo.py",)),
        library,
    )
    assert result.skills_library_version == library.version
