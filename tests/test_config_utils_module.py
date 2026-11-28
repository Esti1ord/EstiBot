import importlib.util
import os
from pathlib import Path

from qq_hermes_bridge import config_utils, model_routing


BRIDGE_PATH = Path(__file__).resolve().parents[1] / "bridge.py"
ENV_EXAMPLE_PATH = BRIDGE_PATH.parent / ".env.example"


def load_bridge_module():
    original_environ = dict(os.environ)
    spec = importlib.util.spec_from_file_location("bridge_config_under_test", BRIDGE_PATH)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    try:
        spec.loader.exec_module(module)
    finally:
        os.environ.clear()
        os.environ.update(original_environ)
    return module


def routing_env_names() -> set[str]:
    names = {
        "MODEL_FALLBACK_ENABLED",
        "OCR_FALLBACK_ENABLED",
        "PRIMARY_MODEL_BY_GROUP",
        "PRIMARY_MODEL_PROVIDER_BY_GROUP",
        "DIRECT_FAST_MODEL_ALIAS",
        "DIRECT_STRONG_MODEL_ALIAS",
        "DIRECT_CHAT_MODEL_PROVIDER",
        "DIRECT_CHAT_MODEL_URL",
        "DIRECT_CHAT_MODEL_BASE_URL",
        "DIRECT_CHAT_MODEL_API_KEY_ENV",
        "DIRECT_CHAT_MODEL_API_KEY",
        "DIRECT_CHAT_MODEL_API",
        "DIRECT_MODEL_TIMEOUT_SECONDS",
        "DIRECT_MAX_OUTPUT_CHARS",
    }
    for attr in (
        "PRIMARY_CHAT_MODEL_ENV_NAMES",
        "PRIMARY_CHAT_PROVIDER_ENV_NAMES",
        "PRIMARY_CHAT_PROVIDER_URL_ENV_NAMES",
        "FALLBACK_CHAT_MODEL_ENV_NAMES",
        "FALLBACK_CHAT_PROVIDER_ENV_NAMES",
        "FALLBACK_CHAT_PROVIDER_URL_ENV_NAMES",
        "PRIMARY_OCR_PROVIDER_ENV_NAMES",
        "PRIMARY_OCR_MODEL_ENV_NAMES",
        "PRIMARY_OCR_PROVIDER_URL_ENV_NAMES",
        "FALLBACK_OCR_PROVIDER_ENV_NAMES",
        "FALLBACK_OCR_MODEL_ENV_NAMES",
        "FALLBACK_OCR_PROVIDER_URL_ENV_NAMES",
    ):
        names.update(getattr(config_utils, attr))
    for attr in (
        "PRIMARY_CHAT_API_KEY_ENV_GROUPS",
        "FALLBACK_CHAT_API_KEY_ENV_GROUPS",
        "PRIMARY_OCR_API_KEY_ENV_GROUPS",
        "FALLBACK_OCR_API_KEY_ENV_GROUPS",
    ):
        for explicit, raw in getattr(config_utils, attr):
            names.update(explicit)
            names.update(raw)
    return names


def mask_routing_env(monkeypatch) -> None:
    for name in routing_env_names():
        monkeypatch.setenv(name, "0" if name in {"DIRECT_MODEL_TIMEOUT_SECONDS", "DIRECT_MAX_OUTPUT_CHARS"} else "")


def test_basic_config_parsers(monkeypatch):
    assert config_utils.parse_bool("true") is True
    assert config_utils.parse_bool("0") is False

    monkeypatch.setenv("EXAMPLE_LIST", "a,b， c ,, d")
    monkeypatch.setenv("SECOND", "two")
    monkeypatch.setenv("THIRD", "three")
    monkeypatch.setenv("FIRST", "   ")
    assert config_utils.env_list("EXAMPLE_LIST", "") == ["a", "b", "c", "d"]
    assert config_utils.env_first("FIRST", "SECOND", "THIRD", default="fallback") == "two"
    assert config_utils.env_name_if_set("FIRST", "SECOND") == "SECOND"
    assert config_utils.parse_group_float_map("1=2.5,2:3,bad") == {1: 2.5, 2: 3.0}
    assert config_utils.parse_group_str_map("1=one,2:two,bad") == {1: "one", 2: "two"}

    monkeypatch.setenv("INT_BAD", "not-an-int")
    monkeypatch.setenv("INT_LOW", "-10")
    monkeypatch.setenv("INT_HIGH", "99999")
    assert config_utils.env_int("INT_MISSING", 42) == 42
    assert config_utils.env_int("INT_BAD", 42, minimum=1, maximum=100) == 42
    assert config_utils.env_int("INT_LOW", 42, minimum=5, maximum=100) == 5
    assert config_utils.env_int("INT_HIGH", 42, minimum=5, maximum=100) == 100

    monkeypatch.setenv("FLOAT_NAN", "nan")
    monkeypatch.setenv("FLOAT_NEG", "-2.5")
    assert config_utils.env_float("FLOAT_NAN", 3.5, minimum=0.0, maximum=10.0) == 3.5
    assert config_utils.env_float("FLOAT_NEG", 3.5, minimum=0.0, maximum=10.0) == 0.0
    assert config_utils.env_float("FLOAT_NEG", 3.5, minimum=0.0, maximum=10.0, negative_as_default=True) == 3.5


