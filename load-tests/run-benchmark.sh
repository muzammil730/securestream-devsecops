#!/usr/bin/env bash
set -euo pipefail

mode="${1:?Specify baseline or tuned}"
image="${2:?Specify k6 image}"

case "$mode" in
  baseline|tuned) ;;
  *) exit 1 ;;
esac

prefix="$PWD/docs/evidence/phase7-$mode"

(
  while true; do
    date -u '+%Y-%m-%dT%H:%M:%SZ'
    docker stats --no-stream \
      --format '{{.Name}} | CPU={{.CPUPerc}} | RAM={{.MemUsage}}' \
      | grep '^securestream-load-' || true
    sleep 30
  done
) > "$prefix-resources.txt" &

sampler=$!

trap 'kill "$sampler" 2>/dev/null || true' EXIT

start="$(date +%s)"

docker run --rm \
  --network securestream-load_edge \
  --user "$(id -u):$(id -g)" \
  -e TEST_VUS=50 \
  -v "$PWD/load-tests:/scripts:ro" \
  -v "$PWD/docs/evidence:/evidence" \
  "$image" run \
  --quiet \
  --log-format raw \
  --summary-export="/evidence/phase7-$mode-k6.json" \
  /scripts/generation-load.js \
  2>&1 | tee "$prefix-k6.txt" && rc=0 || rc=$?

end="$(date +%s)"

sleep 20
metrics_end="$(date +%s)"

printf 'start=%s\nend=%s\nmetrics_end=%s\nexit_code=%s\n' \
  "$start" "$end" "$metrics_end" "$rc" \
  | tee "$prefix-window.txt"

exit "$rc"
