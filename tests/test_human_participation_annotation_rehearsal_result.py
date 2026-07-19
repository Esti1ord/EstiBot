from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re
import stat

import pytest

from qq_hermes_bridge import human_participation_annotation_rehearsal as rehearsal
from qq_hermes_bridge import human_participation_annotation_study as study


ROOT = Path(__file__).resolve().parents[1]
RESULT_PATH = (
    ROOT
    / "tests/fixtures/human_participation_annotation_mechanical_rehearsal_result.json"
)
RESULT_SHA256 = "1a470a6d8bfc2e44266767e3ef0e0b435b2c0396a84e444c94f317447d9548fc"
REPLAY_SIGNATURE = "456a3298a070396bf1a77662722f6f032b244c18df425f20c99ce3339d750e83"
SOURCE_COMMIT = "f96967e75ee9f294b9472835f0f9919cb29ced5b"
RESULT_SIZE_BYTES = 22363

EXPECTED_RESULT_HASHES = {
    "m0_clean_unanimous": "325b2fb1451fc8a4cbf809815fcd90771344dc1e6a216374e7cfb855fe24300f",
    "m1_adjacent_disagreement": "805af950affdcb7c47bf4202f47094f3982927f93305812a8a01c21cf141a047",
    "m2_extreme_disagreement": "45f2f415827aa1542b8281d7b01dfe04d516e569b6d8134ec4bb894516578eae",
    "m3_typed_missing": "39f147f58b22fe466550d4229333d0944accaecfc5982587cdf513a3a777a169",
    "m4_qualification_exclusion": "0b6c427ade833da2badb77b91ae0074080c16c36cd9317c2f1162312cd652583",
}

EXPECTED_CONDITION_SIGNATURES = {
    "m0_clean_unanimous": "620981b47aa8e5afc4c4302fb984661463d61e824f42d967cc81feae4a9afd02",
    "m1_adjacent_disagreement": "77f2e670a16c086975cbab85bc8f8bdf8ec2bbcf35e91c35b71034bedcc673fe",
    "m2_extreme_disagreement": "f112cba1a556c8f33dd61ca3982079c9629771ae04dc2510a078347716efcaf0",
    "m3_typed_missing": "6f837ef0d3b8ea1246d76489f7b8e10fa7d802a76b0f80313370c3647f3417ae",
    "m4_qualification_exclusion": "935515b78648b2228020771c4d7f94a60c4b98a80c5581643090b445804d3740",
}

EXPECTED_COUNTS = {
    "m0_clean_unanimous": (72, 72, 0, 3, 0, 3),
    "m1_adjacent_disagreement": (72, 72, 0, 3, 0, 3),
    "m2_extreme_disagreement": (72, 72, 0, 3, 0, 3),
    "m3_typed_missing": (72, 72, 0, 3, 0, 3),
    "m4_qualification_exclusion": (72, 48, 24, 2, 1, 2),
}

