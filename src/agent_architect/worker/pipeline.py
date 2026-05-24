import json

from agent_architect.adr import ADRGenerator
from agent_architect.classifier import (
    Classification,
    ClassificationResult,
    classify_gitlab_pr,
)
from agent_architect.evaluator import ComplianceAssessor, DecisionContext
from agent_architect.observability import log_event
from agent_architect.publisher.base import ADRPublisher
from agent_architect.queue import IngestionEvent, IngestionQueue
from agent_architect.skills import SkillsLibrary

_SOURCE_MAP = {
    "gitlab": "GITLAB_PR",
    "sdd": "SDD_SPEC",
    "claude_code": "CLAUDE_CODE",
}


class Pipeline:
    def __init__(
        self,
        *,
        library: SkillsLibrary,
        assessor: ComplianceAssessor,
        generator: ADRGenerator,
        publisher: ADRPublisher,
    ) -> None:
        self._library = library
        self._assessor = assessor
        self._generator = generator
        self._publisher = publisher

    async def handle(self, event: IngestionEvent) -> dict | None:
        try:
            payload = json.loads(event.payload.decode("utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError) as exc:
            log_event(
                "pipeline",
                "failed-payload-parse",
                ingestion_id=event.ingestion_id,
                error=str(exc),
            )
            return None

        classification = self._classify(event.source, payload)
        log_event(
            "pipeline_classify",
            classification.classification.value.lower(),
            ingestion_id=event.ingestion_id,
            source=event.source,
            matched_rules=list(classification.matched_rules),
        )

        if classification.classification != Classification.HIGH_IMPACT:
            return {"ingestion_id": event.ingestion_id, "outcome": "routine"}

        ctx = self._context(event.source, payload)
        evaluation = self._assessor.assess(ctx, self._library)
        log_event(
            "pipeline_evaluate",
            evaluation.overall.value.lower(),
            ingestion_id=event.ingestion_id,
            violation_count=len(evaluation.violations),
            highest_severity=(
                evaluation.highest_severity.value if evaluation.highest_severity else None
            ),
        )

        adr = self._generator.generate(evaluation)
        log_event(
            "pipeline_adr_generated",
            "ok",
            ingestion_id=event.ingestion_id,
            adr_id=adr.identifier,
            status=adr.status.value,
        )

        location = self._publisher.publish_adr(adr)
        log_event(
            "pipeline_publish",
            "ok",
            ingestion_id=event.ingestion_id,
            adr_id=adr.identifier,
            location=location,
        )

        self._publisher.append_violations(adr, evaluation.violations)
        if evaluation.violations:
            log_event(
                "pipeline_register_update",
                "ok",
                ingestion_id=event.ingestion_id,
                adr_id=adr.identifier,
                violation_count=len(evaluation.violations),
            )

        return {
            "ingestion_id": event.ingestion_id,
            "outcome": "evaluated",
            "adr_id": adr.identifier,
            "adr_status": adr.status.value,
            "publication_location": location,
            "violation_count": len(evaluation.violations),
        }

    @staticmethod
    def _classify(source: str, payload: dict) -> ClassificationResult:
        if source == "gitlab":
            return classify_gitlab_pr(payload)
        return ClassificationResult(
            classification=Classification.ROUTINE, matched_rules=()
        )

    @staticmethod
    def _context(source: str, payload: dict) -> DecisionContext:
        return DecisionContext(
            source=_SOURCE_MAP.get(source, source.upper()),
            title=payload.get("title", "") or payload.get("object_kind", ""),
            description=payload.get("description", ""),
            changed_files=tuple(payload.get("changes", [])),
            labels=tuple(payload.get("labels", [])),
        )


class QueueWorker:
    def __init__(self, queue: IngestionQueue, pipeline: Pipeline) -> None:
        self._queue = queue
        self._pipeline = pipeline
        self._running = False

    async def run_forever(self) -> None:
        self._running = True
        while self._running:
            event = await self._queue.get()
            try:
                await self._pipeline.handle(event)
            except Exception as exc:  # noqa: BLE001
                log_event(
                    "pipeline",
                    "exception",
                    ingestion_id=event.ingestion_id,
                    error_type=type(exc).__name__,
                    error=str(exc),
                )

    def stop(self) -> None:
        self._running = False
