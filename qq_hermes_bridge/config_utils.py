"""Configuration parsing helpers for the QQ/Hermes bridge."""
from __future__ import annotations

import os
import re
from pathlib import Path

DEFAULT_TARGET_GROUP_ID = 975688631
DEFAULT_PRIMARY_CHAT_MODEL = "deepseekv4"
DEFAULT_PRIMARY_CHAT_PROVIDER = "custom"
DEFAULT_FALLBACK_CHAT_MODEL = "deepseekv4flash"
DEFAULT_FALLBACK_CHAT_PROVIDER = "custom"
DEFAULT_PRIMARY_OCR_PROVIDER = "custom"
DEFAULT_PRIMARY_OCR_MODEL = "mimo"
DEFAULT_FALLBACK_OCR_PROVIDER = "custom"
DEFAULT_FALLBACK_OCR_MODEL = "gpt-5.4"

PRIMARY_CHAT_MODEL_ENV_NAMES = ("PRIMARY_MODEL", "PRIMARY_CHAT_MODEL", "HERMES_MODEL")
PRIMARY_CHAT_PROVIDER_ENV_NAMES = ("PRIMARY_MODEL_PROVIDER", "PRIMARY_CHAT_MODEL_PROVIDER", "HERMES_PROVIDER")

PRIMARY_CHAT_PROVIDER_URL_ENV_NAMES = (
    "PRIMARY_MODEL_URL",
    "PRIMARY_MODEL_BASE_URL",
    "PRIMARY_MODEL_PROVIDER_URL",
    "PRIMARY_MODEL_PROVIDER_BASE_URL",
    "PRIMARY_CHAT_MODEL_URL",
    "PRIMARY_CHAT_MODEL_BASE_URL",
    "PRIMARY_CHAT_MODEL_PROVIDER_URL",
    "PRIMARY_CHAT_MODEL_PROVIDER_BASE_URL",
    "CUSTOM_CHAT_MODEL_URL",
    "CUSTOM_CHAT_MODEL_BASE_URL",
    "CUSTOM_PROVIDER_URL",
    "CUSTOM_PROVIDER_BASE_URL",
    "HERMES_PROVIDER_BASE_URL",
)

PRIMARY_CHAT_API_KEY_ENV_GROUPS = (
    (
        (),
        ("PRIMARY_MODEL_APIKEY",),
    ),
    (
        ("PRIMARY_MODEL_API_KEY_ENV",),
        ("PRIMARY_MODEL_API_KEY", "PRIMARY_MODEL_API"),
    ),
    (
        ("PRIMARY_CHAT_MODEL_API_KEY_ENV",),
        ("PRIMARY_CHAT_MODEL_API_KEY", "PRIMARY_CHAT_MODEL_API"),
    ),
    (
        ("CUSTOM_CHAT_MODEL_API_KEY_ENV", "CUSTOM_PROVIDER_API_KEY_ENV", "CUSTOM_API_KEY_ENV"),
        (
            "CUSTOM_CHAT_MODEL_API_KEY",
            "CUSTOM_CHAT_MODEL_API",
            "CUSTOM_PROVIDER_API_KEY",
            "CUSTOM_PROVIDER_API",
            "CUSTOM_API_KEY",
            "CUSTOM_API",
        ),
    ),
    (
        ("HERMES_API_KEY_ENV",),
        ("HERMES_API_KEY",),
    ),
)

FALLBACK_CHAT_MODEL_ENV_NAMES = ("VICE_MODEL", "VICE_CHAT_MODEL", "HERMES_FALLBACK_MODEL")
FALLBACK_CHAT_PROVIDER_ENV_NAMES = ("VICE_MODEL_PROVIDER", "VICE_CHAT_MODEL_PROVIDER", "HERMES_FALLBACK_PROVIDER")

FALLBACK_CHAT_PROVIDER_URL_ENV_NAMES = (
    "VICE_MODEL_URL",
    "VICE_MODEL_BASE_URL",
    "VICE_CHAT_MODEL_URL",
    "VICE_CHAT_MODEL_BASE_URL",
    "HERMES_FALLBACK_PROVIDER_BASE_URL",
)

FALLBACK_CHAT_API_KEY_ENV_GROUPS = (
    (
        ("VICE_MODEL_API_KEY_ENV",),
        ("VICE_MODEL_API_KEY", "VICE_MODEL_API"),
    ),
    (
        ("VICE_CHAT_MODEL_API_KEY_ENV",),
        ("VICE_CHAT_MODEL_API_KEY", "VICE_CHAT_MODEL_API"),
    ),
    (
        ("HERMES_FALLBACK_API_KEY_ENV",),
        ("HERMES_FALLBACK_API_KEY",),
    ),
)

