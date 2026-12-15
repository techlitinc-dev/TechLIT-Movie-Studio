#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"

API_URL="${TECHLIT_API_URL:-http://127.0.0.1:8000}"
WEB_URL="${TECHLIT_WEB_URL:-http://127.0.0.1:3000}"

ensure_uv() {
  if command -v uv >/dev/null 2>&1; then
    command -v uv
    return
  fi
  if [[ -x "$ROOT/.tools/uv" ]]; then
    echo "$ROOT/.tools/uv"
    return
  fi
  mkdir -p "$ROOT/.tools"
  curl -fL "https://github.com/astral-sh/uv/releases/latest/download/uv-x86_64-unknown-linux-gnu.tar.gz" \
    -o "$ROOT/.tools/uv.tar.gz"
  tar -xzf "$ROOT/.tools/uv.tar.gz" --strip-components=1 -C "$ROOT/.tools"
  echo "$ROOT/.tools/uv"
}

if [[ ! -x "$ROOT/.venv/bin/python" ]]; then
  UV="$(ensure_uv)"
  "$UV" venv --seed "$ROOT/.venv"
  "$UV" pip install --python "$ROOT/.venv/bin/python" \
    -e "$ROOT/packages/techlit-common" \
    -e "$ROOT/apps/api[dev]" \
    -e "$ROOT/apps/worker[dev]"
fi

export PATH="$ROOT/.venv/bin:$PATH"
export PYTHONUNBUFFERED=1
export NEXT_PUBLIC_API_BASE_URL="${NEXT_PUBLIC_API_BASE_URL:-$API_URL}"

if [[ ! -d "$ROOT/node_modules" ]]; then
  corepack pnpm install
fi

mkdir -p \
  "$ROOT/.runtime/queue" \
  "$ROOT/.runtime/worker" \
  "$ROOT/.runtime/artifacts" \
  "$ROOT/.runtime/asset-storage" \
  "$ROOT/.runtime/network-volume" \
  "$ROOT/.runtime/deliveries" \
  "$ROOT/.runtime/ops"

corepack pnpm --filter @techlit/api migrate

pids=()

cleanup() {
  if [[ ${#pids[@]} -gt 0 ]]; then
    kill "${pids[@]}" 2>/dev/null || true
    wait "${pids[@]}" 2>/dev/null || true
  fi
}
trap cleanup INT TERM EXIT

api_running=0
web_running=0
worker_started=0

if curl -fsS "$API_URL/health/live" >/dev/null 2>&1; then
  api_running=1
  echo "API already running at $API_URL"
else
  (
    cd "$ROOT/apps/api"
    PYTHONPATH=src:../../packages/techlit-common/src \
      python -m uvicorn techlit_api.main:app --host 127.0.0.1 --port 8000
  ) &
  pids+=($!)
  echo "API starting at $API_URL"
fi

if [[ "$api_running" -eq 0 ]]; then
  for _ in $(seq 1 60); do
    if curl -fsS "$API_URL/health/live" >/dev/null 2>&1; then
      break
    fi
    sleep 1
  done
fi

(
  cd "$ROOT/apps/worker"
  PYTHONPATH=src:../../packages/techlit-common/src \
    python -m techlit_worker.main --queue-path "$ROOT/.runtime/queue" --processed-log "$ROOT/.runtime/worker/processed.jsonl"
) &
worker_pid=$!
pids+=($worker_pid)
worker_started=1
echo "Worker starting with queue at $ROOT/.runtime/queue"

if curl -fsS "$WEB_URL" >/dev/null 2>&1; then
  web_running=1
  echo "Web app already running at $WEB_URL"
else
  (
    cd "$ROOT/apps/web"
    corepack pnpm dev --port 3000
  ) &
  pids+=($!)
  echo "Web app starting at $WEB_URL"
fi

echo
echo "TechLIT Studio"
echo "  Web: $WEB_URL"
echo "  API: $API_URL"
echo "  Health: $API_URL/health/live"
echo

if [[ ${#pids[@]} -eq 0 ]]; then
  echo "All services were already running."
  exit 0
fi

wait -n
