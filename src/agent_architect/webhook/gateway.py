import uuid
from datetime import datetime, timezone

from fastapi import FastAPI, Header, HTTPException, Request, status

from agent_architect.config import get_webhook_secret
from agent_architect.observability import log_event
from agent_architect.queue import IngestionEvent, get_queue
from agent_architect.webhook.hmac_verify import verify_signature

app = FastAPI(title="Agent Architect — Webhook Gateway")


@app.post("/webhook/{source}", status_code=status.HTTP_202_ACCEPTED)
async def receive_webhook(
    source: str,
    request: Request,
    x_signature: str | None = Header(default=None, alias="X-Signature-256"),
) -> dict:
    body = await request.body()
    secret = get_webhook_secret(source)

    if secret is None:
        log_event("webhook_receive", "rejected-unknown-source", source=source)
        raise HTTPException(status_code=400, detail="invalid request")

    if not x_signature:
        log_event("webhook_receive", "rejected-missing-signature", source=source)
        raise HTTPException(status_code=400, detail="invalid request")

    if not verify_signature(body, x_signature, secret):
        log_event("webhook_receive", "rejected-invalid-signature", source=source)
        raise HTTPException(status_code=400, detail="invalid request")

    event = IngestionEvent(
        ingestion_id=str(uuid.uuid4()),
        source=source,
        payload=body,
        received_at=datetime.now(timezone.utc).isoformat(),
    )
    await get_queue().put(event)
    log_event(
        "webhook_receive",
        "accepted",
        source=source,
        ingestion_id=event.ingestion_id,
    )
    return {"ingestion_id": event.ingestion_id}


@app.get("/health")
async def health() -> dict:
    return {"status": "ok", "queue_depth": get_queue().qsize()}
