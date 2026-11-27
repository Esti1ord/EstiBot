"""Shared pytest configuration for the QQ bot bridge tests."""

import os
import tempfile

os.environ["SCHEDULED_SPEECH_ENABLED"] = "false"

# Admission is always open. Keep automatic discovery entirely in synthetic storage.
_test_group_storage = tempfile.TemporaryDirectory(prefix="esti-pytest-groups-")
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
os.environ["SPEECH_INTENT_ENABLED"] = "false"
os.environ["CONSISTENCY_GUARD_ENABLED"] = "false"
os.environ["CONVERSATION_VIEW_ENABLED"] = "false"
os.environ["CONVERSATION_CONTROLLER_ENABLED"] = "false"
os.environ["CONVERSATION_VIEW_TEST_GROUP_ID"] = ""
os.environ["SPEECH_GATE_ENABLED"] = "false"
os.environ["ATMOSPHERE_OBSERVER_ENABLED"] = "false"
os.environ["ATMOSPHERE_SEND_ENABLED"] = "false"
os.environ["SPEECH_EXPERIMENT_GROUP_IDS"] = ""
os.environ["REACTION_EVENT_PROBE_ENABLED"] = "false"
os.environ["DIRECT_REPLY_COMPRESSION_ENABLED"] = "false"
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
os.environ["WEB_SEARCH_MODEL_PLANNER_ENABLED"] = "false"
os.environ["OCR_MODEL_REVIEW_ENABLED"] = "false"
os.environ["IMAGE_MEMORY_ENABLED"] = "false"


# Collection imports bridge.py in many test modules.  Use the real public kill
# switch before those imports so synthetic tests never touch private group-style
# repositories.  Phase-4 tests explicitly replace the service with tmp_path
# repositories when they exercise observe/inject behavior.
os.environ["STYLE_LEARNING_MODE"] = "disabled"
os.environ["USER_STYLE_MODE"] = "disabled"
os.environ["FEEDBACK_LEARNING_MODE"] = "disabled"
os.environ["SESSION_RHYTHM_ENABLED"] = "false"
# A developer or deployed service may have live Stage 0 rollout values in the
# private environment. Shared synthetic tests must retain the pre-rollout path;
# focused rollout tests explicitly replace parsed settings when needed.
os.environ["PROMPT_ROLLOUT_ENABLED"] = "false"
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
# Paired OCR confidence research is explicitly enabled only in focused tests;
# a deployed private flag must not alter ordinary synthetic runtime imports.
os.environ["OCR_BACKGROUND_CONFIDENCE_SHADOW_ENABLED"] = "false"
# Local empty-stage attribution is also enabled only in focused tests so a
# private deployment flag cannot replace fake vendor methods during collection.
os.environ["OCR_LOCAL_EMPTY_STAGE_SHADOW_ENABLED"] = "false"
os.environ["OCR_LOCAL_EMPTY_NATIVE_COHORT_ENABLED"] = "false"
# Automatic background learning and retrieval are production-controlled. Keep
# ordinary synthetic imports on the unchanged prompt/write path; focused tests
# install explicit settings and tmp_path-backed repositories.
os.environ["BACKGROUND_FACT_LEARNING_ENABLED"] = "false"
os.environ["MEMORY_ORGANIZATION_ENABLED"] = "false"
os.environ["BACKGROUND_FACT_RETRIEVAL_SHADOW_ENABLED"] = "false"
os.environ["BACKGROUND_FACT_PROMPT_ENABLED"] = "false"
os.environ["BACKGROUND_FACT_ALLOWED_GROUP_IDS"] = ""
# Episodic stages are independently gated. Ordinary tests must remain write-
# free even when a developer's private deployment enables learning.
os.environ["EPISODIC_MEMORY_LEARNING_ENABLED"] = "false"
os.environ["EPISODIC_MEMORY_RECONCILIATION_ENABLED"] = "false"
os.environ["EPISODIC_MEMORY_PROJECTION_ENABLED"] = "false"
os.environ["EPISODIC_MEMORY_OUTCOME_PROJECTOR_ENABLED"] = "false"
os.environ["EPISODIC_MEMORY_RETRIEVAL_SHADOW_ENABLED"] = "false"
os.environ["EPISODIC_MEMORY_PROMPT_ENABLED"] = "false"
os.environ["EPISODIC_MEMORY_ALLOWED_GROUP_IDS"] = ""

os.environ["EPISODIC_MEMORY_ALL_GROUPS"] = "false"
os.environ["EPISODIC_MEMORY_MODEL_RECALL_ENABLED"] = "false"

os.environ["BACKGROUND_FACT_ALL_GROUPS"] = "false"

os.environ["WORDCLOUD_ENABLED"] = "false"

os.environ["OCR_FALLBACK_ENABLED"] = "false"
