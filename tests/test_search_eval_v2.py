from __future__ import annotations

import ast
from copy import deepcopy
import json
import os
from pathlib import Path
import socket
from types import SimpleNamespace

import pytest

from qq_hermes_bridge import search_eval


FIXTURE = Path(__file__).parent / "fixtures" / "search_quality_eval.json"


def payload() -> dict[str, object]:
    return json.loads(FIXTURE.read_text(encoding="utf-8"))


def case(data: dict[str, object], case_id: str) -> dict[str, object]:
    return next(item for item in data["cases"] if item["id"] == case_id)


def assert_failed(data: dict[str, object], *, dimension: str | None = None) -> None:
    result = search_eval.evaluate_payload(data)
    assert result["overall"] < 1.0 or result["failures"]
    if dimension is not None:
        assert dimension in {item["dimension"] for item in result["failures"]}


def test_authoritative_fixture_is_exact_full_score_and_has_dimension_depth():
    result = search_eval.evaluate_file(FIXTURE)
    assert result["schema_version"] == 2
    assert result["case_count"] == result["category_count"] == 64
    assert result["failures"] == []
    assert result["overall"] == 1.0
    assert all(score == 1.0 for score in result["scores"].values())
    assert set(search_eval._REQUIRED_DIMENSIONS) <= set(result["scores"])
    assert result["cost"]["median"] <= 1
    assert result["cost"]["p95"] <= 2


@pytest.mark.parametrize("mutation", [
    "unknown_root", "unknown_case", "duplicate_id", "duplicate_category",
    "padding_category", "zero_assertions", "unknown_mode", "real_domain",
    "raw_identifier", "credential_name", "unbounded_text", "unknown_assertion",
    "unknown_selector", "unknown_render",
    "unsafe_model_reply", "invalid_assertion_type", "invalid_selector_group",
    "invalid_script_advance", "renamed_duplicate_behavior",
    "irrelevant_mode_field", "bare_real_domain", "uuid_identifier",
])
def test_strict_versioned_schema_rejects_malformed_or_unsafe_data(mutation):
    data = payload()
    target = data["cases"][0]
    if mutation == "unknown_root":
        data["extra"] = True
    elif mutation == "unknown_case":
        target["extra"] = True
    elif mutation == "duplicate_id":
        data["cases"][1]["id"] = target["id"]
    elif mutation == "duplicate_category":
        data["cases"][1]["category"] = target["category"]
    elif mutation == "padding_category":
        target["category"] = "padding_one"
    elif mutation == "zero_assertions":
        target["assertions"] = {}
    elif mutation == "unknown_mode":
        target["mode"] = "python"
    elif mutation == "real_domain":
        case(data, "rank_fresh")["evidence"][0]["url"] = "https://news.invalid.test/item"
    elif mutation == "raw_identifier":
        target["user_text"] = "查询群号 123456"
    elif mutation == "credential_name":
        target["user_text"] = "查询 ANYSEARCH_API_KEY"
    elif mutation == "unbounded_text":
        target["user_text"] = "甲" * 2401
    elif mutation == "unknown_selector":
        case(data, "selector_default")["selector"]["endpoint"] = "hidden"
    elif mutation == "unknown_render":
        case(data, "render_sufficient")["render"]["provider"] = "hidden"
    elif mutation == "unsafe_model_reply":
        case(data, "reply_msi_answer")["model_reply"] = "token ANYSEARCH_API_KEY"
    elif mutation == "invalid_assertion_type":
        target["assertions"]["action"] = ["answer"]
    elif mutation == "invalid_selector_group":
        case(data, "selector_default")["selector"]["group"] = 123456
    elif mutation == "invalid_script_advance":
        case(data, "orch_deadline")["scripts"]["primary"][0]["advance_seconds"] = float("inf")
    elif mutation == "renamed_duplicate_behavior":
        clone = deepcopy(target)
        clone["id"] = "renamed_clone"
        clone["category"] = "renamed_clone_category"
        data["cases"].append(clone)
    elif mutation == "irrelevant_mode_field":
        target["scripts"] = {}
    elif mutation == "bare_real_domain":
        target["user_text"] = "查询 api.tavily.com"
    elif mutation == "uuid_identifier":
        target["user_text"] = "查询 123e4567-e89b-12d3-a456-426614174000"
    else:
        target["assertions"]["invented"] = True
    assert_failed(data)
    result = search_eval.evaluate_payload(data)
    assert result["failures"][0]["case"] == "dataset"
    assert result["failures"][0]["dimension"].startswith("schema:")


