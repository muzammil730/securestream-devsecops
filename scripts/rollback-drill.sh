#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")/.."

declare -A baseline

for service in api worker reconciler; do
    container="$(docker compose ps -q "$service")"

    baseline[$service]="$(docker inspect \
        --format '{{.Image}}' "$container")"

    ref="$(docker inspect --format '{{.Config.Image}}' "$container")"

    actual="$(docker image inspect --format '{{.Id}}' "$ref")"

    expected="$(docker image inspect --format '{{.Id}}' \
        "securestream-${service}:release-v0.3.1")"

    test "$actual" = "$expected" || {
        echo "FAIL | Not running baseline: $service"
        exit 1
    }

    echo "PASS | Baseline verified: $service"
done

database_snapshot() {
    docker compose exec -T postgres psql \
        -U securestream_owner -d securestream -qAt \
        -c "SELECT json_build_object(
            'users', (SELECT COUNT(*) FROM users),
            'jobs', (SELECT COUNT(*) FROM jobs),
            'transactions', (SELECT COUNT(*) FROM credit_transactions)
        );" </dev/null
}

before="$(database_snapshot)"
echo "BASELINE | $before"

override="$(mktemp)"
trap 'rm -f "$override"' EXIT

cat > "$override" <<'YAML'
services:
  api:
    image: securestream-api:rollback-drill
YAML

docker compose \
    -f docker-compose.yml \
    -f "$override" \
    up -d --no-deps --no-build --pull never --wait api

candidate="$(docker inspect --format '{{.Image}}' \
    "$(docker compose ps -q api)")"

test "$candidate" != "${baseline[api]}"
echo "PASS | Alternate API image deployed"

bash scripts/rollback.sh v0.3.1

for service in api worker reconciler; do
    actual="$(docker inspect --format '{{.Image}}' \
        "$(docker compose ps -q "$service")")"

    test "$actual" = "${baseline[$service]}"
    echo "PASS | Original runtime image restored: $service"
done

after="$(database_snapshot)"
echo "AFTER | $after"

test "$before" = "$after"
echo "PASS | Database record counts preserved"

curl --retry 5 --retry-all-errors \
    --retry-delay 2 -fsS \
    http://localhost:8080/healthz

echo
echo "SUCCESS | Rollback drill completed"
