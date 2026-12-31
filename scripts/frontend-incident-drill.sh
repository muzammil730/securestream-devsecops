#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."

temp_dir="$(mktemp -d)"
needs_restore=0

container="$(docker compose ps -q api)"

baseline_ref="$(docker inspect \
  --format '{{.Config.Image}}' "$container")"

baseline_id="$(docker image inspect \
  --format '{{.Id}}' "$baseline_ref")"

docker image tag "$baseline_ref" \
  securestream-api:phase4-known-good

cat > "$temp_dir/restore.yml" <<'EOF'
services:
  api:
    image: securestream-api:phase4-known-good
EOF

restore() {
    echo "ROLLBACK | Restoring known-good API image"

    docker compose \
      -f docker-compose.yml \
      -f "$temp_dir/restore.yml" \
      up -d --no-deps --no-build --pull never \
      --force-recreate --wait api || return 1

    actual_ref="$(docker inspect \
      --format '{{.Config.Image}}' \
      "$(docker compose ps -q api)")"

    actual_id="$(docker image inspect \
      --format '{{.Id}}' "$actual_ref")"

    test "$actual_id" = "$baseline_id" || return 1

    needs_restore=0

    echo "PASS | Exact original runtime image restored"
}

cleanup() {
    exit_code=$?

    if [ "$needs_restore" -eq 1 ]; then
        restore || {
            echo "CRITICAL | Automatic restoration failed"
            echo "Restore configuration: $temp_dir/restore.yml"
            exit 1
        }
    fi

    rm -rf "$temp_dir"
    exit "$exit_code"
}

trap cleanup EXIT

echo "START | $(date -u +%FT%TZ)"

python3 - <<'PY'
import json
from urllib.request import urlopen

url = (
    "http://localhost:9090/api/v1/query"
    "?query=securestream_synthetic_success"
)

with urlopen(url, timeout=5) as response:
    results = json.load(response)["data"]["result"]

assert results
assert float(results[0]["value"][1]) == 1

with urlopen(
    "http://localhost:9090/api/v1/alerts", timeout=5
) as response:
    alerts = json.load(response)["data"]["alerts"]

assert not any(
    alert["labels"]["alertname"] ==
    "SecureStreamFrontendJourneyFailed"
    for alert in alerts
)

print("PASS | Frontend healthy before incident")
PY

docker compose exec -T api \
  cat /srv/app/frontend/app.js \
  > "$temp_dir/app.js"

cmp frontend/app.js "$temp_dir/app.js"

python3 - "$temp_dir/app.js" <<'PY'
import sys
from pathlib import Path

path = Path(sys.argv[1])
source = path.read_text()

old = 'fetch(`/api${path}`'
new = 'fetch(`http://localhost:8000/api${path}`'

assert source.count(old) == 2, (
    "Unexpected frontend fetch structure"
)

before, marker, after = source.rpartition(old)

assert marker

path.write_text(before + new + after)

print("PASS | Wrong generation API URL injected into temporary copy")
PY

cat > "$temp_dir/Dockerfile" <<'EOF'
FROM securestream-api:phase4-known-good

COPY --chown=10001:10001 app.js /srv/app/frontend/app.js
EOF

docker build \
  -t securestream-api:phase4-wrong-url \
  "$temp_dir"

cat > "$temp_dir/incident.yml" <<'EOF'
services:
  api:
    image: securestream-api:phase4-wrong-url
EOF

started="$(date +%s)"

echo "DEPLOY | $(date -u +%FT%TZ)"

needs_restore=1

docker compose \
  -f docker-compose.yml \
  -f "$temp_dir/incident.yml" \
  up -d --no-deps --no-build --pull never \
  --force-recreate --wait api

curl --retry 5 --retry-delay 2 -fsS \
  http://localhost:8080/static/app.js \
  > "$temp_dir/served-app.js"

grep -F 'http://localhost:8000/api${path}' \
  "$temp_dir/served-app.js"

echo "PASS | Broken frontend deployed and served"

curl -fsS http://localhost:8080/healthz
echo

echo "PASS | Backend remains healthy despite frontend defect"

python3 -u - "$started" <<'PY'
import json
import sys
import time
from datetime import datetime, timezone
from urllib.request import urlopen

started = int(sys.argv[1])

name = "SecureStreamFrontendJourneyFailed"

while time.time() - started < 300:
    with urlopen(
        "http://localhost:9093/api/v2/alerts",
        timeout=5,
    ) as response:
        alerts = json.load(response)

    elapsed = time.time() - started

    for alert in alerts:
        if (
            alert["labels"].get("alertname") == name
            and alert["status"]["state"] == "active"
        ):
            assert elapsed < 300

            print(
                "ALERT FIRED |",
                datetime.now(timezone.utc).isoformat()
            )

            print("ALERT NAME |", name)
            print("SEVERITY |", alert["labels"]["severity"])
            print(f"DETECTION TIME | {elapsed:.2f} seconds")
            print("PASS | Incident detected within five minutes")

            sys.exit(0)

    print(f"WAITING | Elapsed: {elapsed:.1f}s")

    time.sleep(5)

raise SystemExit("FAIL | Detection exceeded five minutes")
PY

echo "SYNTHETIC | Incident-stage browser failures"

docker compose logs --since=5m --no-log-prefix synthetic \
  | grep '"event": "synthetic_failed"'

curl -fsS http://localhost:8080/healthz
echo

echo "PASS | Backend healthy when frontend alert fired"

restore

python3 -u - <<'PY'
import json
import time
from urllib.request import urlopen

deadline = time.monotonic() + 180

while time.monotonic() < deadline:
    with urlopen(
        "http://localhost:9090/api/v1/query"
        "?query=securestream_synthetic_success",
        timeout=5,
    ) as response:
        results = json.load(response)["data"]["result"]

    with urlopen(
        "http://localhost:9090/api/v1/alerts",
        timeout=5,
    ) as response:
        alerts = json.load(response)["data"]["alerts"]

    firing = any(
        alert["labels"]["alertname"] ==
        "SecureStreamFrontendJourneyFailed"
        for alert in alerts
    )

    if (
        results
        and float(results[0]["value"][1]) == 1
        and not firing
    ):
        print("PASS | Frontend browser journey recovered")
        print("PASS | Prometheus incident alert resolved")
        break

    print("WAITING | Frontend recovery")
    time.sleep(5)
else:
    raise SystemExit("FAIL | Recovery verification timed out")
PY

echo "SUCCESS | Frontend incident detection and rollback verified"
echo "END | $(date -u +%FT%TZ)"
