from __future__ import annotations

import importlib.util
import json
import os
from pathlib import Path
import socket
import subprocess
from types import SimpleNamespace

import pytest

from qq_hermes_bridge import search_config
from qq_hermes_bridge.search import canary, contracts


ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests" / "fixtures" / "search_quality_eval.json"


def test_offline_checks_are_network_free_and_do_not_mutate_environment(monkeypatch):
    before = dict(os.environ)

    def forbidden(*_args, **_kwargs):
        raise AssertionError("network forbidden")

    monkeypatch.setattr(socket, "create_connection", forbidden)
    monkeypatch.setattr(socket.socket, "connect", forbidden)
    monkeypatch.setattr(socket.socket, "connect_ex", forbidden)
    monkeypatch.setattr(subprocess, "run", forbidden)
    checks = canary.offline_checks(evaluator_path=FIXTURE)
    assert checks
    assert all(item["pass"] for item in checks)
    assert os.environ == before
    serialized = json.dumps(checks)
    for forbidden_text in ("2026", "http", "api_key", "endpoint", "group_id", "prompt", "exception"):
        assert forbidden_text not in serialized.casefold()


def test_default_cli_is_offline_and_content_safe(monkeypatch, capsys):
    monkeypatch.setattr(canary.config_utils, "load_dotenv", lambda *_: pytest.fail("dotenv forbidden"))
    monkeypatch.setattr(canary, "live_provider_checks", lambda *_args, **_kwargs: pytest.fail("live forbidden"))
    monkeypatch.setattr(canary, "live_fallback_check", lambda *_args, **_kwargs: pytest.fail("live forbidden"))
    monkeypatch.setattr(canary, "live_cache_check", lambda *_args, **_kwargs: pytest.fail("live forbidden"))
    monkeypatch.setattr(canary, "live_replay_checks", lambda *_args, **_kwargs: pytest.fail("live forbidden"))
    monkeypatch.setattr(canary, "live_service_check", lambda *_args, **_kwargs: pytest.fail("service forbidden"))
    assert canary.run_cli([], base_dir=ROOT) == canary.EXIT_OK
    payload = capsys.readouterr().out
    decoded = json.loads(payload)
    assert decoded["live"] is False
    assert decoded["status"] == "pass"
    assert sorted(decoded) == [
        "basic_attempt_count", "check_count", "checks", "live", "mode",
        "passed_count", "provider_request_count", "schema_version", "status",
        "tool_version", "working_tree_dirty",
    ]
    for forbidden_text in ("2026", "http", "api_key", "endpoint", "credential_env", "group_id", "prompt"):
        assert forbidden_text not in payload.casefold()


@pytest.mark.parametrize("args", [
    ["--mode", "providers"], ["--runs", "0"], ["--runs", "6"],
    ["--timeout", "0"], ["--timeout", "16"], ["--timeout", "nan"],
    ["--report", "unsafe.md"], ["--mode", "private-secret-mode"], ["--help"],
])
def test_cli_rejects_unsafe_arguments_without_output(args, capsys):
    assert canary.run_cli(args, base_dir=ROOT) == canary.EXIT_USAGE
    assert capsys.readouterr().out == ""


def test_provider_check_emits_structure_only():
    class Provider:
        runtime_health = "available"

        def search(self, request):
            return contracts.SearchResponse(True, (contracts.Evidence(
                "private title", "https://safe.example.org/item", "private snippet",
            ),), execution_summary=contracts.SearchExecutionSummary(
                tavily_basic_credit_equivalent_attempts=1,
            ))

    result = canary._provider_check("primary", Provider(), timeout=1.0)
    rendered = json.dumps(result)
    assert result["pass"] is True
    assert "private" not in rendered
    assert "example" not in rendered


def test_provider_exception_is_normalized_without_exception_content():
    class Provider:
        runtime_health = "unknown"

        def search(self, request):
            raise RuntimeError("private query https://private.example.org secret-value")

    rendered = json.dumps(canary._provider_check("primary", Provider(), timeout=1.0))
    assert '"error": "internal"' in rendered
    assert "private" not in rendered
    assert "secret-value" not in rendered
    assert "http" not in rendered


def test_provider_check_rejects_trust_metadata():
    class Provider:
        runtime_health = "available"

        def search(self, request):
            return contracts.SearchResponse(True, (contracts.Evidence(
                "title", "https://safe.example.org/item", "snippet",
                original_source=True,
            ),), execution_summary=contracts.SearchExecutionSummary(
                tavily_basic_credit_equivalent_attempts=1,
            ))

    result = canary._provider_check("primary", Provider(), timeout=1.0)
    assert result["pass"] is False