EXPECTED_METRICS = {
    "m0_clean_unanimous": {
        "observed": 1.0,
        "alpha": 1.0,
        "qwk": (3, 3, 1.0, 1.0, 1.0, 1.0),
        "ratings": (72, 72, 0, 0.0, 72),
        "distribution": [15, 15, 15, 15, 12],
        "matrix": [
            [30, 0, 0, 0, 0],
            [0, 30, 0, 0, 0],
            [0, 0, 30, 0, 0],
            [0, 0, 0, 30, 0],
            [0, 0, 0, 0, 24],
        ],
        "completion": 1.0,
    },
    "m1_adjacent_disagreement": {
        "observed": 0.3333333333333333,
        "alpha": 0.7708999289018639,
        "qwk": (
            3,
            3,
            0.7362637362637363,
            0.6043956043956045,
            0.6043956043956045,
            1.0,
        ),
        "ratings": (72, 72, 0, 0.0, 72),
        "distribution": [10, 15, 20, 19, 8],
        "matrix": [
            [10, 10, 0, 0, 0],
            [10, 10, 10, 0, 0],
            [0, 10, 10, 20, 0],
            [0, 0, 20, 10, 8],
            [0, 0, 0, 8, 8],
        ],
        "completion": 1.0,
    },
    "m2_extreme_disagreement": {
        "observed": 0.4722222222222222,
        "alpha": -0.3148891485334271,
        "qwk": (
            3,
            3,
            -0.3285198555956678,
            -0.9927797833935017,
            -0.9927797833935017,
            1.0,
        ),
        "ratings": (72, 72, 0, 0.0, 72),
        "distribution": [14, 15, 15, 15, 13],
        "matrix": [
            [10, 0, 0, 0, 18],
            [0, 10, 0, 20, 0],
            [0, 0, 30, 0, 0],
            [0, 20, 0, 10, 0],
            [18, 0, 0, 0, 8],
        ],
        "completion": 1.0,
    },
    "m3_typed_missing": {
        "observed": 1.0,
        "alpha": 1.0,
        "qwk": (3, 3, 1.0, 1.0, 1.0, 1.0),
        "ratings": (72, 60, 12, 1 / 6, 48),
        "distribution": [12, 12, 13, 13, 10],
        "matrix": [
            [18, 0, 0, 0, 0],
            [0, 18, 0, 0, 0],
            [0, 0, 22, 0, 0],
            [0, 0, 0, 22, 0],
            [0, 0, 0, 0, 16],
        ],
        "completion": 1.0,
    },
    "m4_qualification_exclusion": {
        "observed": 1.0,
        "alpha": 1.0,
        "qwk": (1, 1, 1.0, 1.0, 1.0, 1.0),
        "ratings": (48, 48, 0, 0.0, 24),
        "distribution": [10, 10, 10, 10, 8],
        "matrix": [
            [10, 0, 0, 0, 0],
            [0, 10, 0, 0, 0],
            [0, 0, 10, 0, 0],
            [0, 0, 0, 10, 0],
            [0, 0, 0, 0, 8],
        ],
        "completion": 2 / 3,
    },
}

EXPECTED_FALSE_GATES = {
    "m0_clean_unanimous": frozenset(),
    "m1_adjacent_disagreement": frozenset(),
    "m2_extreme_disagreement": frozenset(
        {"primary_ordinal_alpha_at_least_threshold"}
    ),
    "m3_typed_missing": frozenset(
        {"primary_missingness_at_most_threshold"}
    ),
    "m4_qualification_exclusion": frozenset(
        {"completion_at_least_threshold", "minimum_valid_raters_met"}
    ),
}

EXPECTED_BOOTSTRAP_BOUNDS = {
    "m0_clean_unanimous": {
        "complete_group": {
            "krippendorff_alpha_ordinal": (1.0, 1.0),
            "missingness_rate": (0.0, 0.0),
            "observed_agreement": (1.0, 1.0),
            "pairwise_quadratic_weighted_kappa_mean": (1.0, 1.0),
        },
        "hierarchical_nested_session": {
            "krippendorff_alpha_ordinal": (1.0, 1.0),
            "missingness_rate": (0.0, 0.0),
            "observed_agreement": (1.0, 1.0),
            "pairwise_quadratic_weighted_kappa_mean": (1.0, 1.0),
        },
    },
    "m1_adjacent_disagreement": {
        "complete_group": {
            "krippendorff_alpha_ordinal": (0.6981037127202827, 0.808843805442917),
            "missingness_rate": (0.0, 0.0),
            "observed_agreement": (0.3333333333333333, 0.3333333333333333),
            "pairwise_quadratic_weighted_kappa_mean": (
                0.681592039800995,
                0.7714285714285714,
            ),
        },
        "hierarchical_nested_session": {
            "krippendorff_alpha_ordinal": (0.4996416766802618, 0.8252912684244879),
            "missingness_rate": (0.0, 0.0),
            "observed_agreement": (0.3333333333333333, 0.3333333333333333),
            "pairwise_quadratic_weighted_kappa_mean": (
                0.5666666666666669,
                0.8028941509815828,
            ),
        },
    },
    "m2_extreme_disagreement": {
        "complete_group": {
            "krippendorff_alpha_ordinal": (
                -0.31615646258503416,
                -0.3148148148148149,
            ),
            "missingness_rate": (0.0, 0.0),
            "observed_agreement": (0.4166666666666667, 0.5),
            "pairwise_quadratic_weighted_kappa_mean": (
                -0.3333333333333333,
                -0.24137931034482768,
            ),
        },
        "hierarchical_nested_session": {
            "krippendorff_alpha_ordinal": (
                -0.32155605445696245,
                -0.3148572797431002,
            ),
            "missingness_rate": (0.0, 0.0),
            "observed_agreement": (0.3888888888888889, 0.5833333333333334),
            "pairwise_quadratic_weighted_kappa_mean": (
                -0.3333333333333333,
                -0.045546104617316736,
            ),
        },
    },
    "m3_typed_missing": {
        "complete_group": {
            "krippendorff_alpha_ordinal": (1.0, 1.0),
            "missingness_rate": (0.05555555555555555, 0.3069444444444432),
            "observed_agreement": (1.0, 1.0),
            "pairwise_quadratic_weighted_kappa_mean": (1.0, 1.0),
        },
        "hierarchical_nested_session": {
            "krippendorff_alpha_ordinal": (1.0, 1.0),
            "missingness_rate": (0.05555555555555555, 0.2777777777777778),
            "observed_agreement": (1.0, 1.0),
            "pairwise_quadratic_weighted_kappa_mean": (1.0, 1.0),
        },
    },
    "m4_qualification_exclusion": {
        "complete_group": {
            "krippendorff_alpha_ordinal": (1.0, 1.0),
            "missingness_rate": (0.0, 0.0),
            "observed_agreement": (1.0, 1.0),
            "pairwise_quadratic_weighted_kappa_mean": (1.0, 1.0),
        },
        "hierarchical_nested_session": {
            "krippendorff_alpha_ordinal": (1.0, 1.0),
            "missingness_rate": (0.0, 0.0),
            "observed_agreement": (1.0, 1.0),
            "pairwise_quadratic_weighted_kappa_mean": (1.0, 1.0),
        },
    },
}


