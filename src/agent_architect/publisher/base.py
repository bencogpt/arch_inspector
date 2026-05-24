from typing import Protocol

from agent_architect.adr import ADRDocument
from agent_architect.evaluator import PracticeResult


class ADRPublisher(Protocol):
    def publish_adr(self, adr: ADRDocument) -> str: ...
    def append_violations(
        self, adr: ADRDocument, violations: tuple[PracticeResult, ...]
    ) -> None: ...