def _config(*, assist_slot: str = "ASSIST_SLOT") -> search_config.SearchConfig:
    return search_config.SearchConfig(
        True,
        search_config.SearchProviderConfig(
            "tavily", search_config.DEFAULT_TAVILY_ENDPOINT, "PRIMARY_SLOT",
        ),
        search_config.SearchProviderConfig(
            "anysearch", search_config.DEFAULT_ANYSEARCH_ENDPOINT, assist_slot,
        ),
        8.0,
        5,
        600.0,
        fallback=search_config.SearchProviderConfig(
            "searxng", "http://127.0.0.1:8080/search",
        ),
    )


def test_missing_assist_credential_never_constructs_anonymous_provider(monkeypatch):
    monkeypatch.setattr(canary.os, "getenv", lambda name, default="": "value" if name == "PRIMARY_SLOT" else "")
    monkeypatch.setattr(canary, "_provider_check", lambda stage, provider, timeout: canary._check(stage, True))
    monkeypatch.setattr(
        canary.anysearch,
        "AnySearchProvider",
        lambda *_args, **_kwargs: pytest.fail("anonymous assist forbidden"),
    )
    checks = canary.live_provider_checks(_config(), timeout=1.0)
    assist = next(item for item in checks if item["stage"] == "assist")
    assert assist == {
        "stage": "assist", "status": "fail", "error": "not_ready", "pass": False,
        "request_count": 0,
    }


def test_live_cache_proves_one_canonical_dispatch_and_zero_cost_hit(monkeypatch):
    instances = []

    class Provider:
        name = "canonical"
        identity = ("canonical", "route")

        def __init__(self, *_args, **_kwargs):
            instances.append(self)

        @staticmethod
        def normalize_request(request):
            return request

        def search(self, request):
            return contracts.SearchResponse(
                True,
                (contracts.Evidence("title", "https://cache.example/item", "snippet"),),
                execution_summary=contracts.SearchExecutionSummary(
                    primary_attempts=1,
                    primary_outcome="ok",
                    tavily_basic_credit_equivalent_attempts=1,
                    stop_reason="sufficient",
                ),
            )

    monkeypatch.setattr(canary.tavily, "TavilyProvider", Provider)
    result = canary.live_cache_check(_config(), timeout=1.0)
    assert len(instances) == 1
    assert result["pass"] is True
    assert result["network_calls"] == 1
    assert result["cache_hit"] is True


def test_forced_fallback_has_exact_fake_external_and_loopback_calls(monkeypatch):
    class LocalProvider:
        def __init__(self, *_args, **_kwargs):
            self.calls = 0

        def search(self, request):
            self.calls += 1
            return canary._fake_success()

    monkeypatch.setattr(canary.searxng, "SearxngProvider", LocalProvider)
    result = canary.live_fallback_check(_config(), timeout=8.0)
    assert result["pass"] is True
    assert result["primary_calls"] == 2
    assert result["assist_calls"] == 1
    assert result["fallback_calls"] == 1
    assert result["loopback_ready"] is True


def test_live_exception_is_normalized_to_fixed_json_and_exit(monkeypatch, capsys):
    monkeypatch.setattr(canary, "offline_checks", lambda **_kwargs: [canary._check("evaluator", True)])
    monkeypatch.setattr(canary.config_utils, "load_dotenv", lambda *_args, **_kwargs: None)
    monkeypatch.setattr(canary.search_config, "load_search_config", _config)
    monkeypatch.setattr(canary.search_preflight, "build_preflight", lambda *_args, **_kwargs: {
        "ready_role_count": 3, "credential_ready_count": 2,
        "credential_duplicate_definition_count": 0,
    })
    monkeypatch.setattr(
        canary,
        "live_cache_check",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(RuntimeError("private-secret-value")),
    )
    assert canary.run_cli(["--live", "--mode", "cache"], base_dir=ROOT) == canary.EXIT_LIVE_FAILED
    payload = capsys.readouterr().out
    decoded = json.loads(payload)
    assert decoded["checks"][-1] == {
        "stage": "live_cache", "status": "fail", "error": "internal", "pass": False,
    }
    assert "private-secret-value" not in payload


