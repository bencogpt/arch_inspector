#!/usr/bin/env bash
# Sign a GitLab-style payload with HMAC-SHA256 and POST it to the running gateway.
# Usage:
#   export AGENT_ARCH_WEBHOOK_SECRET_GITLAB=devsecret
#   ./scripts/sign_and_send.sh

set -euo pipefail

SECRET="${AGENT_ARCH_WEBHOOK_SECRET_GITLAB:-}"
if [ -z "$SECRET" ]; then
  echo "set AGENT_ARCH_WEBHOOK_SECRET_GITLAB first" >&2
  exit 1
fi

PAYLOAD='{"object_kind":"merge_request","action":"open","changes":["services/payments/handler.py","migrations/0099_add_ledger.sql"],"labels":["architectural"]}'

SIG=$(python3 -c 'import hmac, hashlib, sys; print(hmac.new(sys.argv[1].encode(), sys.argv[2].encode(), hashlib.sha256).hexdigest())' "$SECRET" "$PAYLOAD")

echo "payload:   $PAYLOAD"
echo "signature: $SIG"
echo

curl -sS -X POST http://127.0.0.1:8000/webhook/gitlab \
  -H "Content-Type: application/json" \
  -H "X-Signature-256: $SIG" \
  --data "$PAYLOAD"
echo
