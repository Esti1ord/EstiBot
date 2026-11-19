"""Typed single-source loader for text and image model routing."""
from __future__ import annotations

import os
from dataclasses import dataclass

from qq_hermes_bridge import config_utils

AUXILIARY_PURPOSES = frozenset({"context_summary", "background_fact_extraction", "memory_organization"})


@dataclass(frozen=True)
class ModelRoutingConfig:
    """Resolved primary/fallback routes consumed by config and runtime."""

    primary_model: str
    primary_provider: str
    primary_base_url: str
    primary_api_key_env: str
    fallback_enabled: bool
    fallback_model: str
    fallback_provider: str
    fallback_base_url: str
    fallback_api_key_env: str
    model_by_group: dict[int, str]
    provider_by_group: dict[int, str]
    direct_fast_model_alias: str
    direct_strong_model_alias: str
    direct_provider: str
    direct_base_url: str
    direct_api_key_env: str
    direct_timeout_seconds: int
    direct_max_output_chars: int
    direct_max_output_tokens: int
    direct_reasoning_effort: str
    primary_image_provider: str
    primary_image_model: str
    primary_image_base_url: str
    primary_image_api_key_env: str
    fallback_image_enabled: bool
    fallback_image_provider: str
    fallback_image_model: str
    fallback_image_base_url: str
    fallback_image_api_key_env: str
    direct_primary_timeout_seconds: int = 0
    fallback_503_only: bool = False
    primary_chat_congestion_enabled: bool = False
    draw_base_url: str = ""
    draw_api_key_env: str = ""
    draw_prompt_model: str = ""
    draw_prompt_base_url: str = ""
    draw_prompt_api_key_env: str = ""
    second_fallback_model: str = ""
    second_fallback_provider: str = ""
    second_fallback_base_url: str = ""
    second_fallback_api_key_env: str = ""
    auxiliary_model: str = ""
    auxiliary_provider: str = ""
    auxiliary_base_url: str = ""
    auxiliary_api_key_env: str = ""


