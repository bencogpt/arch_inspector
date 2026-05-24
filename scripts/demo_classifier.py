"""Load the skills library and run two synthetic PRs through the classifier."""
import json
import sys
from pathlib import Path

from agent_architect.classifier import classify_gitlab_pr
from agent_architect.skills import load_skills_library


def main() -> int:
    repo_root = Path(__file__).resolve().parents[1]
    lib = load_skills_library(repo_root / "skills" / "v1")

    print("=== Skills library loaded ===")
    print(f"version: {lib.version}")
    print(f"practices: {len(lib.practices)}")
    for p in lib.practices:
        print(f"  [{p.severity:8s}] {p.id}  {p.name}  ({p.domain})")

    print("\n=== Sample 1: routine PR (docs only) ===")
    routine = {
        "changes": ["docs/README.md", "docs/howto.md"],
        "labels": [],
    }
    print(json.dumps(routine, indent=2))
    r1 = classify_gitlab_pr(routine)
    print(f"-> classification: {r1.classification.value}")
    print(f"-> matched rules: {r1.matched_rules or '(none)'}")

    print("\n=== Sample 2: high-impact PR (services/ + arch label) ===")
    high = {
        "changes": [
            "services/payments/handler.py",
            "migrations/0099_add_ledger.sql",
            "api/v2/payments.yaml",
        ],
        "labels": ["architectural", "breaking-change"],
    }
    print(json.dumps(high, indent=2))
    r2 = classify_gitlab_pr(high)
    print(f"-> classification: {r2.classification.value}")
    print(f"-> matched rules: {r2.matched_rules}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
