import json
import os
from typing import Any

from anthropic import Anthropic

from agent_architect.evaluator.base import (
    DecisionContext,
    EvaluationResult,
    OverallCompliance,
    PracticeOutcome,
    PracticeResult,
    Severity,
)
from agent_architect.skills import Practice, SkillsLibrary


class ClaudeComplianceAssessor:
    """Calls the Anthropic API with temperature=0 and a constrained JSON output schema."""

    def __init__(self, model: str | None = None, client: Anthropic | None = None) -> None:
        self._client = client or Anthropic()
        self._model = model or os.environ.get("AGENT_ARCH_CLAUDE_MODEL", "claude-sonnet-4-6")

    def assess(self, context: DecisionContext, library: SkillsLibrary) -> EvaluationResult:
        practices = library.for_source(context.source)
        prompt = self._build_prompt(context, practices)
        response = self._client.messages.create(
            model=self._model,
            max_tokens=4096,
            temperature=0,
            messages=[{"role": "user", "content": prompt}],
        )
        text = "".join(getattr(b, "text", "") for b in response.content)
        parsed = self._extract_json(text)
        return self._build_result(parsed, context, library)

    @staticmethod
    def _build_prompt(context: DecisionContext, practices: tuple[Practice, ...]) -> str:
        practice_dump = "\n".join(
            f"- id={p.id} | name={p.name} | domain={p.domain} | "
            f"defined-severity={p.severity}\n  criteria: {p.criteria}"
            for p in practices
        )
        ctx = "\n".join(
            [
                f"TITLE: {context.title}",
                f"DESCRIPTION: {context.description}",
                "CHANGED FILES:",
                *(f"- {f}" for f in context.changed_files),
                "LABELS:",
                *(f"- {label}" for label in context.labels),
            ]
        )
        return (
            "You evaluate an architectural decision against enterprise practices.\n\n"
            "PRACTICES TO EVALUATE:\n"
            f"{practice_dump}\n\n"
            "DECISION CONTEXT:\n"
            f"{ctx}\n\n"
            "For each practice decide: SATISFIED, VIOLATED, or NOT_APPLICABLE.\n"
            "On VIOLATED: severity equals the practice's defined-severity; provide a "
            "verbatim citation from the decision context.\n\n"
            "Respond ONLY with a JSON object in this shape (no surrounding prose):\n"
            "{\n"
            '  "practices": [\n'
            '    {\n'
            '      "practice_id": "<id>",\n'
            '      "outcome": "SATISFIED" | "VIOLATED" | "NOT_APPLICABLE",\n'
            '      "severity": "CRITICAL" | "MAJOR" | "MINOR" | null,\n'
            '      "deviation_description": "<string or null>",\n'
            '      "citation": "<verbatim from context, or null>"\n'
            '    }\n'
            '  ]\n'
            "}"
        )

    @staticmethod
    def _extract_json(text: str) -> dict[str, Any]:
        start = text.find("{")
        end = text.rfind("}")
        if start == -1 or end == -1:
            raise ValueError(f"no JSON object in Claude response: {text[:200]}")
        return json.loads(text[start : end + 1])

    @staticmethod
    def _build_result(
        parsed: dict[str, Any],
        context: DecisionContext,
        library: SkillsLibrary,
    ) -> EvaluationResult:
        by_id = {p.id: p for p in library.practices}
        results: list[PracticeResult] = []
        for entry in parsed.get("practices", []):
            practice = by_id.get(entry["practice_id"])
            if practice is None:
                continue
            severity_raw = entry.get("severity")
            results.append(
                PracticeResult(
                    practice_id=practice.id,
                    practice_name=practice.name,
                    domain=practice.domain,
                    outcome=PracticeOutcome(entry["outcome"]),
                    severity=Severity(severity_raw) if severity_raw else None,
                    deviation_description=entry.get("deviation_description"),
                    citation=entry.get("citation"),
                )
            )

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