PRIMARY_OCR_PROVIDER_ENV_NAMES = ("PRIMARY_IMAGE_MODEL_PROVIDER", "PRIMARY_OCR_MODEL_PROVIDER", "IMAGE_MODEL_PROVIDER", "OCR_PROVIDER")
PRIMARY_OCR_MODEL_ENV_NAMES = ("PRIMARY_IMAGE_MODEL", "PRIMARY_OCR_MODEL", "IMAGE_MODEL", "OCR_MODEL")
PRIMARY_OCR_HERMES_PROVIDER_ENV_NAMES = (
    "PRIMARY_IMAGE_MODEL_HERMES_PROVIDER",
    "PRIMARY_OCR_MODEL_HERMES_PROVIDER",
    "IMAGE_MODEL_HERMES_PROVIDER",
    "OCR_HERMES_PROVIDER",
)
PRIMARY_OCR_PROVIDER_URL_ENV_NAMES = (
    "PRIMARY_IMAGE_MODEL_URL",
    "PRIMARY_IMAGE_MODEL_BASE_URL",
    "PRIMARY_OCR_MODEL_URL",
    "PRIMARY_OCR_MODEL_BASE_URL",
    "IMAGE_MODEL_URL",
    "IMAGE_MODEL_BASE_URL",
    "OCR_PROVIDER_BASE_URL",
)
PRIMARY_OCR_API_KEY_ENV_GROUPS = (
    (
        ("PRIMARY_IMAGE_MODEL_API_KEY_ENV",),
        ("PRIMARY_IMAGE_MODEL_API_KEY", "PRIMARY_IMAGE_MODEL_API"),
    ),
    (
        ("PRIMARY_OCR_MODEL_API_KEY_ENV",),
        ("PRIMARY_OCR_MODEL_API_KEY", "PRIMARY_OCR_MODEL_API"),
    ),
    (
        ("IMAGE_MODEL_API_KEY_ENV", "OCR_API_KEY_ENV"),
        ("IMAGE_MODEL_API_KEY", "IMAGE_MODEL_API", "OCR_API_KEY"),
    ),
)

FALLBACK_OCR_PROVIDER_ENV_NAMES = ("VICE_IMAGE_MODEL_PROVIDER", "VICE_OCR_MODEL_PROVIDER", "OCR_FALLBACK_PROVIDER")
FALLBACK_OCR_MODEL_ENV_NAMES = ("VICE_IMAGE_MODEL", "VICE_OCR_MODEL", "OCR_FALLBACK_MODEL")
FALLBACK_OCR_HERMES_PROVIDER_ENV_NAMES = (
    "VICE_IMAGE_MODEL_HERMES_PROVIDER",
    "VICE_OCR_MODEL_HERMES_PROVIDER",
    "OCR_FALLBACK_HERMES_PROVIDER",
)
FALLBACK_OCR_PROVIDER_URL_ENV_NAMES = (
    "VICE_IMAGE_MODEL_URL",
    "VICE_IMAGE_MODEL_BASE_URL",
    "VICE_OCR_MODEL_URL",
    "VICE_OCR_MODEL_BASE_URL",
    "OCR_FALLBACK_PROVIDER_BASE_URL",
)
FALLBACK_OCR_API_KEY_ENV_GROUPS = (
    (
        ("VICE_IMAGE_MODEL_API_KEY_ENV",),
        ("VICE_IMAGE_MODEL_API_KEY", "VICE_IMAGE_MODEL_API"),
    ),
    (
        ("VICE_OCR_MODEL_API_KEY_ENV",),
        ("VICE_OCR_MODEL_API_KEY", "VICE_OCR_MODEL_API"),
    ),
    (
        ("OCR_FALLBACK_API_KEY_ENV",),
        ("OCR_FALLBACK_API_KEY",),
    ),
)


def parse_bool(value: str, *, true_values: set[str] | None = None) -> bool:
    values = true_values or {"1", "true", "yes"}
    return str(value or "").lower() in values


def load_dotenv(path: Path) -> None:
    if not path.exists():
        return
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        k = k.strip()
        v = v.strip().strip('"').strip("'")
        os.environ.setdefault(k, v)


def env_first(*names: str, default: str = "") -> str:
    for name in names:
        if not name:
            continue
        value = os.getenv(name)
        if value is None:
            continue
        clean = str(value).strip()
        if clean:
            return clean
    return str(default or "").strip()


def env_name_if_set(*names: str) -> str:
    for name in names:
        if not name:
            continue
        value = os.getenv(name)
        if value is None:
            continue
        if str(value).strip():
            return name
    return ""


def api_key_env_name_from_groups(groups: tuple[tuple[tuple[str, ...], tuple[str, ...]], ...]) -> str:
    """Resolve API-key env names by alias family without exposing secret values."""
    for explicit_names, raw_names in groups:
        explicit_name = env_first(*explicit_names)
        if explicit_name:
            return explicit_name
        raw_name = env_name_if_set(*raw_names)
        if raw_name:
            return raw_name
    return ""


def env_list(name: str, default: str) -> list[str]:
    raw = os.getenv(name, default)
    return [x.strip() for x in re.split(r"[,，]", raw) if x.strip()]


def parse_group_float_map(raw: str) -> dict[int, float]:
    mapping: dict[int, float] = {}
    for item in re.split(r"[,，]", raw or ""):
        item = item.strip()
        if not item:
            continue
        if "=" in item:
            left, right = item.split("=", 1)
        elif ":" in item:
            left, right = item.split(":", 1)
        else:
            continue
        try:
            mapping[int(left.strip())] = float(right.strip())
        except (TypeError, ValueError):
            continue
    return mapping


def parse_group_str_map(raw: str) -> dict[int, str]:
    mapping: dict[int, str] = {}
    for item in re.split(r"[,，]", raw or ""):
        item = item.strip()
        if not item:
            continue
        if "=" in item:
            left, right = item.split("=", 1)
        elif ":" in item:
            left, right = item.split(":", 1)
        else:
            continue
        value = right.strip()
        if not value:
            continue
        try:
            mapping[int(left.strip())] = value
        except (TypeError, ValueError):
            continue
    return mapping
