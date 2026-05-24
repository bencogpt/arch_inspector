import hashlib
import hmac

import pytest
from fastapi.testclient import TestClient

from agent_architect.queue.in_memory import IngestionQueue
from agent_architect.webhook import gateway as gw


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv("AGENT_ARCH_WEBHOOK_SECRET_GITLAB", "test-secret")
    fresh = IngestionQueue()
    monkeypatch.setattr(gw, "get_queue", lambda: fresh)
    return TestClient(gw.app), fresh


def _sign(body: bytes, secret: str) -> str:
    return hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()


def test_valid_webhook_accepted_and_enqueued(client):
    c, q = client
    body = b'{"object_kind": "push"}'
    sig = _sign(body, "test-secret")

    response = c.post(
        "/webhook/gitlab",
        content=body,
        headers={"X-Signature-256": sig, "Content-Type": "application/json"},
    )
    assert response.status_code == 202
    assert "ingestion_id" in response.json()
    assert q.qsize() == 1


def test_missing_signature_rejected(client):
    c, q = client
    response = c.post("/webhook/gitlab", content=b'{"x": 1}')
    assert response.status_code == 400
    assert q.qsize() == 0


def test_invalid_signature_rejected(client):
    c, q = client
    response = c.post(
        "/webhook/gitlab",
        content=b'{"x": 1}',
        headers={"X-Signature-256": "deadbeef"},
    )
    assert response.status_code == 400
    assert q.qsize() == 0


def test_unknown_source_rejected(client):
    c, q = client
    response = c.post(
        "/webhook/unknown_source",
        content=b'{"x": 1}',
        headers={"X-Signature-256": "any"},
    )
    assert response.status_code == 400
    assert q.qsize() == 0


def test_health_endpoint(client):
    c, _ = client
    response = c.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"
