#!/usr/bin/env python3
"""
QQ 群聊天机器人桥接服务。

用途：接收 NapCat/OneBot v11 的 HTTP 事件，处理指定群内的机器人消息，调用 OpenAI-compatible HTTP 模型生成回复，再通过 OneBot HTTP API 发回群里。

默认配置见同目录 .env.example。不要把 QQ 密码、验证码或二维码交给本服务。
"""
from __future__ import annotations

import asyncio
import base64
import hashlib
import hmac
import ipaddress
import json
import math
import os
import re
import stat
import sys
import time
import threading
import uuid
from collections import deque
from contextlib import asynccontextmanager
from contextvars import ContextVar
from datetime import datetime
from dataclasses import replace
from pathlib import Path
from typing import Any, Callable, Literal
from zoneinfo import ZoneInfo

from qq_hermes_bridge import history_query, memory_tools, history_recovery, telegram_adapter
from qq_hermes_bridge import model_congestion, meme_stickers
from qq_hermes_bridge import answer_budget, subagent, subagent_context, subagent_tools, source_lifetime
from qq_hermes_bridge import voice_output, voice_private_smoke
from qq_hermes_bridge import answer_agent, answer_tools, chat_arrivals, native_chat, reply_actions, reply_trace, reply_images
from qq_hermes_bridge import turn_understanding, speech_exit_state
from qq_hermes_bridge.reply_output import plain_text_reply

import httpx
from fastapi import FastAPI, HTTPException, Request, WebSocket
from fastapi.exception_handlers import request_validation_exception_handler
from fastapi.exceptions import RequestValidationError
from fastapi.responses import HTMLResponse, JSONResponse, PlainTextResponse
from pydantic import BaseModel, ConfigDict, Field

from qq_hermes_bridge import group_file_reader, scheduled_speech
from qq_hermes_bridge import admin_memory, admin_view, app_helpers, chat_archive, command_utils, commands, config_utils, context_store, conversation_state, events, generation_service, group_files, group_registration, handlers, image_preprocess, jrrp, logging_utils, matching, media, media_fetch, metrics, model_client, model_output, model_routing, onebot, outbound, persona_service, prompt_envelope, prompt_service, prompt_time, reply_processing, reply_queue, runtime_stats, ocr_scheduler as ocr_scheduling, search_config, search_reply, text_utils, user_controls, vision
from qq_hermes_bridge import dialogue_frame
from qq_hermes_bridge import glm_group_reply
from qq_hermes_bridge import conversation_candidate, conversation_controller, conversation_view, conversation_voice, message_content, persona_prompt, reply_resolution, shared_messages, transcript_prompt
from qq_hermes_bridge import image_recovery
from qq_hermes_bridge import model_usage
from qq_hermes_bridge import availability
from qq_hermes_bridge import atmosphere_observer
from qq_hermes_bridge import blocking_work
from qq_hermes_bridge import stat_command, speak_command, voice_group_greeting
from qq_hermes_bridge import group_moderation
from qq_hermes_bridge import draw_command, image_generation, draw_context, draw_quota
from qq_hermes_bridge import fun_commands, daily_report, pjsk_stickers, group_wordcloud
from qq_hermes_bridge import text_sending, action_tools
from qq_hermes_bridge import loop_watchdog
from qq_hermes_bridge.onebot_reverse_ws import ReverseOneBot
from qq_hermes_bridge import speaker_identity, dialogue_focus, response_discipline
from qq_hermes_bridge import image_memory
from qq_hermes_bridge.search import contracts as search_v2_contracts
from qq_hermes_bridge.search import runtime as search_v2_runtime
from qq_hermes_bridge.search import stack as search_v2_stack
from qq_hermes_bridge.search import provenance as search_provenance, evidence_capsule

from qq_hermes_bridge import (
    admin_routes,
    context_runtime,
    direct_agent_runtime,
    media_commands_runtime,
    model_execution,
    ocr_runtime,
)

class _RuntimeNamespace:
    """Live attribute view over this runtime execution's globals dictionary."""

    __slots__ = ("_ns",)

    def __init__(self, ns: dict[str, Any]) -> None:
        object.__setattr__(self, "_ns", ns)

    def __getattr__(self, name: str) -> Any:
        try:
            return self._ns[name]
        except KeyError:
            raise AttributeError(name) from None

    def __setattr__(self, name: str, value: Any) -> None:
        self._ns[name] = value

    def __delattr__(self, name: str) -> None:
        try:
            del self._ns[name]
        except KeyError:
            raise AttributeError(name) from None


_rt = _RuntimeNamespace(globals())
_RUNTIME_SOURCE_PATH = globals().get("_RUNTIME_PATH")
BASE_DIR = (
    Path(_RUNTIME_SOURCE_PATH).resolve().parent.parent
    if _RUNTIME_SOURCE_PATH is not None
    else Path(__file__).resolve().parent.parent
)
LOG_DIR = BASE_DIR / "logs"
LOG_DIR.mkdir(exist_ok=True)
LOG_FILE = LOG_DIR / "bridge.log"


def load_dotenv(path: Path) -> None:
    config_utils.load_dotenv(path)


load_dotenv(BASE_DIR / ".env")

TARGET_GROUP_ID = config_utils.env_int("TARGET_GROUP_ID", config_utils.DEFAULT_TARGET_GROUP_ID)
GROUP_CONFIG_DIR = Path(os.getenv("GROUP_CONFIG_DIR", str(BASE_DIR / "groups")))
MEME_STICKERS_ENABLED = config_utils.parse_bool(os.getenv('MEME_STICKERS_ENABLED', 'true'))
MEME_COOLDOWN_SECONDS = max(0, int(os.getenv('MEME_COOLDOWN_SECONDS', '150') or 150))
_meme_curation_semaphore = asyncio.Semaphore(1)
_meme_write_lock = asyncio.Lock()
_meme_inflight_tasks: set[asyncio.Task] = set()
_meme_last_sent_at: dict[int, float] = {}
_voice_last_spontaneous_at: dict[int, float] = {}
SPONTANEOUS_VOICE_COOLDOWN_SECONDS = max(0.0, float(os.getenv('SPONTANEOUS_VOICE_COOLDOWN_SECONDS', '720') or 720))
GROUP_LIST_FILE = Path(os.getenv("GROUP_LIST_FILE", str(GROUP_CONFIG_DIR / "groups.txt")))


def load_group_ids() -> set[int]:
    ids: set[int] = set()
    raw = os.getenv("GROUP_IDS", os.getenv("ALLOWED_GROUP_IDS", ""))
    for item in raw.split(","):
        item = item.strip()
        if item:
            ids.add(int(item))
    if GROUP_LIST_FILE.exists():
        for raw_line in GROUP_LIST_FILE.read_text(encoding="utf-8").splitlines():
            line = raw_line.split("#", 1)[0].strip()
            if line:
                ids.add(int(line))
    if TARGET_GROUP_ID > 0:
        ids.add(TARGET_GROUP_ID)
    return ids


ALLOWED_GROUP_IDS = load_group_ids()
GROUP_ALLOW_ALL = True  # Legacy environment switch is ignored; IDs are a registry.
DEFAULT_GROUP_CONFIG_DIR = GROUP_CONFIG_DIR
BASE_PERSONA_FILE = Path(os.getenv("BASE_PERSONA_FILE", str(BASE_DIR / "qq_hermes_bridge" / "base_persona.md")))
DEFAULT_PERSONA_FILE = GROUP_CONFIG_DIR / str(TARGET_GROUP_ID) / "persona.md"
BOT_QQ = os.getenv("BOT_QQ", "").strip()
TELEGRAM_ENABLED = config_utils.parse_bool(os.getenv("TELEGRAM_ENABLED", "false"))
TELEGRAM_PRIVATE_ENABLED = config_utils.parse_bool(os.getenv("TELEGRAM_PRIVATE_ENABLED", "true"))
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
TELEGRAM_PROXY = os.getenv("TELEGRAM_PROXY", "")
TELEGRAM_API_BASE_URL = os.getenv("TELEGRAM_API_BASE_URL", "https://api.telegram.org")
TELEGRAM_ALLOWED_GROUP_IDS = telegram_adapter.parse_allowed_groups(os.getenv("TELEGRAM_ALLOWED_GROUPS", ""))
TELEGRAM_ADMIN_IDS = group_moderation.admin_ids(os.getenv("TELEGRAM_ADMIN_IDS", ""))
CHAT_ARCHIVE_CONFIG = chat_archive.config_from_values(
    os.getenv("CHAT_ARCHIVE_ENABLED", "false"),
    os.getenv("CHAT_ARCHIVE_FORMAT", "jsonl"),
    os.getenv("CHAT_ARCHIVE_ROOT", str(BASE_DIR / "archives")),
    os.getenv("CHAT_ARCHIVE_MAX_TEXT_CHARS", "12000"),
)
CHAT_ARCHIVE_SERVICE = chat_archive.ChatArchive(CHAT_ARCHIVE_CONFIG)
ONEBOT_HTTP_URL = os.getenv("ONEBOT_HTTP_URL", "http://127.0.0.1:3000").rstrip("/")
ONEBOT_ACCESS_TOKEN = os.getenv("ONEBOT_ACCESS_TOKEN", "").strip()
ONEBOT_REVERSE_WS_ENABLED = config_utils.parse_bool(os.getenv("ONEBOT_REVERSE_WS_ENABLED", "false"))
ONEBOT_REVERSE_WS = ReverseOneBot()
AVAILABILITY_STORE = availability.AvailabilityStore(
    LOG_DIR / "availability.sqlite3"
    if config_utils.parse_bool(os.getenv("AVAILABILITY_ENABLED", "true")) else None,
)
BRIDGE_INBOUND_TOKEN = os.getenv("BRIDGE_INBOUND_TOKEN", "").strip()
MODEL_ROUTING_CONFIG = model_routing.load_model_routing_config()
WEB_SEARCH_CONFIG = search_config.load_search_config()
WEB_SEARCH_ENABLED = WEB_SEARCH_CONFIG.enabled
WEB_SEARCH_V2_STACK = search_v2_stack.build_v2_stack(WEB_SEARCH_CONFIG)
PRIMARY_MODEL = MODEL_ROUTING_CONFIG.primary_model
PRIMARY_MODEL_PROVIDER = MODEL_ROUTING_CONFIG.primary_provider
PRIMARY_MODEL_BASE_URL = MODEL_ROUTING_CONFIG.primary_base_url
PRIMARY_MODEL_API_KEY_ENV = MODEL_ROUTING_CONFIG.primary_api_key_env
AUXILIARY_MODEL = MODEL_ROUTING_CONFIG.auxiliary_model
AUXILIARY_MODEL_PROVIDER = MODEL_ROUTING_CONFIG.auxiliary_provider
AUXILIARY_MODEL_BASE_URL = MODEL_ROUTING_CONFIG.auxiliary_base_url
AUXILIARY_MODEL_API_KEY_ENV = MODEL_ROUTING_CONFIG.auxiliary_api_key_env
MODEL_FALLBACK_ENABLED = MODEL_ROUTING_CONFIG.fallback_enabled
MODEL_FALLBACK_503_ONLY = MODEL_ROUTING_CONFIG.fallback_503_only
FALLBACK_MODEL = MODEL_ROUTING_CONFIG.fallback_model
FALLBACK_MODEL_PROVIDER = MODEL_ROUTING_CONFIG.fallback_provider
FALLBACK_MODEL_BASE_URL = MODEL_ROUTING_CONFIG.fallback_base_url
FALLBACK_MODEL_API_KEY_ENV = MODEL_ROUTING_CONFIG.fallback_api_key_env
SECOND_FALLBACK_MODEL = MODEL_ROUTING_CONFIG.second_fallback_model
SECOND_FALLBACK_MODEL_PROVIDER = MODEL_ROUTING_CONFIG.second_fallback_provider
SECOND_FALLBACK_MODEL_BASE_URL = MODEL_ROUTING_CONFIG.second_fallback_base_url
SECOND_FALLBACK_MODEL_API_KEY_ENV = MODEL_ROUTING_CONFIG.second_fallback_api_key_env
DIRECT_FAST_MODEL_ALIAS = MODEL_ROUTING_CONFIG.direct_fast_model_alias
DIRECT_STRONG_MODEL_ALIAS = MODEL_ROUTING_CONFIG.direct_strong_model_alias
DIRECT_CHAT_MODEL_PROVIDER = MODEL_ROUTING_CONFIG.direct_provider
DIRECT_CHAT_MODEL_BASE_URL = MODEL_ROUTING_CONFIG.direct_base_url
DIRECT_CHAT_MODEL_API_KEY_ENV = MODEL_ROUTING_CONFIG.direct_api_key_env
PRIMARY_MODEL_BY_GROUP = MODEL_ROUTING_CONFIG.model_by_group
PRIMARY_MODEL_PROVIDER_BY_GROUP = MODEL_ROUTING_CONFIG.provider_by_group
REPLY_PREFIX = os.getenv("REPLY_PREFIX", "").strip()
MAX_PROMPT_CHARS = config_utils.env_int("MAX_PROMPT_CHARS", 12000, minimum=1000, maximum=16000)
DIRECT_PROMPT_PROFILE = prompt_service.normalize_direct_prompt_profile(os.getenv("DIRECT_PROMPT_PROFILE", "fast"))
PROMPT_RENDERER = prompt_service.normalize_prompt_renderer(os.getenv("PROMPT_RENDERER", "social_v2"))
REPLY_STRATEGY = prompt_service.normalize_reply_strategy(os.getenv("REPLY_STRATEGY", "reply_brief"))
NATURALNESS_GUARD_ENABLED = config_utils.parse_bool(os.getenv("NATURALNESS_GUARD_ENABLED", "true"))
DIRECT_PROMPT_TOTAL_BUDGET_CHARS = config_utils.env_int("DIRECT_PROMPT_TOTAL_BUDGET_CHARS", 48000, minimum=2000, maximum=100000)
MODEL_TIMEOUT_SECONDS = config_utils.env_int("MODEL_TIMEOUT_SECONDS", 180, minimum=1)
DIRECT_MODEL_TIMEOUT_SECONDS = MODEL_ROUTING_CONFIG.direct_timeout_seconds
DIRECT_PRIMARY_TIMEOUT_SECONDS = MODEL_ROUTING_CONFIG.direct_primary_timeout_seconds
DIRECT_SAME_NAME_MODEL = os.getenv("DIRECT_SAME_NAME_MODEL", "").strip()
PRIMARY_CHAT_CONGESTION = model_congestion.Gate(
    enabled=MODEL_ROUTING_CONFIG.primary_chat_congestion_enabled,
    max_inflight=MODEL_ROUTING_CONFIG.primary_chat_congestion_max_inflight,
)
MIN_SECONDS_BETWEEN_REPLIES = config_utils.env_float("MIN_SECONDS_BETWEEN_REPLIES", 2.0, minimum=0.0)
CONTEXT_MAX_MESSAGES = config_utils.env_int("CONTEXT_MAX_MESSAGES", 80, minimum=1, maximum=100)
CONTEXT_SUMMARY_MAX = config_utils.env_int("CONTEXT_SUMMARY_MAX", 30, minimum=1)
CONTEXT_SUMMARIZE_BATCH = config_utils.env_int("CONTEXT_SUMMARIZE_BATCH", 20, minimum=1)
CONTEXT_SUMMARY_MAX_CHARS = config_utils.env_int("CONTEXT_SUMMARY_MAX_CHARS", 240, minimum=40)
CONTEXT_SUMMARIZE_ENABLED = config_utils.parse_bool(os.getenv("CONTEXT_SUMMARIZE_ENABLED", "true"))
CONTEXT_MAX_CHARS_PER_MESSAGE = config_utils.env_int("CONTEXT_MAX_CHARS_PER_MESSAGE", 4000, minimum=300, maximum=12000)
PERSONA_FILE = Path(os.getenv("PERSONA_FILE", str(DEFAULT_PERSONA_FILE)))
KNOWLEDGE_MAX_CHARS = config_utils.env_int("KNOWLEDGE_MAX_CHARS", 3500, minimum=100)
USER_COOLDOWN_SECONDS = config_utils.env_float("USER_COOLDOWN_SECONDS", 20.0, minimum=0.0)
MAX_PENDING_REPLIES = config_utils.env_int("MAX_PENDING_REPLIES", 3, minimum=1)
MAX_PENDING_DIRECT_REPLIES = config_utils.env_int("MAX_PENDING_DIRECT_REPLIES", max(20, MAX_PENDING_REPLIES), minimum=1)
DIRECT_COALESCE_WINDOW_MS = config_utils.env_int("DIRECT_COALESCE_WINDOW_MS", 0, minimum=0)
MAX_REPLY_CHARS = config_utils.env_int("MAX_REPLY_CHARS", 450, minimum=20)
DIRECT_MAX_OUTPUT_CHARS = MODEL_ROUTING_CONFIG.direct_max_output_chars
DIRECT_MAX_OUTPUT_TOKENS = MODEL_ROUTING_CONFIG.direct_max_output_tokens
DIRECT_REASONING_EFFORT = MODEL_ROUTING_CONFIG.direct_reasoning_effort
GLM_RESOLVED_REPLY_ENABLED = config_utils.parse_bool(os.getenv("GLM_RESOLVED_REPLY_ENABLED", "false"))
DIRECT_ANSWER_AGENT_ENABLED = config_utils.parse_bool(os.getenv("DIRECT_ANSWER_AGENT_ENABLED", "true"))
DIRECT_REPLY_ACTIONS_ENABLED = config_utils.parse_bool(os.getenv("DIRECT_REPLY_ACTIONS_ENABLED", "false"))
DIRECT_TURN_UNDERSTANDING_ENABLED = config_utils.parse_bool(os.getenv("DIRECT_TURN_UNDERSTANDING_ENABLED", "false"))
VOICE_OUTPUT_SETTINGS = voice_output.Settings.from_env(os.environ)
VOICE_OUTPUT_CLIENT = voice_output.Client(VOICE_OUTPUT_SETTINGS)
SPEAK_QUEUE = speak_command.GroupQueues()
DRAW_ENABLED = config_utils.parse_bool(os.getenv("DRAW_ENABLED", "false"))
DRAW_FLIGHT = draw_command.GroupFlights()
FUN_GROUPS = fun_commands.groups(os.getenv("FUN_COMMAND_GROUPS", ""))
WORDCLOUD_ENABLED = config_utils.parse_bool(os.getenv("WORDCLOUD_ENABLED", "false"))
FUN_ALL_GROUPS = config_utils.parse_bool(os.getenv("FUN_COMMAND_ALL_GROUPS", "false"))
FUN_DAILY_MODEL_ENABLED = config_utils.parse_bool(os.getenv("FUN_DAILY_MODEL_ENABLED", "false"))
STICKER_GROUPS = fun_commands.groups(os.getenv("STICKER_COMMAND_GROUPS", ""))
STICKER_ALL_GROUPS = config_utils.parse_bool(os.getenv("STICKER_COMMAND_ALL_GROUPS", "false"))
FUN_JOBS = fun_commands.Jobs()
BOT_ADMIN_IDS = group_moderation.admin_ids(os.getenv("BOT_ADMIN_IDS", ""))
GROUP_MODERATION = group_moderation.Store(Path(os.getenv("GROUP_MODERATION_FILE", str(LOG_DIR / "group_moderation.json"))))
DRAW_QUOTA = draw_quota.Store(Path(os.getenv("DRAW_QUOTA_FILE", str(LOG_DIR / "draw_quota.json"))))
DRAW_CLIENT = image_generation.Client(
    image_generation.Route(MODEL_ROUTING_CONFIG.draw_base_url or PRIMARY_MODEL_BASE_URL,
                           MODEL_ROUTING_CONFIG.draw_api_key_env or PRIMARY_MODEL_API_KEY_ENV,
                           os.getenv("DRAW_MODEL", "gpt-image-2")),
    image_generation.Route(MODEL_ROUTING_CONFIG.draw_prompt_base_url or PRIMARY_MODEL_BASE_URL,
                           MODEL_ROUTING_CONFIG.draw_prompt_api_key_env or PRIMARY_MODEL_API_KEY_ENV,
                           MODEL_ROUTING_CONFIG.draw_prompt_model or PRIMARY_MODEL),
)

CONVERSATION_CONTROLLER_ENABLED = config_utils.parse_bool(os.getenv("CONVERSATION_CONTROLLER_ENABLED", "false"))
CONVERSATION_CONTROLLER_CONTEXT_BUDGET_CHARS = answer_agent.configured_context_budget(
    os.getenv("CONVERSATION_CONTROLLER_CONTEXT_BUDGET_CHARS"))
CONVERSATION_CANDIDATE_STAGE = conversation_candidate.parse_stage(os.getenv("CONVERSATION_CANDIDATE_STAGE", ""))
CONVERSATION_VIEW_ALL_GROUPS = config_utils.parse_bool(os.getenv("CONVERSATION_VIEW_ALL_GROUPS", "false"))
CONVERSATION_VIEW_ENABLED = config_utils.parse_bool(os.getenv("CONVERSATION_VIEW_ENABLED", "false"))
CONVERSATION_VIEW_TEST_GROUP_ID = conversation_view.parse_test_group(os.getenv("CONVERSATION_VIEW_TEST_GROUP_ID", ""))
SPEECH_EXIT_STATE = speech_exit_state.State()
DIRECT_AGENT_TIMEOUT_SECONDS = config_utils.env_int("DIRECT_AGENT_TIMEOUT_SECONDS", 150, minimum=30, maximum=240)
DIRECT_AGENT_MAX_ROUNDS = config_utils.env_int("DIRECT_AGENT_MAX_ROUNDS", 8, minimum=2, maximum=12)
SUBAGENT_ALL_GROUPS = config_utils.parse_bool(os.getenv("SUBAGENT_ALL_GROUPS", "false"))
SUBAGENT_ENABLED = config_utils.parse_bool(os.getenv("SUBAGENT_ENABLED", "false"))
SUBAGENT_GROUP_IDS = frozenset(config_utils.parse_group_ids(os.getenv("SUBAGENT_GROUP_IDS", "")))
PUNCTUATION_STYLE_ENABLED = config_utils.parse_bool(os.getenv("PUNCTUATION_STYLE_ENABLED", "false"))
SKIP_UNCLEAR_MENTIONS = os.getenv("SKIP_UNCLEAR_MENTIONS", "true").lower() not in {"0", "false", "no"}
CONTEXT_PERSIST_ENABLED = config_utils.parse_bool(os.getenv("CONTEXT_PERSIST_ENABLED", "false"))
CONTEXT_CACHE_FILE = Path(os.getenv("CONTEXT_CACHE_FILE", str(BASE_DIR / "logs" / "recent_context.jsonl")))


def _ocr_env_int(name: str, default: int, *, minimum: int = 0, maximum: int = 10_000) -> int:
    return config_utils.env_int(name, default, minimum=minimum, maximum=maximum)


def _ocr_env_float(name: str, default: float, *, maximum: float = 3600.0) -> float:
    return config_utils.env_float(name, default, minimum=0.0, maximum=maximum, negative_as_default=True)


OCR_ENABLED = config_utils.parse_bool(os.getenv("OCR_ENABLED", "false"))
OCR_TRIGGER_MODE = os.getenv("OCR_TRIGGER_MODE", "direct_only").strip() or "direct_only"
OCR_PROVIDER = MODEL_ROUTING_CONFIG.primary_image_provider
OCR_EXTERNAL_PROVIDER_ALLOWED = config_utils.parse_bool(os.getenv("OCR_EXTERNAL_PROVIDER_ALLOWED", "false"))
OCR_MAX_IMAGES_PER_MESSAGE = config_utils.env_int("OCR_MAX_IMAGES_PER_MESSAGE", 8, minimum=1, maximum=32)
OCR_MAX_BYTES_PER_IMAGE = _ocr_env_int(
    "OCR_MAX_BYTES_PER_IMAGE",
    16 * 1024 * 1024,
    minimum=1024,
    maximum=32 * 1024 * 1024,
)
OCR_ALLOWED_CONTENT_TYPES = set(config_utils.env_list("OCR_ALLOWED_CONTENT_TYPES", "image/jpeg,image/png,image/webp,image/gif"))
# All admitted groups share the same request-local text delivery capability.
TEXT_SEND_TOOL_ENABLED = config_utils.parse_bool(os.getenv("TEXT_SEND_TOOL_ENABLED", "false"))

