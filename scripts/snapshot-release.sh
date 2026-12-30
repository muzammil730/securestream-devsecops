#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")/.."

VERSION="${1:?Usage: snapshot-release.sh VERSION}"

[[ "$VERSION" =~ ^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$ ]] || exit 1

for service in api worker reconciler; do
    container="$(docker compose ps -q "$service")"

    test -n "$container"

    source="$(docker inspect --format '{{.Config.Image}}' "$container")"
    image_id="$(docker image inspect --format '{{.Id}}' "$source")"
    tag="securestream-${service}:release-${VERSION}"

    if docker image inspect "$tag" >/dev/null 2>&1; then
        existing="$(docker image inspect --format '{{.Id}}' "$tag")"
        test "$existing" = "$image_id" || {
            echo "ERROR | Release tag already assigned: $tag"
            exit 1
        }
    else
        docker image tag "$source" "$tag"
    fi

    echo "PASS | Release saved: $tag"
done
