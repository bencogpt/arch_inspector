from dataclasses import dataclass
from enum import Enum
from typing import Any


class Classification(str, Enum):
    HIGH_IMPACT = "HIGH_IMPACT"
    ROUTINE = "ROUTINE"


HIR_001_FILE_COUNT_THRESHOLD = 10

HIR_002_ARCHITECTURAL_PATH_PREFIXES = (
    "services/",
    "api/",
    "schema/",
    "migrations/",
    "infra/",
)

HIR_003_ARCHITECTURAL_LABELS = frozenset(
    {"architectural", "adr-required", "breaking-change"}
)


@dataclass(frozen=True)
class ClassificationResult:
    classification: Classification
    matched_rules: tuple[str, ...]


def classify_gitlab_pr(payload: dict[str, Any]) -> ClassificationResult:
    matched: list[str] = []

    changed_files = list(payload.get("changes", []))
    if len(changed_files) > HIR_001_FILE_COUNT_THRESHOLD:
        matched.append("HIR-001")

    for path in changed_files:
        if any(path.startswith(p) for p in HIR_002_ARCHITECTURAL_PATH_PREFIXES):
            matched.append("HIR-002")
            break

    labels = {str(label).lower() for label in payload.get("labels", [])}
    if labels & HIR_003_ARCHITECTURAL_LABELS:
        matched.append("HIR-003")

    classification = (
        Classification.HIGH_IMPACT if matched else Classification.ROUTINE
    )
    return ClassificationResult(
        classification=classification,
        matched_rules=tuple(matched),
    )