OCR_DOWNLOAD_TIMEOUT = config_utils.env_float("OCR_DOWNLOAD_TIMEOUT", 20.0, minimum=1.0, maximum=300.0)
OCR_PROVIDER_TIMEOUT = config_utils.env_float("OCR_PROVIDER_TIMEOUT", 30.0, minimum=1.0, maximum=300.0)
OCR_MAX_RESULT_CHARS = config_utils.env_int("OCR_MAX_RESULT_CHARS", 800, minimum=50, maximum=20_000)
OCR_INCLUDE_IN_PROMPT = config_utils.parse_bool(os.getenv("OCR_INCLUDE_IN_PROMPT", "true"))
IMAGE_MEMORY_ENABLED = config_utils.parse_bool(os.getenv("IMAGE_MEMORY_ENABLED", "false"))
OCR_DIRECT_PROMPT_WAIT_MS = config_utils.env_int("OCR_DIRECT_PROMPT_WAIT_MS", 1200, minimum=0)
OCR_INCLUDE_IN_CONTEXT = config_utils.parse_bool(os.getenv("OCR_INCLUDE_IN_CONTEXT", "true"))
OCR_PERSIST_TEXT_IN_CONTEXT = config_utils.parse_bool(os.getenv("OCR_PERSIST_TEXT_IN_CONTEXT", "false"))
OCR_MODEL = MODEL_ROUTING_CONFIG.primary_image_model
OCR_PROVIDER_BASE_URL = MODEL_ROUTING_CONFIG.primary_image_base_url
OCR_API_KEY_ENV = MODEL_ROUTING_CONFIG.primary_image_api_key_env
OCR_FALLBACK_ENABLED = MODEL_ROUTING_CONFIG.fallback_image_enabled
OCR_FALLBACK_PROVIDER = MODEL_ROUTING_CONFIG.fallback_image_provider
OCR_FALLBACK_MODEL = MODEL_ROUTING_CONFIG.fallback_image_model
OCR_FALLBACK_PROVIDER_BASE_URL = MODEL_ROUTING_CONFIG.fallback_image_base_url
OCR_FALLBACK_API_KEY_ENV = MODEL_ROUTING_CONFIG.fallback_image_api_key_env
OCR_IMAGE_PROMPT = os.getenv("OCR_IMAGE_PROMPT", vision.DEFAULT_IMAGE_PROMPT).strip() or vision.DEFAULT_IMAGE_PROMPT
# Legacy OCR_CONTEXT_GROUP_IDS is ignored: all connected groups share image access.
OCR_CONTEXT_GROUP_IDS: set[int] = set()
TELEGRAM_RUNTIME = telegram_adapter.TelegramRuntime(TELEGRAM_BOT_TOKEN, enabled=TELEGRAM_ENABLED,
    private_enabled=TELEGRAM_PRIVATE_ENABLED, proxy=TELEGRAM_PROXY,
    api_base_url=TELEGRAM_API_BASE_URL, allowed_groups=TELEGRAM_ALLOWED_GROUP_IDS,
    max_image_bytes=OCR_MAX_BYTES_PER_IMAGE)
OCR_MAX_CONCURRENT_TASKS = _ocr_env_int("OCR_MAX_CONCURRENT_TASKS", 2, minimum=1)
OCR_MAX_CONCURRENT_FETCHES = _ocr_env_int("OCR_MAX_CONCURRENT_FETCHES", 4, minimum=1)
OCR_MAX_CONCURRENT_PREPROCESSES = _ocr_env_int("OCR_MAX_CONCURRENT_PREPROCESSES", 2, minimum=1)
OCR_DIRECT_RESERVED_PREPROCESS_SLOTS = _ocr_env_int("OCR_DIRECT_RESERVED_PREPROCESS_SLOTS", 1)
OCR_DIRECT_RESERVED_PROVIDER_SLOTS = _ocr_env_int("OCR_DIRECT_RESERVED_PROVIDER_SLOTS", 1)
OCR_CONTEXT_START_DELAY_MS = _ocr_env_int("OCR_CONTEXT_START_DELAY_MS", 100, maximum=60_000)
OCR_CONTEXT_QUEUE_TIMEOUT_SECONDS = _ocr_env_float("OCR_CONTEXT_QUEUE_TIMEOUT_SECONDS", 5.0)
OCR_CONTEXT_RESULT_TTL_SECONDS = _ocr_env_float("OCR_CONTEXT_RESULT_TTL_SECONDS", 45.0)
OCR_MAX_PENDING_DIRECT_TASKS = _ocr_env_int("OCR_MAX_PENDING_DIRECT_TASKS", 16, minimum=1)
OCR_MAX_PENDING_CONTEXT_TASKS = _ocr_env_int("OCR_MAX_PENDING_CONTEXT_TASKS", 32, minimum=1)
OCR_PREPROCESS_ENABLED = config_utils.parse_bool(os.getenv("OCR_PREPROCESS_ENABLED", "true"))
OCR_PREPROCESS_MAX_INPUT_PIXELS = _ocr_env_int(
    "OCR_PREPROCESS_MAX_INPUT_PIXELS",
    24_000_000,
    minimum=1,
    maximum=200_000_000,
)
OCR_PREPROCESS_MAX_OUTPUT_PIXELS = _ocr_env_int(
    "OCR_PREPROCESS_MAX_OUTPUT_PIXELS",
    8_000_000,
    minimum=1,
    maximum=200_000_000,
)
OCR_PREPROCESS_MAX_DIMENSION = _ocr_env_int(
    "OCR_PREPROCESS_MAX_DIMENSION",
    8192,
    minimum=16,
    maximum=32_768,
)
OCR_PREPROCESS_MAX_BYTES = _ocr_env_int(
    "OCR_PREPROCESS_MAX_BYTES",
    4_194_304,
    minimum=1024,
    maximum=32 * 1024 * 1024,
)
OCR_PREPROCESS_JPEG_QUALITY = _ocr_env_int(
    "OCR_PREPROCESS_JPEG_QUALITY",
    88,
    minimum=40,
    maximum=95,
)
OCR_CONTENT_CACHE_ENABLED = config_utils.parse_bool(os.getenv("OCR_CONTENT_CACHE_ENABLED", "true"))
OCR_CONTENT_CACHE_TTL_SECONDS = _ocr_env_float("OCR_CONTENT_CACHE_TTL_SECONDS", 3600.0)
OCR_CONTENT_CACHE_MAX_ENTRIES = _ocr_env_int("OCR_CONTENT_CACHE_MAX_ENTRIES", 2048)
OCR_CACHE_TTL_SECONDS = _ocr_env_float("OCR_CACHE_TTL_SECONDS", 3600.0)
OCR_CACHE_MAX_ENTRIES = _ocr_env_int("OCR_CACHE_MAX_ENTRIES", 2048)
PERSONA_ADMIN_SERVICE = persona_service.PersonaService(
    GROUP_CONFIG_DIR,
    path_overrides={TARGET_GROUP_ID: PERSONA_FILE},
)
ADMIN_OPERATION_TIMEOUT_SECONDS = 5.0
ADMIN_OPERATION_MAX_TASKS = 8
_admin_operation_tasks: set[asyncio.Task] = set()
_MEMORY_SPEAKER_SECRET: bytes | None = None
_MEMORY_SPEAKER_SECRET_LOCK = threading.Lock()
REPLY_TRACE_STORE = reply_trace.Store(
    reply_trace.Config(
        enabled=config_utils.parse_bool(os.getenv("REPLY_TRACE_ENABLED", "false")),
        root=LOG_DIR / "reply_traces",
    ),
    secrets=text_utils.collect_env_secrets(os.environ),
)
_reply_trace_epochs: dict[int, int] = {}
_recent_recalls: dict[int, deque[str]] = {}
_shutting_down = False
ATMOSPHERE_SETTINGS = atmosphere_observer.Settings.from_env()
_atmosphere_observer = None
RUNTIME_STATS_ENABLED = runtime_stats.enabled_from_env(os.getenv("RUNTIME_STATS_ENABLED", "true"))
RUNTIME_STATS_FILE = Path(os.getenv("RUNTIME_STATS_FILE", str(LOG_DIR / "runtime_stats.jsonl")))
RUNTIME_STATS_USER_HASH_SALT = os.getenv("RUNTIME_STATS_USER_HASH_SALT", BOT_QQ or "qq-hermes-local")
RUNTIME_STATS_SUMMARY_INTERVAL_SECONDS = config_utils.env_float("RUNTIME_STATS_SUMMARY_INTERVAL_SECONDS", 300.0, minimum=1.0)
PROMETHEUS_ENABLED = config_utils.parse_bool(os.getenv("PROMETHEUS_ENABLED", "true"))
PROMETHEUS_INCLUDE_GROUP_ID_LABEL = config_utils.parse_bool(os.getenv("PROMETHEUS_INCLUDE_GROUP_ID_LABEL", "false"))
metrics.configure(enabled=PROMETHEUS_ENABLED, include_group_id_label=PROMETHEUS_INCLUDE_GROUP_ID_LABEL)


PERF_OBS_ENABLED = config_utils.parse_bool(os.getenv("PERF_OBS_ENABLED", "true"))
PERF_OBS_SAMPLE_RATE = config_utils.env_float("PERF_OBS_SAMPLE_RATE", 1.0, minimum=0.0, maximum=1.0)
PERF_OBS_INTERACTION_TTL_SECONDS = config_utils.env_float("PERF_OBS_INTERACTION_TTL_SECONDS", 3600.0, minimum=1.0)
PERF_OBS_MAX_INTERACTIONS = config_utils.env_int("PERF_OBS_MAX_INTERACTIONS", 2000, minimum=1)
JRRP_STATE_FILE = Path(os.getenv("JRRP_STATE_FILE", str(LOG_DIR / "jrrp_state.json")))
JRRP_RESULTS_FILE = Path(os.getenv("JRRP_RESULTS_FILE", str(BASE_DIR / "jrrp_results.json")))
def env_list(name: str, default: str) -> list[str]:
    return config_utils.env_list(name, default)


def parse_group_float_map(raw: str) -> dict[int, float]:
    return config_utils.parse_group_float_map(raw)


_raw_name_triggers = (
    env_list("NAME_TRIGGERS", "")
    if "NAME_TRIGGERS" in os.environ
    else env_list("PROACTIVE_NAME_TRIGGERS", "Esti,Estilord,Esti1ord,小E")
)
PROACTIVE_NAME_TRIGGERS = matching.normalize_name_triggers(_raw_name_triggers)
_INITIAL_NAME_TRIGGERS = PROACTIVE_NAME_TRIGGERS
NAME_TRIGGERS = PROACTIVE_NAME_TRIGGERS
# Extra names belong only to their configured group, including direct routing.
_raw_group_name_triggers = {
    **config_utils.parse_group_str_map(os.getenv("PROACTIVE_NAME_TRIGGERS_BY_GROUP", "")),
    **config_utils.parse_group_str_map(os.getenv("NAME_TRIGGERS_BY_GROUP", "")),
}
PROACTIVE_NAME_TRIGGERS_BY_GROUP = {
    gid: matching.normalize_name_triggers(names.split("|"))
    for gid, names in _raw_group_name_triggers.items()
}
_INITIAL_NAME_TRIGGERS_BY_GROUP = PROACTIVE_NAME_TRIGGERS_BY_GROUP
NAME_TRIGGERS_BY_GROUP = PROACTIVE_NAME_TRIGGERS_BY_GROUP
SPEAKER_IDENTITY_PROMPT_ENABLED = config_utils.parse_bool(
    os.getenv("SPEAKER_IDENTITY_PROMPT_ENABLED", "false")
)
DIALOGUE_FOCUS_PROMPT_ENABLED = config_utils.parse_bool(
    os.getenv("DIALOGUE_FOCUS_PROMPT_ENABLED", "false")
)
DIALOGUE_EVIDENCE_PROMPT_ENABLED = config_utils.parse_bool(
    os.getenv("DIALOGUE_EVIDENCE_PROMPT_ENABLED", "false")
)
DIALOGUE_VALUE_GUARD_ENABLED = config_utils.parse_bool(
    os.getenv("DIALOGUE_VALUE_GUARD_ENABLED", "false")
)
DIALOGUE_REALIZATION_PROMPT_ENABLED = config_utils.parse_bool(
    os.getenv("DIALOGUE_REALIZATION_PROMPT_ENABLED", "false")
)
SPEAKER_IDENTITY_PROMPT_GROUP_IDS = frozenset(
    gid for gid in config_utils.parse_group_ids(
        os.getenv("SPEAKER_IDENTITY_PROMPT_GROUP_IDS", "")
    ) if gid > 0
)
_SENSITIVE_TOPIC_KEYWORDS = ("密码", "验证码", "账号", "诈骗", "开盒", "身份证", "裸照")
REPLY_TEMPLATES = {
    "empty_reply": [
        "我看到了 不过暂时没想好怎么回",
        "先略过 我还没组织好",
        "这条我先不硬接",
        "我有点卡住了 等会再说",
    ],
    "model_error": [
        "我这边卡了一下 等会再试",
        "刚才没跑顺 稍后再问我一次",
        "这下没处理好 先缓一下",
        "我这边断了一下 等会再来",
    ],
}

DIRECT_GENERATION_FAILURE_NOTICE = reply_processing.DEFAULT_GENERATION_FAILURE_NOTICE


def pick_template(name: str, key: str = "") -> str:
    return logging_utils.pick_template(name, key, templates=REPLY_TEMPLATES)

_last_user_reply_at: dict[str, float] = {}
_pending_replies = 0
_recent_messages_by_group: dict[int, deque[dict[str, Any]]] = {}
_context_summaries_by_group: dict[int, deque[context_store.ContextSummary]] = {}
_context_observation_sequence = 0
_processed_event_keys: deque[str] = deque(maxlen=500)
_processed_event_key_set: set[str] = set()
# One owner per actual direct request, including compatibility callers outside
# the queue worker. Values distinguish overlapping requests in the same group.
_direct_reply_inflight_groups: dict[int, set[str]] = {}
_reply_queue_by_group: dict[Any, deque[dict[str, Any]]] = {}
_reply_locks_by_group: dict[int, asyncio.Lock] = {}
_send_locks_by_group: dict[int, asyncio.Lock] = {}
_last_reply_at_by_group: dict[int, float] = {}
_reply_workers_by_group: dict[int, asyncio.Task] = {}
_recent_outbound_by_group: dict[int, deque[dict[str, Any]]] = {}
_outbound_inflight_by_group: dict[int, set[str]] = {}
_stat_read_work = blocking_work.BoundedWork(capacity=1)
_runtime_started_at = time.time()
_last_runtime_summary_at = _runtime_started_at
_runtime_counters: dict[str, int] = {}
_naturalness_guard_state: dict[str, str] = {
    "last_reason": "accepted",
    "last_action": "accept",
}
_direct_provider_attempts_remaining: ContextVar[int | None] = ContextVar(
    "direct_provider_attempts_remaining",
    default=None,
)
_outbound_dedupe_scope: ContextVar[str] = ContextVar(
    "outbound_dedupe_scope",
    default="",
)
_interaction_started_at: dict[str, float] = {}
_interaction_order: deque[str] = deque(maxlen=max(1, PERF_OBS_MAX_INTERACTIONS))
_ocr_result_cache: dict[str, tuple[float, media.MediaRecognition]] = {}
_ocr_content_result_cache: dict[str, tuple[float, media.MediaRecognition]] = {}
_ocr_inflight: dict[tuple[str, str], asyncio.Task] = {}
_ocr_content_inflight: dict[tuple[str, str], asyncio.Task] = {}
_ocr_context_tasks: set[asyncio.Task] = set()
_ocr_direct_tasks: set[asyncio.Task] = set()
_ocr_context_tasks_by_group: dict[int, set[asyncio.Task]] = {}
_ocr_direct_tasks_by_group: dict[int, set[asyncio.Task]] = {}
_ocr_scheduler_runtime: ocr_scheduling.OCRScheduler | None = None
_context_compaction_pending_by_group: dict[int, deque[list[dict[str, Any]]]] = {}
_context_compaction_tasks_by_group: dict[int, asyncio.Task] = {}
WEB_SEARCH_RUNTIME = search_v2_runtime.SearchRuntime(
    config=WEB_SEARCH_CONFIG,
    v2_stack=WEB_SEARCH_V2_STACK,
    observer=lambda stat, fields: _observe_search_runtime(stat, fields),
)


def log(obj: Any) -> None:
    logging_utils.log(runtime_stats.sanitize_passive_identifiers(obj), log_file=LOG_FILE)


def observe_prometheus_stat(stat: str, fields: dict[str, Any]) -> None:
    try:
        metrics.observe_runtime_stat(stat, fields)
    except Exception as exc:
        log({"type": "metrics_observe_error", "stat": str(stat or "unknown")[:80], "error": type(exc).__name__})


def observe_prometheus_counter(name: str, amount: int = 1) -> None:
    try:
        metrics.observe_runtime_counter(name, amount)
    except Exception as exc:
        log({"type": "metrics_counter_error", "counter": str(name or "unknown")[:80], "error": type(exc).__name__})


def runtime_stat(stat: str, **fields: Any) -> None:
    observe_prometheus_stat(stat, fields)
    if not RUNTIME_STATS_ENABLED:
        return
    if os.getenv("PYTEST_CURRENT_TEST") and RUNTIME_STATS_FILE == LOG_DIR / "runtime_stats.jsonl":
        return
    event = runtime_stats.sanitize_stat_fields(stat, fields)
    event.setdefault("uptime_s", max(0, int(time.time() - _runtime_started_at)))
    RUNTIME_STATS_FILE.parent.mkdir(parents=True, exist_ok=True)
    logging_utils.log(event, log_file=RUNTIME_STATS_FILE)


def increment_runtime_counter(name: str, amount: int = 1) -> None:
    _runtime_counters[name] = int(_runtime_counters.get(name, 0)) + int(amount)
    observe_prometheus_counter(name, amount)


model_usage.configure(
    LOG_DIR / "model_usage.sqlite3" if runtime_stats.enabled_from_env(os.getenv("MODEL_USAGE_ENABLED", "true")) else None,
    observer=lambda stat, fields: runtime_stat(stat, **fields)
    if runtime_stats.enabled_from_env(os.getenv("MODEL_USAGE_ENABLED", "true")) else None,
)


def runtime_user_hash(user_id: Any) -> str:
    if user_id in (None, ""):
        return ""
    return runtime_stats.safe_user_hash(user_id, salt=RUNTIME_STATS_USER_HASH_SALT)


def maybe_log_runtime_summary(now: float | None = None) -> None:
    global _last_runtime_summary_at
    current = time.time() if now is None else now
    if current - _last_runtime_summary_at < RUNTIME_STATS_SUMMARY_INTERVAL_SECONDS:
        return
    summary = runtime_stats.runtime_summary(_runtime_counters, started_at=_runtime_started_at, now=current)
    runtime_stat("runtime_summary", **summary)
    _last_runtime_summary_at = current


def runtime_event_record(event: dict[str, Any]) -> dict[str, Any]:
    return runtime_stats.safe_event_record(
        event,
        message_to_text_fn=message_to_text,
        is_allowed_group_fn=is_allowed_group,
        is_at_me_fn=is_at_me,
        is_reply_to_me_fn=is_reply_to_me,
        user_hash_salt=RUNTIME_STATS_USER_HASH_SALT,
    )


def runtime_now() -> float:
    return time.monotonic()


def runtime_elapsed_ms(start: float | None) -> int:
    if start is None:
        return 0
    return runtime_stats.duration_ms(start)


def runtime_perf_enabled() -> bool:
    return bool(RUNTIME_STATS_ENABLED and PERF_OBS_ENABLED and PERF_OBS_SAMPLE_RATE > 0)


def emit_perf_stat(stat: str, **fields: Any) -> None:
    enriched = dict(fields)
    if "duration_ms" in enriched and "duration_bucket" not in enriched:
        enriched["duration_bucket"] = runtime_stats.duration_bucket(enriched.get("duration_ms") or 0)
    if "queue_wait_ms" in enriched and "queue_wait_bucket" not in enriched:
        enriched["queue_wait_bucket"] = runtime_stats.duration_bucket(enriched.get("queue_wait_ms") or 0)
    if "e2e_ms" in enriched and "e2e_bucket" not in enriched:
        enriched["e2e_bucket"] = runtime_stats.duration_bucket(enriched.get("e2e_ms") or 0)
    if "output_len" in enriched and "output_len_bucket" not in enriched:
        enriched["output_len_bucket"] = runtime_stats.length_bucket(enriched.get("output_len") or 0)
    if "result_len" in enriched and "result_len_bucket" not in enriched:
        enriched["result_len_bucket"] = runtime_stats.length_bucket(enriched.get("result_len") or 0)
    if not runtime_perf_enabled():
        observe_prometheus_stat(stat, enriched)
        return
    runtime_stat(stat, **enriched)


def _observe_search_runtime(stat: str, fields: dict[str, object]) -> None:
    """Content-safe facade observer; failures never affect search execution."""
    try:
        safe = dict(fields) if isinstance(fields, dict) else {}
        if stat == "web_search_stage":
            attempts = safe.get("attempt_count", 0)
            safe["attempt_count_bucket"] = runtime_stats.search_attempt_bucket(attempts)
        elif stat == "web_search_orchestration":
            attempts = safe.get("basic_credit_equivalent_attempts", 0)
            safe["basic_credit_equivalent_bucket"] = runtime_stats.search_attempt_bucket(attempts)
        if stat == "web_search_result":
            sanitized = runtime_stats.sanitize_stat_fields(stat, safe)
            log({
                "type": "web_search_result",
                **{
                    key: value
                    for key, value in sanitized.items()
                    if key not in {"type", "stat", "group_id"}
                },
            })
        emit_perf_stat(stat, **safe)
    except Exception:
        return


def runtime_interaction_id(event: dict[str, Any]) -> str:
    return runtime_stats.safe_interaction_hash(
        [
            event.get("group_id"),
            event.get("user_id"),
            event.get("message_id") or event.get("id") or event.get("message_seq") or event.get("real_id"),
            event.get("time"),
            event.get("post_type"),
            event.get("message_type"),
        ],
        salt=RUNTIME_STATS_USER_HASH_SALT,
    )


def remember_interaction_start(interaction_id: str, started_at: float) -> None:
    if not interaction_id:
        return
    _interaction_started_at[interaction_id] = started_at
    _interaction_order.append(interaction_id)
    while len(_interaction_started_at) > PERF_OBS_MAX_INTERACTIONS and _interaction_order:
        _interaction_started_at.pop(_interaction_order.popleft(), None)
    cutoff = runtime_now() - PERF_OBS_INTERACTION_TTL_SECONDS
    expired = [key for key, ts in _interaction_started_at.items() if ts < cutoff]
    for key in expired:
        _interaction_started_at.pop(key, None)


def interaction_e2e_ms(interaction_id: str | None, fallback_start: float | None = None) -> int:
    if interaction_id and interaction_id in _interaction_started_at:
        return runtime_elapsed_ms(_interaction_started_at.get(interaction_id))
    return runtime_elapsed_ms(fallback_start)


def runtime_route_decision(route: str, **fields: Any) -> None:
    emit_perf_stat("route_decision", route=runtime_stats.normalize_label(route), **fields)
    if fields.get("reason") != "not_group_message":
        trace_reply_event(fields, "route", route=route, **fields)


def trace_reply_event(event: dict[str, Any], stage: str, **data: Any) -> None:
    """Explicit local contentful trace; never routed to passive stats/journal."""
    if not REPLY_TRACE_STORE.config.enabled:
        return
    try:
        group_id = int(event.get("group_id") or 0)
        if not group_access_enabled(group_id):
            return
        if event.get("_reply_trace_epoch", _reply_trace_epochs.get(group_id, 0)) != _reply_trace_epochs.get(group_id, 0):
            return  # A recall invalidates in-flight context copies as well.
        ident = str(event.get("interaction_id") or runtime_interaction_id(event))
        REPLY_TRACE_STORE.write(group_id, ident, stage, data)
    except Exception:
        REPLY_TRACE_STORE.errors += 1


def message_id_from_event(event: dict[str, Any]) -> str:
    for key in ("message_id", "id", "msg_id", "message_seq", "real_id"):
        if event.get(key) not in (None, ""):
            return str(event.get(key))
    return ""


def reply_message_for_event(event: dict[str, Any], message: str) -> str:
    return outbound.reply_to_message(message, message_id_from_event(event))


def name_triggers_for_group(group_id: int | None) -> list[str]:
    base_triggers = NAME_TRIGGERS if NAME_TRIGGERS is not _INITIAL_NAME_TRIGGERS else PROACTIVE_NAME_TRIGGERS
    group_map = (
        NAME_TRIGGERS_BY_GROUP
        if NAME_TRIGGERS_BY_GROUP is not _INITIAL_NAME_TRIGGERS_BY_GROUP
        else PROACTIVE_NAME_TRIGGERS_BY_GROUP
    )
    return matching.normalize_name_triggers([
        *base_triggers,
        *group_map.get(group_id, ()),
    ])


def is_name_mention(event: dict[str, Any]) -> bool:
    text = onebot.message_to_text(event.get("message"), bot_qq=bot_id_for_event(event), include_at=False, include_rich=False)
    return bool(matching.first_name_trigger(text, name_triggers_for_group(group_id_from_event(event))))


def message_identity_from_event(event: dict[str, Any]) -> dict[str, str]:
    identity: dict[str, str] = {}
    for key in ("message_id", "id", "msg_id", "message_seq", "real_id"):
        if event.get(key) not in (None, ""):
            identity[key] = str(event.get(key))
    return identity


def observe_chat_archive_status(status: object) -> None:
    if status == "stored":
        increment_runtime_counter("chat_archive_stored")
    elif status in {"error", "invalid"}:
        increment_runtime_counter("chat_archive_errors")
        log({"type": "chat_archive_error", "reason": "archive_unavailable"})


_history_index_tasks: dict[int, asyncio.Task] = {}
_history_index_dirty: set[int] = set()


def schedule_history_index(group_id: object) -> None:
    """Keep retrieval warm without delaying the reply or calling a model."""
    if (type(group_id) is not int or group_id <= 0 or not CHAT_ARCHIVE_CONFIG.enabled
            or "jsonl" not in CHAT_ARCHIVE_CONFIG.formats):
        return
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        return  # Offline/tests are also covered by sync-on-query.
    _history_index_dirty.add(group_id)
    if group_id in _history_index_tasks:
        return
    config = CHAT_ARCHIVE_CONFIG
    async def update():
        try:
            while group_id in _history_index_dirty:
                _history_index_dirty.discard(group_id)
                result = await asyncio.to_thread(history_query.HistoryIndex(config, group_id).update)
                if result["status"] == "partial":
                    increment_runtime_counter("history_index_partial")
        except asyncio.CancelledError:
            raise
        except Exception:
            increment_runtime_counter("history_index_errors")
        finally:
            _history_index_tasks.pop(group_id, None)
    _history_index_tasks[group_id] = loop.create_task(update())


