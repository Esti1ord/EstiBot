from __future__ import annotations

import builtins
import hashlib
import json
import os
from pathlib import Path

import pytest

from qq_hermes_bridge import participation_risk_construct_final_study as final_study
from qq_hermes_bridge import participation_risk_construct_study as study


ROOT = Path(__file__).resolve().parents[1]
RESULT_PATH = ROOT / "tests/fixtures/participation_risk_construct_selection_result.json"
RESULT_SHA256 = "9eac42275bb89df1eda38155e5e99f2178e26a30042189df7c390429c4d58c2f"
REPLAY_SIGNATURE = "30392f929e48fe4dc3cd806a236b8acfd126a72a47071d246945ad3ac42605b0"
SOURCE_COMMIT = "8094b7d3afca736d6b8a83c8efc76eacfea14262"
EXPECTED_RATES = (
    "0.000000",
    "0.166667",
    "0.333333",
    "0.500000",
    "0.666667",
    "0.833333",
    "1.000000",
)
EXPECTED_COUNTS = {
    "development": (288, 144, 12, 36),
    "calibration": (144, 72, 6, 18),
    "selection": (144, 72, 6, 18),
}


def _load() -> tuple[bytes, dict[str, object]]:
    raw = RESULT_PATH.read_bytes()
    payload = json.loads(raw)
    assert type(payload) is dict
    return raw, payload


def test_exact_artifact_hash_canonical_replay_and_frozen_anchors() -> None:
    raw, payload = _load()
    assert hashlib.sha256(raw).hexdigest() == RESULT_SHA256
    assert raw.endswith(b"\n")
    assert study.verify_canonical_result(raw) is True
    assert payload["schema_version"] == 1
    assert payload["status"] == "selection_passed"
    assert payload["source_commit"] == SOURCE_COMMIT
    assert payload["protocol_commit"] == study.PROTOCOL_COMMIT
    assert payload["protocol_sha256"] == study.PROTOCOL_SHA256
    assert payload["manifest_sha256"] == study.MANIFEST_SHA256
    assert payload["replay_signature_sha256"] == REPLAY_SIGNATURE
    assert payload["replay_verified"] is True
    assert payload["selection_executed"] is True
    assert payload["selection_passed"] is True


def test_partition_counts_and_r0_to_r6_metrics_are_exact_and_monotone() -> None:
    _raw, payload = _load()
    assert payload["partition_order"] == ["development", "calibration", "selection"]
    condition_order = [
        "r0_constant",
        "r1_floor",
        "r2_plus_rejection",
        "r3_plus_agent",
        "r4_plus_monopoly",
        "r5_plus_sensitivity",
        "r6_full",
    ]
    for partition_name, expected_counts in EXPECTED_COUNTS.items():
        partition = payload["partitions"][partition_name]
        assert (
            partition["case_count"],
            partition["pair_count"],
            partition["group_count"],
            partition["nested_session_count"],
        ) == expected_counts
        assert partition["condition_order"] == condition_order
        assert partition["condition_output_replay_verified"] is True
        overall = tuple(
            partition["conditions"][condition]["overall_hazard_direction_accuracy"]["rate"]
            for condition in condition_order
        )
        target = tuple(
            partition["conditions"][condition]["target_channel_direction_accuracy"]["rate"]
            for condition in condition_order
        )
        coverage = tuple(
            partition["conditions"][condition]["evidence_coverage"]["rate"]
            for condition in condition_order
        )
        assert overall == EXPECTED_RATES
        assert target == EXPECTED_RATES
        assert coverage == EXPECTED_RATES
        assert all(
            partition["conditions"][condition]["invariant_channel_preservation"]["rate"]
            == "1.000000"
            for condition in condition_order
        )
        r6 = partition["conditions"]["r6_full"]
        assert all(
            metric["rate"] == "1.000000"
            for metric in r6["per_axis_hazard_direction_accuracy"].values()
        )


def test_six_adjacent_contrasts_and_all_selection_gates_pass_exactly() -> None:
    _raw, payload = _load()
    gates = payload["selection_gates"]
    assert tuple(sorted(gates)) == tuple(sorted(study.SELECTION_GATES))
    assert all(gates.values())
    expected_axes = (
        "floor_ownership",
        "explicit_rejection",
        "agent_saturation",
        "speaker_monopoly",
        "sensitivity_conflict",
        "reopening_relief",
    )
    for partition in payload["partitions"].values():
        contrasts = partition["adjacent_contrasts"]
        assert len(contrasts) == 6
        assert tuple(item["new_axis"] for item in contrasts) == expected_axes
        assert all(
            item["own_new_axis_hazard_direction_accuracy_delta"] == "1.000000"
            for item in contrasts
        )
        assert all(
            delta == "0.000000"
            for item in contrasts
            for delta in item["previously_enabled_axis_hazard_direction_accuracy_deltas"].values()
        )


