import asyncio
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class IngestionEvent:
    ingestion_id: str
    source: str
    payload: bytes
    received_at: str


class IngestionQueue:
    def __init__(self) -> None:
        self._q: asyncio.Queue[IngestionEvent] = asyncio.Queue()

    async def put(self, event: IngestionEvent) -> None:
        await self._q.put(event)

    async def get(self) -> IngestionEvent:
        return await self._q.get()

    def qsize(self) -> int:
        return self._q.qsize()


_singleton: IngestionQueue | None = None


def get_queue() -> IngestionQueue:
    global _singleton
    if _singleton is None:
        _singleton = IngestionQueue()
    return _singleton