def archive_inbound_event(event: object) -> str:
    detail_errors_before = getattr(CHAT_ARCHIVE_SERVICE, "detail_errors", 0)
    try:
        status = CHAT_ARCHIVE_SERVICE.archive_inbound(event, bot_id=bot_id_for_event(event))
    except Exception:
        status = "error"
    observe_chat_archive_status(status)
    detail_errors = getattr(CHAT_ARCHIVE_SERVICE, "detail_errors", 0)-detail_errors_before
    if detail_errors:
        increment_runtime_counter("chat_archive_detail_errors", detail_errors)
    if status == "stored" and type(event) is dict:
        schedule_history_index(event.get("group_id"))
    return status


def archive_outbound_message(group_id: object, message: object, response: object) -> str:
    detail_errors_before = getattr(CHAT_ARCHIVE_SERVICE, "detail_errors", 0)
    try:
        transcript = voice_output.ARCHIVE_TRANSCRIPT.get()
        options = {"synthesis_text": transcript[1]} if transcript and transcript[0] == group_id else {}
        draw = draw_command.ARCHIVE_REQUEST.get()
        if draw and draw.group_id == group_id and draw_request_available(draw):
            options["image_prompt"] = draw.image_prompt
        status = CHAT_ARCHIVE_SERVICE.archive_outbound(group_id, bot_id_for_group(group_id), message, response, **options)
    except Exception:
        status = "error"
    observe_chat_archive_status(status)
    detail_errors = getattr(CHAT_ARCHIVE_SERVICE, "detail_errors", 0)-detail_errors_before
    if detail_errors:
        increment_runtime_counter("chat_archive_detail_errors", detail_errors)
    if status == "stored":
        schedule_history_index(group_id)
    return status


def bot_id_for_group(group_id: object) -> str:
    if telegram_adapter.is_telegram_group(group_id):
        return TELEGRAM_RUNTIME.bot_id or telegram_adapter.bot_id_from_token(TELEGRAM_BOT_TOKEN)
    return BOT_QQ


def bot_id_for_event(event: dict[str, Any]) -> str:
    return str(event.get("self_id") or bot_id_for_group(event.get("group_id")) or "")


def message_to_text(message: Any, include_at: bool = True, *, bot_qq=None) -> str:
    """兼容 OneBot 的 string 和 message segment array。"""
    return onebot.message_to_text(
        message,
        include_at=include_at,
        bot_qq=BOT_QQ if bot_qq is None else bot_qq,
    )


def _sender_name(event: dict[str, Any]) -> str:
    return onebot.sender_name(event)


def matches_event_text(event, text):
    return any(text == message_to_text(event.get('message'), bot_qq=identity) for identity in
               dict.fromkeys((bot_id_for_event(event), bot_id_for_group(event.get('group_id')))))


def group_id_from_event(event: dict[str, Any], default: int | None = TARGET_GROUP_ID) -> int | None:
    return onebot.group_id_from_event(event, default=default)


def required_group_id_from_event(event: dict[str, Any]) -> int | None:
    return onebot.group_id_from_event(event, default=None)


def group_access_enabled(group_id: object) -> bool:
    """Uniform capability access; the registry records data owners, not permissions."""
    if telegram_adapter.is_telegram_group(group_id):
        if not (TELEGRAM_RUNTIME.enabled or TELEGRAM_ENABLED):
            return False
        if telegram_adapter.is_telegram_private(group_id):
            return TELEGRAM_PRIVATE_ENABLED and TELEGRAM_RUNTIME.private_enabled
        return not TELEGRAM_ALLOWED_GROUP_IDS or group_id in TELEGRAM_ALLOWED_GROUP_IDS
    return type(group_id) is int and 0 < group_id < group_registration.MAX_GROUP_ID


def bot_admin(event: dict[str, Any]) -> bool:
    admins = TELEGRAM_ADMIN_IDS if telegram_adapter.is_telegram_group(event.get("group_id")) else BOT_ADMIN_IDS
    return group_moderation.account(event.get("user_id")) in admins


def sender_access_permitted(event: dict[str, Any]) -> bool:
    if bot_admin(event):
        return True
    gid, uid = event.get("group_id"), event.get("user_id")
    return (not GROUP_MODERATION.blocked(gid, uid)
            and event.get("_user_access_revision", GROUP_MODERATION.revision(gid, uid))
            == GROUP_MODERATION.revision(gid, uid))


def is_allowed_group(event: dict[str, Any]) -> bool:
    return (event.get("message_type") == "group" and group_access_enabled(event.get("group_id"))
            and sender_access_permitted(event))


async def initialize_discovered_group(event: dict[str, Any]) -> None:
    """Discover authenticated groups; all-group memory needs no per-group enrollment."""
    if event.get("post_type") != "message" or not is_allowed_group(event):
        return
    gid = event["group_id"]
    async with _admin_group_registration_lock:
        if gid in ALLOWED_GROUP_IDS:
            return
        try:
            await asyncio.to_thread(
                group_registration.register_group,
                gid,
                group_config_dir=GROUP_CONFIG_DIR,
                group_list_file=GROUP_LIST_FILE,
            )
        except (group_registration.GroupRegistrationError, OSError):
            # Group-local fallback text keeps replies independent of disk writes.
            log({"type": "group_auto_registration", "status": "defaults_unavailable"})
        ALLOWED_GROUP_IDS.add(gid)


def ocr_context_enabled_for_group(group_id: int | None) -> bool:
    return type(group_id) is int and group_id > 0


def persona_file_for_group(group_id: int) -> Path:
    return group_files.persona_file_for_group(
        group_id,
        group_config_dir=GROUP_CONFIG_DIR,
        target_group_id=TARGET_GROUP_ID,
        persona_file=PERSONA_FILE,
        default_persona_file=DEFAULT_PERSONA_FILE,
        default_group_config_dir=DEFAULT_GROUP_CONFIG_DIR,
    )


def knowledge_file_for_group(group_id: int) -> Path:
    return group_files.knowledge_file_for_group(group_id, group_config_dir=GROUP_CONFIG_DIR)


def knowledge_for_prompt(group_id: int | None) -> str:
    return group_files.knowledge_for_prompt(
        group_id,
        target_group_id=TARGET_GROUP_ID,
        knowledge_max_chars=KNOWLEDGE_MAX_CHARS,
        knowledge_file_for_group_fn=knowledge_file_for_group,
        load_text_file_fn=load_text_file,
    )


def persona_file_for_prompt(group_id: int) -> Path:
    return group_files.persona_file_for_prompt(
        group_id,
        target_group_id=TARGET_GROUP_ID,
        persona_file=PERSONA_FILE,
        default_persona_file=DEFAULT_PERSONA_FILE,
        persona_file_for_group_fn=persona_file_for_group,
    )


def group_prompt_for_prompt(group_id: int) -> str:
    return group_files.group_prompt_for_prompt(
        group_id,
        persona_file_for_prompt_fn=persona_file_for_prompt,
        load_text_file_fn=load_text_file,
    )


def base_persona_for_prompt() -> str:
    return group_files.base_persona_for_prompt(
        base_persona_file=BASE_PERSONA_FILE,
        load_text_file_fn=load_text_file,
    )


def persona_bundle_for_prompt(group_id: int | None = None) -> str:
    return group_files.persona_bundle_for_prompt(
        group_id,
        base_persona_for_prompt_fn=base_persona_for_prompt,
        group_prompt_for_prompt_fn=group_prompt_for_prompt,
    )


def strip_normal_chat_search_guidance(text: str) -> str:
    """过滤人设/知识库里的旧搜索指令；搜索能力由核心 prompt policy 统一引导。"""
    return group_files.strip_normal_chat_search_guidance(text)


def normal_chat_persona_bundle_for_prompt(group_id: int | None = None) -> str:
    return group_files.normal_chat_persona_bundle_for_prompt(
        group_id,
        persona_bundle_for_prompt_fn=persona_bundle_for_prompt,
    )


def normal_chat_knowledge_for_prompt(group_id: int | None = None) -> str:
    return group_files.normal_chat_knowledge_for_prompt()



def recent_messages_for_group(group_id: int) -> deque[dict[str, Any]]:
    return context_store.recent_messages_for_group(group_id, _recent_messages_by_group)


def context_summaries_for_group(group_id: int) -> deque[context_store.ContextSummary]:
    return context_store.context_summaries_for_group(
        group_id,
        _context_summaries_by_group,
        maxlen=CONTEXT_SUMMARY_MAX,
    )


def reply_lock_for_group(group_id: int) -> asyncio.Lock:
    if group_id not in _reply_locks_by_group:
        _reply_locks_by_group[group_id] = asyncio.Lock()
    return _reply_locks_by_group[group_id]


def send_lock_for_group(group_id: int) -> asyncio.Lock:
    if group_id not in _send_locks_by_group:
        _send_locks_by_group[group_id] = asyncio.Lock()
    return _send_locks_by_group[group_id]


def enqueue_reply_intent(group_id: int, intent: dict[str, Any]) -> dict[str, Any]:
    now = runtime_now()
    intent.setdefault("_perf_enqueued_at", now)
    intent.setdefault("_perf_kind", intent.get("kind") or "unknown")
    event = intent.get("event") if isinstance(intent.get("event"), dict) else {}
    if event.get("_atmosphere_entry"):
        intent["_atmosphere_entry"] = event["_atmosphere_entry"]
        if event["_atmosphere_entry"] == "ambient":
            intent["_speech_opportunity"] = True
            intent["trigger"] = "atmosphere"
    if direct_reply_actions_active(event) and str(intent.get("kind") or "direct") == "direct":
        intent["_reply_action_targets"] = reply_action_targets_for_event(event, str(intent.get("user_text") or ""))
        intent["_reply_context_snapshot"] = reply_actions.ContextSnapshot.capture(
            intent["_reply_action_targets"], list(recent_messages_for_group(group_id)), format_context_summaries(group_id))
    if event:
        interaction_id = intent.setdefault("_perf_interaction_id", runtime_interaction_id(event))
        intent.setdefault("_perf_event_received_at", _interaction_started_at.get(interaction_id, now))
    else:
        interaction_id = str(intent.get("_perf_interaction_id") or "")
    previous = _reply_queue_by_group.get((group_id, "direct"))
    previous_event = dict(previous[-1].get("event") or {}) if previous else {}
    queued = reply_queue.enqueue(
        group_id,
        intent,
        queues=_reply_queue_by_group,
        max_pending_replies=MAX_PENDING_REPLIES,
        max_pending_direct_replies=MAX_PENDING_DIRECT_REPLIES,
        direct_coalesce_window_ms=DIRECT_COALESCE_WINDOW_MS,
        now=now,
    )
    trace_reply_event(event, "queue", result=queued, queue_size=reply_queue_size(group_id))
    if queued.get("coalesced") and previous_event:
        trace_reply_event(previous_event, "completed", status="coalesced", merged_into=interaction_id)
    elif not queued.get("queued"):
        trace_reply_event(event, "completed", status="queue_rejected", reason=queued.get("reason"))
    log({
        "type": "reply_coalesced" if queued.get("coalesced") else ("reply_queued" if queued.get("queued") else "reply_queue_rejected"),
        "group_id": group_id,
        "kind": queued.get("kind") or intent.get("kind"),
        "queued": queued.get("queued"),
        "coalesced": bool(queued.get("coalesced")),
        "queue_size": queued.get("queue_size"),
        "queue_limit": queued.get("queue_limit"),
        "reason": queued.get("reason"),
        "merged_count": queued.get("merged_count"),
        "coalesced_count": queued.get("coalesced_count"),
        "coalesce_window_ms": queued.get("coalesce_window_ms"),
    })
    if queued.get("coalesced"):
        increment_runtime_counter("direct_coalesced")
    else:
        increment_runtime_counter("reply_enqueued" if queued.get("queued") else "queue_full")
    emit_perf_stat(
        "queue_event",
        group_id=group_id,
        interaction_id=interaction_id,
        kind=queued.get("kind") or intent.get("kind"),
        queued=bool(queued.get("queued")),
        coalesced=bool(queued.get("coalesced")),
        queue_size=queued.get("queue_size"),
        queue_limit=queued.get("queue_limit"),
        reason=queued.get("reason") or "",
        status=queued.get("status") or ("coalesced" if queued.get("coalesced") else ("queued" if queued.get("queued") else "rejected")),
        merged_count=queued.get("merged_count") or 0,
        coalesced_count=queued.get("coalesced_count") or (1 if queued.get("queued") else 0),
        coalesce_window_ms=queued.get("coalesce_window_ms") or DIRECT_COALESCE_WINDOW_MS,
        event_to_enqueue_ms=runtime_elapsed_ms(intent.get("_perf_event_received_at")),
        direct_queue_size=reply_queue_size_by_kind(group_id, "direct"),
        worker_running=not reply_worker_idle(group_id),
    )
    return queued


def dequeue_reply_intent(group_id: int) -> dict[str, Any] | None:
    return reply_queue.dequeue(
        group_id,
        queues=_reply_queue_by_group,
        max_pending_replies=MAX_PENDING_REPLIES,
        max_pending_direct_replies=MAX_PENDING_DIRECT_REPLIES,
    )


def reply_queue_size_by_kind(group_id: int, kind: str = "direct") -> int:
    return reply_queue.size_by_kind(
        group_id,
        kind,
        queues=_reply_queue_by_group,
        max_pending_replies=MAX_PENDING_REPLIES,
        max_pending_direct_replies=MAX_PENDING_DIRECT_REPLIES,
    )


def reply_queue_size(group_id: int) -> int:
    return reply_queue.size(
        group_id,
        queues=_reply_queue_by_group,
        max_pending_replies=MAX_PENDING_REPLIES,
        max_pending_direct_replies=MAX_PENDING_DIRECT_REPLIES,
    )


def load_text_file(path: Path, fallback: str) -> str:
    def on_error(exc: Exception, error_path: Path) -> None:
        log({"type": "profile_file_error", "path": str(error_path), "error": type(exc).__name__})

    return group_files.load_text_file(path, fallback, on_error=on_error)


def reply_segments(event: dict[str, Any]) -> list[dict[str, Any]]:
    return onebot.reply_segments(event)


def reply_segment_sender_qq(data: dict[str, Any]) -> str:
    return onebot.reply_segment_sender_qq(data)


def reply_segment_message_id(data: dict[str, Any]) -> str:
    return onebot.reply_segment_message_id(data)


def recent_message_by_id(group_id: int | None, message_id: str) -> dict[str, Any] | None:
    if group_id is None or not message_id:
        return None
    for item in reversed(recent_messages_for_group(group_id)):
        ids = [item.get("message_id"), item.get("id"), item.get("message_seq"), item.get("real_id")]
        if any(str(x) == str(message_id) for x in ids if x not in (None, "")):
            return item
    return None


def is_reply_to_me(event: dict[str, Any]) -> bool:
    return onebot.is_reply_to_me(event, bot_qq=bot_id_for_event(event))


def should_trigger_direct_reply(event: dict[str, Any]) -> bool:
    return is_at_me(event) or is_reply_to_me(event) or is_name_mention(event)


_quote_group = ContextVar('quote_group', default=None)


def quote_fetcher_for_group(group_id):
    async def fetch(message_id):
        if str(message_id) in _recent_recalls.get(group_id, ()):
            return {'status': 'failed', 'retcode': 1}
        token = _quote_group.set(group_id)
        try:
            result = await fetch_quoted_message(message_id)
            if str(message_id) in _recent_recalls.get(group_id, ()):
                return {'status': 'failed', 'retcode': 1}
            return result
        finally:
            _quote_group.reset(token)
    return fetch


async def fetch_quoted_message(message_id: str) -> dict[str, Any]:
    group_id = _quote_group.get()
    if group_id is None or telegram_adapter.is_telegram_group(group_id):
        cached = TELEGRAM_RUNTIME.get_cached_message(message_id, group_id)
        if cached:
            return {"status": "ok", "retcode": 0, "data": cached}
        if group_id is not None:
            return {"status": "failed", "retcode": 1}
    if ONEBOT_REVERSE_WS_ENABLED:
        return await ONEBOT_REVERSE_WS.call("get_msg", {"message_id": message_id}, timeout=3)
    headers = {"Authorization": f"Bearer {ONEBOT_ACCESS_TOKEN}"} if ONEBOT_ACCESS_TOKEN else {}
    async with httpx.AsyncClient(timeout=3, trust_env=False) as client:
        response = await client.post(
            f"{ONEBOT_HTTP_URL.rstrip('/')}/get_msg",
            json={"message_id": message_id}, headers=headers,
        )
        response.raise_for_status()
        return response.json()


async def resolve_onebot_image(file_id: str) -> object:
    if ONEBOT_REVERSE_WS_ENABLED:
        return await ONEBOT_REVERSE_WS.call("get_image", {"file": file_id}, timeout=3)
    headers = {"Authorization": f"Bearer {ONEBOT_ACCESS_TOKEN}"} if ONEBOT_ACCESS_TOKEN else {}
    async with httpx.AsyncClient(timeout=3, trust_env=False) as client:
        response = await client.post(
            f"{ONEBOT_HTTP_URL.rstrip('/')}/get_image",
            json={"file": file_id}, headers=headers,
        )
        response.raise_for_status()
        return response.json()


async def fetch_group_image(ref, *, max_bytes=None):
    limits = dict(timeout=OCR_DOWNLOAD_TIMEOUT, max_bytes=min(OCR_MAX_BYTES_PER_IMAGE, max_bytes) if max_bytes else OCR_MAX_BYTES_PER_IMAGE,
                  allowed_content_types=OCR_ALLOWED_CONTENT_TYPES)
    if str(getattr(ref, 'file_id', '')).startswith('tgfile:'):
        if not (TELEGRAM_RUNTIME.enabled or TELEGRAM_ENABLED):
            return media_fetch._failure(ref, 'not_configured')
        return await TELEGRAM_RUNTIME.fetch_media(ref, **limits)
    return await image_recovery.fetch_image_with_recovery(ref, resolve=resolve_onebot_image,
        onebot_http_url=ONEBOT_HTTP_URL, access_token=ONEBOT_ACCESS_TOKEN, **limits)


async def resolve_group_file_url(group_id: int, file_id: str, busid: int | None = None, timeout: float = 5.0) -> object:
    if telegram_adapter.is_telegram_group(group_id):
        return await TELEGRAM_RUNTIME.resolve_file_base64(file_id, timeout=timeout)
    if str(file_id).startswith("tgfile:"):
        raise ValueError("invalid_file_id")
    params = {"group_id": group_id, "file_id": file_id}
    if busid is not None:
        params["busid"] = busid
    timeout = max(1.0, min(10.0, timeout))
    if ONEBOT_REVERSE_WS_ENABLED:
        return await ONEBOT_REVERSE_WS.call("get_group_file_url", params, timeout=timeout)
    headers = {"Authorization": f"Bearer {ONEBOT_ACCESS_TOKEN}"} if ONEBOT_ACCESS_TOKEN else {}
    async with httpx.AsyncClient(timeout=timeout, trust_env=False) as client:
        response = await client.post(f"{ONEBOT_HTTP_URL.rstrip('/')}/get_group_file_url", json=params, headers=headers)
        response.raise_for_status()
        return response.json()


async def fetch_forward_message(message_id: str, timeout: float) -> dict[str, Any]:
    """Read only the forwarding handle selected from received shared messages."""
    if ONEBOT_REVERSE_WS_ENABLED:
        return await ONEBOT_REVERSE_WS.call("get_forward_msg", {"message_id": message_id}, timeout=timeout)
    headers = {"Authorization": f"Bearer {ONEBOT_ACCESS_TOKEN}"} if ONEBOT_ACCESS_TOKEN else {}
    async with httpx.AsyncClient(timeout=timeout, trust_env=False) as client:
        response = await client.post(f"{ONEBOT_HTTP_URL.rstrip('/')}/get_forward_msg",
                                     json={"message_id": message_id}, headers=headers)
        response.raise_for_status()
        return response.json()


def reply_context_from_event(event: dict[str, Any]) -> str:
    return reply_context_data_from_event(event)[0]


def reply_context_data_from_event(event: dict[str, Any], accounts=None) -> tuple[str, tuple[transcript_prompt.TranscriptQuote, ...]]:
    """Keep legacy excerpts; transcript callers also receive quote provenance."""
    contexts: list[str] = []
    quotes: list[transcript_prompt.TranscriptQuote] = []
    reply_to_bot = is_reply_to_me(event)
    group_id = group_id_from_event(event)
    sources = reply_context_messages(event) if accounts is not None else None
    for seg in reply_segments(event):
        data = seg.get("data") or {}
        text = str(data.get("text") or data.get("message") or data.get("content") or "").strip()
        mid = reply_segment_message_id(data)
        qq = reply_segment_sender_qq(data)
        prefix = "正在回复机器人上一条发言" if reply_to_bot and qq == bot_id_for_event(event) else "引用消息"
        if sources is not None:
            cached = next((item for item in reversed(sources) if mid and reply_actions.message_id(item) == mid), None)
        else:
            cached = recent_message_by_id(group_id, mid) if mid else None
        if not text and mid:
            if cached:
                speaker = str(cached.get("name") or cached.get("user_id") or "引用对象")
                text = f"{speaker}：{cached.get('text') or ''}".strip()
        if text:
            contexts.append(f"{prefix}：{text_utils.clip_context_text(text, 12000)}")
        elif mid:
            contexts.append(f"{prefix}（原文暂不可用；只根据可见上下文回答，不编造引用；确实影响理解时简短询问所指内容）")
        else:
            contexts.append(f"{prefix}（原文暂不可用；不编造引用，必要时澄清所指内容）")
        if accounts is not None:
            author = qq or (str(cached.get("user_id") or "") if cached else "")
            quotes.append(transcript_prompt.TranscriptQuote(
                mid, accounts.label(author) if author else "", text,
                str(data.get("name") or (cached.get("name") if cached else "") or ""),
                "- " + contexts[-1], prefix))
    if reply_to_bot:
        contexts.append("用户这条消息是在接机器人上一条回答，视作连续对话，请优先参考上面的被回复内容理解语气和指代。")
    return ("\n".join(f"- {x}" for x in contexts) if contexts else "（当前消息没有引用/回复上下文）", tuple(quotes))


def context_retention_limit() -> int:
    return context_runtime.context_retention_limit(_rt)

def _sync_legacy_recent_messages(group_id: int | None = None) -> None:
    return context_runtime._sync_legacy_recent_messages(_rt, group_id)

async def save_context_cache_async() -> None:
    return await context_runtime.save_context_cache_async(_rt)

def save_context_cache() -> None:
    return context_runtime.save_context_cache(_rt)

def load_context_cache() -> None:
    return context_runtime.load_context_cache(_rt)

def cooldown_key(group_id: Any, user_id: Any) -> str:
    return context_runtime.cooldown_key(_rt, group_id, user_id)

def should_rate_limit(group_id: Any, user_id: Any, now: float | None = None) -> tuple[bool, str]:
    return context_runtime.should_rate_limit(_rt, group_id, user_id, now)

def mark_user_replied(group_id: Any, user_id: Any, now: float | None = None) -> None:
    return context_runtime.mark_user_replied(_rt, group_id, user_id, now)

def should_rate_limit_direct_enqueue(group_id: Any, user_id: Any) -> tuple[bool, str]:
    return context_runtime.should_rate_limit_direct_enqueue(_rt, group_id, user_id)

def should_skip_unclear_mention(user_text: str) -> bool:
    return context_runtime.should_skip_unclear_mention(_rt, user_text)

def apply_punctuation_style(text: str) -> str:
    return context_runtime.apply_punctuation_style(_rt, text)

def normalize_reply_linebreaks(text: str) -> str:
    return context_runtime.normalize_reply_linebreaks(_rt, text)

def finalize_reply_with_limit(text: str, max_chars: int, *, preserve_paragraphs: bool = False) -> str:
    return context_runtime.finalize_reply_with_limit(_rt, text, max_chars, preserve_paragraphs=preserve_paragraphs)

def finalize_reply(text: str) -> str:
    return context_runtime.finalize_reply(_rt, text)

def finalize_direct_reply(text: str) -> str:
    return context_runtime.finalize_direct_reply(_rt, text)

def prepare_reply_text(text: str) -> str:
    return context_runtime.prepare_reply_text(_rt, text)

def review_generated_reply(text: object) -> str:
    return context_runtime.review_generated_reply(_rt, text)

def conversation_turn_signals(text: object, *, is_bot_turn: bool = False) -> conversation_state.TurnSignals:
    return context_runtime.conversation_turn_signals(_rt, text, is_bot_turn=is_bot_turn)

_AMBIGUOUS_FOLLOWUP_RE = context_runtime._AMBIGUOUS_FOLLOWUP_RE

def search_fact_mode_for_result(search_result: object) -> conversation_state.FactMode:
    return context_runtime.search_fact_mode_for_result(_rt, search_result)

def conversation_input_for_event(
    event: dict[str, Any],
    text: str,
    *,
    route: conversation_state.ReplyRoute = conversation_state.ReplyRoute.DIRECT,
    fact_mode: conversation_state.FactMode = conversation_state.FactMode.LOCAL_CONTEXT,
) -> conversation_state.ConversationInput:
    return context_runtime.conversation_input_for_event(_rt, event, text, route=route, fact_mode=fact_mode)