def test_duplicate_live_credentials_are_not_ready(monkeypatch, capsys):
    monkeypatch.setattr(canary, "offline_checks", lambda **_kwargs: [canary._check("evaluator", True)])
    monkeypatch.setattr(canary.config_utils, "load_dotenv", lambda *_args, **_kwargs: None)
    monkeypatch.setattr(canary.search_config, "load_search_config", _config)
    monkeypatch.setattr(canary.search_preflight, "build_preflight", lambda *_args, **_kwargs: {
        "ready_role_count": 3, "credential_ready_count": 2,
        "credential_duplicate_definition_count": 1,
    })
    assert canary.run_cli(["--live"], base_dir=ROOT) == canary.EXIT_NOT_READY
    payload = json.loads(capsys.readouterr().out)
    preflight = next(item for item in payload["checks"] if item["stage"] == "preflight")
    assert preflight["pass"] is False
    assert preflight["error"] == "not_ready"


def test_replay_accepts_two_of_three_qualified_only_when_every_run_is_usable(monkeypatch):
    results = iter([
        canary._check("replay_run", True, qualified_ready=True, basic_attempts=1),
        canary._check("replay_run", True, qualified_ready=True, basic_attempts=1),
        canary._check("replay_run", True, qualified_ready=False, basic_attempts=0),
    ])

    async def fake_once(*_args, **_kwargs):
        return next(results)

    monkeypatch.setattr(canary, "_replay_once", fake_once)
    checks = canary.live_replay_checks(_config(), runs=3, timeout=1.0)
    aggregate = checks[-1]
    assert aggregate["pass"] is True
    assert aggregate["usable_count"] == 3
    assert aggregate["qualified_count"] == 2


def test_replay_rejects_unbounded_route_calls(monkeypatch):
    async def fake_once(*_args, **_kwargs):
        return canary._check(
            "replay_run", True, qualified_ready=True, basic_attempts=1, primary_calls=3,
        )

    monkeypatch.setattr(canary, "_replay_once", fake_once)
    aggregate = canary.live_replay_checks(_config(), runs=1, timeout=1.0)[-1]
    assert aggregate["pass"] is False
    assert aggregate["unbounded_run_count"] == 1


def test_safe_report_has_only_aggregate_fields():
    report = canary.safe_report({
        "status": "pass",
        "checks": [{"stage": "primary", "status": "pass", "error": "none", "request_count": 1, "result_count": 2, "basic_attempts": 1}],
    }, revision="abc123", tested_at="2026-07-12T12:00:00+08:00")
    assert "abc123" in report
    assert "private" not in report
    assert "query" not in report.casefold()
    assert "endpoint" not in report.casefold()
    assert "tavily" not in report.casefold()
    assert "anysearch" not in report.casefold()
    assert "searxng" not in report.casefold()


def test_safe_report_obfuscates_hostile_revision_time_stage_and_values():
    marker = "private-secret-value"
    report = canary.safe_report({
        "status": marker,
        "working_tree_dirty": True,
        "checks": [{
            "stage": marker, "status": marker, "error": marker,
            "request_count": marker, "result_count": marker,
        }],
    }, revision=marker, tested_at=marker)
    assert marker not in report
    assert "Committed revision: unknown" in report
    assert "Tested at: unknown" in report
    assert "working-tree-with-uncommitted-changes" in report


def test_check_drops_unsafe_field_names_and_values():
    rendered = json.dumps(canary._check(
        "private-stage", True,
        credential_value="private-secret-value",
        stop_reason="private-secret-value",
    ))
    assert "private" not in rendered
    assert "credential" not in rendered
    assert '"stop_reason": "unknown"' in rendered


def test_report_symlink_is_rejected_without_write(tmp_path, capsys):
    docs = tmp_path / "docs"
    docs.mkdir()
    target = tmp_path / "outside.md"
    report = docs / "search-v2-canary-report.md"
    report.symlink_to(target)
    assert canary.run_cli(["--report", str(report)], base_dir=tmp_path) == canary.EXIT_USAGE
    assert capsys.readouterr().out == ""
    assert not target.exists()


def test_report_directory_and_symlinked_docs_parent_are_rejected(tmp_path, capsys):
    docs = tmp_path / "docs"
    docs.mkdir()
    report = docs / "search-v2-canary-report.md"
    report.mkdir()
    args = ["--live", "--mode", "all", "--report", str(report)]
    assert canary.run_cli(args, base_dir=tmp_path) == canary.EXIT_USAGE
    report.rmdir()
    docs.rmdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    docs.symlink_to(outside, target_is_directory=True)
    assert canary.run_cli(args, base_dir=tmp_path) == canary.EXIT_USAGE
    assert capsys.readouterr().out == ""


