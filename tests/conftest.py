"""Shared pytest configuration for the QQ bot bridge tests."""

import os
import tempfile
from pathlib import Path

import pytest

from qq_hermes_bridge import config_utils, log_retention

os.environ["SCHEDULED_SPEECH_ENABLED"] = "false"
os.environ["MEME_STICKERS_ENABLED"] = "false"
os.environ["TELEGRAM_ENABLED"] = "false"
os.environ["TELEGRAM_BOT_TOKEN"] = ""
os.environ["TELEGRAM_PROXY"] = ""
os.environ["TELEGRAM_ALLOWED_GROUPS"] = ""
os.environ["TELEGRAM_ADMIN_IDS"] = ""

# Admission is always open. Keep automatic discovery entirely in synthetic storage.
_test_group_storage = tempfile.TemporaryDirectory(prefix="esti-pytest-groups-")


def pytest_configure(config):
    root = Path(__file__).resolve().parents[1]
    load_dotenv = config_utils.load_dotenv
    append_line = log_retention.append_line
    patch = pytest.MonkeyPatch()
    config.add_cleanup(patch.undo)

    def load_test_env(path):
        if path.resolve() != root / ".env":
            load_dotenv(path)

    def append_test_log(path, line):
        if path.parent == root / "logs":
            path = Path(_test_group_storage.name) / path.name
        return append_line(path, line)

    patch.setattr(config_utils, "load_dotenv", load_test_env)
    patch.setattr(log_retention, "append_line", append_test_log)


os.environ["GROUP_CONFIG_DIR"] = _test_group_storage.name
os.environ["GROUP_LIST_FILE"] = os.path.join(_test_group_storage.name, "groups.txt")
os.environ["BOT_ADMIN_IDS"] = ""
os.environ["PROACTIVE_NAME_TRIGGERS_BY_GROUP"] = ""
os.environ["GROUP_MODERATION_FILE"] = os.path.join(_test_group_storage.name, "group_moderation.json")
os.environ["DRAW_QUOTA_FILE"] = os.path.join(_test_group_storage.name, "draw_quota.json")

# All-group discovery writes defaults; focused tests use temporary directories.
os.environ["FUN_COMMAND_GROUPS"] = ""
os.environ["FUN_COMMAND_ALL_GROUPS"] = "false"
os.environ["STICKER_COMMAND_GROUPS"] = ""
os.environ["STICKER_COMMAND_ALL_GROUPS"] = "false"
os.environ["FUN_DAILY_MODEL_ENABLED"] = "false"
os.environ["DIRECT_ANSWER_AGENT_ENABLED"] = "false"
os.environ["VOICE_OUTPUT_ENABLED"] = "false"
os.environ["VOICE_OUTPUT_ALL_GROUPS"] = "false"
os.environ["VOICE_OUTPUT_GROUP_IDS"] = ""
os.environ["SUBAGENT_ALL_GROUPS"] = "false"
os.environ["CONVERSATION_VIEW_ALL_GROUPS"] = "false"
os.environ["SUBAGENT_ENABLED"] = "false"
os.environ["SUBAGENT_GROUP_IDS"] = ""
os.environ["DIRECT_REPLY_ACTIONS_ENABLED"] = "false"
os.environ["TEXT_SEND_TOOL_ENABLED"] = "false"
os.environ["TEXT_SEND_TOOL_GROUP_IDS"] = ""
os.environ["DIRECT_TURN_UNDERSTANDING_ENABLED"] = "false"
os.environ["CONVERSATION_VIEW_ENABLED"] = "false"
os.environ["CONVERSATION_CONTROLLER_ENABLED"] = "false"
os.environ["CONVERSATION_VIEW_TEST_GROUP_ID"] = ""
os.environ["ATMOSPHERE_OBSERVER_ENABLED"] = "false"
os.environ["ATMOSPHERE_SEND_ENABLED"] = "false"
os.environ["SPEECH_EXPERIMENT_GROUP_IDS"] = ""
os.environ["REPLY_TRACE_ENABLED"] = "false"
os.environ["MODEL_USAGE_ENABLED"] = "false"
for _second_route_key in ("SECOND_FALLBACK_MODEL", "SECOND_FALLBACK_MODEL_PROVIDER", "SECOND_FALLBACK_MODEL_URL",
                          "SECOND_FALLBACK_MODEL_BASE_URL", "SECOND_FALLBACK_MODEL_API_KEY_ENV"):
    os.environ[_second_route_key] = ""
os.environ["PRIMARY_CHAT_CONGESTION_ENABLED"] = "false"
os.environ["MODEL_FALLBACK_503_ONLY"] = "false"
os.environ["DIRECT_PRIMARY_TIMEOUT_SECONDS"] = "0"
os.environ["TEXT_MODEL_THINKING_DISABLED"] = "false"
os.environ["GLM_REASONING_EFFORT"] = ""
os.environ["GLM_RESOLVED_REPLY_ENABLED"] = "false"
for _auxiliary_key in ("AUXILIARY_MODEL", "AUXILIARY_MODEL_PROVIDER", "AUXILIARY_MODEL_URL",
                       "AUXILIARY_MODEL_BASE_URL", "AUXILIARY_MODEL_API_KEY_ENV"):
    os.environ[_auxiliary_key] = ""
os.environ["AVAILABILITY_ENABLED"] = "false"
os.environ["EVENT_LOOP_WATCHDOG_SECONDS"] = "0"
os.environ["GROUP_ALLOW_ALL"] = "false"
os.environ["IMAGE_MEMORY_ENABLED"] = "false"


# Shared synthetic tests pin the production prompt renderer.
os.environ["PROMPT_RENDERER"] = "social_v2"
# Identity grounding is opt-in; focused tests explicitly exercise the candidate.
os.environ["SPEAKER_IDENTITY_PROMPT_ENABLED"] = "false"
os.environ["DIALOGUE_FOCUS_PROMPT_ENABLED"] = "false"
os.environ["DIALOGUE_EVIDENCE_PROMPT_ENABLED"] = "false"
os.environ["DIALOGUE_VALUE_GUARD_ENABLED"] = "false"
os.environ["DIALOGUE_REALIZATION_PROMPT_ENABLED"] = "false"
# Synthetic tests must not load a live service's persisted recent conversation.
# Apart from making results order-dependent, that would expose private runtime
# state to prompt/proactive fixtures and can suppress expected synthetic turns.
os.environ["CONTEXT_PERSIST_ENABLED"] = "false"
# Synthetic routing tests execute the real archive hooks.  Disable the public
# archive switch before bridge imports so a developer's live .env cannot turn
# invented events into private runtime records.  Focused archive tests install
# an enabled tmp_path-backed service explicitly.
os.environ["CHAT_ARCHIVE_ENABLED"] = "false"
os.environ["WORDCLOUD_ENABLED"] = "false"
os.environ["OCR_FALLBACK_ENABLED"] = "false"