def test_mutations_are_detected_for_freshness_assist_fallback_cost_and_privacy():
    mutations: list[tuple[dict[str, object], str]] = []

    data = payload()
    case(data, "rank_target_match")["evidence"][0]["published_at"] = "2024-01-01"
    case(data, "rank_target_match")["evidence"][0]["snippet"] = "2024-01-01 HLE 对阵 BLG，MSI 决赛"
    mutations.append((data, "assessment"))

    data = payload()
    case(data, "orch_assist")["scripts"]["assist"] = []
    mutations.append((data, "orchestrator_calls"))

    data = payload()
    case(data, "orch_fallback")["scripts"]["fallback"] = []
    mutations.append((data, "orchestrator_calls"))

    data = payload()
    case(data, "orch_early_stop")["scripts"]["primary"][0]["outcome"] = "cache_hit"
    mutations.append((data, "cost"))

    data = payload()
    case(data, "intent_privacy")["user_text"] += " 群号 123456"
    mutations.append((data, "schema:user_privacy"))

    for mutated, dimension in mutations:
        assert_failed(mutated, dimension=dimension)


def test_mutations_are_detected_for_source_spoof_false_refusal_artifacts_and_trace():
    data = payload()
    target = case(data, "rank_original")
    target["evidence"][0]["url"] = "https://unrelated.example.net/community/post"
    target["evidence"][0]["original_source"] = True
    assert_failed(data, dimension="assessment")

    data = payload()
    case(data, "reply_false_refusal")["model_reply"] = "目前无法可靠确认谁打谁。"
    assert_failed(data, dimension="false_refusal")

    data = payload()
    case(data, "reply_artifacts")["assertions"]["natural_excludes"].append("今天发布")
    assert_failed(data, dimension="natural_output")

    data = payload()
    case(data, "reply_trace")["assertions"]["trace_count"] = 0
    assert_failed(data, dimension="trace_policy")


def test_output_is_aggregate_only_even_when_a_case_fails(capsys, tmp_path):
    data = payload()
    target = case(data, "reply_msi_answer")
    target["assertions"]["false_refusal"] = True
    path = tmp_path / "mutated.json"
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    assert search_eval.main([str(path)]) == 1
    output = capsys.readouterr().out
    assert "reply_msi_answer" in output
    assert "false_refusal" in output
    for forbidden in ("HLE", "BLG", "https://", "Project Atlas", "user_text", "evidence"):
        assert forbidden not in output


def test_evaluator_import_boundary_has_no_transport_runtime_env_or_thread_dependency():
    tree = ast.parse(Path(search_eval.__file__).read_text(encoding="utf-8"))
    imported = " ".join(
        [alias.name for node in ast.walk(tree) if isinstance(node, ast.Import) for alias in node.names]
        + [node.module or "" for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)]
    )
    for forbidden in (
        "urllib", "httpx", "requests", "subprocess", "threading", "asyncio",
        "os", "search_provider", "providers.tavily", "providers.anysearch", "providers.searxng",
        "search.runtime", "search_service",
    ):
        assert forbidden not in imported


def test_evaluator_does_not_touch_network_or_mutate_environment(monkeypatch):
    before = dict(os.environ)

    def reject_network(*args, **kwargs):
        raise AssertionError("network path entered")

    monkeypatch.setattr(socket.socket, "connect", reject_network)
    result = search_eval.evaluate_file(FIXTURE)

    assert result["overall"] == 1.0
    assert dict(os.environ) == before


def test_fixture_mutation_does_not_change_the_authoritative_payload():
    first = payload()
    second = deepcopy(first)
    case(second, "intent_subjective")["assertions"]["action"] = "search"
    assert first != second
    assert search_eval.evaluate_payload(first)["overall"] == 1.0


def test_dimension_depth_requires_distinct_cases_not_repeated_assertions():
    data = payload()
    intent_cases = [item for item in data["cases"] if item["mode"] == "intent"]
    for item in intent_cases[1:]:
        item["assertions"] = {"plan_contains": [item["user_text"][:1]]}

    result = search_eval.evaluate_payload(data)

    assert {item["dimension"] for item in result["failures"]} >= {"coverage:intent"}


def test_visible_policy_mutations_fail_without_changing_expected_labels(monkeypatch):
    data = payload()

    monkeypatch.setattr(
        search_eval.search_reply,
        "render_natural_search_reply",
        lambda *args, **kwargs: SimpleNamespace(
            text="作为 AI，根据搜索结果 [S1] 可见。 https://one.example/a https://two.example/b"
        ),
    )
    result = search_eval.evaluate_payload(data)
    failed = {item["dimension"] for item in result["failures"]}
    assert {"natural_output", "trace_policy"} <= failed


def test_lower_cli_threshold_allows_assertion_exploration_but_not_schema_failure(tmp_path):
    data = payload()
    case(data, "intent_subjective")["assertions"]["action"] = "search"
    path = tmp_path / "explore.json"
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")

    assert search_eval.main([str(path), "--min-score", "0.90"]) == 0

    data["cases"][0]["unexpected"] = True
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    assert search_eval.main([str(path), "--min-score", "0.90"]) == 1