def test_report_write_failure_is_fixed_json_and_exit_code(monkeypatch, tmp_path, capsys):
    docs = tmp_path / "docs"
    docs.mkdir()
    fixture_dir = tmp_path / "tests" / "fixtures"
    fixture_dir.mkdir(parents=True)
    monkeypatch.setattr(canary, "offline_checks", lambda **_kwargs: [canary._check("evaluator", True)])
    monkeypatch.setattr(canary.config_utils, "load_dotenv", lambda *_args, **_kwargs: None)
    monkeypatch.setattr(canary.search_config, "load_search_config", _config)
    monkeypatch.setattr(canary.search_preflight, "build_preflight", lambda *_args, **_kwargs: {
        "ready_role_count": 3, "credential_ready_count": 2,
        "credential_duplicate_definition_count": 0,
    })
    monkeypatch.setattr(canary, "live_provider_checks", lambda *_args, **_kwargs: [canary._check("primary", True)])
    monkeypatch.setattr(canary, "live_fallback_check", lambda *_args, **_kwargs: canary._check("forced_fallback", True))
    monkeypatch.setattr(canary, "live_cache_check", lambda *_args, **_kwargs: canary._check("live_cache", True))
    monkeypatch.setattr(canary, "live_replay_checks", lambda *_args, **_kwargs: [canary._check("replay", True)])
    monkeypatch.setattr(canary, "live_service_check", lambda *_args, **_kwargs: [canary._check("service_admin", True)])
    monkeypatch.setattr(Path, "write_text", lambda *_args, **_kwargs: (_ for _ in ()).throw(OSError("private")))
    path = docs / "search-v2-canary-report.md"
    assert canary.run_cli([
        "--live", "--mode", "all", "--runs", "3", "--report", str(path),
    ], base_dir=tmp_path) == canary.EXIT_LIVE_FAILED
    payload = capsys.readouterr().out
    decoded = json.loads(payload)
    assert decoded["status"] == "fail"
    assert decoded["checks"][-1]["stage"] == "report"
    assert "private" not in payload


@pytest.mark.parametrize("args", [
    ["--report", "docs/search-v2-canary-report.md"],
    ["--live", "--mode", "providers", "--report", "docs/search-v2-canary-report.md"],
    ["--live", "--mode", "all", "--runs", "2", "--report", "docs/search-v2-canary-report.md"],
])
def test_official_report_requires_complete_three_run_live_suite(args, capsys):
    assert canary.run_cli(args, base_dir=ROOT) == canary.EXIT_USAGE
    assert capsys.readouterr().out == ""


def test_service_check_verifies_restart_health_preflight_and_final_admin(monkeypatch, tmp_path):
    calls = []

    def fake_run(command, **_kwargs):
        calls.append(tuple(command))
        return SimpleNamespace(returncode=0)

    class Response:
        status_code = 200

        def __init__(self, payload):
            self._payload = payload

        def json(self):
            return self._payload

    import httpx

    monkeypatch.setattr(canary.subprocess, "run", fake_run)
    monkeypatch.setattr(
        httpx,
        "get",
        lambda url, **_kwargs: Response({"ok": True}) if url.endswith("/health") else Response({
            "web_search": {
                "orchestrator_mode": "v1", "v2_canary_enabled": False,
                "primary": {"ready": True}, "assist": {"ready": True},
                "fallback": {"ready": True},
            },
        }),
    )
    monkeypatch.setattr(canary.search_config, "load_search_config", lambda: _config())
    monkeypatch.setattr(canary.search_preflight, "build_preflight", lambda *_args, **_kwargs: {
        "ready_role_count": 3, "credential_ready_count": 2,
        "credential_duplicate_definition_count": 0,
    })
    checks = canary.live_service_check(timeout=1.0, base_dir=tmp_path)
    assert all(item["pass"] for item in checks)
    assert [item["stage"] for item in checks] == [
        "service_restart", "service_health", "service_preflight", "service_admin",
    ]
    assert calls[0][:3] == ("systemctl", "--user", "restart")


def test_wrapper_import_does_not_run_cli(capsys):
    path = ROOT / "scripts" / "search-v2-canary.py"
    spec = importlib.util.spec_from_file_location("search_v2_canary_script", path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    assert capsys.readouterr().out == ""


def test_canary_module_has_no_model_or_onebot_send_dependency():
    source = Path(canary.__file__).read_text(encoding="utf-8")
    assert "model_client" not in source
    assert "generation_service" not in source
    assert "send_group_msg" not in source
    assert '"/test"' not in source