def _load() -> tuple[bytes, dict[str, object]]:
    raw = RESULT_PATH.read_bytes()
    payload = json.loads(raw)
    assert type(payload) is dict
    return raw, payload


def test_exact_private_artifact_bytes_hash_signature_source_and_schema() -> None:
    raw, payload = _load()
    canonical = (
        json.dumps(
            payload,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
        )
        + "\n"
    ).encode("utf-8")
    assert raw == canonical
    assert hashlib.sha256(raw).hexdigest() == RESULT_SHA256
    assert len(raw) == RESULT_SIZE_BYTES
    assert RESULT_PATH.is_symlink() is False
    assert RESULT_PATH.is_file() is True
    assert RESULT_PATH.stat().st_size == RESULT_SIZE_BYTES
    assert stat.S_IMODE(RESULT_PATH.stat().st_mode) == 0o600
    assert study.verify_canonical_result(raw) is True
    assert payload["schema_version"] == 1
    assert payload["status"] == "mechanical_directional_rehearsal_passed"
    assert payload["evidence_kind"] == "invented_mechanical_test_only"
    assert payload["source_commit"] == SOURCE_COMMIT
    assert payload["tracked_rehearsal_executed"] is True
    assert payload["replay_signature_sha256"] == REPLAY_SIGNATURE
    assert payload["condition_order"] == list(rehearsal.CONDITION_ORDER)
    assert payload["cross_gate_order"] == list(rehearsal.CROSS_GATE_ORDER)