def resolve_conversation_reply(
    event: dict[str, Any],
    text: str,
    *,
    route: conversation_state.ReplyRoute = conversation_state.ReplyRoute.DIRECT,
    fact_mode: conversation_state.FactMode = conversation_state.FactMode.LOCAL_CONTEXT,
) -> conversation_state.ReplyDecision:
    return context_runtime.resolve_conversation_reply(_rt, event, text, route=route, fact_mode=fact_mode)

def current_date_context(now: datetime | None = None) -> str:
    return context_runtime.current_date_context(_rt, now)

def summary_source_line(message: dict[str, Any]) -> str:
    return context_runtime.summary_source_line(_rt, message)

def summarization_prompt(group_id: int, messages: list[dict[str, Any]]) -> str:
    return context_runtime.summarization_prompt(_rt, group_id, messages)

def summarize_context_messages(group_id: int, messages: list[dict[str, Any]]) -> str:
    return context_runtime.summarize_context_messages(_rt, group_id, messages)

def finalize_summary(text: str) -> str:
    return context_runtime.finalize_summary(_rt, text)

def summary_dedupe_key(text: str) -> str:
    return context_runtime.summary_dedupe_key(_rt, text)

def summary_ngrams(text: str, n: int = 3) -> set[str]:
    return context_runtime.summary_ngrams(_rt, text, n)

def is_low_value_summary(text: str) -> bool:
    return context_runtime.is_low_value_summary(_rt, text)

def visible_context_summaries(group_id: int | None, limit: int = 5) -> list[str]:
    return context_runtime.visible_context_summaries(_rt, group_id, limit)

def _apply_context_summary(group_id: int, old_messages: list[dict[str, Any]], summary: str, *, start: float | None = None, async_mode: bool = False, persist_now: bool = True) -> None:
    return context_runtime._apply_context_summary(_rt, group_id, old_messages, summary, start=start, async_mode=async_mode, persist_now=persist_now)

def compact_context_messages(group_id: int, old_messages: list[dict[str, Any]], *, start: float | None = None, async_mode: bool = False) -> None:
    return context_runtime.compact_context_messages(_rt, group_id, old_messages, start=start, async_mode=async_mode)

async def run_context_compaction_worker(group_id: int) -> None:
    return await context_runtime.run_context_compaction_worker(_rt, group_id)

def schedule_context_compaction_worker(group_id: int) -> bool:
    return context_runtime.schedule_context_compaction_worker(_rt, group_id)

def compact_context_if_needed(group_id: int) -> None:
    return context_runtime.compact_context_if_needed(_rt, group_id)

def remember_message_item(group_id: int, item: dict[str, Any], *, persist_now: bool = True) -> None:
    return context_runtime.remember_message_item(_rt, group_id, item, persist_now=persist_now)

def atmosphere_lease(group_id):
    return context_runtime.atmosphere_lease(_rt, group_id)

def atmosphere_snapshot(group_id):
    return context_runtime.atmosphere_snapshot(_rt, group_id)

def reply_opportunity_active(event, intent):
    return context_runtime.reply_opportunity_active(_rt, event, intent)

def atmosphere_dispatch(group_id, event, trigger):
    return context_runtime.atmosphere_dispatch(_rt, group_id, event, trigger)

def atmosphere_threshold(group_id):
    return context_runtime.atmosphere_threshold(_rt, group_id)

def atmosphere_runtime():
    return context_runtime.atmosphere_runtime(_rt)

def remember_bot_reply(group_id: int | None, text: str, self_id: Any = None, *, web_research_status: str = "", public_evidence: object = None) -> None:
    return context_runtime.remember_bot_reply(_rt, group_id, text, self_id, web_research_status=web_research_status, public_evidence=public_evidence)

def remember_bot_pending_reply(group_id: int | None, user_text: str, self_id: Any = None, *, pending_id: str = "") -> None:
    return context_runtime.remember_bot_pending_reply(_rt, group_id, user_text, self_id, pending_id=pending_id)

def drop_last_bot_pending_reply(group_id: int | None, *, pending_id: str = "") -> None:
    return context_runtime.drop_last_bot_pending_reply(_rt, group_id, pending_id=pending_id)

def replace_last_bot_pending_reply(group_id: int | None, text: str, self_id: Any = None, *, web_research_status: str = "", public_evidence: object = None, pending_id: str = "") -> None:
    return context_runtime.replace_last_bot_pending_reply(_rt, group_id, text, self_id, web_research_status=web_research_status, public_evidence=public_evidence, pending_id=pending_id)

def mark_repeated_bot_wording_for_human_message(group_id: int | None, item: dict[str, Any]) -> None:
    return context_runtime.mark_repeated_bot_wording_for_human_message(_rt, group_id, item)

def _memory_private_directory_safe(path: Path) -> bool:
    return context_runtime._memory_private_directory_safe(_rt, path)

def _memory_speaker_secret() -> bytes:
    return context_runtime._memory_speaker_secret(_rt)

def memory_opaque_key(group_id: int, namespace: str, value: object) -> str:
    return context_runtime.memory_opaque_key(_rt, group_id, namespace, value)

def group_notes_for_prompt(group_id: int | None) -> str:
    return context_runtime.group_notes_for_prompt(_rt, group_id)

def direct_memory_tools_enabled(group_id: object) -> bool:
    return context_runtime.direct_memory_tools_enabled(_rt, group_id)

def build_memory_tools_for_group(group_id: int) -> memory_tools.MemoryTools:
    return context_runtime.build_memory_tools_for_group(_rt, group_id)

def remember_message(event: dict[str, Any], text_override: str | None = None, *, text_without_ocr: str | None = None, ocr_text_nonpersistent: bool = False) -> dict[str, Any] | None:
    item = context_runtime.remember_message(_rt, event, text_override, text_without_ocr=text_without_ocr, ocr_text_nonpersistent=ocr_text_nonpersistent)
    if (item and MEME_STICKERS_ENABLED and '_reply_trace_epoch' in event and is_allowed_group(event)
            and not telegram_adapter.is_telegram_private(event.get('group_id'))
            and str(event.get('user_id') or '') not in ('', bot_id_for_event(event))
            and meme_stickers.extract_sticker_refs(event.get('message'), max_refs=1)):
        schedule_meme_learning(event)
    return item


def meme_store(group_id):
    return meme_stickers.MemeStickerStore(GROUP_CONFIG_DIR / str(int(group_id)))


def schedule_meme_learning(event):
    refs = meme_stickers.extract_sticker_refs(event.get('message'))
    group, mid = group_id_from_event(event), message_id_from_event(event)
    if not refs or not mid or len(_meme_inflight_tasks) >= OCR_MAX_PENDING_CONTEXT_TASKS:
        return
    sender = runtime_stats.safe_hash(event.get('user_id'), salt=f'{RUNTIME_STATS_USER_HASH_SALT}:{group}')
    epoch = event.get('_reply_trace_epoch', _reply_trace_epochs.get(group, 0))
    context = meme_stickers.dialogue_context(list(recent_messages_for_group(group)), event.get('user_id'), mid)
    store = meme_store(group)

    def current():
        return _reply_trace_epochs.get(group, 0) == epoch and recent_message_by_id(group, mid) is not None

    async def record_known(digest):
        async with _meme_write_lock:
            if not current():
                return True
            known = await asyncio.to_thread(store.has_known_or_vetoed, digest)
            if known in ('active', 'candidate') and current():
                await asyncio.to_thread(store.record_existing_sighting, digest, sender, mid, time.time())
            return known != 'none'

    async def learn():
        try:
            for ref in refs:
                if not current():
                    return
                fetched = await fetch_group_image(ref, max_bytes=meme_stickers.MAX_STICKER_BYTES)
                identity = await asyncio.to_thread(meme_stickers.validate_sticker_bytes, fetched.content)
                if not identity:
                    continue
                digest, ext = identity
                if await record_known(digest):
                    continue
                async with _meme_curation_semaphore:
                    if await record_known(digest):
                        continue
                    for build in (build_ocr_provider, build_ocr_fallback_provider):
                        if not current():
                            return
                        verdict = await asyncio.to_thread(meme_stickers.evaluate_sticker_candidate, fetched, context, build())
                        if verdict is not None:
                            async with _meme_write_lock:
                                if current():
                                    await asyncio.to_thread(store.admit_evaluated, digest, ext, fetched.content, verdict, sender, mid, time.time())
                            break
        except Exception as error:
            log({'type': 'meme_learning_error', 'error_type': type(error).__name__})

    task = asyncio.create_task(learn())
    _meme_inflight_tasks.add(task)
    task.add_done_callback(_meme_inflight_tasks.discard)

def format_context_summaries(group_id: int | None = None) -> str:
    return context_runtime.format_context_summaries(_rt, group_id)

def format_recent_context(group_id: int | None = None) -> str:
    return context_runtime.format_recent_context(_rt, group_id)


def is_jrrp_command(text: str) -> bool:
    """今日人品：仅当整条文本严格为 jrrp 时触发，聊天句子里的 jrrp 不触发。"""
    return jrrp.is_jrrp_command(text)


def load_jrrp_state() -> dict[str, Any]:
    return jrrp.load_json_dict(
        JRRP_STATE_FILE,
        on_error=lambda exc: log({"type": "jrrp_state_load_error", "error": type(exc).__name__}),
    )


def save_jrrp_state(state: dict[str, Any]) -> None:
    jrrp.save_json_dict(
        JRRP_STATE_FILE,
        state,
        on_error=lambda exc: log({"type": "jrrp_state_save_error", "error": type(exc).__name__}),
    )


def load_jrrp_results() -> dict[str, Any]:
    return jrrp.load_json_dict(
        JRRP_RESULTS_FILE,
        on_error=lambda exc: log({"type": "jrrp_results_load_error", "error": type(exc).__name__}),
    )


def build_jrrp_reply(user_id: Any, nickname: str = "", now: datetime | None = None) -> tuple[str, bool]:
    return jrrp.build_jrrp_reply(
        user_id,
        nickname,
        now,
        load_state_fn=load_jrrp_state,
        save_state_fn=save_jrrp_state,
        load_results_fn=load_jrrp_results,
    )


def is_context_command(text: str) -> bool:
    """用户显式请求查看本群本地上下文缓存。"""
    return command_utils.is_context_command(text)


def is_context_command_bot_output(item: dict[str, Any]) -> bool:
    return commands.is_context_command_bot_output(item, reply_prefix=REPLY_PREFIX)


def build_context_command_reply(group_id: int | None) -> str:
    """生成 /context 命令回复：只展示当前群本地摘要和最近上下文，不调用 LLM。"""
    gid = group_id if group_id is not None else TARGET_GROUP_ID
    return commands.build_context_command_reply(
        summaries=visible_context_summaries(gid, limit=3),
        messages=list(recent_messages_for_group(gid)),
        fallback_messages=list(_recent_messages),
        target_group=gid == TARGET_GROUP_ID,
        max_reply_chars=MAX_REPLY_CHARS,
        reply_prefix=REPLY_PREFIX,
        is_context_command_fn=is_context_command,
    )


def event_dedupe_key(event: dict[str, Any]) -> str:
    return events.event_dedupe_key(event, message_to_text_fn=message_to_text)


def mark_event_seen(event: dict[str, Any]) -> bool:
    return events.mark_event_seen(
        event,
        keys=_processed_event_keys,
        key_set=_processed_event_key_set,
        message_to_text_fn=message_to_text,
    )


def is_at_me(event: dict[str, Any]) -> bool:
    return onebot.is_at_me(event, bot_qq=bot_id_for_event(event))


def prompt_render_diagnostics(kind: str, group_id: int | None, rendered: Any) -> dict[str, Any]:
    sections = []
    truncated_sections = []
    for section in getattr(rendered, "sections", ()):
        item = {
            "key": section.key,
            "source": section.source,
            "priority": section.priority,
            "original_char_count": section.original_char_count,
            "rendered_char_count": section.rendered_char_count,
            "budget_chars": section.budget_chars,
            "truncated": section.truncated,
        }
        sections.append(item)
        if section.truncated:
            truncated_sections.append(section.key)
    if not sections:
        for section in getattr(rendered, "diagnostics", ()):
            item = {
                "key": section.key,
                "source": section.layer,
                "priority": section.precedence,
                "original_char_count": section.original_char_count,
                "rendered_char_count": section.rendered_char_count,
                "budget_chars": None,
                "truncated": section.truncated,
            }
            sections.append(item)
            if section.truncated:
                truncated_sections.append(section.key)
    rendered_text = getattr(rendered, "text", None)
    if rendered_text is None:
        rendered_text = getattr(rendered, "compatibility_text", "")
    profile = runtime_stats.normalize_label(getattr(rendered, "profile", "") or kind)
    return {
        "type": "prompt_rendered",
        "kind": kind,
        "group_id": group_id,
        "char_count": getattr(rendered, "char_count", len(rendered_text)),
        "section_count": len(sections),
        "truncated_sections": truncated_sections,
        "profile": profile,
        "compiler_version": ("conversation_view_v1" if profile.startswith("conversation_view_v1_") else
                             "transcript_v1" if profile.startswith("transcript_v1_") else
                             "social_v2" if profile.startswith("social_v2_") else "compatibility_v1"),
        "total_budget_chars": getattr(rendered, "total_budget_chars", None),
        "total_truncated": bool(getattr(rendered, "total_truncated", False)),
        "sections": sections,
    }


def log_prompt_render(kind: str, group_id: int | None, rendered: Any) -> None:
    diagnostics = prompt_render_diagnostics(kind, group_id, rendered)
    log(diagnostics)
    emit_perf_stat(
        "prompt_rendered",
        kind=kind,
        group_id=group_id,
        char_count=diagnostics.get("char_count", 0),
        section_count=diagnostics.get("section_count", 0),
        truncated_count=len(diagnostics.get("truncated_sections") or []),
        prompt_profile=diagnostics.get("profile") or kind,
        total_budget_chars=diagnostics.get("total_budget_chars") or 0,
        total_truncated=bool(diagnostics.get("total_truncated")),
    )


def speaker_identity_context_for_prompt(
    group_id: int | None,
) -> speaker_identity.SpeakerIdentity | None:
    if (
        SPEAKER_IDENTITY_PROMPT_ENABLED is not True
        or type(group_id) is not int
        or not group_access_enabled(group_id)
    ):
        return None
    return speaker_identity.from_name_triggers(name_triggers_for_group(group_id))


def response_discipline_context_for_prompt(
    event: dict[str, Any],
) -> response_discipline.ResponseDiscipline | None:
    if DIALOGUE_EVIDENCE_PROMPT_ENABLED is not True and DIALOGUE_REALIZATION_PROMPT_ENABLED is not True:
        return None
    if speaker_identity_context_for_prompt(group_id_from_event(event)) is None:
        return None
    return response_discipline.ResponseDiscipline(
        evidence=DIALOGUE_EVIDENCE_PROMPT_ENABLED is True,
        realization=DIALOGUE_REALIZATION_PROMPT_ENABLED is True,
    )


def dialogue_focus_context_for_prompt(
    event: dict[str, Any],
    *, route: dialogue_frame.DialogueRoute,
) -> dialogue_focus.TurnFocus | None:
    if DIALOGUE_FOCUS_PROMPT_ENABLED is not True:
        return None
    group_id = group_id_from_event(event)
    if speaker_identity_context_for_prompt(group_id) is None:
        return None
    frame = event.get("_conversation_frame")
    if type(frame) is not dialogue_frame.ConversationFrame:
        return None
    try:
        frame = replace(frame)
        if (
            frame.current.group_id != group_id or frame.route is not route
            or frame.current.user_id != str(event.get("user_id") or "")
            or frame.current.message_id != str(message_id_from_event(event) or "")
        ):
            return None
        quoted = [reply_segment_message_id(seg.get("data") or {}) for seg in reply_segments(event)]
        return dialogue_focus.project(frame, quoted_message_id=quoted[0] if len(quoted) == 1 else "")
    except (TypeError, ValueError):
        return None


def account_roster_for_event(event: dict[str, Any]) -> speaker_identity.GroupAccounts:
    """Join platform account facts with the same key used by group memory."""
    group_id = group_id_from_event(event, default=None) or 0
    self_id = bot_id_for_event(event)
    if not group_id or event.get("message_type") == "private":
        return speaker_identity.GroupAccounts(0, self_id)
    keyer = None
    if direct_memory_tools_enabled(group_id) or (IMAGE_MEMORY_ENABLED and group_access_enabled(group_id)):
        keyer = memory_opaque_key
    accounts = speaker_identity.GroupAccounts(group_id, self_id, keyer=keyer)
    for item in list(recent_messages_for_group(group_id))[-100:]:
        accounts.observe(item.get("user_id"), str(item.get("name") or ""))
    accounts.observe(event.get("user_id"), _sender_name(event))
    for segment in message_content.segments(event.get("message")):
        data = segment.get("data") or {}
        uid = str(data.get("qq") or "") if type(data) is dict else ""
        if segment.get("type") == "at" and uid.isdecimal() and uid not in accounts.names:
            accounts.observe(uid, str(data.get("name") or data.get("card") or data.get("nickname") or ""))
    for segment in reply_segments(event):
        data = segment.get("data") or {}
        uid = reply_segment_sender_qq(data)
        if uid and uid not in accounts.names:
            accounts.observe(uid, str(data.get("name") or ""))
    return accounts


def mentioned_people_labels(event: dict[str, Any], *, accounts=None) -> list[str]:
    """Resolve only platform mentions using this group's observed account names."""
    accounts = accounts or account_roster_for_event(event)
    return ["@" + accounts.describe(uid) for uid in onebot.mentioned_account_ids(event.get("message"))
            if uid not in {"all", accounts.self_id}]


def direct_reply_actions_active(event: dict[str, Any]) -> bool:
    return bool(DIRECT_REPLY_ACTIONS_ENABLED and DIRECT_ANSWER_AGENT_ENABLED
                and event.get("message_type") != "private" and group_id_from_event(event, default=None))


def speech_opt_out_active(event: dict[str, Any]) -> bool:
    return bool(ATMOSPHERE_SETTINGS.enabled and ATMOSPHERE_SETTINGS.send_enabled
                and conversation_controller_active(event) and direct_reply_actions_active(event))


def speech_group_hash(group_id: int) -> str:
    return runtime_stats.safe_hash(group_id, salt=RUNTIME_STATS_USER_HASH_SALT)


def record_speech_opt_out(group_id: int, kind: str) -> None:
    name = "speech_opt_out_" + kind
    fields = {"group_hash": speech_group_hash(group_id), "count": 1}
    increment_runtime_counter(name)
    runtime_stat(name, **fields)
    log({"type": name, **fields})


def speech_opt_out_blocks(event: dict[str, Any], *, own_until: float | None = None) -> bool:
    if not speech_opt_out_active(event) or is_at_me(event):
        return False
    group_id = group_id_from_event(event)
    if not SPEECH_EXIT_STATE.active(speech_group_hash(group_id), now=time.time(), own_until=own_until):
        return False
    record_speech_opt_out(group_id, "skip")
    return True


def resume_speech_on_at(event: dict[str, Any]) -> None:
    if (speech_opt_out_active(event) and is_at_me(event)
            and str(event.get("user_id") or "") != bot_id_for_event(event)):
        SPEECH_EXIT_STATE.clear(speech_group_hash(group_id_from_event(event)), now=time.time())


def reply_action_targets_for_event(event: dict[str, Any], text: str = "") -> reply_actions.Targets:
    group_id = group_id_from_event(event, default=None)
    return reply_actions.build(event, list(recent_messages_for_group(group_id)), account_roster_for_event(event), current_text=text)


def reply_context_messages(event: dict[str, Any]) -> list[dict]:
    snapshot = event.get("_reply_context_snapshot")
    if snapshot is not None:
        if type(snapshot) is not reply_actions.ContextSnapshot or not snapshot.targets.matches(event):
            raise ValueError("direct_context_changed")
        return list(snapshot.messages)
    return list(recent_messages_for_group(group_id_from_event(event)))


def subagent_active(event: dict[str, Any]) -> bool:
    return bool(SUBAGENT_ENABLED and DIRECT_ANSWER_AGENT_ENABLED
                and event.get("message_type") == "group"
                and (SUBAGENT_ALL_GROUPS or group_id_from_event(event, default=None) in SUBAGENT_GROUP_IDS)
                and is_allowed_group(event))


def voice_output_active(event: dict[str, Any]) -> bool:
    return bool(event.get("_speak_command") is True
                and event.get("message_type") == "group" and direct_reply_actions_active(event)
                and VOICE_OUTPUT_SETTINGS.active(group_id_from_event(event, default=None))
                and group_access_enabled(group_id_from_event(event, default=None)))


def speak_tool_active(event: dict[str, Any]) -> bool:
    """Reuse voice enrollment without enabling mandatory /speak completion."""
    return bool(not event.get("_speak_command")
                and voice_output_active({**event, "_speak_command": True})
                and is_allowed_group(event))


def conversation_view_scope_permits(group_id: int | None) -> bool:
    return bool(group_access_enabled(group_id) and (CONVERSATION_VIEW_ALL_GROUPS
                or group_id == CONVERSATION_VIEW_TEST_GROUP_ID))


def conversation_view_active(event: dict[str, Any]) -> bool:
    return bool(CONVERSATION_VIEW_ENABLED and DIRECT_ANSWER_AGENT_ENABLED
                and is_allowed_group(event)
                and conversation_view_scope_permits(group_id_from_event(event, default=None)))


def conversation_controller_active(event: dict[str, Any]) -> bool:
    return bool(CONVERSATION_CONTROLLER_ENABLED and conversation_view_active(event)
                and DIRECT_REPLY_ACTIONS_ENABLED and PROMPT_RENDERER == "transcript_v1")


def render_direct_transcript_prompt(event, user_text, prompt_kwargs, accounts=None, *, information_view=False):
    """Render the transcript_v1 direct prompt from shared prompt inputs."""
    group_id = group_id_from_event(event)
    user_id = event.get("user_id")
    nick = prompt_kwargs["nick"]
    accounts = accounts or account_roster_for_event(event)
    prompt_kwargs["reply_context"], transcript_quotes = reply_context_data_from_event(event, accounts)
    prompt_kwargs["nick"] = accounts.describe(user_id, nick)
    targets = onebot.mentioned_account_ids(event.get("message"))
    prompt_kwargs["mentioned_labels"] = "、".join(
        "@全体成员" if uid == "all" else "@" + accounts.describe(uid) for uid in targets
    ) or "（当前消息没有真实 @）"
    quoted_authors = []
    for seg in reply_segments(event):
        data = seg.get("data") or {}
        uid = reply_segment_sender_qq(data)
        cached = next((item for item in reversed(reply_context_messages(event))
                       if reply_segment_message_id(data) and reply_actions.message_id(item) == reply_segment_message_id(data)), None)
        if not uid and cached:
            uid = str(cached.get("user_id") or "")
        if uid:
            quoted_authors.append(accounts.describe(uid))
    if quoted_authors:
        prompt_kwargs["reply_context"] += "\n引用作者（不是自动被询问对象）：" + "、".join(quoted_authors)
    own_aliases = speaker_identity.from_name_triggers(name_triggers_for_group(group_id))
    account_context = json.dumps({
        "self": accounts.describe(accounts.self_id),
        "self_aliases": own_aliases.aliases if own_aliases else (),
        "current_sender": accounts.describe(user_id, nick),
        "actual_mentions": ["all" if uid == "all" else accounts.label(uid) for uid in targets if uid != accounts.self_id],
        "quoted_authors": quoted_authors,
        "current_message": reply_actions.message_id(event) or "未记录",
        "current_time": prompt_time.message_time_label(event.get("time")),
    }, ensure_ascii=False)
    history = transcript_prompt.history_from_context(
        reply_context_messages(event)[-context_retention_limit():],
        current_mid=str(event.get("message_id") or ""), current_user_id=user_id,
        current_text_forms={str(user_text).strip(), message_to_text(event.get("message"), bot_qq=bot_id_for_event(event), include_at=False).strip()},
        bot_id=bot_id_for_event(event), accounts=accounts)
    transcript_request = prompt_service.build_direct_prompt_request(**prompt_kwargs)
    rendered = transcript_prompt.render(transcript_request, tuple(history),
                                         account_context=account_context, reply_required=is_at_me(event),
                                         initiator_account=accounts.label(user_id),
                                         history_block_size=max(1, min(100, CONTEXT_SUMMARIZE_BATCH)),
                                         turn_record=bool(GLM_RESOLVED_REPLY_ENABLED and information_view
                                             and conversation_view_active(event) and direct_model_for_group(group_id).casefold() == glm_group_reply.MODEL),
                                         quotes=transcript_quotes,
                                         view_context=(conversation_view.ViewContext(
                                             group_id, _reply_trace_epochs.get(group_id, 0),
                                             reply_actions.message_id(event), prompt_time.message_timestamp(event.get("time")),
                                             is_at_me(event), "at" if is_at_me(event) else "non_at")
                                             if information_view and conversation_view_active(event) else None))
    voice_context = transcript_prompt.voice_for_editor(transcript_request, rendered)
    public_records = transcript_prompt.retained_public_records(group_id, tuple(history), rendered)
    visible_history = transcript_prompt.visible_history(tuple(history), rendered)
    return rendered, voice_context, public_records, visible_history


_prompt_build_work = blocking_work.BoundedWork(capacity=4)
PROMPT_BUILD_TIMEOUT_SECONDS = 10.0


