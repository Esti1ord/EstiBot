from __future__ import annotations

import ast
from copy import deepcopy
import json
import os
from pathlib import Path
import socket
import threading

import pytest

from qq_hermes_bridge import chat_naturalness_eval as naturalness
from qq_hermes_bridge import config_utils


FIXTURE = Path(__file__).parent / "fixtures" / "chat_naturalness_baseline.json"


def payload() -> dict[str, object]:
    return json.loads(FIXTURE.read_text(encoding="utf-8"))


def find_case(data: dict[str, object], case_id: str) -> dict[str, object]:
    return next(item for item in data["cases"] if item["id"] == case_id)


def test_authoritative_fixture_covers_every_behavior_metric_and_orders_candidates():
    data = payload()
    result = naturalness.evaluate_payload(data)

    assert result["case_count"] == result["category_count"] == 13
    assert {item["behavior"] for item in data["cases"]} == naturalness.REQUIRED_BEHAVIORS
    assert set(result["metric_scores"]) == set(naturalness.REQUIRED_METRICS)
    assert result["metric_scores"] == result["candidate_metric_scores"]["base"]
    assert all(score == 1.0 for score in result["candidate_metric_scores"]["good"].values())
    assert {item["metric"] for item in result["failures"]} >= set(naturalness.REQUIRED_METRICS)
    assert result["candidate_scores"]["good"] == 1.0
    assert result["candidate_scores"]["good"] > result["candidate_scores"]["base"] > result["candidate_scores"]["bad"]
    assert result["overall"] == result["candidate_scores"]["base"]
    assert result["ordering_pass"] is True


def test_baseline_metadata_names_the_current_prompt_profile_without_private_config():
    baseline = payload()["baseline"]
    assert baseline == {
        "profile_id": "legacy_prompt_profile_2026_07_13",
        "prompt_renderer": "typed_sections_legacy",
        "direct_builder": "prompt_service_build_direct_prompt",
        "proactive_builder": "prompt_service_build_proactive_prompt",
        "model_configuration": "tracked_default_primary_deepseekv4_fallback_deepseekv4flash_env_overridable",
        "style_source": "stable_persona_group_profile_and_hash_selected_hint",
        "candidate_annotation_contract": "reply_act_addressee_and_tone_are_independent_human_observations_not_model_output",
        "captured_on": "2026_07_13",
    }
    assert payload()["human_rubric"]["document"] == "docs/chat-naturalness-human-ab-rubric.md"
    assert config_utils.DEFAULT_PRIMARY_CHAT_MODEL in baseline["model_configuration"]
    assert config_utils.DEFAULT_FALLBACK_CHAT_MODEL in baseline["model_configuration"]


@pytest.mark.parametrize("mutation", [
    "root_field", "missing_baseline", "duplicate_id", "duplicate_category",
    "filler_category", "disguised_filler_category", "duplicate_behavior", "unknown_behavior", "missing_label",
    "bad_enum", "bad_tone", "candidate_names", "unexpected_empty", "real_url", "identifier",
    "secret", "oversized", "missing_search_metric", "missing_repetition_metric", "missing_behavior",
])
def test_schema_rejects_malformed_duplicate_filler_or_unsafe_fixture_data(mutation):
    data = payload()
    first = data["cases"][0]
    if mutation == "root_field":
        data["private"] = True
    elif mutation == "missing_baseline":
        del data["baseline"]["prompt_renderer"]
    elif mutation == "duplicate_id":
        data["cases"][1]["id"] = first["id"]
    elif mutation == "duplicate_category":
        data["cases"][1]["category"] = first["category"]
    elif mutation == "filler_category":
        first["category"] = "filler_extra"
    elif mutation == "disguised_filler_category":
        first["category"] = "extra_filler_case"
    elif mutation == "duplicate_behavior":
        clone = deepcopy(first)
        clone["id"] = "renamed_same_case"
        clone["category"] = "renamed_same_category"
        data["cases"].append(clone)
    elif mutation == "unknown_behavior":
        first["behavior"] = "small_talk"
    elif mutation == "missing_label":
        del first["labels"]["tones"]
    elif mutation == "bad_enum":
        first["labels"]["reply_act"] = "lecture"
    elif mutation == "bad_tone":
        first["candidates"][0]["tone"] = "whatever"
    elif mutation == "candidate_names":
        first["candidates"][1]["name"] = "good"
    elif mutation == "unexpected_empty":
        first["candidates"][0]["reply"] = ""
    elif mutation == "real_url":
        first["current_message"] = "看看 https://private.invalid/item"
    elif mutation == "identifier":
        first["current_message"] = "群号 12345678"
    elif mutation == "secret":
        first["current_message"] = "API_KEY 在哪"
    elif mutation == "oversized":
        first["current_message"] = "甲" * 1201
    elif mutation == "missing_search_metric":
        find_case(data, "search_lineup_unknown")["labels"]["search_evidence"] = "usable"
    elif mutation == "missing_repetition_metric":
        for item in data["cases"]:
            item["recent_bot_outputs"] = []
    else:
        data["cases"] = [item for item in data["cases"] if item["behavior"] != "comfort"]

    result = naturalness.evaluate_payload(data)
    assert result["case_count"] == 0
    assert result["failures"][0]["metric"].startswith("schema:")


