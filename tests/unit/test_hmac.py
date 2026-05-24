import hashlib
import hmac

from agent_architect.webhook.hmac_verify import verify_signature


def _sign(payload: bytes, secret: str) -> str:
    return hmac.new(secret.encode(), payload, hashlib.sha256).hexdigest()


def test_valid_signature_accepted():
    payload = b'{"event": "push"}'
    secret = "test-secret"
    assert verify_signature(payload, _sign(payload, secret), secret) is True


def test_invalid_signature_rejected():
    assert verify_signature(b'{"event": "push"}', "wrong", "test-secret") is False


def test_missing_signature_rejected():
    assert verify_signature(b"payload", "", "secret") is False


def test_missing_secret_rejected():
    assert verify_signature(b"payload", "sig", "") is False


def test_tampered_payload_rejected():
    secret = "test-secret"
    original = b'{"event": "push"}'
    sig = _sign(original, secret)
    tampered = b'{"event": "tampered"}'
    assert verify_signature(tampered, sig, secret) is False
