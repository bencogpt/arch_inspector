from agent_architect.evaluator.base import (
    DecisionContext,
    EvaluationResult,
    OverallCompliance,
    PracticeOutcome,
    PracticeResult,
    Severity,
)
from agent_architect.skills import Practice, SkillsLibrary

NON_APPROVED_DBMS = ("oracle", "dynamodb", "cassandra", "sqlserver", "mssql")


class FakeComplianceAssessor:
    """Deterministic heuristic evaluator for offline demos and tests; no LLM."""

    def assess(self, context: DecisionContext, library: SkillsLibrary) -> EvaluationResult:
        text = self._render(context).lower()
        results = [self._evaluate(p, context, text) for p in library.for_source(context.source)]

        violations = [p for p in results if p.outcome == PracticeOutcome.VIOLATED]
        if violations:
            order = {Severity.CRITICAL: 3, Severity.MAJOR: 2, Severity.MINOR: 1}
            highest = max(
                (v.severity for v in violations if v.severity),
                key=lambda s: order[s],
            )
            overall = OverallCompliance.VIOLATION_PRESENT
        else:
            highest = None
            overall = OverallCompliance.COMPLIANT

        return EvaluationResult(
            skills_library_version=library.version,
            decision_context=context,
            practices=tuple(results),
            overall=overall,
            highest_severity=highest,
        )

    @staticmethod
    def _render(c: DecisionContext) -> str:
        return "\n".join([c.title, c.description, *c.changed_files, *c.labels])

    def _evaluate(self, practice: Practice, ctx: DecisionContext, text: str) -> PracticeResult:
        if practice.id == "dbms-001":
            for nonappr in NON_APPROVED_DBMS:
                if nonappr in text:
                    return self._violated(practice, ctx,
                        f"Non-approved DBMS '{nonappr}' detected in decision context.",
                        self._first_citation(ctx, nonappr))
            return self._satisfied(practice, ctx)

        if practice.id == "dbms-002":
            if "pii" in text and "encrypt" not in text:
                return self._violated(practice, ctx,
                    "PII handling referenced without encryption-at-rest evidence.",
                    self._first_citation(ctx, "pii"))
            return self._satisfied(practice, ctx)

        if practice.id == "api-001":
            api_paths = [f for f in ctx.changed_files if "api/" in f.lower()]
            if not api_paths:
                return self._not_applicable(practice)
            if not any("api/v" in p.lower() for p in api_paths):
                return self._violated(practice, ctx,
                    "API path detected without a /vN/ version segment.",
                    api_paths[0])
            return self._satisfied(practice, ctx, citation=api_paths[0])

        if practice.id == "api-002":
            if "synchronous" in text or "sync http" in text or "blocking call" in text:
                return self._violated(practice, ctx,
                    "Synchronous service-to-service coupling referenced.",
                    self._first_citation(ctx, "synchronous"))
            return self._satisfied(practice, ctx)

        return self._satisfied(practice, ctx)

    @staticmethod
    def _violated(practice: Practice, ctx: DecisionContext, deviation: str, citation: str) -> PracticeResult:
        return PracticeResult(
            practice_id=practice.id,
            practice_name=practice.name,
            domain=practice.domain,
            outcome=PracticeOutcome.VIOLATED,
            severity=Severity(practice.severity),
            deviation_description=deviation,
            citation=citation,
        )

    @staticmethod
    def _satisfied(practice: Practice, ctx: DecisionContext, citation: str | None = None) -> PracticeResult:
        return PracticeResult(
            practice_id=practice.id,
            practice_name=practice.name,
            domain=practice.domain,
            outcome=PracticeOutcome.SATISFIED,
            severity=None,
            deviation_description=None,
            citation=citation or ctx.title or "(decision context)",
        )

    @staticmethod
    def _not_applicable(practice: Practice) -> PracticeResult:
        return PracticeResult(
            practice_id=practice.id,
            practice_name=practice.name,
            domain=practice.domain,
            outcome=PracticeOutcome.NOT_APPLICABLE,
            severity=None,
            deviation_description=None,
            citation=None,
        )

    @staticmethod
    def _first_citation(ctx: DecisionContext, needle: str) -> str:
        needle_l = needle.lower()
        for fld in (ctx.title, ctx.description):
            if needle_l in fld.lower():
                return fld
        for f in ctx.changed_files:
            if needle_l in f.lower():
                return f
        return "(matched in decision context)"
