#!/usr/bin/env bash
set -euo pipefail

if [ "$#" -ne 2 ]; then
  exit 2
fi

CURRENT_BASE_DIR="$(cd "$(dirname "$0")/.." && pwd)"
ARTIFACT_DIR="$1"
CONFIG_CONTRACT="$2"

case "$ARTIFACT_DIR" in
  /*) ;;
  *) exit 2 ;;
esac
case "$CONFIG_CONTRACT" in
  "$CURRENT_BASE_DIR"/deploy/search-release/*.env) ;;
  *) exit 2 ;;
esac

if [ ! -x "$ARTIFACT_DIR/start-bridge.sh" ] || [ ! -f "$CONFIG_CONTRACT" ]; then
  exit 2
fi

# Load the live deployment environment into the process only. It is never copied
# into the immutable artifact directory or the non-secret rollback contract.
# shellcheck source=/home/roxy/qq-hermes/scripts/load_env.sh
source "$CURRENT_BASE_DIR/scripts/load_env.sh" "$CURRENT_BASE_DIR/.env"

while IFS='=' read -r key value || [ -n "${key:-}" ]; do
  case "${key:-}" in
    ''|'#'*) continue ;;
    WEB_SEARCH_ORCHESTRATOR|WEB_SEARCH_V2_CANARY_ENABLED|WEB_SEARCH_V2_CANARY_GROUP_IDS)
      export "$key=$value"
      ;;
    *) exit 2 ;;
  esac
done < "$CONFIG_CONTRACT"

export QQ_HERMES_BASE_DIR="$ARTIFACT_DIR"
export QQ_HERMES_PYTHON="${QQ_HERMES_PYTHON:-$CURRENT_BASE_DIR/venv/bin/python}"
export PYTHONDONTWRITEBYTECODE=1
exec "$ARTIFACT_DIR/start-bridge.sh"