async def build_prompt_async(event: dict[str, Any], user_text: str,
                             media_context: str, *, external_search_context: str) -> str:
    """Keep synchronous context storage off the loop with bounded ownership."""
    group_id = group_id_from_event(event)
    return await _prompt_build_work.run(group_id, lambda: build_prompt(
        event, user_text, media_context, external_search_context=external_search_context),
        timeout=PROMPT_BUILD_TIMEOUT_SECONDS)


def build_prompt(
    event: dict[str, Any],
    user_text: str,
    media_context: str = "（当前消息没有图片识别结果）",
    external_search_context: str = "状态：本次问题无需联网搜索。不要声称搜索过。",
) -> str:
    live_renderer = PROMPT_RENDERER
    voice_context = None
    public_records = ()
    visible_history = ()
    live_reply_strategy = REPLY_STRATEGY
    nick = _sender_name(event)
    user_id = event.get("user_id")
    group_id = group_id_from_event(event)
    accounts = account_roster_for_event(event) if live_renderer == "transcript_v1" else None
    if accounts is not None and onebot.mentioned_account_ids(event.get("message")):
        # Bind actual segments before clipping. Rendered @names (or raw @digits)
        # are ambiguous and must not be regex-rewritten elsewhere in the body.
        # Preserve explicit caller overrides/coalesced inputs when they differ.
        if matches_event_text(event, user_text.strip()):
            user_text = speaker_identity.prompt_message_text(event.get("message"), accounts, omit_self_at=True)
    clipped = text_utils.clip_context_text(user_text, MAX_PROMPT_CHARS)
    fact_mode = event.get("_conversation_fact_mode")
    if type(fact_mode) is not conversation_state.FactMode:
        fact_mode = conversation_state.FactMode.LOCAL_CONTEXT
    reply_decision = resolve_conversation_reply(
        event,
        clipped,
        route=conversation_state.ReplyRoute.DIRECT,
        fact_mode=fact_mode,
    )
    reply_brief = reply_decision.brief
    snapshot = event.get("_reply_context_snapshot")
    snapshot_messages = reply_context_messages(event) if snapshot is not None else None
    frozen_recent = (context_store.format_recent_context(group_id, target_group_id=TARGET_GROUP_ID,
        context_max_messages=CONTEXT_MAX_MESSAGES, recent_messages_for_group_fn=lambda _: deque(snapshot_messages),
        legacy_recent_messages=deque()) if snapshot_messages is not None else format_recent_context(group_id))
    prompt_kwargs = dict(
        group_id=group_id,
        date_context=current_date_context(),
        context_summaries=snapshot.summaries if snapshot is not None else format_context_summaries(group_id),
        recent_context=frozen_recent,
        reply_context=reply_context_from_event(event),
        reply_to_bot_note="用户正在回复机器人上一条发言；把它视作连续对话，优先承接机器人上一条回答和用户这句短回复。" if is_reply_to_me(event) else "（不是回复机器人消息）",
        nick=nick,
        user_id=user_id,
        mentioned_labels="、".join(mentioned_people_labels(event, accounts=accounts)) or "（当前消息没有额外 @ 其他人）",
        user_text=clipped,
        person_profile="",
        mentioned_profiles="",
        related_profiles="",
        persona=normal_chat_persona_bundle_for_prompt(group_id),
        max_prompt_chars=MAX_PROMPT_CHARS,
        style_hint=(
            prompt_service.PINNED_LEGACY_STYLE_HINT
            if live_reply_strategy == "legacy"
            else conversation_state.style_guidance_for(reply_brief)
        ),
        media_context=media_context,
        group_notes_context=group_notes_for_prompt(group_id),
        external_search_context=external_search_context,
        direct_prompt_profile=DIRECT_PROMPT_PROFILE,
        total_budget_chars=DIRECT_PROMPT_TOTAL_BUDGET_CHARS,
        reply_brief=reply_brief,
        reply_strategy=live_reply_strategy,
    )
    focus_context = dialogue_focus_context_for_prompt(event, route=dialogue_frame.DialogueRoute.DIRECT)
    if focus_context is not None:
        prompt_kwargs["dialogue_focus_context"] = focus_context
    discipline_context = response_discipline_context_for_prompt(event)
    if discipline_context is not None:
        prompt_kwargs["response_discipline_context"] = discipline_context
    identity_context = speaker_identity_context_for_prompt(group_id)
    if identity_context is not None:
        prompt_kwargs["speaker_identity_context"] = identity_context
    if live_renderer == "transcript_v1":
        rendered, voice_context, public_records, visible_history = render_direct_transcript_prompt(
            event, user_text, prompt_kwargs, accounts, information_view=True)
    elif live_renderer == "social_v2":
        rendered = prompt_service.build_rendered_chat_social_v2(**prompt_kwargs)
    elif live_renderer == "envelope":
        rendered = prompt_service.build_rendered_chat_envelope(**prompt_kwargs)
    else:
        rendered = commands.build_rendered_chat_prompt(**prompt_kwargs)
    if voice_context is None:
        # Every live compiler shares the same complete admin role with editing.
        # This builds a local DTO only; it makes no model or provider request.
        voice_request = prompt_service.build_direct_prompt_request(**prompt_kwargs)
        voice_context = transcript_prompt.voice_for_editor(voice_request, rendered)
    log_prompt_render("direct", group_id, rendered)
    if not NATURALNESS_GUARD_ENABLED:
        if isinstance(rendered, prompt_envelope.RenderedPromptEnvelope):
            return generation_service.StructuredPromptText(rendered.compatibility_text, rendered.messages, voice_context=voice_context, public_records=public_records, visible_history=visible_history, source_text=rendered.source_text, view_refs=rendered.view_refs, view_sources=rendered.view_sources)
        return generation_service.StructuredPromptText(rendered.text, (), voice_context=voice_context)
    naturalness_context = naturalness_context_for_reply(
        route="direct",
        brief=reply_brief,
        group_id=group_id,
        current_text=clipped,
        serious_clamp=False,
    )
    if isinstance(rendered, prompt_envelope.RenderedPromptEnvelope):
        return attach_naturalness_context(
            rendered.compatibility_text,
            messages=rendered.messages,
            context=naturalness_context,
            voice_context=voice_context,
            public_records=public_records,
            visible_history=visible_history,
            source_text=rendered.source_text,
            view_refs=rendered.view_refs,
            view_sources=rendered.view_sources,
        )
    return attach_naturalness_context(rendered.text, context=naturalness_context, voice_context=voice_context)


def image_memory_store(group_id: int) -> image_memory.ImageMemory | None:
    return ocr_runtime.image_memory_store(_rt, group_id)

def image_memory_sources(event: dict, refs: list[media.MediaRef]) -> dict[int, str]:
    return ocr_runtime.image_memory_sources(_rt, event, refs)

def _image_memory_sources(event: dict, refs: list[media.MediaRef]) -> dict[int, str]:
    return ocr_runtime._image_memory_sources(_rt, event, refs)

async def persist_image_results(group_id: int | None, sources: dict[int, str], results: list,
                                *, kind: str = "basic", question: str = "") -> None:
    return await ocr_runtime.persist_image_results(_rt, group_id, sources, results, kind=kind, question=question)

def deep_vision_provider() -> vision.OpenAICompatibleVisionProvider | None:
    return ocr_runtime.deep_vision_provider(_rt)

async def inspect_selected_images(
    group_id: int, refs: list[media.MediaRef], question: str, timeout: float,
) -> str:
    return await ocr_runtime.inspect_selected_images(_rt, group_id, refs, question, timeout)

def naturalize_search_backed_reply(
    reply: str,
    *,
    user_text: str,
    search_result: dict[str, Any],
    route: str,
    max_chars: int,
) -> str:
    return ocr_runtime.naturalize_search_backed_reply(_rt, reply, user_text=user_text, search_result=search_result, route=route, max_chars=max_chars)

def search_reply_visible_envelope(
    event: dict[str, Any] | None,
    *,
    route: str,
    total_max_chars: int,
) -> tuple[str, str, int]:
    return ocr_runtime.search_reply_visible_envelope(_rt, event, route=route, total_max_chars=total_max_chars)

def search_result_has_usable_evidence(search_result: dict[str, Any]) -> bool:
    return ocr_runtime.search_result_has_usable_evidence(_rt, search_result)

def ocr_enabled_for_route(route: str) -> bool:
    return ocr_runtime.ocr_enabled_for_route(_rt, route)

def _ocr_provider_key(
    provider: str | None,
    model: str | None,
    base_url: str | None,
    api_key_env: str | None,
) -> tuple[str, str, str, str]:
    return ocr_runtime._ocr_provider_key(_rt, provider, model, base_url, api_key_env)

def _ocr_transport_key(
    provider: str | None,
    base_url: str | None,
    api_key_env: str | None,
) -> tuple[str, str, str]:
    return ocr_runtime._ocr_transport_key(_rt, provider, base_url, api_key_env)

def ocr_fallback_shares_primary_transport() -> bool:
    return ocr_runtime.ocr_fallback_shares_primary_transport(_rt)

def ocr_http_config_status(
    provider: str | None,
    model: str | None,
    base_url: str | None,
    api_key_env: str | None,
    *,
    enabled: bool,
) -> dict[str, bool]:
    return ocr_runtime.ocr_http_config_status(_rt, provider, model, base_url, api_key_env, enabled=enabled)

def ocr_backend_status(provider: str | None) -> dict[str, Any]:
    return ocr_runtime.ocr_backend_status(_rt, provider)

def build_ocr_provider() -> vision.VisionProvider:
    return ocr_runtime.build_ocr_provider(_rt)

def ocr_fallback_available() -> bool:
    return ocr_runtime.ocr_fallback_available(_rt)

def build_ocr_fallback_provider() -> vision.VisionProvider:
    return ocr_runtime.build_ocr_fallback_provider(_rt)

def _vision_provider_cache_identity(provider: vision.VisionProvider) -> tuple[object, ...]:
    return ocr_runtime._vision_provider_cache_identity(_rt, provider)

def ocr_recognition_policy_key(provider: vision.VisionProvider) -> str:
    return ocr_runtime.ocr_recognition_policy_key(_rt, provider)

def ocr_cache_key(ref: media.MediaRef, policy_key: str = "") -> str:
    return ocr_runtime.ocr_cache_key(_rt, ref, policy_key)

def ocr_content_cache_key(level: str, digest: str, policy_key: str) -> str:
    return ocr_runtime.ocr_content_cache_key(_rt, level, digest, policy_key)

def _prune_ocr_recognition_cache(
    cache: dict[str, tuple[float, media.MediaRecognition]],
    *,
    ttl_seconds: float,
    max_entries: int,
    now: float,
) -> None:
    return ocr_runtime._prune_ocr_recognition_cache(_rt, cache, ttl_seconds=ttl_seconds, max_entries=max_entries, now=now)

def prune_ocr_cache(now: float | None = None) -> None:
    return ocr_runtime.prune_ocr_cache(_rt, now)

def _ocr_cache_lookup(
    cache: dict[str, tuple[float, media.MediaRecognition]],
    key: str,
    *,
    ttl_seconds: float,
    now: float | None = None,
) -> media.MediaRecognition | None:
    return ocr_runtime._ocr_cache_lookup(_rt, cache, key, ttl_seconds=ttl_seconds, now=now)

def emit_ocr_cache_event(
    cache_level: str,
    route: str,
    status: str,
    *,
    cache_size: int,
    started_at: float | None = None,
) -> None:
    return ocr_runtime.emit_ocr_cache_event(_rt, cache_level, route, status, cache_size=cache_size, started_at=started_at)

def _ocr_byte_bucket(value: int) -> str:
    return ocr_runtime._ocr_byte_bucket(_rt, value)

def _ocr_pixel_bucket(width: int, height: int) -> str:
    return ocr_runtime._ocr_pixel_bucket(_rt, width, height)

def _ocr_dimension_bucket(width: int, height: int) -> str:
    return ocr_runtime._ocr_dimension_bucket(_rt, width, height)

def _ocr_frame_bucket(frame_count: int) -> str:
    return ocr_runtime._ocr_frame_bucket(_rt, frame_count)

def _ocr_media_kind(content_type: str) -> str:
    return ocr_runtime._ocr_media_kind(_rt, content_type)

def emit_ocr_preprocess_result(
    prepared: image_preprocess.PreparedImage,
    *,
    route: str,
    status: str,
    duration_ms: int,
) -> None:
    return ocr_runtime.emit_ocr_preprocess_result(_rt, prepared, route=route, status=status, duration_ms=duration_ms)

def ocr_preprocess_config() -> image_preprocess.ImagePreprocessConfig:
    return ocr_runtime.ocr_preprocess_config(_rt)

def ocr_scheduler_config() -> ocr_scheduling.OCRSchedulerConfig:
    return ocr_runtime.ocr_scheduler_config(_rt)

def ocr_scheduler_runtime() -> ocr_scheduling.OCRScheduler:
    return ocr_runtime.ocr_scheduler_runtime(_rt)

def stale_ocr_recognition(ref: media.MediaRef, provider_name: str, error: str) -> media.MediaRecognition:
    return ocr_runtime.stale_ocr_recognition(_rt, ref, provider_name, error)

def cached_ocr_content_result(
    ref: media.MediaRef,
    *,
    digest: str,
    cache_level: str,
    policy_key: str,
    route: str,
) -> media.MediaRecognition | None:
    return ocr_runtime.cached_ocr_content_result(_rt, ref, digest=digest, cache_level=cache_level, policy_key=policy_key, route=route)

def store_ocr_content_result(
    prepared: image_preprocess.PreparedImage,
    result: media.MediaRecognition,
    *,
    policy_key: str,
    route: str,
) -> None:
    return ocr_runtime.store_ocr_content_result(_rt, prepared, result, policy_key=policy_key, route=route)

async def prepare_fetched_ocr_image(
    fetched: media_fetch.MediaFetchResult,
    *,
    route: str,
    scheduled_at: float | None,
) -> image_preprocess.PreparedImage:
    return await ocr_runtime.prepare_fetched_ocr_image(_rt, fetched, route=route, scheduled_at=scheduled_at)

async def recognize_prepared_ocr_image(
    prepared: image_preprocess.PreparedImage,
    provider: vision.VisionProvider,
    *,
    route: str,
    scheduled_at: float | None,
    policy_key: str,
) -> media.MediaRecognition:
    return await ocr_runtime.recognize_prepared_ocr_image(_rt, prepared, provider, route=route, scheduled_at=scheduled_at, policy_key=policy_key)

async def fetch_and_prepare_ocr_media(
    ref: media.MediaRef,
    provider: vision.VisionProvider,
    *,
    route: str = "context",
    scheduled_at: float | None = None,
    policy_key: str | None = None,
) -> tuple[
    image_preprocess.PreparedImage | None,
    media.MediaRecognition | None,
    str,
]:
    return await ocr_runtime.fetch_and_prepare_ocr_media(_rt, ref, provider, route=route, scheduled_at=scheduled_at, policy_key=policy_key)

async def fetch_and_recognize_one_media(
    ref: media.MediaRef,
    provider: vision.VisionProvider,
    *,
    route: str = "context",
    scheduled_at: float | None = None,
    policy_key: str | None = None,
) -> media.MediaRecognition:
    return await ocr_runtime.fetch_and_recognize_one_media(_rt, ref, provider, route=route, scheduled_at=scheduled_at, policy_key=policy_key)

async def recognize_image_with_fallback(fetched: media_fetch.MediaFetchResult, primary_provider: vision.VisionProvider) -> media.MediaRecognition:
    return await ocr_runtime.recognize_image_with_fallback(_rt, fetched, primary_provider)

def reindex_media_recognition(result: media.MediaRecognition, ref: media.MediaRef) -> media.MediaRecognition:
    return ocr_runtime.reindex_media_recognition(_rt, result, ref)

def ocr_inflight_lane(route: str) -> str:
    return ocr_runtime.ocr_inflight_lane(_rt, route)

def ocr_inflight_join_keys(cache_key: str, route: str) -> tuple[tuple[str, str], ...]:
    return ocr_runtime.ocr_inflight_join_keys(_rt, cache_key, route)

def cached_ocr_reference_result(
    ref: media.MediaRef,
    *,
    policy_key: str,
    route: str,
) -> media.MediaRecognition | None:
    return ocr_runtime.cached_ocr_reference_result(_rt, ref, policy_key=policy_key, route=route)

def store_ocr_reference_result(
    ref: media.MediaRef,
    result: media.MediaRecognition,
    *,
    policy_key: str,
    route: str,
) -> None:
    return ocr_runtime.store_ocr_reference_result(_rt, ref, result, policy_key=policy_key, route=route)

async def fetch_and_recognize_one_media_cached(
    ref: media.MediaRef,
    provider: vision.VisionProvider,
    *,
    route: str = "context",
    scheduled_at: float | None = None,
) -> media.MediaRecognition:
    return await ocr_runtime.fetch_and_recognize_one_media_cached(_rt, ref, provider, route=route, scheduled_at=scheduled_at)

def reindex_media_ref(ref: media.MediaRef, index: int) -> media.MediaRef:
    return ocr_runtime.reindex_media_ref(_rt, ref, index)

def media_ref_identity(ref: media.MediaRef) -> tuple[str, str, str, str, str]:
    return ocr_runtime.media_ref_identity(_rt, ref)

def reply_media_messages_from_data(data: dict[str, Any]) -> list[Any]:
    return ocr_runtime.reply_media_messages_from_data(_rt, data)

def media_refs_for_event(event: dict[str, Any], *, max_refs: int, include_reply_media: bool = False) -> list[media.MediaRef]:
    return ocr_runtime.media_refs_for_event(_rt, event, max_refs=max_refs, include_reply_media=include_reply_media)

async def recognize_media_for_event(
    event: dict[str, Any],
    *,
    route: str,
    include_failures: bool = True,
    scheduled_at: float | None = None,
) -> dict[str, Any]:
    return await ocr_runtime.recognize_media_for_event(_rt, event, route=route, include_failures=include_failures, scheduled_at=scheduled_at)

def ocr_context_text(base_text: str, media_context: str) -> str:
    return ocr_runtime.ocr_context_text(_rt, base_text, media_context)

def update_recent_message_media_context(group_id: int | None, identity: dict[str, str], media_context: str, *, text_without_ocr: str, persist_now: bool = True) -> bool:
    return ocr_runtime.update_recent_message_media_context(_rt, group_id, identity, media_context, text_without_ocr=text_without_ocr, persist_now=persist_now)

def _register_ocr_task(task: asyncio.Task, group_id: int | None, global_tasks: set[asyncio.Task], grouped_tasks: dict[int, set[asyncio.Task]]) -> None:
    return ocr_runtime._register_ocr_task(_rt, task, group_id, global_tasks, grouped_tasks)

def _discard_ocr_task(task: asyncio.Task, group_id: int | None, global_tasks: set[asyncio.Task], grouped_tasks: dict[int, set[asyncio.Task]]) -> None:
    return ocr_runtime._discard_ocr_task(_rt, task, group_id, global_tasks, grouped_tasks)

def _consume_ocr_direct_task(task: asyncio.Task, group_id: int | None = None) -> None:
    return ocr_runtime._consume_ocr_direct_task(_rt, task, group_id)

async def recognize_and_update_direct_context_for_event(event: dict[str, Any], *, base_text: str, identity: dict[str, str], scheduled_at: float | None = None) -> dict[str, Any]:
    return await ocr_runtime.recognize_and_update_direct_context_for_event(_rt, event, base_text=base_text, identity=identity, scheduled_at=scheduled_at)

def schedule_direct_ocr_for_event(event: dict[str, Any], *, base_text: str, identity: dict[str, str]) -> asyncio.Task | None:
    return ocr_runtime.schedule_direct_ocr_for_event(_rt, event, base_text=base_text, identity=identity)

async def recognize_and_update_context_for_event(
    event: dict[str, Any],
    *,
    base_text: str,
    identity: dict[str, str],
    scheduled_at: float | None = None,
) -> None:
    return await ocr_runtime.recognize_and_update_context_for_event(_rt, event, base_text=base_text, identity=identity, scheduled_at=scheduled_at)

def _consume_ocr_context_task(task: asyncio.Task, group_id: int | None = None) -> None:
    return ocr_runtime._consume_ocr_context_task(_rt, task, group_id)

def schedule_context_ocr_for_event(event: dict[str, Any], *, base_text: str, identity: dict[str, str]) -> None:
    return ocr_runtime.schedule_context_ocr_for_event(_rt, event, base_text=base_text, identity=identity)

def remember_message_and_schedule_context_ocr(event: dict[str, Any]) -> dict[str, Any] | None:
    return ocr_runtime.remember_message_and_schedule_context_ocr(_rt, event)

def primary_model_for_group(group_id: int | None) -> str:
    return model_execution.primary_model_for_group(_rt, group_id)

def primary_model_provider_for_group(group_id: int | None) -> str:
    return model_execution.primary_model_provider_for_group(_rt, group_id)

def direct_fast_lane_configured() -> bool:
    return model_execution.direct_fast_lane_configured(_rt)

def direct_transport_override_configured() -> bool:
    return model_execution.direct_transport_override_configured(_rt)

def direct_model_for_group(group_id: int | None, *, strong: bool = False) -> str:
    return model_execution.direct_model_for_group(_rt, group_id, strong=strong)

def direct_intent_is_reply_to_bot(intent: dict[str, Any]) -> bool:
    return model_execution.direct_intent_is_reply_to_bot(_rt, intent)

def direct_intent_has_media(intent: dict[str, Any]) -> bool:
    return model_execution.direct_intent_has_media(_rt, intent)

def direct_media_context_available(media_context: Any) -> bool:
    return model_execution.direct_media_context_available(_rt, media_context)

def direct_profile_for_intent(intent: dict[str, Any], *, media_context: Any = None) -> str:
    return model_execution.direct_profile_for_intent(_rt, intent, media_context=media_context)

def direct_provider_for_group(group_id: int | None) -> str:
    return model_execution.direct_provider_for_group(_rt, group_id)

def direct_model_timeout_seconds() -> int:
    return model_execution.direct_model_timeout_seconds(_rt)

def direct_max_output_chars() -> int:
    # Zero is an intentional no-cap setting. Never fall back to the shorter
    # command/proactive presentation limit here.
    return model_execution.direct_max_output_chars(_rt)

def _strip_reply_prefix(text: str) -> str:
    return model_execution._strip_reply_prefix(_rt, text)

def recent_bot_reply_texts_for_group(group_id: int | None, limit: int = 8) -> list[str]:
    return model_execution.recent_bot_reply_texts_for_group(_rt, group_id, limit)

_NATURALNESS_LIST_REQUEST_RE = model_execution._NATURALNESS_LIST_REQUEST_RE

_NATURALNESS_REPEAT_REQUEST_RE = model_execution._NATURALNESS_REPEAT_REQUEST_RE

def naturalness_context_for_reply(
    *,
    route: str,
    brief: conversation_state.ReplyBrief,
    group_id: int | None,
    current_text: str = "",
    serious_clamp: bool = False,
) -> model_output.NaturalnessContext:
    return model_execution.naturalness_context_for_reply(_rt, route=route, brief=brief, group_id=group_id, current_text=current_text, serious_clamp=serious_clamp)

def attach_naturalness_context(
    rendered_text: str,
    *,
    messages: tuple[prompt_envelope.PromptMessage, ...] = (),
    context: model_output.NaturalnessContext,
    voice_context: conversation_voice.VoiceContext | None = None,
    public_records: tuple[evidence_capsule.PublicRecord, ...] = (),
    visible_history: tuple[tuple[str, int], ...] = (),
    source_text: str | None = None,
    view_refs: tuple[str, ...] = (),
    view_sources: tuple[conversation_view.SourceRecord, ...] = (),
) -> generation_service.StructuredPromptText:
    return model_execution.attach_naturalness_context(_rt, rendered_text, messages=messages, context=context, voice_context=voice_context, public_records=public_records, visible_history=visible_history, source_text=source_text, view_refs=view_refs, view_sources=view_sources)

def _model_provider_key(model: str | None, provider: str | None, base_url: str | None = None, api_key_env: str | None = None) -> tuple[str, str, str, str]:
    return model_execution._model_provider_key(_rt, model, provider, base_url, api_key_env)

def text_model_http_config(
    *,
    model: str | None,
    provider: str | None,
    base_url: str | None,
    api_key_env: str | None,
) -> dict[str, str] | None:
    return model_execution.text_model_http_config(_rt, model=model, provider=provider, base_url=base_url, api_key_env=api_key_env)

def text_model_http_only() -> bool:
    """Text generation is permanently restricted to direct HTTP providers."""
    return True

def missing_text_http_config_result() -> dict[str, Any]:
    return model_execution.missing_text_http_config_result(_rt)

def primary_text_http_config_for_group(group_id: int | None = None) -> dict[str, str] | None:
    return model_execution.primary_text_http_config_for_group(_rt, group_id)

def direct_text_http_config_for_group(group_id: int | None = None, *, strong: bool = False) -> dict[str, str] | None:
    return model_execution.direct_text_http_config_for_group(_rt, group_id, strong=strong)

def auxiliary_text_http_config_for_group(group_id: int | None = None) -> dict[str, str] | None:
    return model_execution.auxiliary_text_http_config_for_group(_rt, group_id)

def fallback_text_http_config() -> dict[str, str] | None:
    return model_execution.fallback_text_http_config(_rt)

def second_fallback_text_http_config() -> dict[str, str] | None:
    return model_execution.second_fallback_text_http_config(_rt)

def text_fallback_routes(active: dict[str, str]) -> list[tuple[dict[str, str], str]]:
    return model_execution.text_fallback_routes(_rt, active)