def test_all_condition_counts_metrics_hashes_and_gate_patterns_are_exact() -> None:
    _raw, payload = _load()
    conditions = payload["conditions"]
    assert type(conditions) is dict
    assert tuple(conditions) == rehearsal.CONDITION_ORDER
    for name, entry in conditions.items():
        aggregate = entry["aggregate"]
        counts = aggregate["counts"]
        metrics = aggregate["primary_ordinal_metrics"]
        expected = EXPECTED_METRICS[name]
        nested_raw = study._canonical_bytes(aggregate)
        assert entry["result_sha256"] == EXPECTED_RESULT_HASHES[name]
        assert hashlib.sha256(nested_raw).hexdigest() == EXPECTED_RESULT_HASHES[name]
        assert study.verify_canonical_result(nested_raw) is True
        assert aggregate["replay_signature_sha256"] == EXPECTED_CONDITION_SIGNATURES[name]
        assert aggregate["schema_version"] == 1
        assert aggregate["evidence_kind"] == "invented_mechanical_test_only"
        assert aggregate["replay_verified"] is True
        assert aggregate["aggregate_privacy_verified"] is True
        assert aggregate["human_evidence_available"] is False
        assert aggregate["human_study_executed"] is False
        assert aggregate["pilot_advancement_authorized"] is False
        assert aggregate["external_call_count"] == 0
        assert aggregate["runtime_import_count"] == 0
        assert aggregate["runtime_call_count"] == 0
        assert aggregate["status"] == (
            "mechanical_rehearsal_failed"
            if EXPECTED_FALSE_GATES[name]
            else "mechanical_rehearsal_passed"
        )
        assert aggregate["manifest"] == {
            "bootstrap_samples": 500,
            "complete_group_seed": 20260901,
            "completion_threshold": 0.8,
            "confidence_level": 0.95,
            "gate_order": list(study.GATE_ORDER),
            "hierarchical_nested_session_seed": 20260902,
            "human_study_authorized": False,
            "mechanical_test_only": True,
            "minimum_valid_raters_per_unit": 3,
            "planned_raters_per_unit": 3,
            "primary_alpha_threshold": 0.67,
            "primary_missingness_threshold": 0.15,
            "schema_version": 1,
        }
        assert (
            counts["submitted_annotation_count"],
            counts["eligible_annotation_count"],
            counts["excluded_annotation_count"],
            counts["eligible_annotator_count"],
            counts["excluded_annotator_count"],
            counts["minimum_eligible_raters_per_evaluation_unit"],
        ) == EXPECTED_COUNTS[name]
        assert (
            counts["evaluation_unit_count"],
            counts["qualification_unit_count"],
            counts["group_count"],
            counts["nested_session_count"],
            counts["annotator_count"],
            counts["participant_self_report_fabrication_count"],
        ) == (24, 6, 6, 12, 3, 0)
        assert metrics["observed_agreement"] == {
            "reason": None,
            "status": "observed",
            "value": expected["observed"],
        }
        assert metrics["krippendorff_alpha_ordinal"] == {
            "reason": None,
            "status": "observed",
            "value": expected["alpha"],
        }
        qwk = expected["qwk"]
        assert metrics["pairwise_quadratic_weighted_kappa"] == {
            "defined_count": qwk[0],
            "total_count": qwk[1],
            "mean": qwk[2],
            "median": qwk[3],
            "minimum": qwk[4],
            "maximum": qwk[5],
            "reason": None,
            "status": "observed",
        }
        ratings = expected["ratings"]
        assert (
            metrics["rating_count"],
            metrics["nonmissing_rating_count"],
            metrics["insufficient_context_count"],
            metrics["missingness_rate"],
            metrics["comparable_pair_count"],
        ) == ratings
        assert metrics["label_distribution"] == expected["distribution"]
        assert metrics["disagreement_matrix"] == expected["matrix"]
        assert aggregate["completion_rate"] == expected["completion"]
        gates = aggregate["pilot_gate_rehearsal"]
        assert set(gates) == set(study.GATE_ORDER)
        assert frozenset(key for key, passed in gates.items() if not passed) == (
            EXPECTED_FALSE_GATES[name]
        )
        assert aggregate["mechanical_gates_passed"] is (not EXPECTED_FALSE_GATES[name])


def test_all_bootstrap_settings_and_intervals_are_pinned() -> None:
    _raw, payload = _load()
    for name, entry in payload["conditions"].items():
        bootstrap = entry["aggregate"]["bootstrap"]
        assert set(bootstrap) == {
            "method",
            "samples",
            "confidence_level",
            "complete_group_seed",
            "hierarchical_nested_session_seed",
            "fixed_draws_reused_across_metrics",
            "unit_atomic_with_all_rater_labels",
            "intervals",
        }
        assert bootstrap["method"] == (
            "complete_group_and_group_nested_session_percentile"
        )
        assert bootstrap["samples"] == 500
        assert bootstrap["confidence_level"] == 0.95
        assert bootstrap["complete_group_seed"] == 20260901
        assert bootstrap["hierarchical_nested_session_seed"] == 20260902
        assert bootstrap["fixed_draws_reused_across_metrics"] is True
        assert bootstrap["unit_atomic_with_all_rater_labels"] is True
        assert set(bootstrap["intervals"]) == set(EXPECTED_BOOTSTRAP_BOUNDS[name])
        for cluster_name, expected_metrics in EXPECTED_BOOTSTRAP_BOUNDS[name].items():
            cluster = bootstrap["intervals"][cluster_name]
            assert set(cluster) == set(expected_metrics)
            for metric_name, (lower, upper) in expected_metrics.items():
                assert cluster[metric_name] == {
                    "defined_samples": 500,
                    "lower": lower,
                    "reason": None,
                    "status": "observed",
                    "total_samples": 500,
                    "upper": upper,
                }


