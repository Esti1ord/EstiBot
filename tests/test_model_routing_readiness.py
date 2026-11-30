import os
from test_three_model_fallback import configure


def test_strict_503_fallback_advances_past_unready_first_backup_to_second(monkeypatch):
    bridge = configure(monkeypatch)
    monkeypatch.setattr(bridge, "MODEL_FALLBACK_503_ONLY", True)
    monkeypatch.setattr(bridge, "FALLBACK_MODEL_API_KEY_ENV", "TEST_UNREADY_FALLBACK_KEY")
    monkeypatch.delenv("TEST_UNREADY_FALLBACK_KEY", raising=False)
    real_chat = bridge.model_client.run_openai_compatible_chat_completion
    seen = []

    def fake_chat(prompt, **kwargs):
        if not os.getenv(kwargs["api_key_env"], "").strip():
            return real_chat(prompt, **kwargs)
        seen.append(kwargs["model"])
        return {"ok": True, "text": "recovered from fallback2", "reason": ""}

    monkeypatch.setattr(bridge.model_client, "run_openai_compatible_chat_completion", fake_chat)
    token = bridge._direct_provider_attempts_remaining.set(1)
    try:
        result = bridge.run_model_fallback_result("hello", bridge.TARGET_GROUP_ID, purpose="direct_reply", primary_reason="http_status")
    finally:
        bridge._direct_provider_attempts_remaining.reset(token)
    assert result["ok"] is True
    assert result["text"] == "recovered from fallback2"
    assert seen == ["third"]