def text_http_config_status(config: dict[str, str] | None, *, enabled: bool = True) -> dict[str, bool]:
    return model_execution.text_http_config_status(_rt, config, enabled=enabled)

def primary_chat_gate(config: dict[str, str], purpose: str) -> model_congestion.Gate | None:
    # Draw preparation and background memory retain their separate deadlines.
    return model_execution.primary_chat_gate(_rt, config, purpose)

def run_text_http_result(
    prompt: str,
    *,
    messages: tuple[prompt_envelope.PromptMessage, ...] = (),
    config: dict[str, str],
    group_id: int | None = None,
    purpose: str = "unknown",
    phase: str = "primary",
    timeout_s: int | None = None,
    max_reply_chars: int | None = None,
    max_output_tokens: int | None = None,
    json_output: bool = False,
) -> dict[str, Any]:
    return model_execution.run_text_http_result(_rt, prompt, messages=messages, config=config, group_id=group_id, purpose=purpose, phase=phase, timeout_s=timeout_s, max_reply_chars=max_reply_chars, max_output_tokens=max_output_tokens, json_output=json_output)

def model_fallback_available(
    group_id: int | None = None,
    *,
    active_model: str | None = None,
    active_provider: str | None = None,
    active_base_url: str | None = None,
    active_api_key_env: str | None = None,
) -> bool:
    return model_execution.model_fallback_available(_rt, group_id, active_model=active_model, active_provider=active_provider, active_base_url=active_base_url, active_api_key_env=active_api_key_env)

def direct_primary_timeout_seconds(config: dict[str, str], group_id: int | None) -> int:
    return model_execution.direct_primary_timeout_seconds(_rt, config, group_id)

def _model_failure_allows_fallback(status: object, reason: str = "", *, direct: bool = False) -> bool:
    return model_execution._model_failure_allows_fallback(_rt, status, reason, direct=direct)

def _model_result_needs_fallback(result: dict[str, Any], *, direct: bool = False) -> bool:
    return model_execution._model_result_needs_fallback(_rt, result, direct=direct)

def run_model_fallback_result(
    prompt: str,
    group_id: int | None = None,
    *,
    messages: tuple[prompt_envelope.PromptMessage, ...] = (),
    purpose: str = "unknown",
    primary_reason: str = "",
    active_model: str | None = None,
    active_provider: str | None = None,
    active_base_url: str | None = None,
    active_api_key_env: str | None = None,
    timeout_s: int | None = None,
    max_reply_chars: int | None = None,
) -> dict[str, Any] | None:
    return model_execution.run_model_fallback_result(_rt, prompt, group_id, messages=messages, purpose=purpose, primary_reason=primary_reason, active_model=active_model, active_provider=active_provider, active_base_url=active_base_url, active_api_key_env=active_api_key_env, timeout_s=timeout_s, max_reply_chars=max_reply_chars)

def _generate_standard_text_result(
    prompt: str,
    group_id: int | None = None,
    use_context: bool = True,
    purpose: str = "unknown",
    messages: tuple[prompt_envelope.PromptMessage, ...] = (),
) -> dict[str, Any]:
    return model_execution._generate_standard_text_result(_rt, prompt, group_id, use_context, purpose, messages)

def _generate_direct_text_result(
    prompt: str,
    group_id: int | None = None,
    *,
    messages: tuple[prompt_envelope.PromptMessage, ...] = (),
    use_context: bool = True,
    purpose: str = "direct_reply",
    strong: bool = False,
) -> dict[str, Any]:
    return model_execution._generate_direct_text_result(_rt, prompt, group_id, messages=messages, use_context=use_context, purpose=purpose, strong=strong)

def _runtime_generation_adapter(request: generation_service.GenerationRequest) -> dict[str, Any]:
    return model_execution._runtime_generation_adapter(_rt, request)

TEXT_GENERATION_SERVICE = generation_service.TextGenerationService(_runtime_generation_adapter)

def generate_text_result(
    prompt: str,
    group_id: int | None = None,
    *,
    messages: tuple[prompt_envelope.PromptMessage, ...] = (),
    compatibility_prompt: str = "",
    use_context: bool = True,
    purpose: str = "unknown",
    profile: generation_service.GenerationProfile = "standard",
) -> dict[str, Any]:
    return model_execution.generate_text_result(_rt, prompt, group_id, messages=messages, compatibility_prompt=compatibility_prompt, use_context=use_context, purpose=purpose, profile=profile)

def generate_text_raw(
    prompt: str,
    group_id: int | None = None,
    *,
    use_context: bool = True,
    purpose: str = "unknown",
    profile: generation_service.GenerationProfile = "standard",
) -> str:
    return model_execution.generate_text_raw(_rt, prompt, group_id, use_context=use_context, purpose=purpose, profile=profile)

def generate_text(prompt: str, group_id: int | None = None, *, use_context: bool = True, purpose: str = "unknown") -> str:
    return model_execution.generate_text(_rt, prompt, group_id, use_context=use_context, purpose=purpose)

def generate_direct_text_raw(
    prompt: str,
    group_id: int | None = None,
    *,
    use_context: bool = True,
    purpose: str = "direct_reply",
    strong: bool = False,
) -> str:
    return model_execution.generate_direct_text_raw(_rt, prompt, group_id, use_context=use_context, purpose=purpose, strong=strong)

def generate_direct_text_result(
    prompt: str,
    group_id: int | None = None,
    *,
    use_context: bool = True,
    purpose: str = "direct_reply",
    strong: bool = False,
) -> dict[str, Any]:
    return model_execution.generate_direct_text_result(_rt, prompt, group_id, use_context=use_context, purpose=purpose, strong=strong)

def direct_retry_prompt(prompt: str) -> str:
    return model_execution.direct_retry_prompt(_rt, prompt)

def naturalness_context_from_prompt(
    prompt: object,
    *,
    expected_route: str,
) -> model_output.NaturalnessContext | None:
    return model_execution.naturalness_context_from_prompt(_rt, prompt, expected_route=expected_route)

def targeted_direct_retry_prompt(
    prompt: str,
    reason: model_output.NaturalnessReason,
) -> str:
    return model_execution.targeted_direct_retry_prompt(_rt, prompt, reason)

def _naturalness_repair_rate_bucket() -> str:
    return model_execution._naturalness_repair_rate_bucket(_rt)

def record_naturalness_guard(
    assessment: model_output.NaturalnessAssessment,
    *,
    stage: str,
) -> None:
    return model_execution.record_naturalness_guard(_rt, assessment, stage=stage)

def assess_naturalness_safely(
    output: object,
    context: model_output.NaturalnessContext,
) -> model_output.NaturalnessAssessment | None:
    return model_execution.assess_naturalness_safely(_rt, output, context)

def _failed_direct_generation(group_id: int | None, reason: str) -> dict[str, Any]:
    return model_execution._failed_direct_generation(_rt, group_id, reason)

def _direct_output_is_failure_notice(output: object) -> bool:
    return model_execution._direct_output_is_failure_notice(_rt, output)

def _direct_naturalness_assessment(
    output: object,
    context: model_output.NaturalnessContext,
) -> model_output.NaturalnessAssessment | None:
    return model_execution._direct_naturalness_assessment(_rt, output, context)

def _finalized_candidate_safe_to_send(
    output: object,
    context: model_output.NaturalnessContext,
) -> str:
    return model_execution._finalized_candidate_safe_to_send(_rt, output, context)

def generate_direct_reply(prompt: str, group_id: int | None = None, *, strong: bool = False) -> dict[str, Any]:
    return model_execution.generate_direct_reply(_rt, prompt, group_id, strong=strong)

def direct_failure_notice_for_event(event: dict[str, Any], reason: str = "") -> str:
    return model_execution.direct_failure_notice_for_event(_rt, event, reason)


_forward_retry_after: dict[int, float] = {}


def _passive_send_status(value):
    return value if isinstance(value, str) and value in ('ok', 'async', 'failed', 'http_error', 'timeout', 'network_error') else 'unknown'


async def send_group_msg(group_id: int, message: str | list[dict]) -> dict[str, Any]:
    start = time.monotonic()
    requested_forward = outbound.is_forward_reply(message)
    forwarded = requested_forward
    if requested_forward:
        if start < _forward_retry_after.get(group_id, 0):
            message = message[0]["data"]["content"]
            forwarded = False
        else:
            _forward_retry_after.pop(group_id, None)
    data: dict[str, Any] = {"ok": False, "error": "send_not_attempted"}
    try:
        if telegram_adapter.is_telegram_group(group_id):
            data = await TELEGRAM_RUNTIME.send_group_msg(group_id, message)
        elif ONEBOT_REVERSE_WS_ENABLED:
            action, params = outbound.group_send_request(group_id, message)
            data = await ONEBOT_REVERSE_WS.call(
                action, params,
            )
        else:
            data = await outbound.send_group_msg(
                group_id,
                message,
                onebot_http_url=ONEBOT_HTTP_URL,
                access_token=ONEBOT_ACCESS_TOKEN,
            )
        transcript = voice_output.ARCHIVE_TRANSCRIPT.get()
        if (transcript and transcript[0] == group_id and send_group_msg_succeeded(data)
                and not chat_archive.outbound_message_id(data)):
            data = {"error": "voice_receipt_missing"}
        draw = draw_command.ARCHIVE_REQUEST.get()
        if (draw and draw.group_id == group_id and send_group_msg_succeeded(data)
                and not chat_archive.outbound_message_id(data)):
            data = {"error": "draw_receipt_missing"}
        if forwarded and data.get("status") == "failed" and "发送转发消息（res_id：" in str(data.get("message") or data.get("wording")):
            # NapCat uploaded the resource but could not confirm its group message.
            data = {**data, "error": "forward_receipt_missing"}
        if requested_forward and send_group_msg_succeeded(data) and not chat_archive.outbound_message_id(data):
            data = {"error": "forward_receipt_missing"}
        if forwarded and data.get("error") == "forward_receipt_missing":
            _forward_retry_after[group_id] = time.monotonic() + 300
        archive_available = text_sending.ARCHIVE_AVAILABLE.get()
        if send_group_msg_succeeded(data) and (archive_available is None or archive_available()):
            archive_outbound_message(group_id, message[0]["data"]["content"] if forwarded else message, data)
        status_code = data.get("status_code") if isinstance(data, dict) else None
        log({
            "type": "send_group_msg",
            "status_code": status_code if type(status_code) is int else None,
            "ok": send_group_msg_succeeded(data) if isinstance(data, dict) else False,
            "onebot_status": _passive_send_status(data.get('status')),
            "retcode": data.get('retcode') if type(data.get('retcode')) is int else None,
            "response_len": len(str(data)) if isinstance(data, dict) else 0,
        })
        return data
    except Exception as exc:
        data = {"error": type(exc).__name__}
        reason = ('timeout' if isinstance(exc, (TimeoutError, httpx.TimeoutException)) else
                  'http_error' if isinstance(exc, httpx.HTTPStatusError) else
                  'network_error' if isinstance(exc, (ConnectionError, httpx.TransportError)) else 'unknown')
        log({"type": "send_group_msg_error", "error": reason})
        return data
    finally:
        ok = send_group_msg_succeeded(data)
        increment_runtime_counter("send_attempts")
        if not ok:
            increment_runtime_counter("send_errors")
        runtime_stat(
            "send_group_msg",
            group_id=group_id,
            duration_ms=runtime_stats.duration_ms(start),
            ok=ok,
            status_code=data.get('status_code') if isinstance(data, dict) and type(data.get('status_code')) is int else None,
            onebot_status=_passive_send_status(data.get('status') if isinstance(data, dict) else None),
            output_len=outbound.message_length(message),
            suppressed_duplicate=False,
        )


def send_group_msg_succeeded(data: dict[str, Any]) -> bool:
    return outbound.send_group_msg_succeeded(data)


def _outbound_key(message: str | list[dict], *, scope: str = "") -> str:
    return outbound.outbound_key(message, scope=scope)


def is_recent_duplicate_outbound(group_id: int, message: str | list[dict], now: float | None = None, window: float = 30.0, *, scope: str = "") -> bool:
    return outbound.is_recent_duplicate_outbound(
        group_id,
        message,
        recent_by_group=_recent_outbound_by_group,
        now=now,
        window=window,
        scope=scope,
    )


def remember_successful_outbound(group_id: int, message: str | list[dict], now: float | None = None, window: float = 30.0, *, scope: str = "") -> None:
    outbound.remember_successful_outbound(
        group_id,
        message,
        recent_by_group=_recent_outbound_by_group,
        now=now,
        window=window,
        scope=scope,
    )


async def reserve_outbound_attempt(group_id: int, message: str | list[dict], duplicate_window: float = 30.0, *, scope: str = "") -> tuple[str, bool]:
    key = _outbound_key(message, scope=scope)
    async with _outbound_lock:
        if is_recent_duplicate_outbound(group_id, message, window=duplicate_window, scope=scope):
            return key, True
        inflight = _outbound_inflight_by_group.setdefault(group_id, set())
        if key in inflight:
            return key, True
        inflight.add(key)
        return key, False


async def finish_outbound_attempt(group_id: int, message: str | list[dict], key: str, succeeded: bool, duplicate_window: float = 30.0, *, scope: str = "") -> None:
    async with _outbound_lock:
        inflight = _outbound_inflight_by_group.setdefault(group_id, set())
        inflight.discard(key)
        if succeeded:
            remember_successful_outbound(group_id, message, window=duplicate_window, scope=scope)


async def send_group_msg_once(group_id: int, message: str | list[dict], duplicate_window: float = 30.0, *, scope: str = "") -> tuple[dict[str, Any], bool]:
    effective_scope = scope or _outbound_dedupe_scope.get()
    key, suppressed = await reserve_outbound_attempt(group_id, message, duplicate_window, scope=effective_scope)
    if suppressed:
        log({"type": "duplicate_outbound_suppressed", "group_id": group_id, "message_len": outbound.message_length(message)})
        increment_runtime_counter("duplicate_outbound_suppressed")
        runtime_stat(
            "send_group_msg",
            group_id=group_id,
            duration_ms=0,
            ok=True,
            output_len=outbound.message_length(message),
            suppressed_duplicate=True,
        )
        return {"ok": True, "suppressed": "duplicate_outbound"}, True
    data: dict[str, Any] = {"ok": False, "error": "send_not_attempted"}
    try:
        data = await send_group_msg(group_id, message)
        return data, False
    finally:
        await finish_outbound_attempt(
            group_id,
            message,
            key,
            send_group_msg_succeeded(data),
            duplicate_window=duplicate_window,
            scope=effective_scope,
        )


async def send_group_msg_rate_limited(group_id: int, message: str | list[dict], *, once: bool = False, duplicate_window: float = 30.0, scope: str = "",
                                      before_send: Callable[[], str] | None = None, text_followup: bool = False) -> tuple[dict[str, Any], bool]:
    global _last_reply_at
    start = runtime_now()
    waited_ms = 0
    data: dict[str, Any] = {"ok": False, "error": "send_not_attempted"}
    suppressed = False
    async with send_lock_for_group(group_id):
        last_reply_at = _last_reply_at_by_group.get(group_id, 0.0)
        interval = min(.6, MIN_SECONDS_BETWEEN_REPLIES) if text_followup else MIN_SECONDS_BETWEEN_REPLIES
        wait = interval - (time.time() - last_reply_at)
        if wait > 0:
            wait_start = runtime_now()
            await asyncio.sleep(wait)
            waited_ms = runtime_elapsed_ms(wait_start)
        suppression_reason = before_send() if before_send is not None else ""
        if suppression_reason:
            data, suppressed = {"ok": True, "suppressed_reason": suppression_reason}, True
        elif once:
            data, suppressed = await send_group_msg_once(group_id, message, duplicate_window=duplicate_window, scope=scope)
        else:
            data = await send_group_msg(group_id, message)
            suppressed = False
        if not suppression_reason and send_group_msg_succeeded(data):
            sent_at = time.time()
            _last_reply_at_by_group[group_id] = sent_at
            _last_reply_at = sent_at
    emit_perf_stat(
        "send_group_msg_rate_limited",
        group_id=group_id,
        duration_ms=runtime_elapsed_ms(start),
        rate_limit_wait_ms=waited_ms,
        ok=not suppressed and send_group_msg_succeeded(data),
        output_len=outbound.message_length(message),
        suppressed_duplicate=suppressed and not suppression_reason,
        suppressed_before_send=bool(suppression_reason),
    )
    return data, suppressed


async def send_immediate_reply(group_id: int, reply: str, event: dict[str, Any], trigger: str, log_type: str, remember_context: bool = False, **extra: Any) -> dict[str, Any]:
    """发送不进普通回复队列的命令回复，统一限速、失败判断和用户冷却标记。"""
    command_epoch = extra.pop("_command_epoch", None)
    def _check_immediate_send() -> str:
        if command_epoch is not None and _reply_trace_epochs.get(group_id, 0) != command_epoch:
            return "command_source_changed"
        return "blocked_user" if not sender_access_permitted(event) else ""
    if REPLY_PREFIX:
        reply = REPLY_PREFIX + reply
    data, _suppressed = await send_group_msg_rate_limited(group_id, reply, before_send=_check_immediate_send)
    if _suppressed:
        return {"ok": True, "replied": False, "ignored": data.get("suppressed_reason", "blocked_user"), "trigger": trigger}
    if not send_group_msg_succeeded(data):
        log({
            "type": f"{log_type}_send_failed",
            "group_id": group_id,
            "user_id": event.get("user_id"),
            "error": _passive_send_status(data.get('error') if isinstance(data, dict) else None),
            "status_code": data.get('status_code') if isinstance(data, dict) and type(data.get('status_code')) is int else None,
            "onebot_status": _passive_send_status(data.get('status') if isinstance(data, dict) else None),
        })
        return {"ok": False, "replied": False, "trigger": trigger, "error": "send_failed", "response": data}
    if remember_context:
        remember_bot_reply(group_id, reply, event.get("self_id"))
    mark_user_replied(group_id, event.get("user_id"))
    log({"type": f"{log_type}_reply_sent", "group_id": group_id, "user_id": event.get("user_id"), **extra})
    return {"ok": True, "replied": True, "trigger": trigger, **extra}


def runtime_dialogue_application_context(group_id=None) -> dialogue_frame.ApplicationContext:
    """Inject current runtime owners without freezing bridge globals."""
    return dialogue_frame.ApplicationContext(
        message_to_text=lambda message, include_at: message_to_text(message, include_at=include_at,
            **({'bot_qq': bot_id_for_group(group_id)} if telegram_adapter.is_telegram_group(group_id) else {})),
        group_id_from_event=lambda event: group_id_from_event(event, default=None),
        sender_name_from_event=lambda event: _sender_name(event),
        message_id_from_event=lambda event: message_id_from_event(event),
        reply_context_from_event=lambda event: reply_context_from_event(event),
        segment_type_counts_from_event=lambda event: runtime_stats.segment_type_counts(event.get("message")),
        recent_messages_for_group=lambda group_id: recent_messages_for_group(group_id),
        is_bot_context_item=lambda item: context_store.is_bot_context_item(item),
        is_pending_bot_context_item=lambda item: (
            context_store.is_pending_bot_context_item(item)
        ),
        is_at_bot=lambda event: is_at_me(event),
        is_reply_to_bot=lambda event: is_reply_to_me(event),
        is_name_mention=lambda event: is_name_mention(event),
        media_context_available=lambda value: direct_media_context_available(value),
        bot_id=bot_id_for_group(group_id),
    )


def build_runtime_conversation_frame(
    queued_intent: dict[str, Any],
    *,
    route: dialogue_frame.DialogueRoute,
    trigger: object,
    current_user_text: object | None = None,
    prompt_user_text: object | None = None,
    search_user_text: object | None = None,
    base_context_text: object | None = None,
    initial_media_context: object = "（当前消息没有图片识别结果）",
    media_pending: object = False,
) -> dialogue_frame.ConversationFrame | None:
    """Attach one private typed entry frame without affecting legacy control."""
    try:
        queued_intent.pop("_conversation_frame", None)
        event = queued_intent.get("event")
        if type(event) is not dict:
            return None
        if current_user_text is None:
            derived_text = message_to_text(event.get("message"), bot_qq=bot_id_for_event(event), include_at=False)
            current_user_text = derived_text
            prompt_user_text = derived_text
            search_user_text = derived_text
            base_context_text = derived_text or "（非文本消息）"
        app_context = runtime_dialogue_application_context(event.get("group_id"))
        snapshot = queued_intent.get("_reply_context_snapshot")
        if type(snapshot) is reply_actions.ContextSnapshot and snapshot.targets.matches(event):
            app_context = replace(app_context, recent_messages_for_group=lambda gid:
                list(snapshot.messages) if gid == snapshot.targets.group_id else [])
        frame = dialogue_frame.build_conversation_frame(
            app_context,
            event=event,
            route=route,
            trigger=trigger,
            current_user_text=current_user_text,
            prompt_user_text=(
                current_user_text if prompt_user_text is None else prompt_user_text
            ),
            search_user_text=(
                current_user_text if search_user_text is None else search_user_text
            ),
            base_context_text=(
                current_user_text if base_context_text is None else base_context_text
            ),
            initial_media_context=initial_media_context,
            media_pending=media_pending,
        )
        queued_intent["_conversation_frame"] = frame
        return frame
    except Exception:
        queued_intent.pop("_conversation_frame", None)
        return None


def record_direct_reply_runtime_result(group_id: int, event: dict[str, Any], *, trigger: str, result: dict[str, Any], output_len: int, duration_start: float, perf: dict[str, Any] | None = None) -> None:
    perf = perf or {}
    trace_reply_event(event, "completed", result=result, timings=perf,
        status=("failed" if result.get("generation_failed") or result.get("error") else
                "sent" if result.get("replied") else result.get("ignored") or "completed"))
    interaction_id = str(perf.get("interaction_id") or "")
    if result.get("replied"):
        increment_runtime_counter("direct_replies_sent")
    if result.get("generation_failed"):
        increment_runtime_counter("direct_generation_failures")
    if result.get("error") == "send_failed":
        increment_runtime_counter("direct_send_errors")
    emit_perf_stat(
        "direct_reply_result",
        interaction_id=interaction_id,
        group_id=group_id,
        user_hash=runtime_user_hash(event.get("user_id")),
        trigger=trigger,
        ok=bool(result.get("ok")),
        replied=bool(result.get("replied")),
        generation_failed=bool(result.get("generation_failed")),
        send_failed=result.get("error") == "send_failed",
        failure_notice_sent=bool(result.get("failure_notice_sent")),
        ignored=result.get("ignored") or "",
        suppressed_duplicate=result.get("ignored") == "duplicate_outbound",
        output_len=output_len,
        queue_remaining=result.get("queue_remaining", reply_queue_size(group_id)),
        direct_model_profile=runtime_stats.normalize_label(perf.get("direct_model_profile") or "standard", default="standard", max_len=16),
        direct_model_override=bool(perf.get("direct_model_override")),
        coalesced_count=perf.get("coalesced_count", 1),
        coalesce_window_ms=perf.get("coalesce_window_ms", 0),
        queue_wait_ms=perf.get("queue_wait_ms", 0),
        prompt_build_ms=perf.get("prompt_build_ms", 0),
        search_ms=perf.get("search_ms", 0),
        generation_ms=perf.get("generation_ms", 0),
        e2e_ms=perf.get("e2e_ms", 0),
        duration_ms=runtime_stats.duration_ms(duration_start),
    )


async def wait_direct_ocr_task(queued_intent: dict[str, Any], *, wait_ms: int) -> dict[str, Any]:
    return await direct_agent_runtime.wait_direct_ocr_task(_rt, queued_intent, wait_ms=wait_ms)

async def generate_direct_agent_reply(
    prompt: str, group_id: int, event: dict[str, Any], queued_intent: dict[str, Any],
    question: str, *, strong: bool = False,
) -> tuple[dict[str, Any], dict[str, Any]]:
    return await direct_agent_runtime.generate_direct_agent_reply(_rt, prompt, group_id, event, queued_intent, question, strong=strong)

async def process_direct_reply_intent(group_id: int, queued_intent: dict[str, Any]) -> dict[str, Any]:
    if queued_intent.get('_trigger_recalled'):
        return {'ok': True, 'replied': False, 'ignored': 'direct_message_recalled'}
    with telegram_adapter.event_topic(queued_intent.get('event') or {}):
        return await direct_agent_runtime.process_direct_reply_intent(_rt, group_id, queued_intent)

async def _process_direct_reply_intent(group_id: int, queued_intent: dict[str, Any], *, pending_id: str) -> dict[str, Any]:
    return await direct_agent_runtime._process_direct_reply_intent(_rt, group_id, queued_intent, pending_id=pending_id)


async def wait_direct_coalesce_window(group_id: int) -> None:
    window_ms = max(0, int(DIRECT_COALESCE_WINDOW_MS or 0))
    if window_ms <= 0:
        return
    if reply_queue_size_by_kind(group_id, "direct") <= 0:
        return
    await asyncio.sleep(window_ms / 1000.0)


