import json
import sys
from datetime import datetime, timezone
from typing import Any


def log_event(
    operation: str,
    outcome: str,
    actor: str = "agent_architect",
    **context: Any,
) -> None:
    payload: dict[str, Any] = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "actor": actor,
        "operation": operation,
        "outcome": outcome,
    }
    if context:
        payload["context"] = context
    sys.stdout.write(json.dumps(payload, default=str) + "\n")
    sys.stdout.flush()
