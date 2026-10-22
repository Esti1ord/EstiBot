"""Runtime wiring uses invented configuration and mocked providers only."""
import asyncio

from qq_hermes_bridge import memory_organization
from test_admin_routes import load_bridge_module


def test_model_runner_has_distinct_purpose_and_sufficient_structured_output_budget(monkeypatch):
    bridge = load_bridge_module()
    seen = {}
    monkeypatch.setattr(bridge, "primary_text_http_config_for_group", lambda gid: {"model": "invented"})
    def run(prompt, **kwargs):
        seen.update(kwargs)
        return {"ok": True, "text": '{"version":1}'}
    monkeypatch.setattr(bridge, "run_text_http_result", run)
    assert bridge._memory_organization_generate("invented prompt", 123) == '{"version":1}'
    assert seen["purpose"] == "memory_organization"
    assert seen["max_output_tokens"] == 16384
    assert seen["max_reply_chars"] == 60000
    assert seen["json_output"] is True


def test_http_runner_honors_output_override_and_preserves_purpose(monkeypatch):
    bridge = load_bridge_module()
    seen = {}
    def complete(prompt, **kwargs):
        seen.update(kwargs)
        return {"ok": True, "text": "{}"}
    monkeypatch.setattr(bridge.model_client, "run_openai_compatible_chat_completion", complete)
    monkeypatch.setattr(bridge, "runtime_stat", lambda *a, **kw: None)
    monkeypatch.setattr(bridge, "log", lambda *a, **kw: None)
    bridge.run_text_http_result("invented", config={}, purpose="memory_organization", max_output_tokens=16384, json_output=True)
    assert seen["max_output_tokens"] == 16384
    assert seen["usage_purpose"] == "memory_organization"
    assert seen["json_output"] is True


def test_global_kill_switch_and_archive_requirement_are_lazy(monkeypatch):
    bridge = load_bridge_module()
    monkeypatch.setattr(bridge, "_MEMORY_ORGANIZATION_COORDINATOR", None)
    monkeypatch.setattr(bridge, "MEMORY_ORGANIZATION_POLICY", memory_organization.OrganizationPolicy(enabled=False))
    monkeypatch.setattr(bridge, "background_fact_service_runtime", lambda: (_ for _ in ()).throw(AssertionError("should stay lazy")))
    bridge.start_memory_organization()
    assert bridge._MEMORY_ORGANIZATION_COORDINATOR is None
    monkeypatch.setattr(bridge, "MEMORY_ORGANIZATION_POLICY", memory_organization.OrganizationPolicy(enabled=True))
    bridge.start_memory_organization()  # The imported synthetic archive is disabled.
    assert bridge._MEMORY_ORGANIZATION_COORDINATOR is None


def test_lifespan_stops_daily_worker(monkeypatch):
    bridge = load_bridge_module()
    called = []
    async def noop(*args, **kwargs):
        pass
    class Worker:
        async def shutdown(self, **kwargs):
            called.append("stop")
    monkeypatch.setattr(bridge, "start_memory_organization", lambda: called.append("start"))
    monkeypatch.setattr(bridge, "_MEMORY_ORGANIZATION_COORDINATOR", Worker())
    for name in ("warm_style_learning_cards", "warm_local_ocr_runtime", "wait_ocr_semantic_tasks",
                 "wait_feedback_learning_tasks", "wait_style_learning_tasks"):
        monkeypatch.setattr(bridge, name, noop)
    async def run():
        async with bridge.app_lifespan(bridge.app):
            assert called == ["start"]
    asyncio.run(run())
    assert called == ["start", "stop"]