async def process_one_reply_intent(group_id: int) -> dict[str, Any]:
    async with reply_lock_for_group(group_id):
        await wait_direct_coalesce_window(group_id)
        queued_intent = dequeue_reply_intent(group_id)
        if queued_intent is None:
            return {"ok": True, "ignored": "reply_queue_empty"}

        kind = str(queued_intent.get("kind") or "")
        interaction_id = str(queued_intent.get("_perf_interaction_id") or "")
        queue_wait_ms = runtime_elapsed_ms(queued_intent.get("_perf_enqueued_at"))
        queued_intent["_reply_started"] = True
        queued_intent["_direct_reply_started"] = kind == "direct"
        queued_intent["_perf_queue_wait_ms"] = queue_wait_ms
        emit_perf_stat(
            "reply_intent_dequeued",
            group_id=group_id,
            interaction_id=interaction_id,
            kind=kind,
            coalesced_count=reply_queue.coalesced_count(queued_intent),
            coalesce_window_ms=int(queued_intent.get("_coalesced_window_ms") or 0),
            queue_wait_ms=queue_wait_ms,
            direct_queue_size=reply_queue_size_by_kind(group_id, "direct"),
        )
        if kind == "direct":
            return await process_direct_reply_intent(group_id, queued_intent)

        return {"ok": True, "ignored": "unknown_reply_intent", "kind": kind}


async def process_reply_intent(group_id: int, intent: dict[str, Any]) -> dict[str, Any]:
    """Compatibility wrapper: process one queued reply intent immediately."""
    return await process_one_reply_intent(group_id)


def reply_worker_idle(group_id: int) -> bool:
    task = _reply_workers_by_group.get(group_id)
    return task is None or task.done()


async def drain_reply_queue(group_id: int) -> None:
    cancelled = False
    worker_start = runtime_now()
    processed_count = 0
    error_count = 0
    log({"type": "reply_worker_started", "group_id": group_id})
    emit_perf_stat("reply_worker_started", group_id=group_id, direct_queue_size=reply_queue_size_by_kind(group_id, "direct"))
    try:
        while True:
            result = await process_one_reply_intent(group_id)
            log({
                "type": "reply_worker_processed",
                "group_id": group_id,
                "ok": bool(result.get("ok")),
                "ignored": result.get("ignored") or "",
                "error": result.get("error") or "",
                "generation_failed": bool(result.get("generation_failed")),
                "failure_notice_sent": bool(result.get("failure_notice_sent")),
                "queue_remaining": result.get("queue_remaining"),
            })
            if result.get("ignored") == "reply_queue_empty":
                break
            processed_count += 1
            if not result.get("ok", True):
                error_count += 1
    except asyncio.CancelledError:
        cancelled = True
        raise
    except Exception as exc:
        error_count += 1
        log({"type": "reply_worker_error", "group_id": group_id, "error": type(exc).__name__})
    finally:
        current = asyncio.current_task()
        if _reply_workers_by_group.get(group_id) is current:
            _reply_workers_by_group.pop(group_id, None)
        queue_remaining = reply_queue_size(group_id)
        log({"type": "reply_worker_drained", "group_id": group_id, "queue_remaining": queue_remaining})
        emit_perf_stat(
            "reply_worker_drained",
            group_id=group_id,
            duration_ms=runtime_elapsed_ms(worker_start),
            processed_count=processed_count,
            error_count=error_count,
            queue_remaining=queue_remaining,
            direct_queue_size=reply_queue_size_by_kind(group_id, "direct"),
        )
        if not cancelled and not _shutting_down and queue_remaining > 0 and reply_worker_idle(group_id):
            ensure_reply_worker(group_id)


def ensure_reply_worker(group_id: int) -> dict[str, Any]:
    task = _reply_workers_by_group.get(group_id)
    if task is not None and not task.done():
        return {
            "ok": True,
            "queued": True,
            "group_id": group_id,
            "queue_size": reply_queue_size(group_id),
            "worker": "already_running",
        }
    task = asyncio.create_task(drain_reply_queue(group_id))
    _reply_workers_by_group[group_id] = task
    log({"type": "reply_worker_scheduled", "group_id": group_id, "queue_size": reply_queue_size(group_id)})
    return {
        "ok": True,
        "queued": True,
        "group_id": group_id,
        "queue_size": reply_queue_size(group_id),
        "worker": "scheduled",
    }


async def wait_reply_worker(group_id: int) -> None:
    task = _reply_workers_by_group.get(group_id)
    if task is not None:
        await task


async def wait_context_compaction_tasks(group_id: int | None = None) -> None:
    tasks = [
        task
        for task_group_id, task in list(_context_compaction_tasks_by_group.items())
        if group_id is None or task_group_id == group_id
    ]
    if not tasks:
        return
    await asyncio.gather(*tasks, return_exceptions=True)


async def wait_ocr_direct_tasks(group_id: int | None = None) -> None:
    if group_id is None:
        tasks = list(_ocr_direct_tasks)
    else:
        tasks = list(_ocr_direct_tasks_by_group.get(group_id) or ())
    if not tasks:
        return
    await asyncio.gather(*tasks, return_exceptions=True)


async def wait_ocr_context_tasks(group_id: int | None = None) -> None:
    if group_id is None:
        tasks = list(_ocr_context_tasks)
    else:
        tasks = list(_ocr_context_tasks_by_group.get(group_id) or ())
    if not tasks:
        return
    await asyncio.gather(*tasks, return_exceptions=True)


# Scheduled speech is explicit operator configuration, separate from ambient admission.
SCHEDULED_SPEECH_ENABLED = config_utils.parse_bool(os.getenv("SCHEDULED_SPEECH_ENABLED", "false"))
SCHEDULED_SPEECH_FILE = Path(os.getenv("SCHEDULED_SPEECH_FILE", str(GROUP_CONFIG_DIR / "scheduled_speech.json")))
SCHEDULED_SPEECH_STATE = Path(os.getenv("SCHEDULED_SPEECH_STATE", str(BASE_DIR / "data/scheduled_speech.sqlite3")))
_scheduled_speech: scheduled_speech.Scheduler | None = None


async def dispatch_scheduled_speech(job, slot, valid) -> str:
    group_id = job.group_id
    epoch = _reply_trace_epochs.get(group_id, 0)

    def available():
        return (SCHEDULED_SPEECH_ENABLED and valid() and group_access_enabled(group_id)
                and _reply_trace_epochs.get(group_id, 0) == epoch)

    if not available():
        return "skipped"
    recent = list(recent_messages_for_group(group_id))
    if scheduled_speech.should_skip_cold_group(recent):
        return "skipped"
    prompt = scheduled_speech.prompt(job, slot, persona_bundle_for_prompt(group_id),
                                    recent_context=scheduled_speech.recent_context_snippet(recent, limit=5))
    result = await asyncio.to_thread(generate_direct_text_result, prompt, group_id,
                                     use_context=False, purpose="scheduled_reminder")
    if not result.get("ok") or not result.get("text"):
        return "failed"
    clean = review_generated_reply(str(result["text"]))
    if not clean.strip():
        return "failed"
    text = plain_text_reply(finalize_direct_reply(clean))
    if not text:
        return "failed"
    if not available():
        return "skipped"
    message = outbound.forward_long_reply(outbound.text_segments(text), text=text, self_id=bot_id_for_group(group_id))
    status = await _send_scheduled_message(group_id, message, text, "操作员配置的定时提醒", available)
    return 'failed' if status == 'delivery_unknown' else status


async def dispatch_user_reminder(reminder: scheduled_speech.UserReminder, slot: str, valid) -> str:
    group_id = reminder.group_id

    def available():
        return SCHEDULED_SPEECH_ENABLED and valid() and group_access_enabled(group_id)

    if not available():
        return "skipped"
    secrets = tuple(text_utils.collect_env_secrets(os.environ))
    if text_utils.contains_authentication_secret(reminder.message, extra_secrets=secrets):
        return "failed"
    prompt = scheduled_speech.reminder_prompt(reminder, slot, persona_bundle_for_prompt(group_id))
    try:
        result = await asyncio.to_thread(generate_direct_text_result, prompt, group_id,
                                         use_context=False, purpose="user_reminder")
    except Exception:
        result = {}
    clean = review_generated_reply(str(result.get("text") or "")) if result.get("ok") else ""
    text = plain_text_reply(finalize_direct_reply(clean)) if clean.strip() else ""
    if not text or text_utils.contains_authentication_secret(text, extra_secrets=secrets):
        text = f"提醒时间到啦：{scheduled_speech._line(reminder.message)}"
    text = text_utils.clip_context_text(text, 180)
    segments = [{"type": "at", "data": {"qq": reminder.creator_id}}, {"type": "text", "data": {"text": " " + text}}]
    return await _send_scheduled_message(group_id, segments, f"@{reminder.creator_name} {text}", "群友设置的定时提醒", available)


async def _send_scheduled_message(group_id, message, text, annotation, available):
    if not available():
        return "skipped"
    token = text_sending.ARCHIVE_AVAILABLE.set(available)
    try:
        data, suppressed = await send_group_msg_rate_limited(group_id, message,
            before_send=lambda: "scheduled_speech_unavailable" if not available() else "")
    finally:
        text_sending.ARCHIVE_AVAILABLE.reset(token)
    if suppressed:
        return "skipped"
    message_id = chat_archive.outbound_message_id(data)
    if not send_group_msg_succeeded(data):
        return "failed" if outbound.definitely_rejected(data) else "delivery_unknown"
    if not message_id:
        return "delivery_unknown"
    if available():
        remember_bot_reply(group_id, text, bot_id_for_group(group_id))
        item = recent_messages_for_group(group_id)[-1]
        item["message_id"] = message_id
        item["annotation"] = annotation
        if CONTEXT_PERSIST_ENABLED:
            await save_context_cache_async()
    return "sent"


@asynccontextmanager
async def app_lifespan(app: FastAPI):
    global _scheduled_speech, _shutting_down
    _shutting_down = False
    availability_task = None
    availability_recorder = None
    watchdog = loop_watchdog.LoopWatchdog(loop_watchdog.timeout_from_value(
        os.getenv("EVENT_LOOP_WATCHDOG_SECONDS", "0"),
    ))
    if AVAILABILITY_STORE.path is not None:
        availability_recorder = availability.AvailabilityRecorder(AVAILABILITY_STORE)

        def observe_connection(status):
            availability_recorder.submit({"enabled": ONEBOT_REVERSE_WS_ENABLED, **status})

        async def checkpoint_availability():
            while True:
                await asyncio.sleep(5)
                snapshot = {"enabled": ONEBOT_REVERSE_WS_ENABLED, **ONEBOT_REVERSE_WS.status()}
                # Snapshot order/time belongs to this loop; disk I/O does not.
                availability_recorder.submit(snapshot)

        availability_recorder.start({"enabled": ONEBOT_REVERSE_WS_ENABLED, **ONEBOT_REVERSE_WS.status()})
        ONEBOT_REVERSE_WS.on_status = observe_connection
        availability_task = asyncio.create_task(checkpoint_availability())
    try:
        watchdog.start()
        if TELEGRAM_ENABLED and TELEGRAM_BOT_TOKEN:
            await TELEGRAM_RUNTIME.start(process_onebot_event, apply_edited_group_message)
        if SCHEDULED_SPEECH_ENABLED:
            _scheduled_speech = scheduled_speech.Scheduler(SCHEDULED_SPEECH_FILE, SCHEDULED_SPEECH_STATE,
                dispatch=dispatch_scheduled_speech, remind_send=dispatch_user_reminder, record=log,
                user_permitted=lambda gid, uid: sender_access_permitted({'group_id': gid, 'user_id': uid, 'message_type': 'group'}))
            _scheduled_speech.start()
        yield
    finally:
        _shutting_down = True
        if TELEGRAM_ENABLED and TELEGRAM_BOT_TOKEN:
            await TELEGRAM_RUNTIME.close()
        if _scheduled_speech is not None:
            await _scheduled_speech.close()
            _scheduled_speech = None
        watchdog.stop()
        if _atmosphere_observer is not None:
            await _atmosphere_observer.close()
        inflight_tasks = [
            task
            for task in (
                *list(_reply_workers_by_group.values()),
                *list(_ocr_direct_tasks),
                *list(_ocr_context_tasks),
                *list(_meme_inflight_tasks),
                *list(_context_compaction_tasks_by_group.values()),
            )
            if isinstance(task, asyncio.Task) and not task.done()
        ]
        for task in inflight_tasks:
            task.cancel()
        if inflight_tasks:
            _, still_pending = await asyncio.wait(inflight_tasks, timeout=3.0)
            for task in still_pending:
                task.cancel()
        await SPEAK_QUEUE.close()
        await DRAW_FLIGHT.close()
        await FUN_JOBS.close()
        ONEBOT_REVERSE_WS.on_status = None
        if availability_task is not None:
            availability_task.cancel()
            await asyncio.gather(availability_task, return_exceptions=True)
            await asyncio.to_thread(availability_recorder.stop)
        if _admin_operation_tasks:
            done, pending = await asyncio.wait(tuple(_admin_operation_tasks), timeout=ADMIN_OPERATION_TIMEOUT_SECONDS)
            for task in pending:
                task.cancel()


def voice_greeting_permitted(group_id: int) -> bool:
    return bool(VOICE_OUTPUT_SETTINGS.active(group_id) and group_access_enabled(group_id)
        and is_allowed_group({"message_type": "group", "group_id": group_id})
        and not (CONVERSATION_VIEW_ENABLED and conversation_view_scope_permits(group_id)))


async def send_voice_greeting(group_id: int, message: list[dict], transcript: str) -> dict:
    epoch = _reply_trace_epochs.get(group_id, 0)
    token = voice_output.ARCHIVE_TRANSCRIPT.set((group_id, transcript))
    try:
        data, suppressed = await send_group_msg_rate_limited(group_id, message, once=True, scope="voice-group-greeting",
            before_send=lambda: "voice_disabled" if not voice_greeting_permitted(group_id)
            or _reply_trace_epochs.get(group_id, 0) != epoch else "")
    finally:
        voice_output.ARCHIVE_TRANSCRIPT.reset(token)
    if suppressed:
        return {"status": "failed", "retcode": 1}
    if send_group_msg_succeeded(data) and chat_archive.outbound_message_id(data) and _reply_trace_epochs.get(group_id, 0) == epoch:
        remember_bot_reply(group_id, transcript, bot_id_for_group(group_id))
        item = recent_messages_for_group(group_id)[-1]
        item["message_id"] = chat_archive.outbound_message_id(data)
        item["annotation"] = "操作员授权的打招呼语音；正文为语音合成输入文本"
        if CONTEXT_PERSIST_ENABLED:
            await save_context_cache_async()
    return data


app = FastAPI(title="QQ Bot Bridge", lifespan=app_lifespan)
app.include_router(voice_group_greeting.router(voice_group_greeting.Greeting(
    BASE_DIR / "deploy/voice/.runtime", permitted=voice_greeting_permitted, send=send_voice_greeting),
    lambda: ONEBOT_ACCESS_TOKEN))
app.include_router(voice_private_smoke.router(
    voice_private_smoke.Probe(BASE_DIR / "deploy/voice/.runtime", ONEBOT_REVERSE_WS),
    lambda: ONEBOT_ACCESS_TOKEN,
))


class _DuplicateAdminField(ValueError):
    pass


def _reject_duplicate_admin_fields(pairs):
    result = {}
    for key, value in pairs:
        if type(key) is not str or key in result:
            raise _DuplicateAdminField("invalid admin request")
        result[key] = value
    return result


@app.middleware("http")
async def content_safe_admin_body_guard(req: Request, call_next):
    path = str(getattr(getattr(req, "url", None), "path", "") or "")
    guarded = (
        path == "/admin/persona"
        or path.startswith("/admin/persona/")
        or path == "/admin/groups"
    )
    if guarded:
        try:
            require_admin_access(req)
        except HTTPException:
            return JSONResponse(status_code=403, content={"detail": "admin endpoint is local-only"})
    if guarded and str(getattr(req, "method", "")).upper() in {"POST", "PUT", "PATCH"}:
        try:
            body = await req.body()
            if len(body) > 128_000:
                raise _DuplicateAdminField("invalid admin request")
            json.loads(body, object_pairs_hook=_reject_duplicate_admin_fields)
        except Exception:
            return JSONResponse(status_code=422, content={"detail": "invalid_admin_request"})
    return await call_next(req)


@app.exception_handler(RequestValidationError)
async def content_safe_validation_error(req: Request, exc: RequestValidationError):
    path = str(getattr(getattr(req, "url", None), "path", "") or "")
    if path.startswith("/admin/"):
        return JSONResponse(status_code=422, content={"detail": "invalid_admin_request"})
    return await request_validation_exception_handler(req, exc)


_last_reply_at = 0.0
_outbound_lock = asyncio.Lock()
_recent_messages: deque[dict[str, Any]] = deque(maxlen=CONTEXT_MAX_MESSAGES)
if CONTEXT_PERSIST_ENABLED:
    load_context_cache()
runtime_stat(
    "bridge_start",
    allowed_group_count=len(ALLOWED_GROUP_IDS),
    target_group_configured=bool(TARGET_GROUP_ID),
    runtime_stats_enabled=RUNTIME_STATS_ENABLED,
    prometheus_enabled=PROMETHEUS_ENABLED,
    prometheus_group_id_label_enabled=PROMETHEUS_INCLUDE_GROUP_ID_LABEL,
    context_persist_enabled=CONTEXT_PERSIST_ENABLED,
    direct_coalesce_window_ms=DIRECT_COALESCE_WINDOW_MS,
)


def require_inbound_auth(req: Request) -> None:
    headers = getattr(req, "headers", {})
    if BRIDGE_INBOUND_TOKEN.strip():
        if app_helpers.request_is_authorized(headers, BRIDGE_INBOUND_TOKEN):
            return
    else:
        client = getattr(req, "client", None)
        if (client is None and not isinstance(req, Request)) or app_helpers.is_loopback_client(getattr(client, "host", None)):
            return
    raise HTTPException(status_code=401, detail="unauthorized")


from qq_hermes_bridge.admin_routes import (AdminGroupRegistrationRequest, AdminMemoryAddRequest, AdminMemoryDeleteRequest, AdminMemoryStrengthenRequest, _StrictAdminModel, AdminHistoryRecoveryRequest, AdminPersonaReplaceRequest, AdminPersonaResetRequest)

def admin_request_is_allowed(req: Request) -> bool:
    return admin_routes.admin_request_is_allowed(_rt, req)

def require_admin_access(req: Request) -> None:
    return admin_routes.require_admin_access(_rt, req)

_admin_group_thread_locks: dict[int, threading.Lock] = {}

_admin_group_thread_locks_guard = threading.Lock()

def _phase9_group_id(value: object) -> int:
    return admin_routes._phase9_group_id(_rt, value)

def _admin_thread_lock(group_id: int) -> threading.Lock:
    return admin_routes._admin_thread_lock(_rt, group_id)

async def _run_phase9_operation(group_id: int, callback, *, on_complete=None) -> tuple[str, Any]:
    return await admin_routes._run_phase9_operation(_rt, group_id, callback, on_complete=on_complete)

def _admin_reply_queue_size_raw(group_id: int) -> int:
    return admin_routes._admin_reply_queue_size_raw(_rt, group_id)

def _admin_group_ids(selected_group_id: int | None = None) -> list[int]:
    return admin_routes._admin_group_ids(_rt, selected_group_id)

def _admin_context_stats_for_group(group_id: int) -> dict[str, Any]:
    return admin_routes._admin_context_stats_for_group(_rt, group_id)

def _admin_group_state(group_id: int) -> dict[str, Any]:
    return admin_routes._admin_group_state(_rt, group_id)

def _admin_memory_summary_for_group(group_id: int) -> dict[str, Any]:
    return admin_routes._admin_memory_summary_for_group(_rt, group_id)

def _admin_naturalness_guard_summary() -> dict[str, Any]:
    return admin_routes._admin_naturalness_guard_summary(_rt)

def admin_api_routes(group_id: int | None = None) -> list[dict[str, Any]]:
    return admin_routes.admin_api_routes(_rt, group_id)

def build_admin_state(group_id: int | None = None) -> dict[str, Any]:
    return admin_routes.build_admin_state(_rt, group_id)

@app.get("/admin", response_class=HTMLResponse)
async def admin_page(req: Request) -> HTMLResponse:
    return await admin_routes.admin_page(_rt, req)

@app.get("/admin/state")
async def admin_state(req: Request, group_id: int | None = None) -> dict[str, Any]:
    return await admin_routes.admin_state(_rt, req, group_id)

@app.get("/admin/reply-traces")
async def admin_reply_traces(req: Request, group_id: int, limit: int = 20) -> dict[str, Any]:
    return await admin_routes.admin_reply_traces(_rt, req, group_id, limit)

@app.get("/admin/model-usage")
async def admin_model_usage(req: Request, hours: int = 24) -> dict[str, Any]:
    return await admin_routes.admin_model_usage(_rt, req, hours)

@app.get("/admin/api-status")
async def admin_api_status(req: Request, group_id: int | None = None) -> dict[str, Any]:
    return await admin_routes.admin_api_status(_rt, req, group_id)

@app.get("/admin/availability")
async def admin_availability(req: Request, hours: int = 24) -> dict[str, Any]:
    return await admin_routes.admin_availability(_rt, req, hours)

@app.get("/admin/reply-traces/{trace_id}")
async def admin_reply_trace(req: Request, trace_id: str, group_id: int) -> dict[str, Any]:
    return await admin_routes.admin_reply_trace(_rt, req, trace_id, group_id)

_admin_group_registration_lock = asyncio.Lock()

@app.post("/admin/groups")
async def admin_register_group(
    req: Request,
    payload: AdminGroupRegistrationRequest,
) -> dict[str, Any]:
    return await admin_routes.admin_register_group(_rt, req, payload)

_history_recovery_groups: set[int] = set()

@app.post("/admin/history/recover")
async def admin_history_recover(req: Request, payload: AdminHistoryRecoveryRequest):
    return await admin_routes.admin_history_recover(_rt, req, payload)

def _admin_memory_group_id(group_id: int | None) -> int:
    return admin_routes._admin_memory_group_id(_rt, group_id)

def _raise_admin_memory_error(exc: Exception) -> None:
    return admin_routes._raise_admin_memory_error(_rt, exc)

@app.get("/admin/memory")
async def admin_memory_list(req: Request, group_id: int | None = None) -> dict[str, Any]:
    return await admin_routes.admin_memory_list(_rt, req, group_id)

@app.post("/admin/memory/add")
async def admin_memory_add(req: Request, payload: AdminMemoryAddRequest) -> dict[str, Any]:
    return await admin_routes.admin_memory_add(_rt, req, payload)

@app.post("/admin/memory/delete")
async def admin_memory_delete(req: Request, payload: AdminMemoryDeleteRequest) -> dict[str, Any]:
    return await admin_routes.admin_memory_delete(_rt, req, payload)

@app.post("/admin/memory/strengthen")
async def admin_memory_strengthen(req: Request, payload: AdminMemoryStrengthenRequest) -> dict[str, Any]:
    return await admin_routes.admin_memory_strengthen(_rt, req, payload)

@app.get("/admin/persona")
async def admin_persona_summary(req: Request, group_id: int) -> dict[str, Any]:
    return await admin_routes.admin_persona_summary(_rt, req, group_id)

@app.post("/admin/persona/replace")
async def admin_persona_replace(req: Request, payload: AdminPersonaReplaceRequest) -> dict[str, Any]:
    return await admin_routes.admin_persona_replace(_rt, req, payload)

@app.post("/admin/persona/reset")
async def admin_persona_reset(req: Request, payload: AdminPersonaResetRequest) -> dict[str, Any]:
    return await admin_routes.admin_persona_reset(_rt, req, payload)

@app.get("/health")
async def health(req: Request) -> dict[str, Any]:
    return await admin_routes.health(_rt, req)

@app.get("/metrics", response_class=PlainTextResponse)
async def prometheus_metrics() -> PlainTextResponse:
    return await admin_routes.prometheus_metrics(_rt)


def select_command_action(event: dict[str, Any], user_text: str, group_id: int | None = None) -> dict[str, Any] | None:
    route_group_id = group_id if group_id is not None else group_id_from_event(event)
    return handlers.command_action_for_text(
        user_text,
        event=event,
        group_id=route_group_id,
        is_context_command_fn=is_context_command,
        is_jrrp_command_fn=is_jrrp_command,
        sender_name_fn=_sender_name,
        build_context_reply_fn=build_context_command_reply,
        build_jrrp_reply_fn=build_jrrp_reply,
    )


def fun_status() -> dict:
    return media_commands_runtime.fun_status(_rt)

def fun_group_enabled(kind: str, group_id: int) -> bool:
    return media_commands_runtime.fun_group_enabled(_rt, kind, group_id)

def fun_request_available(job: fun_commands.Job) -> bool:
    return media_commands_runtime.fun_request_available(_rt, job)

async def fun_notice(event, text, *, epoch, stage="notice"):
    return await media_commands_runtime.fun_notice(_rt, event, text, epoch=epoch, stage=stage)

async def fun_failed(job, reason):
    return await media_commands_runtime.fun_failed(_rt, job, reason)

def prepare_daily_report(job, day, cutoff):
    return media_commands_runtime.prepare_daily_report(_rt, job, day, cutoff)

def prepare_wordcloud(job, cutoff, blocked):
    return media_commands_runtime.prepare_wordcloud(_rt, job, cutoff, blocked)

def generate_daily_report(job, snapshot):
    return media_commands_runtime.generate_daily_report(_rt, job, snapshot)

async def process_fun_request(job):
    return await media_commands_runtime.process_fun_request(_rt, job)

async def submit_fun_command(event):
    return await media_commands_runtime.submit_fun_command(_rt, event)

def draw_status() -> dict[str, Any]:
    return media_commands_runtime.draw_status(_rt)

def draw_request_available(job: draw_command.Request) -> bool:
    return media_commands_runtime.draw_request_available(_rt, job)

def record_text_tool_external_output(event: dict, data: dict, suppressed: bool, text: str) -> None:
    return media_commands_runtime.record_text_tool_external_output(_rt, event, data, suppressed, text)

