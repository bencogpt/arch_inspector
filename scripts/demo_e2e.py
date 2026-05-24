"""End-to-end MVP demo. Runs in-process with the fake assessor + filesystem publisher.

No API keys, no network, no Confluence. Produces ADR markdown files in ./out/adrs/
and updates ./out/register.md.
"""
import asyncio
import json
from pathlib import Path

from agent_architect.adr import ADRGenerator
from agent_architect.evaluator import FakeComplianceAssessor
from agent_architect.publisher import FilesystemPublisher
from agent_architect.queue import IngestionEvent
from agent_architect.skills import load_skills_library
from agent_architect.worker import Pipeline


def banner(text: str) -> None:
    print(f"\n{'=' * 70}\n{text}\n{'=' * 70}")


CASES = [
    {
        "name": "Compliant PR — PostgreSQL, versioned /v1/ API, no PII",
        "payload": {
            "title": "Add receipts service on PostgreSQL",
            "description": "New receipts microservice backed by PostgreSQL. API at /v1/receipts.",
            "changes": [
                "services/receipts/handler.py",
                "api/v1/receipts.yaml",
                "migrations/0042_create_receipts.sql",
            ],
            "labels": ["architectural"],
        },
    },
    {
        "name": "Violations — Oracle (non-approved), unversioned API, PII without encryption",
        "payload": {
            "title": "Add billing service on Oracle",
            "description": "New billing service backed by Oracle. Stores customer PII directly.",
            "changes": [
                "services/billing/handler.py",
                "api/billing.yaml",
                "migrations/0099_create_billing.sql",
            ],
            "labels": ["architectural", "breaking-change"],
        },
    },
    {
        "name": "Routine PR — docs only, no architectural impact",
        "payload": {
            "title": "Fix typo in README",
            "description": "Doc-only change.",
            "changes": ["docs/README.md"],
            "labels": [],
        },
    },
]


async def main() -> int:
    repo_root = Path(__file__).resolve().parents[1]
    out_dir = repo_root / "out"

    if out_dir.exists():
        for p in (out_dir / "adrs").glob("*.md"):
            p.unlink()
        (out_dir / "register.md").unlink(missing_ok=True)

    library = load_skills_library(repo_root / "skills" / "v1")
    pipeline = Pipeline(
        library=library,
        assessor=FakeComplianceAssessor(),
        generator=ADRGenerator(),
        publisher=FilesystemPublisher(root=out_dir),
    )

    banner("SKILLS LIBRARY")
    print(f"version: {library.version}")
    for p in library.practices:
        print(f"  [{p.severity:8s}] {p.id}  {p.name}  ({p.domain})")

    results: list[dict] = []
    for i, case in enumerate(CASES, start=1):
        banner(f"CASE {i}: {case['name']}")
        print(f"Payload:\n{json.dumps(case['payload'], indent=2)}")
        event = IngestionEvent(
            ingestion_id=f"demo-{i:03d}",
            source="gitlab",
            payload=json.dumps(case["payload"]).encode(),
            received_at="2026-05-20T00:00:00+00:00",
        )
        result = await pipeline.handle(event)
        results.append(result or {})
        print(f"\nPipeline result:\n{json.dumps(result, indent=2)}")

    banner("PRODUCED ARTIFACTS")
    adrs_dir = out_dir / "adrs"
    adr_files = sorted(adrs_dir.glob("*.md"))
    print(f"\nADRs in {adrs_dir}:")
    for p in adr_files:
        print(f"  - {p.name}")

    print(f"\nViolation register ({out_dir / 'register.md'}):")
    print((out_dir / "register.md").read_text())

    if len(adr_files) >= 2:
        banner(f"ADR BODY — {adr_files[1].name}  (this is the BLOCKED case)")
        print(adr_files[1].read_text())

    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
