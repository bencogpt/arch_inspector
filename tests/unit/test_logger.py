import io
import json
from contextlib import redirect_stdout

from agent_architect.observability import log_event


def test_log_event_emits_required_fields():
    buf = io.StringIO()
    with redirect_stdout(buf):
        log_event("webhook_receive", "accepted", source="gitlab", ingestion_id="abc")

    record = json.loads(buf.getvalue().strip())
    assert record["operation"] == "webhook_receive"
    assert record["outcome"] == "accepted"
    assert record["actor"] == "agent_architect"
    assert record["context"]["source"] == "gitlab"
    assert record["context"]["ingestion_id"] == "abc"
    assert "timestamp" in record


def test_log_event_iso_timestamp():
    buf = io.StringIO()
    with redirect_stdout(buf):
        log_event("test_op", "ok")

    record = json.loads(buf.getvalue().strip())
    assert "T" in record["timestamp"]
    assert "+" in record["timestamp"] or record["timestamp"].endswith("Z")


def test_log_event_without_context():
    buf = io.StringIO()
    with redirect_stdout(buf):
        log_event("op", "outcome")

    record = json.loads(buf.getvalue().strip())
    assert "context" not in record
