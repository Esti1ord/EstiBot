#!/usr/bin/env bash
set -u

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BASE_DIR="${ESTIBOT_BASE_DIR:-$SCRIPT_DIR}"
if [ -f "$BASE_DIR/scripts/load_env.sh" ]; then
  # shellcheck source=scripts/load_env.sh
  . "$BASE_DIR/scripts/load_env.sh" "$BASE_DIR/.env"
fi
BASE_DIR="${ESTIBOT_BASE_DIR:-$BASE_DIR}"
TOKEN="${ONEBOT_ACCESS_TOKEN:-}"
API_URL="${ONEBOT_HTTP_URL:-http://127.0.0.1:3000}"
BRIDGE_URL="${BRIDGE_URL:-http://127.0.0.1:18765/health}"
REVERSE_WS="${ONEBOT_REVERSE_WS_ENABLED:-false}"
CONTAINER="${NAPCAT_CONTAINER:-${NAPCAT_CONTAINER_NAME:-napcat}}"
QR_PATH="$BASE_DIR/napcat-login/qrcode.png"

DOCKER="${DOCKER:-docker}"
if ! $DOCKER ps >/dev/null 2>&1 && command -v sudo >/dev/null 2>&1; then
  DOCKER="sudo docker"
fi

ok=0
warn=0
bad=0

say() { printf '%s\n' "$*"; }
section() { printf '\n== %s ==\n' "$*"; }
pass() { ok=$((ok+1)); say "[OK] $*"; }
notice() { warn=$((warn+1)); say "[WARN] $*"; }
fail() { bad=$((bad+1)); say "[FAIL] $*"; }

json_get_bool() {
  python3 -c 'import json,sys; data=json.load(sys.stdin); cur=data; 
for p in sys.argv[1].split("."):
    cur=cur[p]
print("true" if cur is True else "false" if cur is False else cur)' "$1" 2>/dev/null
}

section "Bridge"
if command -v systemctl >/dev/null 2>&1; then
  if systemctl --user is-active --quiet qq-bot.service; then
    pass "qq-bot.service active"
  else
    fail "qq-bot.service not active；可执行：systemctl --user restart qq-bot.service"
  fi
else
  notice "systemctl 不可用，跳过 bridge service 检查"
fi

bridge_resp="$(curl -sS --noproxy '*' -m 5 "$BRIDGE_URL" 2>/dev/null || true)"
if printf '%s' "$bridge_resp" | grep -q '"ok"[[:space:]]*:[[:space:]]*true'; then
  pass "bridge health ok: $BRIDGE_URL"
else
  fail "bridge health 不正常: ${bridge_resp:-无响应}"
fi

if [ "${TELEGRAM_ENABLED:-false}" = "true" ]; then
  section "Telegram"
  tg_status="$(curl -fsS --noproxy '*' -m 5 -H "Authorization: Bearer ${BRIDGE_INBOUND_TOKEN:-$TOKEN}" \
    "${BRIDGE_URL%/health}/telegram/status" 2>/dev/null | json_get_bool connected)"
  if [ "$tg_status" = "true" ]; then
    pass "Telegram long poller connected"
  else
    fail "Telegram disconnected or status unavailable"
  fi
fi

section "NapCat container"
if ! command -v docker >/dev/null 2>&1; then
  fail "docker 命令不存在"
else
  ps_line="$($DOCKER ps -a --filter name="^/${CONTAINER}$" --format 'name={{.Names}} status={{.Status}} ports={{.Ports}}' 2>/dev/null || true)"
  if [ -z "$ps_line" ]; then
    notice "当前用户暂时不能读取 Docker 容器列表，跳过容器名检查；如果 OneBot API reachable，NapCat 实际已经在运行。"
  else
    say "$ps_line"
    if printf '%s' "$ps_line" | grep -q 'status=Up'; then
      pass "NapCat container running"
    else
      fail "NapCat container not running；可执行：sudo docker start $CONTAINER"
    fi
  fi
fi

if [ "$REVERSE_WS" = "true" ]; then
  section "OneBot reverse WebSocket"
  STATUS_URL="${BRIDGE_URL%/health}/onebot/v11/status"
