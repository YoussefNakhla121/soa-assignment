#!/usr/bin/env bash
set -e

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PIDS=()

cleanup() {
  for pid in "${PIDS[@]}"; do
    kill "$pid" 2>/dev/null || true
  done
}
trap cleanup EXIT INT TERM

for service in doctor billing patient notification appointment; do
  (
    cd "$ROOT/services/$service"
    exec python3 app.py
  ) &
  PIDS+=("$!")
  echo "Started $service on its configured port (PID ${PIDS[-1]})"
  sleep 1
done

wait
