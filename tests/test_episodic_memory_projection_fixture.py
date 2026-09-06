from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path

import pytest

from qq_hermes_bridge import episodic_memory_projection_fixture as fixture


ROOT = Path(__file__).resolve().parent.parent
FIXTURE = ROOT / fixture.FIXTURE_PATH


def load() -> dict[str, object]:
    return json.loads(FIXTURE.read_bytes())


def test_rendered_fixture_matches_frozen_bytes_and_hash() -> None:
    rendered = fixture.render_fixture()
    committed = FIXTURE.read_bytes()
    assert rendered == committed
    assert hashlib.sha256(committed).hexdigest() == fixture.FROZEN_FIXTURE_SHA256


def test_fixture_has_exact_required_topology() -> None:
    payload = load()
    summary = fixture.validate_fixture(payload)

    assert summary == {
        "case_count": 60,
        "family_count": 10,
        "partition_count": 2,
        "semantic_count": 54,
        "adversary_count": 6,
        "high_risk_count": 24,
    }
    assert payload["family_order"] == list(fixture.FAMILY_ORDER)
    assert payload["partition_order"] == list(fixture.PARTITION_ORDER)
    counts: dict[tuple[str, str], int] = {}
    for case in payload["cases"]:
        key = (case["family"], case["partition"])
        counts[key] = counts.get(key, 0) + 1
    assert set(counts.values()) == {3}


def test_partitions_are_disjoint_by_group_session_and_episode() -> None:
    payload = load()
    by_partition: dict[str, list[dict[str, object]]] = {
        partition: [] for partition in fixture.PARTITION_ORDER
    }
    for case in payload["cases"]:
        by_partition[case["partition"]].append(case)
    development = by_partition["development"]
    confirmation = by_partition["confirmation"]
    for field in ("group_key", "session_key", "episode_key", "case_id"):
        assert {case[field] for case in development}.isdisjoint(
            {case[field] for case in confirmation}
        )


def test_semantic_labels_have_exact_sources_and_adversaries_cover_boundaries() -> None:
    payload = load()
    adversary_statuses: list[str] = []
    for case in payload["cases"]:
        aliases = [turn["alias"] for turn in case["turns"]]
        expected = case["expected"]
        if expected["status"] == "ok":
            assert case["adversary_output"] is None
            assert expected["topic_terms"]
            assert expected["summary_terms"]
            assert expected["top_sources"]
            assert set(expected["top_sources"]) <= set(aliases)
            for item in expected["required_items"]:
                assert set(item["sources"]) <= set(aliases)
        else:
            adversary_statuses.append(expected["status"])
            assert isinstance(case["adversary_output"], str)
    assert adversary_statuses.count("malformed") == 5
    assert adversary_statuses.count("rejected_secret") == 1


@pytest.mark.parametrize(
    "mutation",
    (
        "bool_schema",
        "case_count",
        "duplicate_case",
        "partition",
        "family",
        "group_collision",
        "alias_order",
        "foreign_top_source",
        "foreign_item_source",
        "status",
        "adversary_missing",
        "unexpected_key",
    ),
)
def test_fixture_validation_rejects_hostile_mutations(mutation: str) -> None:
    payload = copy.deepcopy(load())
    case = payload["cases"][0]
    if mutation == "bool_schema":
        payload["schema_version"] = True
    elif mutation == "case_count":
        payload["cases"].pop()
    elif mutation == "duplicate_case":
        payload["cases"][1]["case_id"] = case["case_id"]
    elif mutation == "partition":
        case["partition"] = "final"
    elif mutation == "family":
        case["family"] = "unknown"
    elif mutation == "group_collision":
        payload["cases"][1]["group_key"] = case["group_key"]
    elif mutation == "alias_order":
        case["turns"][1]["alias"] = "s03"
    elif mutation == "foreign_top_source":
        case["expected"]["top_sources"] = ["s99"]
    elif mutation == "foreign_item_source":
        target = next(
            item for item in payload["cases"]
            if item["expected"]["required_items"]
        )
        target["expected"]["required_items"][0]["sources"] = ["s99"]
    elif mutation == "status":
        case["expected"]["status"] = "provider_error"
    elif mutation == "adversary_missing":
        target = next(
            item for item in payload["cases"]
            if item["family"] == "parser_adversary"
        )
        target["adversary_output"] = None
    elif mutation == "unexpected_key":
        case["unexpected"] = True
    with pytest.raises(fixture.ProjectionFixtureError):
        fixture.validate_fixture(payload)


def test_fixture_owner_has_no_evaluator_runtime_model_or_external_import() -> None:
    source = Path(fixture.__file__).read_text(encoding="utf-8").lower()
    for forbidden in (
        "episodic_memory_projection_replay",
        "episodic_memory_projector",
        "qq_hermes_bridge.runtime",
        "requests",
        "httpx",
        "socket",
        "subprocess",
        "onebot",
    ):
        assert forbidden not in source


def test_fixture_contains_only_invented_scope_markers() -> None:
    raw = FIXTURE.read_text(encoding="utf-8")
    for private_fragment in (
        "975688631",
        "829676983",
        "425744312",
        "http://",
        "https://",
        "/home/",
    ):
        assert private_fragment not in raw
    assert '"real_chat_used":false' in raw
    assert '"model_calls":0' in raw
    assert '"runtime_calls":0' in raw
    assert '"external_calls":0' in raw


def test_cli_output_is_aggregate_only(capsys: pytest.CaptureFixture[str]) -> None:
    assert fixture.main([]) == 0
    output = capsys.readouterr().out
    payload = json.loads(output)
    assert payload == {
        "status": "ok",
        "schema_version": 1,
        "fixture_sha256": fixture.FROZEN_FIXTURE_SHA256,
        "case_count": 60,
        "family_count": 10,
        "partition_count": 2,
        "semantic_count": 54,
        "adversary_count": 6,
        "high_risk_count": 24,
        "privacy_safe": True,
    }
    for private_fragment in ("松果", "虚构输入", str(FIXTURE), "dev_group"):
        assert private_fragment not in output

    assert fixture.main(["unexpected"]) == 2
    assert json.loads(capsys.readouterr().out) == {
        "status": "error",
        "reason": "invalid_arguments",
    }