else
  section "OneBot HTTP API"
  STATUS_URL="$API_URL/get_status"
fi
if [ -n "$TOKEN" ]; then
  status_resp="$(curl -sS --noproxy '*' -m 8 -H "Authorization: Bearer ${TOKEN}" "$STATUS_URL" 2>/dev/null || true)"
else
  status_resp="$(curl -sS --noproxy '*' -m 8 "$STATUS_URL" 2>/dev/null || true)"
fi
online=false
if [ -z "$status_resp" ]; then
  fail "OneBot 状态接口无响应：$STATUS_URL"
elif [ "$REVERSE_WS" = "true" ]; then
  enabled="$(printf '%s' "$status_resp" | json_get_bool enabled || true)"
  connected="$(printf '%s' "$status_resp" | json_get_bool connected || true)"
  online="$(printf '%s' "$status_resp" | json_get_bool online || true)"
  if [ "$enabled" != "true" ]; then
    fail "反向 WebSocket 状态不可用；请检查 bridge 配置和 OneBot token"
  elif [ "$connected" = "true" ] && [ "$online" = "true" ]; then
    pass "反向 WebSocket 已连接，QQ 账号在线"
  elif [ "$connected" = "true" ]; then
    fail "反向 WebSocket 已连接，但 QQ 离线；请在 NapCat WebUI 检查登录状态"
  else
    fail "反向 WebSocket 未连接；请检查 NapCat 登录状态及连接配置"
  fi
elif printf '%s' "$status_resp" | grep -q '"status"[[:space:]]*:[[:space:]]*"ok"'; then
  pass "OneBot API reachable"
  online="$(printf '%s' "$status_resp" | json_get_bool data.online || true)"
  good="$(printf '%s' "$status_resp" | json_get_bool data.good || true)"
  say "online=$online good=$good"
  if [ "$good" = "true" ] && [ "$online" = "true" ]; then
    pass "QQ 账号在线：不要重复登录"
  elif [ "$good" = "true" ] && [ "$online" = "false" ]; then
    fail "NapCat 服务正常，但 QQ 账号离线：需要扫码/手机确认登录"
  else
    fail "OneBot 返回异常状态；请检查 NapCat"
  fi
else
  fail "OneBot API 返回异常；请检查 NapCat 配置"
  if printf '%s' "$status_resp" | grep -qi 'token verify failed'; then
    notice "token 不匹配；请检查 ONEBOT_ACCESS_TOKEN 与 NapCat 配置是否一致"
  fi
fi

section "Login hints"
if [ "$online" != "true" ] && command -v docker >/dev/null 2>&1 && $DOCKER ps --filter name="^/${CONTAINER}$" --format '{{.Names}}' 2>/dev/null | grep -qx "$CONTAINER"; then
  latest_kick="$($DOCKER logs --since 2h "$CONTAINER" 2>&1 | grep -E 'KickedOffLine|登录态已失效|账号状态变更为离线|请重新登录' | grep -vE '二维码解码URL|https?://txz\.qq\.com/' | tail -5 || true)"
  if [ -n "$latest_kick" ]; then
    notice "最近 2 小时出现登录失效/离线日志："
    printf '%s\n' "$latest_kick"
  fi
  if $DOCKER logs --since 2h "$CONTAINER" 2>&1 | grep '二维码解码URL' >/dev/null; then
    say "最近 2 小时的日志中检测到登录二维码"
  fi
  mkdir -p "$BASE_DIR/napcat-login"
  if $DOCKER cp "$CONTAINER:/app/napcat/cache/qrcode.png" "$QR_PATH" >/dev/null 2>&1; then
    chmod 600 "$QR_PATH"
    say "二维码图片已复制到：$QR_PATH"
  else
    notice "未能复制二维码图片；如果当前已在线，这通常不影响使用"
  fi
fi

section "Summary"
say "OK=$ok WARN=$warn FAIL=$bad"
if [ "$bad" -eq 0 ]; then
  say "结论：服务链路正常。以当前 OneBot 状态接口的 online=true 为准。"
  exit 0
fi
say "结论：存在需要处理的问题；优先看上面的 [FAIL]。"
exit 1