async def draw_notice(event: dict[str, Any], text: str, *, epoch: int) -> dict[str, Any]:
    return await media_commands_runtime.draw_notice(_rt, event, text, epoch=epoch)

async def draw_request_failed(job: draw_command.Request, reason: str, *, stage: str = "") -> None:
    return await media_commands_runtime.draw_request_failed(_rt, job, reason, stage=stage)

async def prepare_draw_reference_pngs(job: draw_command.Request) -> list[bytes]:
    return await media_commands_runtime.prepare_draw_reference_pngs(_rt, job)


async def prepare_draw_prompt(job: draw_command.Request, content: str) -> str:
    # One shared deadline includes quote lookup, local context, tools and both
    # model turns. No stage starts a fresh preparation budget.
    return await media_commands_runtime.prepare_draw_prompt(_rt, job, content)

async def process_draw_request(job: draw_command.Request) -> None:
    return await media_commands_runtime.process_draw_request(_rt, job)

async def execute_draw_request(job: draw_command.Request) -> None:
    return await media_commands_runtime.execute_draw_request(_rt, job)

def submit_draw_tool(event: dict[str, Any], args: dict, *, epoch: int, image_refs=()) -> str:
    return media_commands_runtime.submit_draw_tool(_rt, event, args, epoch=epoch, image_refs=image_refs)

async def submit_draw_command(event: dict[str, Any]) -> dict[str, Any]:
    return await media_commands_runtime.submit_draw_command(_rt, event)

async def speak_notice(event: dict[str, Any], text: str, *, epoch: int) -> dict[str, Any]:
    return await media_commands_runtime.speak_notice(_rt, event, text, epoch=epoch)

def speak_request_available(job: speak_command.Request) -> bool:
    return media_commands_runtime.speak_request_available(_rt, job)

async def speak_request_failed(job: speak_command.Request, reason: str) -> None:
    return await media_commands_runtime.speak_request_failed(_rt, job, reason)

async def process_speak_request(job: speak_command.Request) -> None:
    return await media_commands_runtime.process_speak_request(_rt, job)

def submit_speak_tool(event: dict[str, Any], args: dict, *, epoch: int) -> str:
    return media_commands_runtime.submit_speak_tool(_rt, event, args, epoch=epoch)

async def enqueue_speak_command(event: dict[str, Any]) -> dict[str, Any]:
    return await media_commands_runtime.enqueue_speak_command(_rt, event)

async def send_action_tool_result(event: dict, text: str, *, epoch: int, tool: str) -> dict:
    return await media_commands_runtime.send_action_tool_result(_rt, event, text, epoch=epoch, tool=tool)

async def sing_song_action(event: dict, group: int, args: dict, targets, epoch: int, marker, accept_text) -> dict:
    return await media_commands_runtime.sing_song_action(_rt, event, group, args, targets, epoch, marker, accept_text)

async def execute_group_action_tool(event: dict, name: str, args: dict, *, targets,
                                    outputs: action_tools.Outputs, epoch: int, accept_meme_text=None) -> str:
    return await media_commands_runtime.execute_group_action_tool(_rt, event, name, args, targets=targets, outputs=outputs, epoch=epoch, accept_meme_text=accept_meme_text)

async def build_stat_command_reply(group_id: int, event: dict[str, Any]) -> str:
    return await media_commands_runtime.build_stat_command_reply(_rt, group_id, event)

async def execute_command_action(group_id: int | None, event: dict[str, Any], command_action: dict[str, Any]) -> dict[str, Any]:
    return await media_commands_runtime.execute_command_action(_rt, group_id, event, command_action)


def select_direct_route_action(
    event: dict[str, Any],
    user_text: str,
    media_context: str = "",
    *,
    group_id: int | None = None,
    ocr_task: asyncio.Task | None = None,
    base_context_text: str = "",
    message_identity: dict[str, str] | None = None,
) -> dict[str, Any]:
    route_group_id = group_id if group_id is not None else group_id_from_event(event)
    if is_at_me(event) and matches_event_text(event, user_text):
        user_text = speaker_identity.prompt_message_text(event["message"], account_roster_for_event(event), omit_self_at=True)
    return handlers.direct_action_for_event(
        event,
        user_text=user_text,
        skip_unclear_mentions=SKIP_UNCLEAR_MENTIONS and not event.get("_atmosphere_entry"),
        should_skip_unclear_mention_fn=lambda text: should_skip_unclear_mention(
            message_to_text(event.get("message"), bot_qq=bot_id_for_event(event), include_at=False)
            if isinstance(event.get("message"), list) else text
        ),
        should_rate_limit_fn=should_rate_limit_direct_enqueue,
        group_id_fn=lambda _event: route_group_id,
        is_reply_to_me_fn=is_reply_to_me,
        is_at_me_fn=is_at_me,
        is_name_mention_fn=is_name_mention,
        enqueue_reply_intent_fn=enqueue_reply_intent,
        log_fn=log,
        media_context=media_context,
        ocr_task=ocr_task,
        base_context_text=base_context_text,
        message_identity=message_identity,
    )


async def execute_route_action(action: dict[str, Any]) -> dict[str, Any]:
    if action.get("kind") == "process_reply_intent":
        return ensure_reply_worker(action["group_id"])
    return action


@app.post("/onebot")
async def onebot_event(req: Request) -> dict[str, Any]:
    require_inbound_auth(req)
    event = await req.json()
    return await process_qq_event(event)


def _qq_segments_have_tgfile(message: Any) -> bool:
    if not isinstance(message, (list, str)):
        return False
    for seg in message_content.segments(message):
        if seg.get('type') == 'text':
            continue
        data = seg.get('data')
        if isinstance(data, dict):
            if any(isinstance(v, str) and v.startswith('tgfile:') for v in data.values()):
                return True
            if _qq_segments_have_tgfile(data.get('message')):
                return True
    return False


async def process_qq_event(event):
    if isinstance(event, dict):
        if telegram_adapter.is_telegram_group(event.get('group_id')):
            return {'ok': True, 'ignored': 'other_group'}
        uploaded = event.get('file')
        if (_qq_segments_have_tgfile(event.get('message'))
                or (isinstance(uploaded, dict) and any(isinstance(v, str) and v.startswith('tgfile:') for v in uploaded.values()))):
            return {'ok': True, 'ignored': 'invalid_media'}
    return await process_onebot_event(event)


@app.websocket("/onebot/v11/ws")
async def onebot_reverse_socket(socket: WebSocket):
    await ONEBOT_REVERSE_WS.serve(
        socket, token=ONEBOT_ACCESS_TOKEN, bot_id=BOT_QQ,
        enabled=ONEBOT_REVERSE_WS_ENABLED, on_event=process_qq_event,
    )


@app.get("/onebot/v11/status")
async def onebot_reverse_status(req: Request):
    if not ONEBOT_ACCESS_TOKEN or not app_helpers.request_is_authorized(req.headers, ONEBOT_ACCESS_TOKEN):
        raise HTTPException(status_code=401, detail="unauthorized")
    return {"enabled": ONEBOT_REVERSE_WS_ENABLED, **ONEBOT_REVERSE_WS.status()}


@app.get("/telegram/status")
async def telegram_status(req: Request):
    if not any(token and app_helpers.request_is_authorized(req.headers, token)
               for token in (BRIDGE_INBOUND_TOKEN, ONEBOT_ACCESS_TOKEN)):
        raise HTTPException(status_code=401, detail="unauthorized")
    return TELEGRAM_RUNTIME.status()


def _screen_recalled_event(group_id, event):
    recalled = _recent_recalls.get(group_id)
    if not recalled:
        return True
    if message_id_from_event(event) in recalled:
        return False
    for segment in onebot.reply_segments(event):
        data = segment.get('data')
        target = onebot.reply_segment_message_id(data) if isinstance(data, dict) else ''
        if target in recalled:
            reply_resolution.scrub_quote(event, target)
    return True


async def apply_edited_group_message(event):
    if not is_allowed_group(event):
        return
    gid = event['group_id']
    mid = str(event['message_id'])
    if not _screen_recalled_event(gid, event):
        return
    raw_text = message_to_text(event['message'], include_at=False, bot_qq=bot_id_for_event(event))
    clipped = text_utils.clip_context_text(raw_text or '（非文本消息）', CONTEXT_MAX_CHARS_PER_MESSAGE)
    def edit_record(record):
        record['text'] = clipped
        if 'text_without_ocr' in record:
            record['text_without_ocr'] = clipped
        record['mentions'] = list(onebot.mentioned_account_ids(event['message']))
        record['real_at_bot'] = is_at_me(event)

    item = recent_message_by_id(gid, mid)
    if item is not None:
        edit_record(item)
        _sync_legacy_recent_messages(gid)
    _reply_trace_epochs[gid] = _reply_trace_epochs.get(gid, 0) + 1
    for intent in _reply_queue_by_group.get((gid, 'direct'), ()):
        remove = False
        for member in reply_queue.members(intent):
            current = member.get('event') or {}
            snapshot = member.get('_reply_context_snapshot')
            targets = member.get('_reply_action_targets')
            if message_id_from_event(current) == mid:
                current = {**current, 'message': event['message']}
                current.pop('raw_message', None)
                member.update(event=current, user_text=message_to_text(current['message'], bot_qq=bot_id_for_event(current)), base_context_text=raw_text)
                if not should_trigger_direct_reply(current) and not intent.get('_speech_opportunity'):
                    remove = True
                    continue
                targets = reply_action_targets_for_event(current, raw_text)
                member['_reply_action_targets'] = targets
                if not intent.get('_speech_opportunity'):
                    member['trigger'] = 'at' if is_at_me(current) else 'reply_to_bot' if is_reply_to_me(current) else 'name'
            elif isinstance(snapshot, reply_actions.ContextSnapshot):
                targets = replace(snapshot.targets, messages=tuple((handle, msg_id, author, clipped[:240] if msg_id == mid else preview, relation)
                    for handle, msg_id, author, preview, relation in snapshot.targets.messages))
            if isinstance(snapshot, reply_actions.ContextSnapshot):
                records = []
                for record in snapshot.messages:
                    if message_id_from_event(record) == mid:
                        record = dict(record)
                        edit_record(record)
                    records.append(record)
                member['_reply_context_snapshot'] = replace(snapshot, targets=targets, messages=tuple(records))
                member['_reply_action_targets'] = targets
        if remove:
            reply_queue.remove_member(intent, mid)
        else:
            reply_queue.refresh(intent)
    if item is not None and CONTEXT_PERSIST_ENABLED:
        await save_context_cache_async()


async def process_moderation_command(event: dict[str, Any], command: tuple) -> dict[str, Any]:
    action, target = command
    group = event["group_id"]
    if not mark_event_seen(event):
        return {"ok": True, "ignored": "duplicate_event"}
    if not bot_admin(event):
        message = "只有机器人管理员可以使用这个命令。"
    elif target is None:
        message = "请使用 /屏蔽 @用户 或 /取消屏蔽 @用户，每次指定一位群友。"
    elif target in (TELEGRAM_ADMIN_IDS if telegram_adapter.is_telegram_group(group) else BOT_ADMIN_IDS) or target == group_moderation.account(event.get("self_id")):
        message = "不能屏蔽机器人或机器人管理员。"
    else:
        try:
            changed = await GROUP_MODERATION.change(group, target, blocked=action == "block")
            message = (("已在本群屏蔽该用户。" if changed else "该用户已被本群屏蔽。") if action == "block"
                       else ("已取消本群对该用户的屏蔽。" if changed else "该用户未被本群屏蔽。"))
        except group_moderation.Unavailable:
            message = "屏蔽设置暂时无法保存，请稍后再试。"
    data, suppressed = await send_group_msg_rate_limited(group,
        [{"type": "reply", "data": {"id": message_id_from_event(event)}},
         {"type": "text", "data": {"text": message}}], once=True,
        scope="moderation:" + runtime_interaction_id(event),
        before_send=lambda: "blocked_user" if not sender_access_permitted(event) else "")
    return {"ok": not suppressed and send_group_msg_succeeded(data), "command": action,
            "replied": not suppressed and send_group_msg_succeeded(data)}


async def process_onebot_event(event: dict[str, Any]) -> dict[str, Any]:
    if type(event) is not dict:
        raise HTTPException(status_code=400, detail="invalid event")
    with telegram_adapter.event_topic(event):
        return await _process_group_event(event)


async def _process_group_event(event):
    if event.get("message_type") == "private":
        return {"ok": True, "ignored": "not_group_message"}
    if (event.get("post_type") == "message" and event.get("message_type") == "group"
            and group_access_enabled(event.get("group_id"))):
        try:
            await GROUP_MODERATION.ready()
        except group_moderation.Unavailable:
            return {"ok": False, "ignored": "moderation_unavailable"}
        event["_user_access_revision"] = GROUP_MODERATION.revision(event["group_id"], event.get("user_id"))
        if not sender_access_permitted(event):
            return {"ok": True, "ignored": "blocked_user"}
        management = group_moderation.command(event)
        if management is not None:
            return await process_moderation_command(event, management)
    await initialize_discovered_group(event)
    request_start = runtime_now()
    if event.get("post_type") == "notice" and event.get("notice_type") == "group_upload":
        uploaded = event.get("file")
        if (is_allowed_group({**event, "message_type": "group"}) and isinstance(uploaded, dict)
                and (uploaded.get("name") or uploaded.get("fileName"))
                and any(uploaded.get(key) for key in ("id", "file_id", "fileId", "url"))):
            remember_message({**event, "post_type": "message", "message_type": "group",
                              "message": [{"type": "file", "data": dict(uploaded)}]})
            return {"ok": True, "ignored": "group_upload_recorded"}
    if event.get("post_type") == "notice" and event.get("notice_type") in {"group_recall", "message_recall"}:
        recalled_group = event.get('group_id')
        recalled_id = str(event.get("message_id") or "")
        if type(recalled_group) is not int or not (recalled_group > 0 or telegram_adapter.is_telegram_group(recalled_group)):
            return {'ok': True, 'ignored': 'invalid_group_id'}
        if recalled_id:
            _recent_recalls.setdefault(recalled_group, deque(maxlen=256)).append(recalled_id)
            WEB_SEARCH_RUNTIME.invalidate_subject(recalled_group, recalled_id)
            # Purge this group's transient observations on any source recall.
            if ATMOSPHERE_SETTINGS.enabled and ATMOSPHERE_SETTINGS.send_enabled:
                SPEECH_EXIT_STATE.clear(speech_group_hash(recalled_group))
            _reply_trace_epochs[recalled_group] = _reply_trace_epochs.get(recalled_group, 0) + 1
            if _atmosphere_observer is not None:
                _atmosphere_observer.invalidate(recalled_group)
            SPEAK_QUEUE.invalidate(recalled_group)
            _voice_last_spontaneous_at.pop(recalled_group, None)
            DRAW_FLIGHT.invalidate(recalled_group)
            FUN_JOBS.invalidate(recalled_group)
            try:
                REPLY_TRACE_STORE.clear(recalled_group)
            except Exception:
                REPLY_TRACE_STORE.errors += 1
            for intent in _reply_queue_by_group.get((recalled_group, "direct"), ()):
                for member in reply_queue.members(intent):
                    reply_resolution.scrub_quote(member.get('event') or {}, recalled_id)
                    snapshot = member.get('_reply_context_snapshot')
                    if isinstance(snapshot, reply_actions.ContextSnapshot):
                        member['_reply_context_snapshot'] = snapshot.without(recalled_id)
                        member['_reply_action_targets'] = member['_reply_context_snapshot'].targets
                reply_queue.remove_member(intent, recalled_id)
            context_runtime.forget_message(_rt, recalled_group, recalled_id)
            try:
                async with _meme_write_lock:
                    await asyncio.to_thread(meme_store(recalled_group).revoke_message, recalled_id)
            except (OSError, ValueError, meme_stickers.sqlite3.Error):
                log({'type': 'meme_revoke_failed'})
            if CHAT_ARCHIVE_CONFIG.enabled:
                if await asyncio.to_thread(CHAT_ARCHIVE_SERVICE.revoke_shared, recalled_group, recalled_id) == 'error':
                    log({'type': 'archive_revoke_failed', 'group_id': recalled_group})
            if CONTEXT_PERSIST_ENABLED:
                await save_context_cache_async()
    interaction_id = runtime_interaction_id(event)
    remember_interaction_start(interaction_id, request_start)
    log_record = handlers.event_log_record(event)
    event_record = runtime_event_record({**event, "post_type": log_record["post_type"],
                                        "message_type": log_record["message_type"]})
    emit_perf_stat("interaction_received", interaction_id=interaction_id, duration_ms=runtime_elapsed_ms(request_start), **event_record)
    increment_runtime_counter("events_total")
    if event.get("post_type") == "message" and event.get("message_type") == "group" and is_allowed_group(event):
        increment_runtime_counter("allowed_group_messages")
    runtime_stat("inbound_event", interaction_id=interaction_id, **event_record)
    log(log_record)
    if event.get("post_type") == "message" and event.get("message_type") == "group" and not mark_event_seen(event):
        increment_runtime_counter("duplicate_events")
        increment_runtime_counter("ignored_total")
        runtime_route_decision("ignored", interaction_id=interaction_id, group_id=event.get("group_id"), user_hash=runtime_user_hash(event.get("user_id")), reason="duplicate_event", duration_ms=runtime_elapsed_ms(request_start))
        maybe_log_runtime_summary()
        log({"type": "ignored", "reason": "duplicate_event", "group_id": event.get("group_id"), "message_id": event.get("message_id")})
        return {"ok": True, "ignored": "duplicate_event"}
    precheck = handlers.precheck_group_message(event, is_allowed_group_fn=is_allowed_group)
    if precheck is not None:
        missing_group_id = event.get("post_type") == "message" and event.get("message_type") == "group" and required_group_id_from_event(event) is None
        if missing_group_id:
            increment_runtime_counter("ignored_total")
            runtime_route_decision("ignored", interaction_id=interaction_id, group_id=None, user_hash=runtime_user_hash(event.get("user_id")), reason="missing_group_id", duration_ms=runtime_elapsed_ms(request_start))
            maybe_log_runtime_summary()
            return {"ok": True, "ignored": "missing_group_id"}
        increment_runtime_counter("ignored_total")
        runtime_route_decision("ignored", interaction_id=interaction_id, group_id=event.get("group_id"), user_hash=runtime_user_hash(event.get("user_id")), reason=precheck.get("ignored", "precheck"), duration_ms=runtime_elapsed_ms(request_start))
        maybe_log_runtime_summary()
        return precheck

    group_id = required_group_id_from_event(event)
    if group_id is None:
        increment_runtime_counter("ignored_total")
        runtime_route_decision("ignored", interaction_id=interaction_id, group_id=None, user_hash=runtime_user_hash(event.get("user_id")), reason="missing_group_id", duration_ms=runtime_elapsed_ms(request_start))
        maybe_log_runtime_summary()
        return {"ok": True, "ignored": "missing_group_id"}
    if not _screen_recalled_event(group_id, event):
        return {'ok': True, 'ignored': 'message_recalled'}
    archive_status = archive_inbound_event(event)
    # Clear at arrival, before commands, queue waits or model work. Older
    # in-flight controls cannot reinstate a withdrawal after this wake-up.
    resume_speech_on_at(event)
    event["_reply_trace_epoch"] = _reply_trace_epochs.get(group_id, 0)
    trace_reply_event(event, "received", message_id=message_id_from_event(event),
        user_id=event.get("user_id"), self_id=event.get("self_id"),
        text=message_to_text(event.get("message"), bot_qq=bot_id_for_event(event)), segments=event.get("message"))
    user_text = onebot.message_to_text(event.get("message"), bot_qq=bot_id_for_event(event), include_rich=False)
    if telegram_adapter.is_telegram_group(group_id):
        command = event.get('_telegram_command')
        if command in {'/draw', '/speak', '/wordcloud', '/daily'}:
            remember_message(event)
            if command == '/draw':
                return await submit_draw_command(event)
            if command == '/speak':
                return await enqueue_speak_command(event)
            return await submit_fun_command(event)
        if command in {'/jrrp', '/stat'} and not event.get('_telegram_args'):
            user_text = command[1:]
    # Explicit command exceptions coexist with their model-owned tools.
    if is_jrrp_command(user_text) or stat_command.is_stat_command(user_text):
        command = "jrrp" if is_jrrp_command(user_text) else "stat"
        reply, first_draw = build_jrrp_reply(event.get("user_id"), _sender_name(event)) if command == "jrrp" else ("", False)
        remember_message_and_schedule_context_ocr(event)
        command_action = {"command": command, "reply": reply, "trigger": command, "log_type": command,
                          "remember_context": False, "extra": {"first_draw": first_draw} if command == "jrrp" else {},
                          "interaction_id": interaction_id}
        runtime_route_decision("command", interaction_id=interaction_id, group_id=group_id,
                               command=command, trigger=command, duration_ms=runtime_elapsed_ms(request_start))
        result = await execute_command_action(group_id, event, command_action)
        trace_reply_event(event, "completed", status="command", result=result)
        maybe_log_runtime_summary()
        return result

    quote_status = await reply_resolution.hydrate_quotes(
        event, cached=recent_message_by_id, fetch=quote_fetcher_for_group(group_id),
    )
    if not _screen_recalled_event(group_id, event):
        return {'ok': True, 'ignored': 'message_recalled'}
    if quote_status != "skipped":
        log({"type": "quote_resolution", "status": quote_status})
    direct_trigger = should_trigger_direct_reply(event)
    trace_reply_event(event, "input_prepared", quote_status=quote_status,
                      direct_candidate=direct_trigger, text=message_to_text(event.get("message"), bot_qq=bot_id_for_event(event)))
    if (ATMOSPHERE_SETTINGS.enabled and ATMOSPHERE_SETTINGS.send_enabled
            and conversation_controller_active(event)
            and not telegram_adapter.is_telegram_private(group_id)):
        if str(event.get("user_id") or "") == bot_id_for_event(event):
            remember_message_and_schedule_context_ocr(event)
            return {"ok": True, "ignored": "atmosphere_self"}
        if direct_trigger:
            remember_message(event)
        else:
            remember_message_and_schedule_context_ocr(event)
        trigger = ("at" if is_at_me(event) else "name" if is_name_mention(event)
                   else "reply_to_bot" if is_reply_to_me(event) else "")
        result = atmosphere_runtime().notify(group_id, event, trigger=trigger)
        maybe_log_runtime_summary()
        return result
    if not direct_trigger:
        remember_message_and_schedule_context_ocr(event)
        increment_runtime_counter("ignored_total")
        runtime_route_decision("ignored", interaction_id=interaction_id, group_id=group_id, user_hash=runtime_user_hash(event.get("user_id")), reason="not_at_me", duration_ms=runtime_elapsed_ms(request_start))
        maybe_log_runtime_summary()
        return {"ok": True, "ignored": "not_at_me"}

    user_text = message_to_text(event.get("message"), bot_qq=bot_id_for_event(event))
    base_context_text = message_to_text(event.get("message"), bot_qq=bot_id_for_event(event), include_at=False) or "（非文本消息）"
    message_identity = message_identity_from_event(event)
    remember_message(event, base_context_text)
    # Native participation must decide before new image work. Images remain
    # selectable by open_images; existing cached observations are still reusable.
    ocr_task = (None if direct_reply_actions_active(event)
                else schedule_direct_ocr_for_event(event, base_text=base_context_text, identity=message_identity))
    action = select_direct_route_action(
        event,
        user_text,
        "（当前消息没有图片识别结果）",
        group_id=group_id,
        ocr_task=ocr_task,
        base_context_text=base_context_text,
        message_identity=message_identity,
    )
    if action.get("kind") != "process_reply_intent" and ocr_task is not None and not ocr_task.done():
        ocr_task.cancel()
    if action.get("kind") == "process_reply_intent":
        increment_runtime_counter("direct_requests")
        runtime_route_decision("direct", interaction_id=interaction_id, group_id=group_id, user_hash=runtime_user_hash(event.get("user_id")), trigger=(action.get("intent") or {}).get("trigger", "at"), queued=True, duration_ms=runtime_elapsed_ms(request_start))
        result = await execute_route_action(action)
        maybe_log_runtime_summary()
        return result
    increment_runtime_counter("ignored_total")
    runtime_route_decision("ignored", interaction_id=interaction_id, group_id=group_id, user_hash=runtime_user_hash(event.get("user_id")), reason=action.get("ignored", "direct_not_queued"), duration_ms=runtime_elapsed_ms(request_start))
    maybe_log_runtime_summary()
    return action



class TestRequest(BaseModel):
    text: str = "测试一下 @ 回复"
    user_id: int = 10000
    nickname: str = "测试用户"
    group_id: int = TARGET_GROUP_ID


@app.post("/test")
async def test(request: Request, req: TestRequest) -> dict[str, Any]:
    require_inbound_auth(request)
    fake = {
        "post_type": "message",
        "message_type": "group",
        "group_id": req.group_id,
        "user_id": req.user_id,
        "self_id": int(BOT_QQ or 0),
        "sender": {"nickname": req.nickname},
        "message": [{"type": "at", "data": {"qq": BOT_QQ or "0"}}, {"type": "text", "data": {"text": req.text}}],
    }
    prompt = build_prompt(fake, req.text)
    raw = await asyncio.to_thread(
        generate_direct_text_raw,
        prompt,
        req.group_id,
        purpose="test_endpoint",
    )
    reply = plain_text_reply(finalize_reply(raw)) if raw else pick_template("model_error", str(req.group_id))
    return {"ok": True, "reply": reply}
