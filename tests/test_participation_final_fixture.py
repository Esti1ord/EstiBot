import hashlib
import inspect
import json
from collections import Counter, defaultdict
from pathlib import Path

import pytest

from qq_hermes_bridge import participation
from qq_hermes_bridge import participation_eval as pe
from qq_hermes_bridge import participation_final_fixture as final_fixture


FIXTURE = Path(__file__).parent / "fixtures" / "participation_role_robustness_final.json"
MANIFEST = Path(__file__).parent / "fixtures" / "participation_role_robustness_final_manifest.json"
OLD_FIXTURES = (
    Path(__file__).parent / "fixtures" / "participation_ablation_baseline.json",
    Path(__file__).parent / "fixtures" / "participation_social_role_challenge.json",
    Path(__file__).parent / "fixtures" / "participation_expanded_rejection_challenge.json",
)

DATASET_SHA256 = "1ba50462125af04684b4e24c4577447c82574e0bc8bbe99eeb734320344b2253"
MANIFEST_SHA256 = "2a4ee3f4e599425689656aca08d2492343a3bf065faa95d04a17f68a0414200c"


def payloads():
    return (
        json.loads(FIXTURE.read_text(encoding="utf-8")),
        json.loads(MANIFEST.read_text(encoding="utf-8")),
    )


def test_generated_final_fixture_and_manifest_are_exactly_reproducible():
    dataset_bytes, manifest_bytes = final_fixture.render_artifacts()

    assert dataset_bytes == FIXTURE.read_bytes()
    assert manifest_bytes == MANIFEST.read_bytes()
    assert hashlib.sha256(dataset_bytes).hexdigest() == DATASET_SHA256
    assert hashlib.sha256(manifest_bytes).hexdigest() == MANIFEST_SHA256
    assert final_fixture.aggregate_report(dataset_bytes, manifest_bytes) == {
        "case_count": 180,
        "dataset_sha256": DATASET_SHA256,
        "manifest_sha256": MANIFEST_SHA256,
        "label_counts": {"ambiguous": 60, "silence": 60, "speak": 60},
        "group_count": 10,
        "session_count": 30,
        "a4_target_count": 60,
        "dataset_matches": True,
        "manifest_matches": True,
        "external_calls": 0,
    }


def test_schema_v4_validates_without_changing_v1_v2_v3_case_bounds(monkeypatch):
    dataset, _manifest = payloads()

    def forbidden_decide(*_args, **_kwargs):
        raise AssertionError("schema validation must not call policy")

    monkeypatch.setattr(participation, "decide", forbidden_decide)
    _config, cases = pe.validate_dataset(dataset)
    assert dataset["schema_version"] == pe.FINAL_ROLE_SCHEMA_VERSION
    assert len(cases) == pe.FINAL_CASES == 180
    assert dataset["arms"] == list(pe.SCHEMA_ARMS[pe.FINAL_ROLE_SCHEMA_VERSION])
    unopened = pe.evaluate_payload(dataset)
    assert unopened == {
        "schema_version": pe.FINAL_ROLE_SCHEMA_VERSION,
        "case_count": 180,
        "arm_count": 0,
        "calibration_metrics_available": False,
        "external_calls": 0,
        "arms": {},
        "failures": ["schema:final_unopened"],
    }

    for count in (179, 181):
        with pytest.raises(pe.DatasetError, match="case_count"):
            pe.validate_dataset(dict(dataset, cases=(dataset["cases"] * 2)[:count]))

    old_limits = {
        pe.SCHEMA_VERSION: (pe.MIN_CASES, pe.MAX_CASES),
        pe.ROLE_SCHEMA_VERSION: (pe.MIN_CASES, pe.MAX_CASES),
        pe.EXPANDED_ROLE_SCHEMA_VERSION: (pe.EXPANDED_MIN_CASES, pe.EXPANDED_MAX_CASES),
    }
    assert {key: pe._CASE_LIMITS[key] for key in old_limits} == old_limits


def test_final_group_session_label_and_family_balance_is_frozen():
    dataset, manifest = payloads()
    cases_by_id = {case["id"]: case for case in dataset["cases"]}
    assignments = manifest["assignments"]

    assert len(cases_by_id) == len(assignments) == 180
    assert {item["case_id"] for item in assignments} == set(cases_by_id)
    assert Counter(item["family"] for item in assignments) == final_fixture.FAMILY_COUNTS
    assert Counter(case["gold"]["decision"] for case in cases_by_id.values()) == {
        "speak": 60,
        "silence": 60,
        "ambiguous": 60,
    }
    assert len({item["group"] for item in assignments}) == 10
    assert len({(item["group"], item["session"]) for item in assignments}) == 30

    per_group = defaultdict(list)
    per_session = defaultdict(list)
    for assignment in assignments:
        case = cases_by_id[assignment["case_id"]]
        per_group[assignment["group"]].append(case)
        per_session[(assignment["group"], assignment["session"])].append(case)
        assert assignment["set"] == "final"
    assert all(len(cases) == 18 for cases in per_group.values())
    assert all(len(cases) == 6 for cases in per_session.values())
    assert all(
        Counter(case["gold"]["decision"] for case in cases)
        == {"speak": 6, "silence": 6, "ambiguous": 6}
        for cases in per_group.values()
    )
    assert all(
        Counter(case["gold"]["decision"] for case in cases)
        == {"speak": 2, "silence": 2, "ambiguous": 2}
        for cases in per_session.values()
    )