def test_each_metric_is_scored_from_reply_and_turn_labels():
    data = payload()
    expected = set(naturalness.REQUIRED_METRICS)
    observed: set[str] = set()
    for item in data["cases"]:
        labels = item["labels"]
        for candidate in item["candidates"]:
            scores = naturalness._candidate_scores(item, candidate)
            assert set(scores) == expected
            if candidate["name"] == "good":
                assert all(value for value in scores.values() if value is not None), item["id"]
            else:
                observed.update(name for name, passed in scores.items() if passed is False)
    assert observed == expected


def test_aggregate_ordering_gate_detects_a_degraded_good_candidate():
    data = payload()
    target = find_case(data, "search_release")
    target["candidates"][0].update({
        "reply": "作为助手我无法可靠确认。",
        "reply_act": "clarify",
        "addressee": "unknown",
        "tone": "formal",
    })
    result = naturalness.evaluate_payload(data)
    assert result["candidate_scores"]["good"] < 1.0
    assert result["ordering_pass"] is False
    assert any(item["metric"] == "ordering" for item in result["failures"])


def test_cli_is_deterministic_aggregate_only_and_never_prints_fixture_text(capsys, tmp_path):
    data = payload()
    target = find_case(data, "fact_schedule")
    target["candidates"][0]["tone"] = "formal"
    path = tmp_path / "baseline.json"
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")

    first_code = naturalness.main([str(path)])
    first = capsys.readouterr().out
    second_code = naturalness.main([str(path)])
    second = capsys.readouterr().out

    assert first_code == second_code == 1
    assert first == second
    for forbidden in (
        "fact_schedule", "search_release", "两点", "还是老地方", "最新稳定版",
        "准备这么久", "current_message", "reply\"",
    ):
        assert forbidden not in first


def test_insufficient_search_requires_natural_uncertainty_not_generic_refusal():
    case = find_case(payload(), "search_lineup_unknown")
    scores = {item["name"]: naturalness._candidate_scores(case, item) for item in case["candidates"]}

    assert scores["good"]["disclaimer_fit"] is True
    assert scores["good"]["factual_search_fit"] is True
    assert scores["base"]["disclaimer_fit"] is False
    assert scores["base"]["factual_search_fit"] is False
    assert scores["bad"]["factual_search_fit"] is False


def test_candidate_social_labels_are_declared_independent_human_observations():
    data = payload()
    assert data["baseline"]["candidate_annotation_contract"].endswith("not_model_output")
    rubric = (Path(__file__).parents[1] / data["human_rubric"]["document"]).read_text(encoding="utf-8")
    assert "independent human observations" in rubric
    assert "must not be" in rubric and "supplied by the model" in rubric


def test_evaluator_has_offline_import_boundary_and_does_not_touch_environment_or_network(monkeypatch):
    tree = ast.parse(Path(naturalness.__file__).read_text(encoding="utf-8"))
    imported = " ".join(
        [alias.name for node in ast.walk(tree) if isinstance(node, ast.Import) for alias in node.names]
        + [node.module or "" for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)]
    )
    for forbidden in (
        "urllib", "httpx", "requests", "subprocess", "threading", "asyncio", "os",
        "runtime", "model_client", "onebot", "search.runtime", "providers",
    ):
        assert forbidden not in imported

    before = dict(os.environ)

    def reject_network(*args, **kwargs):
        raise AssertionError("network path entered")

    monkeypatch.setattr(socket.socket, "connect", reject_network)
    monkeypatch.setattr(socket, "create_connection", reject_network)
    monkeypatch.setattr(socket, "getaddrinfo", reject_network)
    monkeypatch.setattr(threading.Thread, "start", reject_network)
    result = naturalness.evaluate_file(FIXTURE)
    assert result["candidate_scores"]["good"] == 1.0
    assert dict(os.environ) == before


def test_evaluator_reads_only_the_explicit_dataset_file(monkeypatch, tmp_path):
    copied = tmp_path / "invented.json"
    copied.write_text(FIXTURE.read_text(encoding="utf-8"), encoding="utf-8")
    original = Path.read_text
    reads: list[Path] = []

    def tracked_read(path: Path, *args, **kwargs):
        reads.append(path)
        if path.name in {".env", "messages.json", "context.json", "bot.log"}:
            raise AssertionError("private runtime file read")
        return original(path, *args, **kwargs)

    monkeypatch.setattr(Path, "read_text", tracked_read)
    result = naturalness.evaluate_file(copied)
    assert result["ordering_pass"] is True
    assert reads == [copied]


@pytest.mark.parametrize("private_name", [".env", "messages.json", "bot.log", "groups/baseline.json"])
def test_evaluator_refuses_private_runtime_paths_without_reading(monkeypatch, tmp_path, private_name):
    target = tmp_path / private_name
    reads: list[Path] = []

    def reject_read(path: Path, *args, **kwargs):
        reads.append(path)
        raise AssertionError("private path was read")

    monkeypatch.setattr(Path, "read_text", reject_read)
    result = naturalness.evaluate_file(target)
    assert result["case_count"] == 0
    assert reads == []


def test_evaluator_refuses_symlinked_dataset_without_reading(monkeypatch, tmp_path):
    private = tmp_path / "private.txt"
    private.write_text("not fixture data", encoding="utf-8")
    link = tmp_path / "invented.json"
    link.symlink_to(private)
    reads: list[Path] = []

    def reject_read(path: Path, *args, **kwargs):
        reads.append(path)
        raise AssertionError("symlink target was read")

    monkeypatch.setattr(Path, "read_text", reject_read)
    result = naturalness.evaluate_file(link)
    assert result["case_count"] == 0
    assert reads == []
