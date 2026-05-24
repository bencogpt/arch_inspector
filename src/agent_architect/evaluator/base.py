from dataclasses import dataclass
from enum import Enum
from typing import Protocol

from agent_architect.skills import SkillsLibrary


class PracticeOutcome(str, Enum):
    SATISFIED = "SATISFIED"
    VIOLATED = "VIOLATED"
    NOT_APPLICABLE = "NOT_APPLICABLE"


class Severity(str, Enum):
    CRITICAL = "CRITICAL"
    MAJOR = "MAJOR"
    MINOR = "MINOR"


class OverallCompliance(str, Enum):
    COMPLIANT = "COMPLIANT"
    VIOLATION_PRESENT = "VIOLATION_PRESENT"


@dataclass(frozen=True)
class PracticeResult:
    practice_id: str
    practice_name: str
    domain: str
    outcome: PracticeOutcome
    severity: Severity | None
    deviation_description: str | None
    citation: str | None


@dataclass(frozen=True)
class DecisionContext:
    source: str
    title: str
    description: str
    changed_files: tuple[str, ...]
    labels: tuple[str, ...]


@dataclass(frozen=True)
class EvaluationResult:
    skills_library_version: str
    decision_context: DecisionContext
    practices: tuple[PracticeResult, ...]
    overall: OverallCompliance
    highest_severity: Severity | None

    @property
    def violations(self) -> tuple[PracticeResult, ...]:
        return tuple(p for p in self.practices if p.outcome == PracticeOutcome.VIOLATED)


class ComplianceAssessor(Protocol):
    def assess(self, context: DecisionContext, library: SkillsLibrary) -> EvaluationResult: ...
