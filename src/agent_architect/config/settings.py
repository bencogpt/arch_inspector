import os


def get_webhook_secret(source: str) -> str | None:
    return os.environ.get(f"AGENT_ARCH_WEBHOOK_SECRET_{source.upper()}")
