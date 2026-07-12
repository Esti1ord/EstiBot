import json

from qq_hermes_bridge import search_config, search_preflight


def test_preflight_reports_only_boolean_count_role_and_selector_state(monkeypatch):
    monkeypatch.setenv("PRIMARY_TEST_KEY", "PRIVATE_PRIMARY_SECRET")
    monkeypatch.setenv("ASSIST_TEST_KEY", "PRIVATE_ASSIST_SECRET")
    config = search_config.SearchConfig(
        enabled=True,
        primary=search_config.SearchProviderConfig(
            name="tavily", endpoint="https://api.tavily.com/search", api_key_env="PRIMARY_TEST_KEY",
        ),
        secondary=search_config.SearchProviderConfig(
            name="anysearch", endpoint="https://api.anysearch.com/mcp", api_key_env="ASSIST_TEST_KEY",
        ),
        fallback=search_config.SearchProviderConfig(
            name="searxng", endpoint="http://127.0.0.1:18888/search", api_key_env="",
        ),
        timeout_seconds=8,
        max_results=5,
        cache_ttl_seconds=600,
        v2_canary_enabled=True,
        v2_canary_group_ids=frozenset({123, 456}),
    )

    result = search_preflight.build_preflight(config)
    rendered = json.dumps(result, sort_keys=True)

    assert result["configured_role_count"] == 3
    assert result["ready_role_count"] == 3
    assert result["credential_configured_count"] == 2
    assert result["credential_ready_count"] == 2
    assert result["credential_duplicate_definition_count"] == 0
    assert result["orchestrator"] == {
        "mode": "v1", "status": "selected_v1", "v2_canary_enabled": True,
        "v2_canary_group_count": 2,
    }
    assert set(result["roles"]) == {"primary", "assist", "fallback"}
    assert "PRIVATE" not in rendered
    assert "PRIMARY_TEST_KEY" not in rendered
    assert "ASSIST_TEST_KEY" not in rendered
    assert "tavily" not in rendered
    assert "anysearch" not in rendered
    assert "searxng" not in rendered
    assert "123" not in rendered
    assert "456" not in rendered


def test_preflight_v2_request_reports_fixed_fallback_without_executing_v2():
    config = search_config.SearchConfig(
        enabled=False,
        primary=search_config.SearchProviderConfig(name="", endpoint="", api_key_env=""),
        secondary=None,
        timeout_seconds=8,
        max_results=5,
        cache_ttl_seconds=600,
        orchestrator="v2",
        orchestrator_config_status="v2_unavailable_fallback_v1",
    )

    result = search_preflight.build_preflight(config)

    assert result["orchestrator"]["mode"] == "v1"
    assert result["orchestrator"]["status"] == "v2_unavailable_fallback_v1"
    assert result["ready_role_count"] == 0


def test_preflight_requires_an_explicit_anysearch_credential_value_when_named(monkeypatch):
    monkeypatch.delenv("ASSIST_TEST_KEY", raising=False)
    config = search_config.SearchConfig(
        enabled=True,
        primary=search_config.SearchProviderConfig(
            name="tavily", endpoint="https://api.tavily.com/search", api_key_env="PRIMARY_TEST_KEY",
        ),
        secondary=search_config.SearchProviderConfig(
            name="anysearch", endpoint="https://api.anysearch.com/mcp", api_key_env="ASSIST_TEST_KEY",
        ),
        timeout_seconds=8,
        max_results=5,
        cache_ttl_seconds=600,
    )
    monkeypatch.setenv("PRIMARY_TEST_KEY", "synthetic-value")

    result = search_preflight.build_preflight(config)

    assert result["roles"]["assist"] == {
        "configured": True,
        "credential_configured": True,
        "credential_ready": False,
        "route_ready": False,
    }
    assert result["ready_role_count"] == 1


def test_preflight_does_not_call_provider_search_methods(monkeypatch):
    def forbidden(*_args, **_kwargs):
        raise AssertionError("preflight must not issue a search request")

    monkeypatch.setattr(search_preflight.search_provider.TavilyProvider, "search", forbidden)
    monkeypatch.setattr(search_preflight.search_provider.AnySearchProvider, "search", forbidden)
    config = search_config.SearchConfig(
        enabled=True,
        primary=search_config.SearchProviderConfig(
            name="tavily", endpoint="https://api.tavily.com/search", api_key_env="",
        ),
        secondary=search_config.SearchProviderConfig(
            name="anysearch", endpoint="https://api.anysearch.com/mcp", api_key_env="",
        ),
        timeout_seconds=8,
        max_results=5,
        cache_ttl_seconds=600,
    )

    result = search_preflight.build_preflight(config)

    assert result["configured_role_count"] == 1


def test_preflight_counts_duplicate_credential_definitions_without_exposing_names(tmp_path, monkeypatch):
    monkeypatch.setenv("PRIMARY_TEST_KEY", "PRIVATE_VALUE")
    dotenv = tmp_path / ".env"
    dotenv.write_text(
        "PRIMARY_TEST_KEY=first\nPRIMARY_TEST_KEY=second\nUNRELATED_KEY=value\n",
        encoding="utf-8",
    )
    config = search_config.SearchConfig(
        enabled=True,
        primary=search_config.SearchProviderConfig(
            name="tavily", endpoint="https://api.tavily.com/search", api_key_env="PRIMARY_TEST_KEY",
        ),
        secondary=None,
        timeout_seconds=8,
        max_results=5,
        cache_ttl_seconds=600,
    )

    result = search_preflight.build_preflight(config, dotenv_path=dotenv)
    rendered = json.dumps(result, sort_keys=True)

    assert result["credential_duplicate_definition_count"] == 1
    assert "PRIMARY_TEST_KEY" not in rendered
    assert "PRIVATE_VALUE" not in rendered