def test_canonical_model_slots_drive_routing_and_runtime(monkeypatch):
    mask_routing_env(monkeypatch)
    canonical = {
        "PRIMARY_MODEL": "canonical-primary-text",
        "PRIMARY_MODEL_PROVIDER": "canonical-primary-provider",
        "VICE_MODEL": "canonical-fallback-text",
        "VICE_MODEL_PROVIDER": "canonical-fallback-provider",
        "PRIMARY_IMAGE_MODEL": "canonical-primary-image",
        "PRIMARY_IMAGE_MODEL_PROVIDER": "canonical-primary-image-provider",
        "VICE_IMAGE_MODEL": "canonical-fallback-image",
        "VICE_IMAGE_MODEL_PROVIDER": "canonical-fallback-image-provider",
    }
    compatibility = {
        "PRIMARY_CHAT_MODEL": "ignored-primary-text",
        "VICE_CHAT_MODEL": "ignored-fallback-text",
        "PRIMARY_OCR_MODEL": "ignored-primary-image",
        "OCR_MODEL": "ignored-legacy-image",
        "VICE_OCR_MODEL": "ignored-fallback-image",
    }
    for name, value in {**canonical, **compatibility}.items():
        monkeypatch.setenv(name, value)

    routing = model_routing.load_model_routing_config()
    bridge = load_bridge_module()

    assert (
        routing.primary_model,
        routing.fallback_model,
        routing.primary_image_model,
        routing.fallback_image_model,
    ) == (
        "canonical-primary-text",
        "canonical-fallback-text",
        "canonical-primary-image",
        "canonical-fallback-image",
    )
    assert (bridge.PRIMARY_MODEL, bridge.FALLBACK_MODEL, bridge.OCR_MODEL, bridge.OCR_FALLBACK_MODEL) == (
        routing.primary_model,
        routing.fallback_model,
        routing.primary_image_model,
        routing.fallback_image_model,
    )


def test_model_routing_resolves_direct_and_secret_env_names(monkeypatch):
    mask_routing_env(monkeypatch)
    monkeypatch.setenv("PRIMARY_MODEL", "primary")
    monkeypatch.setenv("PRIMARY_MODEL_PROVIDER", "custom")
    monkeypatch.setenv("PRIMARY_MODEL_URL", "https://primary.invalid/v1")
    monkeypatch.setenv("PRIMARY_MODEL_APIKEY", "secret-primary")
    monkeypatch.setenv("DIRECT_FAST_MODEL_ALIAS", "fast")
    monkeypatch.setenv("DIRECT_STRONG_MODEL_ALIAS", "strong")
    monkeypatch.setenv("DIRECT_CHAT_MODEL_PROVIDER", "openai")
    monkeypatch.setenv("DIRECT_CHAT_MODEL_URL", "https://direct.invalid/v1")
    monkeypatch.setenv("DIRECT_CHAT_MODEL_API_KEY", "secret-direct")
    monkeypatch.setenv("DIRECT_MODEL_TIMEOUT_SECONDS", "12")
    monkeypatch.setenv("DIRECT_MAX_OUTPUT_CHARS", "345")

    routing = model_routing.load_model_routing_config()

    assert routing.primary_api_key_env == "PRIMARY_MODEL_APIKEY"
    assert routing.direct_fast_model_alias == "fast"
    assert routing.direct_strong_model_alias == "strong"
    assert routing.direct_provider == "openai"
    assert routing.direct_api_key_env == "DIRECT_CHAT_MODEL_API_KEY"
    assert routing.direct_timeout_seconds == 12
    assert routing.direct_max_output_chars == 345


def test_model_routing_uses_hard_coded_fallback_defaults(monkeypatch):
    mask_routing_env(monkeypatch)

    routing = model_routing.load_model_routing_config()

    assert routing.primary_model == config_utils.DEFAULT_PRIMARY_CHAT_MODEL
    assert routing.fallback_model == config_utils.DEFAULT_FALLBACK_CHAT_MODEL
    assert routing.primary_image_model == config_utils.DEFAULT_PRIMARY_OCR_MODEL
    assert routing.fallback_image_model == config_utils.DEFAULT_FALLBACK_OCR_MODEL


def test_model_routing_defaults_direct_timeout_to_30_seconds(monkeypatch):
    mask_routing_env(monkeypatch)
    monkeypatch.delenv("DIRECT_MODEL_TIMEOUT_SECONDS")

    routing = model_routing.load_model_routing_config()

    assert routing.direct_timeout_seconds == 30


def test_env_example_has_unique_keys_and_only_canonical_daily_model_values():
    rows = []
    for raw in ENV_EXAMPLE_PATH.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        rows.append((key.strip(), value.strip()))

    keys = [key for key, _value in rows]
    assert len(keys) == len(set(keys))
    model_keys = {
        key: value
        for key, value in rows
        if key in set(config_utils.PRIMARY_CHAT_MODEL_ENV_NAMES)
        | set(config_utils.FALLBACK_CHAT_MODEL_ENV_NAMES)
        | set(config_utils.PRIMARY_OCR_MODEL_ENV_NAMES)
        | set(config_utils.FALLBACK_OCR_MODEL_ENV_NAMES)
    }
    assert {key for key, value in model_keys.items() if value} == {
        "PRIMARY_MODEL",
        "VICE_MODEL",
        "PRIMARY_IMAGE_MODEL",
        "VICE_IMAGE_MODEL",
    }


def test_load_dotenv_sets_missing_values_without_overwriting_existing(tmp_path, monkeypatch):
    path = tmp_path / ".env"
    path.write_text("FIRST=from-file\nSECOND='quoted value'\n", encoding="utf-8")
    monkeypatch.setenv("FIRST", "existing")
    monkeypatch.delenv("SECOND", raising=False)

    config_utils.load_dotenv(path)

    assert os.getenv("FIRST") == "existing"
    assert os.getenv("SECOND") == "quoted value"