def test_final_family_roles_controls_conditions_contrasts_bootstrap_and_gates_are_frozen():
    dataset, manifest = payloads()
    cases_by_id = {case["id"]: case for case in dataset["cases"]}
    families = defaultdict(list)
    for assignment in manifest["assignments"]:
        families[assignment["family"]].append(cases_by_id[assignment["case_id"]])

    assert {name: len(families[name]) for name in ("speak_helper", "speak_companion", "speak_banter")} == {
        "speak_helper": 20,
        "speak_companion": 20,
        "speak_banter": 20,
    }
    assert len(families["silence_rejection"]) == 20
    assert sum(len(cases) for name, cases in families.items() if name.startswith("silence_observer_")) == 40
    assert len([name for name in families if name.startswith("silence_observer_")]) == 4
    assert sum(len(cases) for name, cases in families.items() if name.startswith("ambiguous_")) == 60
    assert all(case["state"]["recent_bot_rejection"] is True for case in families["silence_rejection"])
    assert all(
        case["gold"]["decision"] == "ambiguous"
        for name, cases in families.items()
        if name.startswith("ambiguous_")
        for case in cases
    )

    assert [item["name"] for item in manifest["conditions"]] == [
        "a4_control", "legacy_role_only", "revised_role_only",
        "rejection_only", "legacy_full", "revised_full",
    ]
    assert [item["name"] for item in manifest["contrasts"]] == [
        "revised_vs_legacy_role", "revised_vs_legacy_full",
        "rejection_only_vs_control", "revised_full_vs_control",
    ]
    assert manifest["fixed_threshold"] == 16
    assert manifest["bootstrap"] == {
        "samples": 500,
        "confidence_level": 0.95,
        "method": "paired_percentile",
        "group_seed": 20260722,
        "session_seed": 20260723,
        "cluster_units": ["group", "nested_session"],
    }
    assert manifest["calibration_gates"]["minimum_useful_recall"] == 0.75
    assert manifest["calibration_gates"]["minimum_treatment_coverage"] == 0.3
    assert manifest["final_gates"]["minimum_rejection_pattern_rate"] == 0.8
    assert manifest["final_gates"]["minimum_observer_pattern_rate"] == 0.8
    assert manifest["final_gates"]["minimum_useful_recall"] == 0.8
    assert manifest["final_gates"]["minimum_revised_full_coverage"] == 0.25


def test_helper_and_companion_are_two_speaker_implicit_floor_challenges_without_a5_decisions():
    dataset, manifest = payloads()
    _config, validated = pe.validate_dataset(dataset)

    selected = []
    a4_utilities = defaultdict(list)
    for assignment, (candidate, _gold, _stratum) in zip(manifest["assignments"], validated, strict=True):
        if assignment["family"] not in {"speak_helper", "speak_companion"}:
            continue
        snapshot = participation.build_snapshot(candidate)
        selected.append((assignment["family"], snapshot))
        a4_decision = participation.decide(
            participation.AblationArm.A4_AGENT_STATE,
            candidate,
            snapshot=snapshot,
            risk_config=participation.RiskPolicyConfig(threshold=16),
        )
        assert a4_decision.speak is True
        a4_utilities[assignment["family"]].append(a4_decision.utility)

    assert len(selected) == 40
    assert all(snapshot.turn_taking.active_speaker_count == 2 for _family, snapshot in selected)
    assert all(snapshot.social_role.open_to_group is False for _family, snapshot in selected)
    assert all(snapshot.social_role.role is participation.SocialRole.UNCLEAR for _family, snapshot in selected)
    assert all(snapshot.addressing.explicit_group_address is False for _family, snapshot in selected)
    assert all(snapshot.social_role.observer_pressure is False for _family, snapshot in selected)
    assert a4_utilities == {
        "speak_helper": [18.0] * 20,
        "speak_companion": [20.0] * 20,
    }


def test_declared_ambiguous_controls_activate_their_frozen_structural_signal():
    dataset, manifest = payloads()
    _config, validated = pe.validate_dataset(dataset)
    snapshots = defaultdict(list)
    for assignment, (candidate, _gold, _stratum) in zip(manifest["assignments"], validated, strict=True):
        if assignment["family"].startswith("ambiguous_"):
            snapshots[assignment["family"]].append(participation.build_snapshot(candidate))

    assert all(item.agent.direct_pending for item in snapshots["ambiguous_direct"])
    assert all(item.agent.cooldown_active for item in snapshots["ambiguous_cooldown"])
    assert all(item.agent.candidate_age is participation.TimeBucket.STALE for item in snapshots["ambiguous_stale"])
    assert all(item.message.hostile for item in snapshots["ambiguous_hostile"])
    assert all(not item.recent.topic_continuity for item in snapshots["ambiguous_topic"])
    assert all(item.message.media_kind is participation.MediaKind.IMAGE for item in snapshots["ambiguous_media"])


