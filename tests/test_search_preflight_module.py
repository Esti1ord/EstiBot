from qq_hermes_bridge import search_config, search_preflight


def config(*, enabled=True, assist_key="ASSIST_TEST_KEY"):
    return search_config.SearchConfig(
        enabled=enabled,
        primary=search_config.SearchProviderConfig(
            "tavily", search_config.DEFAULT_TAVILY_ENDPOINT, "PRIMARY_TEST_KEY",
        ),
        assist=search_config.SearchProviderConfig(
            "anysearch", search_config.DEFAULT_ANYSEARCH_ENDPOINT, assist_key,
        ),
        fallback=search_config.SearchProviderConfig(
            "searxng", "http://127.0.0.1:18888/search", "",
        ),
        timeout_seconds=8,
        max_results=5,
    )


def test_preflight_reports_only_canonical_roles_and_v2_readiness(monkeypatch):
    monkeypatch.setenv("PRIMARY_TEST_KEY", "configured")
    monkeypatch.setenv("ASSIST_TEST_KEY", "configured")
    result = search_preflight.build_preflight(config())
    assert result["configured_role_count"] == 3
    assert result["ready_role_count"] == 3
    assert result["credential_ready_count"] == 2
    assert result["orchestrator"] == {"mode": "v2", "status": "selected_v2"}
    assert set(result["roles"]) == {"primary", "assist", "fallback", "deepseek"}
    assert not result["roles"]["deepseek"]["configured"]
    assert "secondary" not in repr(result)


def test_preflight_fails_closed_when_stack_is_incomplete(monkeypatch):
    monkeypatch.delenv("PRIMARY_TEST_KEY", raising=False)
    monkeypatch.delenv("ASSIST_TEST_KEY", raising=False)
    result = search_preflight.build_preflight(config(enabled=False))
    assert result["ready_role_count"] == 0
    assert result["orchestrator"]["status"] == "v2_unavailable"


def test_preflight_requires_named_authenticated_assist_credential(monkeypatch):
    monkeypatch.setenv("PRIMARY_TEST_KEY", "configured")
    monkeypatch.delenv("ASSIST_TEST_KEY", raising=False)
    result = search_preflight.build_preflight(config())
    assert result["roles"]["assist"]["credential_configured"] is True
    assert result["roles"]["assist"]["credential_ready"] is False
    assert result["roles"]["assist"]["route_ready"] is False


def test_preflight_counts_duplicate_definitions_without_exposing_names(tmp_path, monkeypatch):
    monkeypatch.setenv("PRIMARY_TEST_KEY", "configured")
    monkeypatch.setenv("ASSIST_TEST_KEY", "configured")
    dotenv = tmp_path / ".env"
    dotenv.write_text("PRIMARY_TEST_KEY=a\nPRIMARY_TEST_KEY=b\n", encoding="utf-8")
    result = search_preflight.build_preflight(config(), dotenv_path=dotenv)
    assert result["credential_duplicate_definition_count"] == 1
    assert "PRIMARY_TEST_KEY" not in repr(result)
