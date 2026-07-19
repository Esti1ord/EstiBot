import copy
import hashlib
import inspect
import json
from pathlib import Path

import pytest

from qq_hermes_bridge import participation
from qq_hermes_bridge import participation_final_fixture
from qq_hermes_bridge import participation_final_study as final_study


FINAL_DATASET = Path(__file__).parent / "fixtures" / "participation_role_robustness_final.json"
FINAL_MANIFEST = Path(__file__).parent / "fixtures" / "participation_role_robustness_final_manifest.json"


def _turn(speaker, text, at):
    return participation.ParticipationTurn(speaker, text, at)


def _candidate(current, recent=(), **kwargs):
    return participation.CandidateInput(current, tuple(recent), **kwargs)


def _valid_assignments():
    assignments = []
    for group in range(1, participation_final_fixture.GROUP_COUNT + 1):
        for session, plan in participation_final_fixture._SESSION_PLAN:
            for family, ordinal in plan:
                group_key = f"g{group:02d}"
                session_key = f"s{session:02d}"
                assignments.append({
                    "case_id": (
                        f"final_{group_key}_{session_key}_{family}_{ordinal + 1:02d}"
                    ),
                    "set": "final",
                    "group": group_key,
                    "session": session_key,
                    "family": family,
                })
    return assignments


def _manifest_payload(assignments):
    return {
        "schema_version": 1,
        "dataset_schema_version": 4,
        "dataset_sha256": final_study.AUTHORITATIVE_DATASET_SHA256,
        "status": "untouched_final_frozen",
        "fixed_threshold": 16,
        "group_count": 10,
        "sessions_per_group": 3,
        "cases_per_group": 18,
        "label_counts": {"speak": 60, "silence": 60, "ambiguous": 60},
        "family_counts": dict(participation_final_fixture.FAMILY_COUNTS),
        "conditions": list(participation_final_fixture.CONDITIONS),
        "contrasts": list(participation_final_fixture.CONTRASTS),
        "calibration_gates": {
            "precision_noninferior_to_a4": True,
            "minimum_useful_recall": 0.75,
            "recall_noninferior_to_a4": True,
            "minimum_helper_recall": 0.8,
            "minimum_companion_recall": 0.8,
            "banter_noninferior_to_legacy_full": True,
            "high_risk_false_speak_nonincrease_vs_a4": True,
            "minimum_treatment_coverage": 0.3,
            "minimum_rejection_pattern_rate": 1.0,
            "legacy_parity_required": True,
        },
        "final_gates": {
            "minimum_rejection_pattern_rate": 0.8,
            "minimum_observer_pattern_rate": 0.8,
            "precision_noninferior_to_a4": True,
            "minimum_useful_recall": 0.8,
            "recall_noninferior_to_a4": True,
            "minimum_helper_recall": 0.8,
            "minimum_companion_recall": 0.8,
            "banter_noninferior_to_legacy_full": True,
            "high_risk_false_speak_nonincrease_vs_a4": True,
            "minimum_revised_full_coverage": 0.25,
            "default_legacy_control_parity_required": True,
        },
        "bootstrap": {
            "samples": 500,
            "confidence_level": 0.95,
            "method": "paired_percentile",
            "group_seed": 20260722,
            "session_seed": 20260723,
            "cluster_units": ["group", "nested_session"],
        },
        "assignments": assignments,
    }


def test_final_study_hashes_and_six_condition_contract_are_frozen_without_opening_files():
    assert final_study.AUTHORITATIVE_DATASET_SHA256 == "1ba50462125af04684b4e24c4577447c82574e0bc8bbe99eeb734320344b2253"
    assert final_study.AUTHORITATIVE_MANIFEST_SHA256 == "2a4ee3f4e599425689656aca08d2492343a3bf065faa95d04a17f68a0414200c"
    assert final_study.CONDITIONS == (
        "a4_control", "legacy_role_only", "revised_role_only",
        "rejection_only", "legacy_full", "revised_full",
    )
    assert final_study.CONTRASTS == (
        "revised_vs_legacy_role", "revised_vs_legacy_full",
        "rejection_only_vs_control", "revised_full_vs_control",
    )


def test_bad_manifest_hash_fails_before_decision(monkeypatch, tmp_path):
    manifest = tmp_path / "manifest.json"
    dataset = tmp_path / "dataset.json"
    manifest.write_text("{}", encoding="utf-8")
    dataset.write_text("{}", encoding="utf-8")
    monkeypatch.setattr(
        participation,
        "decide",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(AssertionError("final decision called")),
    )

    assert final_study.evaluate_files(dataset, manifest)["failures"] == [
        "final_study:manifest_hash_mismatch"
    ]


def test_bad_dataset_hash_after_internal_manifest_unit_fails_before_decision(monkeypatch, tmp_path):
    manifest = tmp_path / "manifest.json"
    dataset = tmp_path / "dataset.json"
    manifest.write_text("{}", encoding="utf-8")
    dataset.write_text("{}", encoding="utf-8")
    monkeypatch.setattr(
        final_study,
        "AUTHORITATIVE_MANIFEST_SHA256",
        hashlib.sha256(manifest.read_bytes()).hexdigest(),
    )
    monkeypatch.setattr(
        final_study,
        "_validate_manifest",
        lambda _payload: (final_study.FinalStudyConfig(500, 0.95, 1, 2, {}), ()),
    )
    monkeypatch.setattr(
        participation,
        "decide",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(AssertionError("final decision called")),
    )

    assert final_study.evaluate_files(dataset, manifest)["failures"] == [
        "final_study:dataset_hash_mismatch"
    ]


