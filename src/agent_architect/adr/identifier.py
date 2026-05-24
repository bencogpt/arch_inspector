from datetime import datetime, timezone
from threading import Lock


class IdentifierAllocator:
    """In-memory ADR identifier allocator.

    v0 single-instance only. R-11 calls for Confluence-backed persistence with
    optimistic locking; deferred to v0.2 per PLAN-MVP-001.
    """

    def __init__(self, space_key: str = "ARCH") -> None:
        self._space_key = space_key
        self._counters: dict[int, int] = {}
        self._lock = Lock()

    def next_id(self) -> str:
        year = datetime.now(timezone.utc).year
        with self._lock:
            self._counters[year] = self._counters.get(year, 0) + 1
            seq = self._counters[year]
        return f"{self._space_key}-ADR-{year}-{seq:04d}"
