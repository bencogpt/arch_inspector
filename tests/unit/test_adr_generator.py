from agent_architect.adr import ADRGenerator, ADRStatus, IdentifierAllocator
from agent_architect.evaluator import (
    DecisionContext,
    EvaluationResult,
    OverallCompliance,
    PracticeOutcome,
    PracticeResult,
    Severity,
)


def _ctx() -> DecisionContext:
    return DecisionContext(
        source="GITLAB_PR",
        title="Test PR",
        description="A test PR.",
        changed_files=("src/test.py",),
        labels=("architectural",),
    )


def _eval(violations=None, severity=None) -> EvaluationResult:
    practices: list[PracticeResult] = []
    if violations:
        for sev, name in violations:
            practices.append(
                PracticeResult(
                    practice_id=f"test-{name}",
                    practice_name=name,
                    domain="Test Domain",
                    outcome=PracticeOutcome.VIOLATED,
                    severity=sev,
                    deviation_description=f"violated {name}",
                    citation="cite",
                )
            )
    else:
        practices.append(
            PracticeResult(
                practice_id="test-ok",
                practice_name="ok",
                domain="Test Domain",
                outcome=PracticeOutcome.SATISFIED,
                severity=None,
                deviation_description=None,
                citation="cite",
            )
        )
    overall = (
        OverallCompliance.VIOLATION_PRESENT if violations else OverallCompliance.COMPLIANT
    )
    return EvaluationResult(
        skills_library_version="1.0.0",
        decision_context=_ctx(),
        practices=tuple(practices),
        overall=overall,
        highest_severity=severity,
    )


def test_compliant_yields_accepted():
    adr = ADRGenerator().generate(_eval())
    assert adr.status == ADRStatus.ACCEPTED
    assert "Compliance Confirmation" in adr.markdown
    assert "Violation Notice" not in adr.markdown


def test_major_yields_violation_pending():
    adr = ADRGenerator().generate(
        _eval(violations=[(Severity.MAJOR, "api")], severity=Severity.MAJOR)
    )
    assert adr.status == ADRStatus.VIOLATION_PENDING
    assert "Violation Notice" in adr.markdown
    assert "MAJOR" in adr.markdown


def test_critical_yields_blocked():
    adr = ADRGenerator().generate(
        _eval(
            violations=[(Severity.CRITICAL, "dbms")], severity=Severity.CRITICAL
        )
    )
    assert adr.status == ADRStatus.BLOCKED
    assert "CRITICAL" in adr.markdown


def test_identifiers_increment():
    gen = ADRGenerator(allocator=IdentifierAllocator(space_key="TEST"))
    first = gen.generate(_eval()).identifier
    second = gen.generate(_eval()).identifier
    assert first != second
    assert "0001" in first
    assert "0002" in second
    assert first.startswith("TEST-ADR-")


def test_skills_library_version_present_in_markdown():
    adr = ADRGenerator().generate(_eval())
    assert "1.0.0" in adr.markdown
