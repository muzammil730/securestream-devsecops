#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

umask 077

python3 - "$ROOT" <<'PY'
import os
import secrets
import sys
from pathlib import Path

root = Path(sys.argv[1])
target = root / ".env"

keys = {
    "POSTGRES_PASSWORD",
    "DB_APP_PASSWORD",
    "DB_WORKER_PASSWORD",
    "REDIS_PASSWORD",
    "JWT_SECRET_KEY",
    "GRAFANA_ADMIN_PASSWORD",
}

if target.exists():
    if target.is_symlink() or not target.is_file():
        raise SystemExit("Invalid environment file")

    values = {}

    for line in target.read_text().splitlines():
        if "=" in line and not line.lstrip().startswith("#"):
            key, value = line.split("=", 1)
            values[key.strip()] = value.strip()

    for key in keys:
        if len(values.get(key, "")) < 32:
            raise SystemExit(f"Missing or weak secret: {key}")

    target.chmod(0o600)
    print("PASS | Existing environment preserved")

else:
    template = (root / ".env.example").read_text()
    lines = []
    generated = set()

    for line in template.splitlines():
        key = line.split("=", 1)[0]

        if key in keys:
            line = f"{key}={secrets.token_hex(32)}"
            generated.add(key)

        lines.append(line)

    if generated != keys:
        raise SystemExit("Environment template is incomplete")

    fd = os.open(
        target,
        os.O_WRONLY | os.O_CREAT | os.O_EXCL,
        0o600,
    )

    with os.fdopen(fd, "w") as file:
        file.write("\n".join(lines) + "\n")

    print("PASS | Secure environment generated")

print("PASS | Environment permissions: 600")
PY
