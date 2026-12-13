#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BACKEND_DIR="$ROOT/backend"
FRONTEND_DIR="$ROOT/frontend"
BACKEND_PORT="${BACKEND_PORT:-8787}"
FRONTEND_PORT="${FRONTEND_PORT:-5173}"
TARGET="${1:-all}"

log() { printf '\033[1;31m[Lensa]\033[0m %s\n' "$*"; }

ensure_backend() {
  if [ ! -x "$BACKEND_DIR/.venv/bin/uvicorn" ]; then
    log "Membuat venv backend + install requirements..."
    python3 -m venv "$BACKEND_DIR/.venv"
    "$BACKEND_DIR/.venv/bin/pip" install -q --upgrade pip
    "$BACKEND_DIR/.venv/bin/pip" install -q -r "$BACKEND_DIR/requirements.txt"
  fi
}

ensure_frontend() {
  if [ ! -d "$FRONTEND_DIR/node_modules" ]; then
    log "Install dependensi frontend (npm install)..."
    (cd "$FRONTEND_DIR" && npm install)
  fi
}

BACKEND_PID=""
cleanup() {
  if [ -n "$BACKEND_PID" ] && kill -0 "$BACKEND_PID" 2>/dev/null; then
    log "Menghentikan backend (pid $BACKEND_PID)..."
    kill "$BACKEND_PID" 2>/dev/null || true
    wait "$BACKEND_PID" 2>/dev/null || true
  fi
}
trap cleanup INT TERM EXIT

start_backend_bg() {
  ensure_backend
  log "Backend  -> http://localhost:$BACKEND_PORT  (log: backend.log)"
  (cd "$BACKEND_DIR" && exec .venv/bin/uvicorn app.main:app --host 0.0.0.0 --port "$BACKEND_PORT" --loop asyncio > "$ROOT/backend.log" 2>&1) &
  BACKEND_PID=$!
}

start_frontend_fg() {
  ensure_frontend
  log "Frontend -> http://localhost:$FRONTEND_PORT"
  (cd "$FRONTEND_DIR" && exec npm run dev -- --host 127.0.0.1 --port "$FRONTEND_PORT")
}

case "$TARGET" in
  backend)
    ensure_backend
    log "Menjalankan backend saja di port $BACKEND_PORT..."
    cd "$BACKEND_DIR"
    exec .venv/bin/uvicorn app.main:app --host 0.0.0.0 --port "$BACKEND_PORT" --loop asyncio
    ;;
  frontend)
    ensure_frontend
    log "Menjalankan frontend saja di port $FRONTEND_PORT..."
    cd "$FRONTEND_DIR"
    exec npm run dev -- --host 127.0.0.1 --port "$FRONTEND_PORT"
    ;;
  all|"")
    start_backend_bg
    start_frontend_fg
    ;;
  *)
    echo "Usage: ./start.sh [all|backend|frontend]"
    exit 1
    ;;
esac
