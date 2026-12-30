#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

echo "[1/5] Preparing environment"
bash scripts/bootstrap-env.sh

echo "[2/5] Validating Docker Compose"
docker compose config --quiet

echo "[3/5] Building and starting services"
docker compose up -d --build --wait --wait-timeout 180

echo "[4/5] Checking service status"
docker compose ps

echo "[5/5] Verifying application health"
docker compose exec -T nginx \
    wget -q -O - http://127.0.0.1:8080/healthz

echo
echo "SUCCESS | SecureStream deployment completed"
