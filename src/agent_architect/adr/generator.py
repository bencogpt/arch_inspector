from dataclasses import dataclass
from datetime import datetime, timezone
from enum import Enum

from agent_architect.adr.identifier import IdentifierAllocator
from agent_architect.evaluator import (
    DecisionContext,
    EvaluationResult,
    OverallCompliance,
    PracticeOutcome,
    Severity,
)


class ADRStatus(str, Enum):
    DRAFT = "DRAFT"
    ACCEPTED = "ACCEPTED"
    VIOLATION_PENDING = "VIOLATION_PENDING"
    BLOCKED = "BLOCKED"
    ACCEPTED_OVERRIDE = "ACCEPTED_OVERRIDE"
    SUPERSEDED = "SUPERSEDED"


@dataclass(frozen=True)
class ADRDocument:
    identifier: str
    title: str
    status: ADRStatus
    skills_library_version: str
    generated_at: str
    markdown: str
    evaluation: EvaluationResult


class ADRGenerator:
    def __init__(self, allocator: IdentifierAllocator | None = None) -> None:
        self._allocator = allocator or IdentifierAllocator()

    def generate(self, evaluation: EvaluationResult) -> ADRDocument:
        identifier = self._allocator.next_id()
        status = self._derive_status(evaluation)
        title = self._title(evaluation, identifier)
        return ADRDocument(
            identifier=identifier,
            title=title,
            status=status,
            skills_library_version=evaluation.skills_library_version,
            generated_at=datetime.now(timezone.utc).isoformat(),
            markdown=self._render(identifier, title, status, evaluation),
            evaluation=evaluation,
        )

    @staticmethod
    def _derive_status(evaluation: EvaluationResult) -> ADRStatus:
        if evaluation.highest_severity == Severity.CRITICAL:
            return ADRStatus.BLOCKED
        if evaluation.overall == OverallCompliance.VIOLATION_PRESENT:
            return ADRStatus.VIOLATION_PENDING
        return ADRStatus.ACCEPTED

    @staticmethod
    def _title(evaluation: EvaluationResult, identifier: str) -> str:
        ctx = evaluation.decision_context
        if ctx.title:
            return f"{identifier}: {ctx.title}"
        return f"{identifier}: Architectural decision from {ctx.source}"

    def _render(
        self,
        identifier: str,
        title: str,
        status: ADRStatus,
        evaluation: EvaluationResult,
    ) -> str:
        ctx = evaluation.decision_context
        sections: list[str] = [
            f"# {title}",
            "",
            f"**Status:** `{status.value}`",
            f"**Skills Library Version:** `{evaluation.skills_library_version}`",
            f"**Source:** {ctx.source}",
            "",
            "## Context",
            ctx.description or "(no description in triggering artifact)",
            "",
            "## Decision",
            self._render_decision(ctx),
            "",
            "## Consequences",
            self._render_consequences(evaluation),
            "",
            "## Alternatives Considered",
            "(no documented alternatives in the triggering artifact)",
            "",
            "## Related Decisions",
            "(none identified)",
            "",
        ]
        if evaluation.overall == OverallCompliance.COMPLIANT:
            sections += self._render_compliance(evaluation)
        else:
            sections += self._render_violation_notice(evaluation)
        return "\n".join(sections)

    @staticmethod
    def _render_decision(ctx: DecisionContext) -> str:
        parts: list[str] = []
        if ctx.changed_files:
            parts.append("Changed files in the triggering artifact:")
            parts.extend(f"- `{f}`" for f in ctx.changed_files)
        if ctx.labels:
            parts.append("")
            parts.append(f"Labels: {', '.join(ctx.labels)}")
        return "\n".join(parts) if parts else "(decision context not provided)"

    @staticmethod
    def _render_consequences(evaluation: EvaluationResult) -> str:
        sat = sum(1 for p in evaluation.practices if p.outcome == PracticeOutcome.SATISFIED)
        vio = len(evaluation.violations)
        na = sum(1 for p in evaluation.practices if p.outcome == PracticeOutcome.NOT_APPLICABLE)
        return (
            f"Evaluation outcome: {evaluation.overall.value}. "
            f"{sat} practices satisfied, {vio} violated, {na} not applicable."
        )

    @staticmethod
    def _render_compliance(evaluation: EvaluationResult) -> list[str]:
        lines = ["## Compliance Confirmation", ""]
        lines.append(
            f"This decision was evaluated against skills library "
            f"`{evaluation.skills_library_version}`."
        )
        lines.append("")
        lines.append("Practices satisfied:")
        for p in evaluation.practices:
            if p.outcome == PracticeOutcome.SATISFIED:
                lines.append(f"- **{p.practice_name}** ({p.domain})")
        not_applicable = [p for p in evaluation.practices if p.outcome == PracticeOutcome.NOT_APPLICABLE]
        if not_applicable:
            lines.extend(["", "Not applicable:"])
            for p in not_applicable:
                lines.append(f"- **{p.practice_name}** ({p.domain})")
        return lines

    @staticmethod
    def _render_violation_notice(evaluation: EvaluationResult) -> list[str]:
        order = {Severity.CRITICAL: 0, Severity.MAJOR: 1, Severity.MINOR: 2}
        violations = sorted(
            evaluation.violations, key=lambda v: order.get(v.severity, 99)
        )
        lines: list[str] = ["## Violation Notice", ""]
        for v in violations:
            sev = v.severity.value if v.severity else "?"
            lines.append(f"### {v.practice_name}  [`{sev}`]")
            lines.append(f"- **Practice ID:** `{v.practice_id}`")
            lines.append(f"- **Domain:** {v.domain}")
            lines.append(f"- **Deviation:** {v.deviation_description or '(not specified)'}")
            lines.append(f"- **Citation:** {v.citation or '(no citation)'}")
            lines.append("")
        return lines
