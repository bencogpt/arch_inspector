from pathlib import Path

from agent_architect.adr import ADRDocument, ADRStatus
from agent_architect.evaluator import (
    DecisionContext,
    EvaluationResult,
    OverallCompliance,
    PracticeOutcome,
    PracticeResult,
    Severity,
)
from agent_architect.publisher import FilesystemPublisher


def _adr(identifier="TEST-ADR-2026-0001", status=ADRStatus.VIOLATION_PENDING, violations=()):
    ctx = DecisionContext(
        source="GITLAB_PR", title="t", description="d", changed_files=(), labels=()
    )
    evaluation = EvaluationResult(
        skills_library_version="1.0.0",
        decision_context=ctx,
        practices=tuple(violations),
        overall=(
            OverallCompliance.VIOLATION_PRESENT
            if violations
            else OverallCompliance.COMPLIANT
        ),
        highest_severity=None,
    )
    return ADRDocument(
        identifier=identifier,
        title=f"{identifier}: t",
        status=status,
        skills_library_version="1.0.0",
        generated_at="2026-05-20T00:00:00+00:00",
        markdown=f"# {identifier}\n\n**Status:** `{status.value}`\n",
        evaluation=evaluation,
    )


def test_publish_writes_markdown_file(tmp_path):
    pub = FilesystemPublisher(root=tmp_path)
    adr = _adr()
    location = pub.publish_adr(adr)
    assert Path(location).exists()
    assert Path(location).read_text().startswith(f"# {adr.identifier}")


def test_register_seeded_with_header(tmp_path):
    FilesystemPublisher(root=tmp_path)
    content = (tmp_path / "register.md").read_text()
    assert "# Violation Register" in content
    assert "| ADR |" in content


def test_append_violations_writes_rows(tmp_path):
    pub = FilesystemPublisher(root=tmp_path)
    violation = PracticeResult(
        practice_id="dbms-001",
        practice_name="Approved Catalog",
        domain="DBMS Selection",
        outcome=PracticeOutcome.VIOLATED,
        severity=Severity.CRITICAL,
        deviation_description="bad",
        citation="oracle",
    )
    adr = _adr(violations=(violation,))
    pub.append_violations(adr, (violation,))
    content = (tmp_path / "register.md").read_text()
    assert adr.identifier in content
    assert "Approved Catalog" in content
    assert "OPEN_BLOCKED" in content


def test_no_violations_leaves_register_unchanged(tmp_path):
    pub = FilesystemPublisher(root=tmp_path)
    before = (tmp_path / "register.md").read_text()
    pub.append_violations(_adr(), ())
    assert (tmp_path / "register.md").read_text() == before