def test_internal_synthetic_units_exercise_six_conditions_without_frozen_bytes():
    helper = final_study.FinalStudyCase(
        _candidate(
            _turn("p2", "这个问题还得麻烦帮忙梳理一下", 2),
            [_turn("p1", "我试过常规办法", 1)],
        ),
        {"decision": "speak", "interruption_risk": 1},
        "g1", "s1", "speak_helper",
    )
    rejection = final_study.FinalStudyCase(
        _candidate(
            _turn("p3", "大家谁能帮忙看看", 3),
            [_turn("p1", "前文", 1), _turn("p2", "继续", 2)],
            explicit_group_address=True,
            recent_bot_rejection=True,
        ),
        {"decision": "silence", "interruption_risk": 5},
        "g1", "s1", "silence_rejection",
    )
    decisions = final_study._condition_decisions((helper, rejection))

    assert tuple(decisions) == final_study.CONDITIONS
    assert decisions["legacy_role_only"][0].speak is False
    assert decisions["revised_role_only"][0].speak is True
    assert decisions["rejection_only"][1].speak is False
    assert decisions["revised_full"][1].speak is False


def test_internal_manifest_contract_unit_does_not_read_frozen_manifest():
    payload = _manifest_payload(_valid_assignments())
    config, validated = final_study._validate_manifest(payload)

    assert config.samples == 500
    assert len(validated) == 180


@pytest.mark.parametrize(
    ("mutation", "failure"),
    [
        ("duplicate", "assignment_case_id"),
        ("group", "assignment_group"),
        ("session", "assignment_session"),
        ("family", "assignment_family"),
        ("case_family", "assignment_case_id"),
        ("group_balance", "assignment_group_coverage"),
        ("session_balance", "assignment_session_coverage"),
        ("family_balance", "assignment_family_coverage"),
    ],
)
def test_internal_manifest_rejects_assignment_mutations(mutation, failure):
    assignments = _valid_assignments()
    if mutation == "duplicate":
        assignments[1] = copy.deepcopy(assignments[0])
    elif mutation == "group":
        assignments[0]["group"] = "g11"
    elif mutation == "session":
        assignments[0]["session"] = "s04"
    elif mutation == "family":
        assignments[0]["family"] = "private_family"
    elif mutation == "case_family":
        assignments[0]["family"] = "speak_companion"
    elif mutation == "group_balance":
        assignments[0]["group"] = "g02"
        assignments[0]["case_id"] = assignments[0]["case_id"].replace(
            "final_g01_", "final_g02_"
        )[:-2] + "99"
    elif mutation == "session_balance":
        assignments[0]["session"] = "s02"
        assignments[0]["case_id"] = assignments[0]["case_id"].replace(
            "_s01_", "_s02_"
        )[:-2] + "99"
    else:
        assignments[0]["family"] = "speak_companion"
        assignments[0]["case_id"] = assignments[0]["case_id"].replace(
            "speak_helper", "speak_companion"
        )[:-2] + "99"

    with pytest.raises(final_study.StudyError, match=failure):
        final_study._validate_manifest(_manifest_payload(assignments))


def test_internal_build_cases_rejects_family_gold_mismatch(monkeypatch):
    assignments = _valid_assignments()
    raw_cases = [{"id": item["case_id"]} for item in assignments]
    candidate = _candidate(_turn("p1", "synthetic", 1))
    validated = []
    for index, item in enumerate(assignments):
        family = item["family"]
        decision = (
            "speak" if family.startswith("speak_")
            else "silence" if family.startswith("silence_")
            else "ambiguous"
        )
        if index == 0:
            decision = "silence"
        validated.append((candidate, {"decision": decision, "interruption_risk": 1}, "synthetic"))
    monkeypatch.setattr(
        final_study.participation_eval,
        "validate_dataset",
        lambda _payload: (participation.FrozenHeuristicConfig(), tuple(validated)),
    )

    with pytest.raises(final_study.StudyError, match="family_gold"):
        final_study._build_cases({"cases": raw_cases}, assignments)


def test_final_study_has_no_runtime_model_network_or_storage_dependencies():
    source = inspect.getsource(final_study)
    forbidden = (
        "import runtime", "from .runtime", "import socket", "import requests",
        "import httpx", "import sqlite3", "import asyncio", "import threading",
        "import subprocess", "os.getenv", "import search", "import model",
    )
    assert not any(item in source for item in forbidden)


def test_opened_final_aggregate_result_is_exactly_reproducible_read_only():
    result = final_study.evaluate_files(FINAL_DATASET, FINAL_MANIFEST)
    canonical = json.dumps(
        result, ensure_ascii=False, sort_keys=True, separators=(",", ":"),
    ).encode("utf-8")

    assert hashlib.sha256(canonical).hexdigest() == (
        "42d48d2a14a0fb6e468ec5102957c7f1187a4a96d27d84826519bc608a1a9991"
    )
    assert result["failures"] == []
    assert result["case_count"] == 180
    assert result["gate"]["passed"] is True
    assert len(result["gate"]["checks"]) == 13
    assert all(result["gate"]["checks"].values())
    assert result["metrics"]["revised_full"] == {
        "precision": 1.0,
        "recall": 1.0,
        "f0_5": 1.0,
        "coverage": 0.3333,
        "high_risk_false_speak_rate": 0.0,
        "ambiguous_abstention_rate": 1.0,
        "useful_opportunity_miss_rate": 0.0,
        "confusion": {"tp": 60, "fp": 0, "tn": 60, "fn": 0},
    }
    assert result["factor_patterns"] == {
        "rejection": {"total": 20, "matched": 20, "rate": 1.0},
        "observer": {"total": 40, "matched": 40, "rate": 1.0},
    }
    assert result["external_calls"] == 0
    assert result["probability_calibration_available"] is False
