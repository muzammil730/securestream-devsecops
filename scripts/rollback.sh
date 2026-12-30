#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")/.."

VERSION="${1:?Usage: rollback.sh VERSION}"

[[ "$VERSION" =~ ^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$ ]] || exit 1

for service in api worker reconciler; do
    docker image inspect \
        "securestream-${service}:release-${VERSION}" \
        >/dev/null
done

override="$(mktemp)"
trap 'rm -f "$override"' EXIT

cat > "$override" <<YAML
services:
  api:
    image: securestream-api:release-${VERSION}
  worker:
    image: securestream-worker:release-${VERSION}
  reconciler:
    image: securestream-reconciler:release-${VERSION}
YAML

echo "Restoring application release: $VERSION"

docker compose \
    -f docker-compose.yml \
    -f "$override" \
    up -d --no-build --pull never \
    --wait --wait-timeout 180 \
    api worker reconciler nginx

for service in api worker reconciler; do
    container="$(docker compose ps -q "$service")"

    actual_ref="$(docker inspect --format '{{.Config.Image}}' "$container")"
    actual="$(docker image inspect --format '{{.Id}}' "$actual_ref")"

    expected="$(docker image inspect --format '{{.Id}}' \
        "securestream-${service}:release-${VERSION}")"

    test "$actual" = "$expected"

    echo "PASS | Restored exact image: $service"
done

echo "SUCCESS | Rollback completed: $VERSION"
