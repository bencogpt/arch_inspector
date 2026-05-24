import os

from agent_architect.evaluator.base import (
    ComplianceAssessor,
    DecisionContext,
    EvaluationResult,
    OverallCompliance,
    PracticeOutcome,
    PracticeResult,
    Severity,
)
from agent_architect.evaluator.fake import FakeComplianceAssessor


def get_assessor() -> ComplianceAssessor:
    impl = os.environ.get("AGENT_ARCH_EVALUATOR", "fake").lower()
    if impl == "fake":
        return FakeComplianceAssessor()
    if impl == "claude":
        from agent_architect.evaluator.claude import ClaudeComplianceAssessor

        return ClaudeComplianceAssessor()
    if impl == "bedrock":
        from agent_architect.evaluator.bedrock import make_bedrock_assessor

        return make_bedrock_assessor()
    raise ValueError(f"unknown AGENT_ARCH_EVALUATOR: {impl}")


__all__ = [
    "ComplianceAssessor",
    "DecisionContext",
    "EvaluationResult",
    "FakeComplianceAssessor",
    "OverallCompliance",
    "PracticeOutcome",
    "PracticeResult",
    "Severity",
    "get_assessor",
]