def test_bootstrap_settings_pair_preserving_evidence_and_intervals_are_pinned() -> None:
    _raw, payload = _load()
    expected_seeds = {
        "development": (20260801, 20260802),
        "calibration": (20260803, 20260804),
        "selection": (20260805, 20260806),
    }
    for name, partition in payload["partitions"].items():
        bootstrap = partition["bootstrap"]
        assert bootstrap["method"] == "paired_percentile"
        assert bootstrap["samples"] == 500
        assert bootstrap["confidence_level"] == "0.950000"
        assert (
            bootstrap["complete_group_seed"],
            bootstrap["hierarchical_nested_session_seed"],
        ) == expected_seeds[name]
        intervals = bootstrap["intervals"]
        assert set(intervals) == {"complete_group", "hierarchical_nested_session"}
        for cluster in intervals.values():
            r6 = cluster["per_condition"]["r6_full"]
            for metric in (
                "overall_hazard_direction_accuracy",
                "target_channel_direction_accuracy",
                "invariant_channel_preservation",
                "evidence_coverage",
            ):
                assert r6[metric] == {"lower": "1.000000", "upper": "1.000000"}
            for contrast in cluster["adjacent_condition_contrasts"].values():
                assert contrast["own_new_axis_hazard_direction_accuracy_delta"] == {
                    "lower": "1.000000",
                    "upper": "1.000000",
                }
                assert all(
                    interval == {"lower": "0.000000", "upper": "0.000000"}
                    for interval in contrast[
                        "previously_enabled_axis_hazard_direction_accuracy_deltas"
                    ].values()
                )
    selection_hierarchical = payload["partitions"]["selection"]["bootstrap"]["intervals"]
    assert selection_hierarchical["complete_group"]["per_condition"]["r1_floor"][
        "overall_hazard_direction_accuracy"
    ] == {"lower": "0.166667", "upper": "0.166667"}
    assert selection_hierarchical["hierarchical_nested_session"]["per_condition"]["r1_floor"][
        "overall_hazard_direction_accuracy"
    ] == {"lower": "0.111111", "upper": "0.222222"}


def test_aggregate_privacy_and_zero_normative_external_runtime_final_counts() -> None:
    raw, payload = _load()
    assert study.aggregate_privacy_safe(payload["partitions"]) is True
    lowered = raw.decode("utf-8").casefold()
    for forbidden in (
        "rcv6_",
        "case_id",
        "group_id",
        "session_id",
        "pair_id",
        "speaker_tokens",
        "requires_human_label",
        "http://",
        "https://",
    ):
        assert forbidden not in lowered
    assert payload["external_calls"] == 0
    assert payload["runtime_import_count"] == 0
    assert payload["runtime_call_count"] == 0
    assert payload["final_accessed"] is False
    for partition in payload["partitions"].values():
        for metrics in partition["conditions"].values():
            assert metrics["normative_label_fabrication_count"] == 0
            assert metrics["forbidden_source_count"] == 0
            assert metrics["external_call_count"] == 0
            assert metrics["runtime_import_count"] == 0
            assert metrics["runtime_call_count"] == 0
            assert metrics["final_access_count"] == 0


def test_final_owner_remains_unpinned_and_fails_before_every_probe(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: list[str] = []

    def fail(*_args: object, **_kwargs: object) -> object:
        calls.append("probe")
        raise AssertionError("final probe occurred")

    monkeypatch.setattr(Path, "stat", fail)
    monkeypatch.setattr(Path, "lstat", fail)
    monkeypatch.setattr(Path, "open", fail)
    monkeypatch.setattr(Path, "read_bytes", fail)
    monkeypatch.setattr(Path, "read_text", fail)
    monkeypatch.setattr(builtins, "open", fail)
    monkeypatch.setattr(os, "open", fail)
    monkeypatch.setattr(hashlib, "sha256", fail)
    monkeypatch.setattr(json, "loads", fail)
    assert final_study.AUTHORITATIVE_SELECTION_RESULT_HASH is None
    result = final_study.evaluate_files(object(), object(), object(), object())
    assert result == {
        "status": "blocked",
        "failures": ["risk_construct_final_study:selection_unpinned"],
        "final_accessed": False,
        "external_calls": 0,
    }
    assert calls == []