def load_model_routing_config() -> ModelRoutingConfig:
    """Resolve all canonical text and OCR routes from the environment."""

    return ModelRoutingConfig(
        primary_chat_congestion_enabled=config_utils.parse_bool(os.getenv("PRIMARY_CHAT_CONGESTION_ENABLED", "false")),
        draw_base_url=config_utils.env_first("DRAW_MODEL_URL", "DRAW_MODEL_BASE_URL"),
        draw_api_key_env=config_utils.env_first("DRAW_MODEL_API_KEY_ENV"),
        draw_prompt_model=config_utils.env_first("DRAW_PROMPT_MODEL"),
        draw_prompt_base_url=config_utils.env_first("DRAW_PROMPT_MODEL_URL", "DRAW_PROMPT_MODEL_BASE_URL"),
        draw_prompt_api_key_env=config_utils.env_first("DRAW_PROMPT_MODEL_API_KEY_ENV"),
        second_fallback_model=config_utils.env_first("SECOND_FALLBACK_MODEL"),
        second_fallback_provider=config_utils.env_first("SECOND_FALLBACK_MODEL_PROVIDER"),
        second_fallback_base_url=config_utils.env_first("SECOND_FALLBACK_MODEL_URL", "SECOND_FALLBACK_MODEL_BASE_URL"),
        second_fallback_api_key_env=config_utils.env_first("SECOND_FALLBACK_MODEL_API_KEY_ENV"),
        direct_primary_timeout_seconds=max(0, min(60, int(os.getenv("DIRECT_PRIMARY_TIMEOUT_SECONDS", "0")))),
        fallback_503_only=config_utils.parse_bool(os.getenv("MODEL_FALLBACK_503_ONLY", "false")),
        auxiliary_model=config_utils.env_first("AUXILIARY_MODEL"),
        auxiliary_provider=config_utils.env_first("AUXILIARY_MODEL_PROVIDER"),
        auxiliary_base_url=config_utils.env_first("AUXILIARY_MODEL_URL", "AUXILIARY_MODEL_BASE_URL"),
        auxiliary_api_key_env=config_utils.env_first("AUXILIARY_MODEL_API_KEY_ENV"),
        primary_model=config_utils.env_first(
            *config_utils.PRIMARY_CHAT_MODEL_ENV_NAMES,
            default=config_utils.DEFAULT_PRIMARY_CHAT_MODEL,
        ),
        primary_provider=config_utils.env_first(
            *config_utils.PRIMARY_CHAT_PROVIDER_ENV_NAMES,
            default=config_utils.DEFAULT_PRIMARY_CHAT_PROVIDER,
        ),
        primary_base_url=config_utils.env_first(
            *config_utils.PRIMARY_CHAT_PROVIDER_URL_ENV_NAMES
        ),
        primary_api_key_env=config_utils.api_key_env_name_from_groups(
            config_utils.PRIMARY_CHAT_API_KEY_ENV_GROUPS
        ),
        fallback_enabled=config_utils.parse_bool(
            os.getenv("MODEL_FALLBACK_ENABLED", "true")
        ),
        fallback_model=config_utils.env_first(
            *config_utils.FALLBACK_CHAT_MODEL_ENV_NAMES,
            default=config_utils.DEFAULT_FALLBACK_CHAT_MODEL,
        ),
        fallback_provider=config_utils.env_first(
            *config_utils.FALLBACK_CHAT_PROVIDER_ENV_NAMES,
            default=config_utils.DEFAULT_FALLBACK_CHAT_PROVIDER,
        ),
        fallback_base_url=config_utils.env_first(
            *config_utils.FALLBACK_CHAT_PROVIDER_URL_ENV_NAMES
        ),
        fallback_api_key_env=config_utils.api_key_env_name_from_groups(
            config_utils.FALLBACK_CHAT_API_KEY_ENV_GROUPS
        ),
        model_by_group=config_utils.parse_group_str_map(
            os.getenv("PRIMARY_MODEL_BY_GROUP", "")
        ),
        provider_by_group=config_utils.parse_group_str_map(
            os.getenv("PRIMARY_MODEL_PROVIDER_BY_GROUP", "")
        ),
        direct_fast_model_alias=config_utils.env_first(
            "DIRECT_FAST_MODEL_ALIAS", default=""
        ),
        direct_strong_model_alias=config_utils.env_first(
            "DIRECT_STRONG_MODEL_ALIAS", default=""
        ),
        direct_provider=config_utils.env_first(
            "DIRECT_CHAT_MODEL_PROVIDER", default=""
        ),
        direct_base_url=config_utils.env_first(
            "DIRECT_CHAT_MODEL_URL", "DIRECT_CHAT_MODEL_BASE_URL"
        ),
        direct_api_key_env=config_utils.api_key_env_name_from_groups(
            (
                (
                    ("DIRECT_CHAT_MODEL_API_KEY_ENV",),
                    ("DIRECT_CHAT_MODEL_API_KEY", "DIRECT_CHAT_MODEL_API"),
                ),
            )
        ),
        direct_timeout_seconds=max(
            0, int(os.getenv("DIRECT_MODEL_TIMEOUT_SECONDS", "30"))
        ),
        direct_max_output_chars=max(
            0, min(12000, int(os.getenv("DIRECT_MAX_OUTPUT_CHARS", "0")))
        ),
        direct_max_output_tokens=max(1024, min(16384, int(os.getenv("DIRECT_MAX_OUTPUT_TOKENS", "8192")))),
        direct_reasoning_effort="low" if os.getenv("DIRECT_REASONING_EFFORT", "low").strip().lower() == "low" else "off",
        primary_image_provider=config_utils.env_first(
            *config_utils.PRIMARY_OCR_PROVIDER_ENV_NAMES,
            default=config_utils.DEFAULT_PRIMARY_OCR_PROVIDER,
        ),
        primary_image_model=config_utils.env_first(
            *config_utils.PRIMARY_OCR_MODEL_ENV_NAMES,
            default=config_utils.DEFAULT_PRIMARY_OCR_MODEL,
        ),
        primary_image_base_url=config_utils.env_first(
            *config_utils.PRIMARY_OCR_PROVIDER_URL_ENV_NAMES
        ),
        primary_image_api_key_env=config_utils.api_key_env_name_from_groups(
            config_utils.PRIMARY_OCR_API_KEY_ENV_GROUPS
        ),
        fallback_image_enabled=config_utils.parse_bool(
            os.getenv("OCR_FALLBACK_ENABLED", "true")
        ),
        fallback_image_provider=config_utils.env_first(
            *config_utils.FALLBACK_OCR_PROVIDER_ENV_NAMES,
            default=config_utils.DEFAULT_FALLBACK_OCR_PROVIDER,
        ),
        fallback_image_model=config_utils.env_first(
            *config_utils.FALLBACK_OCR_MODEL_ENV_NAMES,
            default=config_utils.DEFAULT_FALLBACK_OCR_MODEL,
        ),
        fallback_image_base_url=config_utils.env_first(
            *config_utils.FALLBACK_OCR_PROVIDER_URL_ENV_NAMES
        ),
        fallback_image_api_key_env=config_utils.api_key_env_name_from_groups(
            config_utils.FALLBACK_OCR_API_KEY_ENV_GROUPS
        ),
    )


__all__ = [
    "ModelRoutingConfig",
    "load_model_routing_config",
]
