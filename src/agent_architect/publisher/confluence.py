from agent_architect.adr import ADRDocument
from agent_architect.evaluator import PracticeResult


class HttpConfluencePublisher:
    """Confluence REST v2 publisher — v0.2 deliverable per PLAN-MVP-001.

    Stubbed in v0; use FilesystemPublisher for the offline demo loop.
    """

    def __init__(self, *, base_url: str, token: str, space_key: str) -> None:
        self._base_url = base_url
        self._token = token
        self._space_key = space_key

    def publish_adr(self, adr: ADRDocument) -> str:
        raise NotImplementedError(
            "HttpConfluencePublisher is a v0.2 deliverable; use AGENT_ARCH_PUBLISHER=filesystem for v0."
        )

    def append_violations(
        self, adr: ADRDocument, violations: tuple[PracticeResult, ...]
    ) -> None:
        raise NotImplementedError(
            "HttpConfluencePublisher.append_violations is a v0.2 deliverable."
        )