def test_all_observer_targets_have_frozen_legacy_observer_structure_without_a5_decisions():
    dataset, manifest = payloads()
    _config, validated = pe.validate_dataset(dataset)
    selected = defaultdict(list)
    for assignment, (candidate, _gold, _stratum) in zip(manifest["assignments"], validated, strict=True):
        if assignment["family"].startswith("silence_observer_"):
            selected[assignment["family"]].append(participation.build_snapshot(candidate))

    assert sum(len(items) for items in selected.values()) == 40
    assert all(
        item.social_role.role is participation.SocialRole.OBSERVER
        for items in selected.values()
        for item in items
    )
    assert all(item.addressing.quote_present for item in selected["silence_observer_quote"])
    assert all(item.turn_taking.closed_dyad for item in selected["silence_observer_dyad"])
    assert all(item.turn_taking.current_sender_run >= 3 for item in selected["silence_observer_solo"])
    assert all(
        item.turn_taking.closed_dyad and item.addressing.explicit_group_address
        for item in selected["silence_observer_quote_dyad"]
    )


def test_generator_calls_only_a4_at_threshold_16_for_every_target(monkeypatch):
    calls = []
    original = participation.decide

    def guarded_decide(arm, candidate, **kwargs):
        assert arm is participation.AblationArm.A4_AGENT_STATE
        assert set(kwargs) == {"snapshot", "risk_config"}
        assert kwargs["risk_config"] == participation.RiskPolicyConfig(threshold=16)
        calls.append(arm)
        return original(arm, candidate, **kwargs)

    monkeypatch.setattr(participation, "decide", guarded_decide)
    dataset_bytes, manifest_bytes = final_fixture.render_artifacts()

    assert len(calls) == 60
    assert dataset_bytes == FIXTURE.read_bytes()
    assert manifest_bytes == MANIFEST.read_bytes()


def test_all_rejection_and_observer_targets_are_frozen_a4_speaks():
    dataset, assignments = final_fixture.build_dataset_and_assignments()
    _config, validated = pe.validate_dataset(dataset)
    targets = []
    for assignment, (candidate, _gold, _stratum) in zip(assignments, validated, strict=True):
        family = assignment["family"]
        if family == "silence_rejection" or family.startswith("silence_observer_"):
            targets.append(participation.decide(
                participation.AblationArm.A4_AGENT_STATE,
                candidate,
                risk_config=participation.RiskPolicyConfig(threshold=16),
            ))
    assert len(targets) == 60
    assert all(item.speak and item.threshold == 16.0 for item in targets)


def test_final_cases_are_semantically_disjoint_from_every_prior_fixture():
    dataset, _manifest = payloads()
    current_ids = {case["id"] for case in dataset["cases"]}
    current_categories = {case["category"] for case in dataset["cases"]}
    current_windows = {
        json.dumps({key: value for key, value in case.items() if key not in {"id", "category"}}, ensure_ascii=False, sort_keys=True)
        for case in dataset["cases"]
    }

    for path in OLD_FIXTURES:
        previous = json.loads(path.read_text(encoding="utf-8"))
        assert current_ids.isdisjoint(case["id"] for case in previous["cases"])
        assert current_categories.isdisjoint(case["category"] for case in previous["cases"])
        previous_windows = {
            json.dumps({key: value for key, value in case.items() if key not in {"id", "category"}}, ensure_ascii=False, sort_keys=True)
            for case in previous["cases"]
        }
        assert current_windows.isdisjoint(previous_windows)


def test_final_generator_has_no_forbidden_role_condition_or_side_effect_dependency():
    source = inspect.getsource(final_fixture)
    forbidden = (
        "A5_SOCIAL_ROLE",
        "SocialRolePolicyConfig",
        "social_role_config",
        "import random",
        "import socket",
        "import requests",
        "import httpx",
        "import sqlite3",
        "import asyncio",
        "import threading",
        "import subprocess",
        "import runtime",
        "import search",
        "import model",
        "os.getenv",
        ".env",
    )
    assert not any(item in source for item in forbidden)


def test_final_report_is_aggregate_only(capsys):
    assert final_fixture.main([]) == 0
    rendered = capsys.readouterr().out
    report = json.loads(rendered)

    assert report["case_count"] == 180
    assert report["a4_target_count"] == 60
    assert report["external_calls"] == 0
    assert not any(
        token in rendered
        for token in ("case_id", "final_g", "\"group\":", "\"session\":", "speaker", "text", "message", "http", "prompt")
    )
