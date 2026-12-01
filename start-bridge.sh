#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BASE_DIR="${ESTIBOT_BASE_DIR:-$SCRIPT_DIR}"
if [ -f "$BASE_DIR/scripts/load_env.sh" ]; then
  # shellcheck source=scripts/load_env.sh
  source "$BASE_DIR/scripts/load_env.sh" "$BASE_DIR/.env"
fi
BASE_DIR="${ESTIBOT_BASE_DIR:-$BASE_DIR}"
PYTHON_BIN="${ESTIBOT_PYTHON:-$BASE_DIR/venv/bin/python}"
HOST="${ESTIBOT_HOST:-0.0.0.0}"
PORT="${ESTIBOT_PORT:-18765}"
APP="${ESTIBOT_APP:-bridge:app}"

cd "$BASE_DIR"

if [ ! -x "$PYTHON_BIN" ]; then
  printf 'start-bridge: Python interpreter not executable: %s\n' "$PYTHON_BIN" >&2
  exit 1
fi

# Load the project-local patched SQLite before Python imports _sqlite3. Keep
# Conda/system installations untouched and apply the same library to workers.
SQLITE_LIBRARY="$BASE_DIR/deploy/sqlite/.runtime/libsqlite3.so.0"
if [ -f "$SQLITE_LIBRARY" ]; then
  export LD_PRELOAD="$SQLITE_LIBRARY${LD_PRELOAD:+:$LD_PRELOAD}"
fi
"$PYTHON_BIN" "$BASE_DIR/scripts/check-sqlite-runtime.py"

mkdir -p "$BASE_DIR/logs"

if [ -z "${BRIDGE_INBOUND_TOKEN:-}" ]; then
  printf 'start-bridge: BRIDGE_INBOUND_TOKEN is not set; /onebot and /test inbound auth stays disabled.\n' >&2
fi

exec "$PYTHON_BIN" -m uvicorn "$APP" --host "$HOST" --port "$PORT"
