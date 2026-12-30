#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

TEMP_DIR="$(mktemp -d)"
PROJECT="securestream-clean-$(date +%s)"

cleanup() {
    if [[ -f "$TEMP_DIR/.env" ]]; then
        APP_PORT=18080 \
        docker compose \
            -p "$PROJECT" \
            --project-directory "$TEMP_DIR" \
            -f "$TEMP_DIR/docker-compose.yml" \
            down --volumes --remove-orphans || true
    fi

    rm -rf "$TEMP_DIR"
}

trap cleanup EXIT

git check-ignore .env >/dev/null

git ls-files --cached --others --exclude-standard -z |
    sort -zu |
    tar --null -T - -cf - |
    tar -xf - -C "$TEMP_DIR"

test ! -e "$TEMP_DIR/.env"

echo "PASS | Clean source copied without local secrets"

cd "$TEMP_DIR"

export COMPOSE_PROJECT_NAME="$PROJECT"
export APP_PORT=18080

bash scripts/deploy.sh

test "$(stat -c '%a' .env)" = "600"
echo "PASS | Fresh secure environment generated"

python3 - <<'PY'
import json
import secrets
import time

from uuid import uuid4
from urllib.request import Request, urlopen

BASE = "http://127.0.0.1:18080"


def api(path, method="GET", data=None, token=None, key=None):
    headers = {"Content-Type": "application/json"}

    if token:
        headers["Authorization"] = f"Bearer {token}"

    if key:
        headers["Idempotency-Key"] = key

    request = Request(
        BASE + path,
        data=json.dumps(data).encode() if data is not None else None,
        headers=headers,
        method=method,
    )

    with urlopen(request, timeout=15) as response:
        return response.status, json.load(response)


credentials = {
    "email": "clean-deploy@example.com",
    "password": secrets.token_urlsafe(24),
}

status, _ = api("/api/register", "POST", credentials)
assert status == 201
print("PASS | Fresh database registration", flush=True)

status, result = api("/api/login", "POST", credentials)
assert status == 200

token = result["access_token"]
print("PASS | Authentication on clean deployment", flush=True)

status, result = api(
    "/api/generate",
    "POST",
    {
        "product_name": "Clean deployment test",
        "description": "Verify fresh background processing",
    },
    token,
    uuid4().hex,
)

assert status == 202

job_id = result["job_id"]
print("PASS | Fresh job accepted", flush=True)

deadline = time.monotonic() + 150

while time.monotonic() < deadline:
    _, job = api(f"/api/jobs/{job_id}", token=token)

    if job["status"] == "succeeded":
        break

    assert job["status"] != "failed", job

    time.sleep(3)

else:
    raise AssertionError("Generation timed out")

print("PASS | Fresh worker generation completed", flush=True)

status, output = api(
    f"/api/jobs/{job_id}/output",
    token=token,
)

assert status == 200
assert output["job_id"] == job_id

print("PASS | Private output verified", flush=True)

_, account = api("/api/me", token=token)

assert account["credit_balance"] == 99
assert account["reserved_credits"] == 0

print("PASS | Credit settlement verified", flush=True)

print("SUCCESS | Clean deployment test completed")
PY