def test_cross_gates_privacy_human_boundary_and_zero_calls_are_exact() -> None:
    raw, payload = _load()
    assert payload["cross_condition_directional_gates"] == {
        name: True for name in rehearsal.CROSS_GATE_ORDER
    }
    assert payload["directional_gates_passed"] is True
    assert payload["exact_replay_verified"] is True
    assert payload["aggregate_privacy_verified"] is True
    assert payload["human_evidence_available"] is False
    assert payload["human_study_executed"] is False
    assert payload["pilot_advancement_authorized"] is False
    zero_fields = (
        "participant_self_report_fabrication_count",
        "external_call_count",
        "runtime_import_count",
        "runtime_call_count",
        "network_call_count",
        "model_call_count",
        "search_call_count",
        "qq_call_count",
    )
    assert all(payload[name] == 0 for name in zero_fields)
    assert study.aggregate_privacy_safe(payload) is True
    decoded = raw.decode("utf-8")
    assert re.search(r"(?:st|bu|un|gr|se|an)_[0-9a-f]{32}", decoded) is None
    assert "http://" not in decoded.casefold()
    assert "https://" not in decoded.casefold()
    forbidden_keys = {
        "study_token",
        "bundle_token",
        "unit_token",
        "group_token",
        "session_token",
        "annotator_token",
        "stimulus_fingerprint_sha256",
        "raw_text",
        "free_text",
        "message",
        "prompt",
        "reply",
        "url",
        "identity_mapping",
    }

    def walk(value: object) -> None:
        if type(value) is dict:
            assert not (set(value) & forbidden_keys)
            for item in value.values():
                walk(item)
        elif type(value) is list:
            for item in value:
                walk(item)

    walk(payload)
    for entry in payload["conditions"].values():
        aggregate = entry["aggregate"]
        assert aggregate["evidence_kind"] == "invented_mechanical_test_only"
        assert aggregate["human_evidence_available"] is False
        assert aggregate["human_study_executed"] is False
        assert aggregate["pilot_advancement_authorized"] is False
        assert aggregate["external_call_count"] == 0
        assert aggregate["runtime_import_count"] == 0
        assert aggregate["runtime_call_count"] == 0


def test_read_only_reload_self_checks_without_runner_or_research_input_probe(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    raw, payload = _load()
    calls: list[str] = []

    def fail(*_args: object, **_kwargs: object) -> object:
        calls.append("probe")
        raise AssertionError("tracked runner or research input probe occurred")

    rehearsal._condition_result_evidence.cache_clear()
    monkeypatch.setattr(rehearsal, "main", fail)
    monkeypatch.setattr(rehearsal, "run_tracked_rehearsal", fail)
    monkeypatch.setattr(rehearsal, "_repository_head_commit", fail)
    monkeypatch.setattr(rehearsal, "_write_private_atomic", fail)
    monkeypatch.setattr(study, "_write_private_atomic", fail)
    monkeypatch.setattr(Path, "open", fail)
    monkeypatch.setattr(Path, "read_bytes", fail)
    monkeypatch.setattr(Path, "read_text", fail)
    monkeypatch.setattr(Path, "stat", fail)
    monkeypatch.setattr(Path, "lstat", fail)
    monkeypatch.setattr(Path, "exists", fail)
    monkeypatch.setattr(Path, "is_symlink", fail)
    run = rehearsal.MechanicalRehearsalRun(
        result_bytes=raw,
        result_sha256=RESULT_SHA256,
        replay_signature_sha256=REPLAY_SIGNATURE,
        source_commit=SOURCE_COMMIT,
        tracked_rehearsal_executed=True,
        directional_gates_passed=True,
    )
    assert run.result_bytes == raw
    assert run.result_sha256 == RESULT_SHA256
    assert run.source_commit == payload["source_commit"]
    assert run.tracked_rehearsal_executed is True
    assert run.directional_gates_passed is True
    assert calls == []
