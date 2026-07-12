#!/usr/bin/env bash
set -euo pipefail
umask 077

BASE_DIR="$(cd "$(dirname "$0")/.." && pwd)"
DEPLOY_DIR="$BASE_DIR/deploy/searxng"
ENV_FILE="$DEPLOY_DIR/.env"
SETTINGS_TEMPLATE="$DEPLOY_DIR/settings.yml.example"
SETTINGS_FILE="$DEPLOY_DIR/settings.yml"
HOST_CA_SOURCE="/etc/ssl/certs/ca-certificates.crt"
HOST_CA_FILE="$DEPLOY_DIR/host-ca-certificates.crt"
COMPOSE_FILE="$DEPLOY_DIR/compose.yml"

fail() {
  printf 'status=error reason=%s\n' "$1" >&2
  exit 1
}

require_command() {
  command -v "$1" >/dev/null 2>&1 || fail "missing_$1"
}

read_env_value() {
  local key="$1"
  sed -n "s/^${key}=//p" "$ENV_FILE" | tail -n 1
}

init_config() {
  require_command openssl
  if [ ! -f "$ENV_FILE" ]; then
    local secret
    secret="$(openssl rand -hex 32)"
    {
      printf 'SEARXNG_HOST_PORT=18888\n'
      printf 'SEARXNG_IMAGE=ghcr.io/searxng/searxng@sha256:aaf56bb5ad737d48a8a375778d42eb4ab1757231e6b1eb7980e71d8dd5bdf0de\n'
      printf 'SEARXNG_SECRET=%s\n' "$secret"
    } > "$ENV_FILE"
  fi
  local secret
  secret="$(read_env_value SEARXNG_SECRET)"
  [[ "$secret" =~ ^[0-9a-fA-F]{64}$ ]] || fail invalid_local_secret
  [ -s "$HOST_CA_SOURCE" ] || fail missing_host_ca_bundle
  if [ ! -f "$SETTINGS_FILE" ]; then
    sed "s/__SEARXNG_SECRET__/$secret/" "$SETTINGS_TEMPLATE" > "$SETTINGS_FILE"
  fi
  cp "$HOST_CA_SOURCE" "$HOST_CA_FILE"
  chmod 600 "$ENV_FILE" "$SETTINGS_FILE" "$HOST_CA_FILE"
  printf 'status=ready\n'
}

compose() {
  docker compose --project-directory "$DEPLOY_DIR" --env-file "$ENV_FILE" -f "$COMPOSE_FILE" "$@"
}

local_port() {
  local value
  value="$(read_env_value SEARXNG_HOST_PORT)"
  [[ "$value" =~ ^[0-9]{1,5}$ ]] || fail invalid_local_port
  (( 10#$value >= 1 && 10#$value <= 65535 )) || fail invalid_local_port
  printf '%s' "$value"
}

health() {
  require_command curl
  local code
  code="$(curl --silent --output /dev/null --max-time 5 --write-out '%{http_code}' "http://127.0.0.1:$(local_port)/healthz" 2>/dev/null || true)"
  if [ "$code" = "200" ]; then
    printf 'status=ok http_status=200\n'
  else
    printf 'status=unavailable http_status=%s\n' "${code:-000}"
    return 1
  fi
}

smoke() {
  require_command curl
  require_command jq
  local output count unresponsive round shape query engine min_count="" min_engine_count=""
  output="$(mktemp)"
  trap "rm -f -- '$output'" EXIT
  for shape in general current_event; do
    if [ "$shape" = "general" ]; then
      query='python programming language'
    else
      query='2026 League of Legends MSI final matchup schedule'
    fi
    for round in 1 2; do
      curl --silent --fail --max-time 20 \
        --get "http://127.0.0.1:$(local_port)/search" \
        --data-urlencode "q=$query" \
        --data 'format=json' \
        --output "$output" 2>/dev/null || fail smoke_http_failed
      jq -e '.results | type == "array"' "$output" >/dev/null 2>&1 || fail smoke_invalid_shape
      count="$(jq -r '.results | length' "$output" 2>/dev/null)" || fail smoke_invalid_count
      unresponsive="$(jq -r '(.unresponsive_engines // []) | length' "$output" 2>/dev/null)" || fail smoke_invalid_shape
      [[ "$count" =~ ^[0-9]+$ ]] || fail smoke_invalid_count
      [[ "$unresponsive" =~ ^[0-9]+$ ]] || fail smoke_invalid_shape
      [ "$count" -gt 0 ] || fail smoke_empty_results
      [ "$unresponsive" -eq 0 ] || fail smoke_unresponsive_engine
      if [ -z "$min_count" ] || [ "$count" -lt "$min_count" ]; then
        min_count="$count"
      fi
    done
  done
  for engine in naver yandex; do
    for shape in general current_event; do
      if [ "$shape" = "general" ]; then
        query='python programming language'
      else
        query='2026 League of Legends MSI final matchup schedule'
      fi
      for round in 1 2; do
        curl --silent --fail --max-time 20 \
          --get "http://127.0.0.1:$(local_port)/search" \
          --data-urlencode "q=$query" \
          --data 'format=json' \
          --data-urlencode "engines=$engine" \
          --output "$output" 2>/dev/null || fail smoke_http_failed
        jq -e '.results | type == "array"' "$output" >/dev/null 2>&1 || fail smoke_invalid_shape
        count="$(jq -r '.results | length' "$output" 2>/dev/null)" || fail smoke_invalid_count
        unresponsive="$(jq -r '(.unresponsive_engines // []) | length' "$output" 2>/dev/null)" || fail smoke_invalid_shape
        [[ "$count" =~ ^[0-9]+$ ]] || fail smoke_invalid_count
        [[ "$unresponsive" =~ ^[0-9]+$ ]] || fail smoke_invalid_shape
        [ "$count" -gt 0 ] || fail smoke_engine_empty_results
        [ "$unresponsive" -eq 0 ] || fail smoke_unresponsive_engine
        if [ -z "$min_engine_count" ] || [ "$count" -lt "$min_engine_count" ]; then
          min_engine_count="$count"
        fi
      done
    done
  done
  printf 'status=ok rounds=2 query_shape_count=2 min_result_count=%s verified_engine_count=2 min_engine_result_count=%s unresponsive_engine_count=0\n' \
    "$min_count" "$min_engine_count"
}

command_name="${1:-status}"
case "$command_name" in
  init)
    init_config
    ;;
  up)
    require_command docker
    init_config >/dev/null
    compose up -d --wait
    health
    ;;
  down)
    require_command docker
    [ -f "$ENV_FILE" ] || fail not_initialized
    compose down
    printf 'status=stopped\n'
    ;;
  health)
    [ -f "$ENV_FILE" ] || fail not_initialized
    health
    ;;
  smoke)
    [ -f "$ENV_FILE" ] || fail not_initialized
    smoke
    ;;
  status)
    require_command docker
    [ -f "$ENV_FILE" ] || fail not_initialized
    if [ "$(compose ps --status running --quiet | wc -l)" -gt 0 ]; then
      printf 'status=running\n'
    else
      printf 'status=stopped\n'
    fi
    ;;
  *)
    fail invalid_command
    ;;
esac
