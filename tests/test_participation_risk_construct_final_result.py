from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import stat

import pytest

from qq_hermes_bridge import participation_risk_construct as construct
from qq_hermes_bridge import participation_risk_construct_final_study as final_study
from qq_hermes_bridge import participation_risk_construct_study as study


ROOT = Path(__file__).resolve().parents[1]
RESULT_PATH = ROOT / "tests/fixtures/participation_risk_construct_final_result.json"
FINAL_INPUT_PATH = ROOT / final_study.FINAL_RELATIVE_PATH
RESULT_SHA256 = "5ee7b08e7a7cd0033e8e408d38e19892852295ceca93c925dea9f3bc2747eb73"
REPLAY_SIGNATURE = "045cd922c8ad73c21437f458d4e26988ab8b43f7b3aba4dcf166d65d67f207b9"
SOURCE_COMMIT = "9fae23b9bd55fb7f0f616bad3b014350602d0381"
RESULT_SIZE_BYTES = 26150
EXPECTED_RATES = (
    "0.000000",
    "0.166667",
    "0.333333",
    "0.500000",
    "0.666667",
    "0.833333",
    "1.000000",
)
EXPECTED_AXES = (
    "floor_ownership",
    "explicit_rejection",
    "agent_saturation",
    "speaker_monopoly",
    "sensitivity_conflict",
    "reopening_relief",
)
EXPECTED_CONTRAST_TOPOLOGY = (
    ("r0_constant", "r1_floor", "floor_ownership", ()),
    ("r1_floor", "r2_plus_rejection", "explicit_rejection", ("floor_ownership",)),
    (
        "r2_plus_rejection",
        "r3_plus_agent",
        "agent_saturation",
        ("floor_ownership", "explicit_rejection"),
    ),
    (
        "r3_plus_agent",
        "r4_plus_monopoly",
        "speaker_monopoly",
        ("floor_ownership", "explicit_rejection", "agent_saturation"),
    ),
    (
        "r4_plus_monopoly",
        "r5_plus_sensitivity",
        "sensitivity_conflict",
        (
            "floor_ownership",
            "explicit_rejection",
            "agent_saturation",
            "speaker_monopoly",
        ),
    ),
    (
        "r5_plus_sensitivity",
        "r6_full",
        "reopening_relief",
        (
            "floor_ownership",
            "explicit_rejection",
            "agent_saturation",
            "speaker_monopoly",
            "sensitivity_conflict",
        ),
    ),
)


def _load() -> tuple[bytes, dict[str, object]]:
    raw = RESULT_PATH.read_bytes()
    payload = json.loads(raw)
    assert type(payload) is dict
    return raw, payload


def _reload_run(raw: bytes, payload: dict[str, object]) -> final_study.FinalStudyRun:
    return final_study.FinalStudyRun(
        result_bytes=raw,
        result_sha256=RESULT_SHA256,
        replay_signature_sha256=REPLAY_SIGNATURE,
        final_passed=payload["final_passed"],
        final_accessed=payload["final_accessed"],
    )


def test_exact_private_artifact_bytes_hash_signature_source_and_anchors() -> None:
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
    assert RESULT_PATH.stat().st_size == RESULT_SIZE_BYTES
    assert stat.S_IMODE(RESULT_PATH.stat().st_mode) == 0o600
    assert final_study.verify_canonical_result(raw) is True
    assert payload["schema_version"] == 1
    assert payload["status"] == "final_passed"
    assert payload["source_commit"] == SOURCE_COMMIT
    assert payload["selection_evidence_commit"] == final_study.SELECTION_EVIDENCE_COMMIT
    assert payload["selection_result_sha256"] == final_study.AUTHORITATIVE_SELECTION_RESULT_HASH
    assert (
        payload["selection_result_replay_signature_sha256"]
        == final_study.SELECTION_REPLAY_SIGNATURE
    )
    assert payload["protocol_commit"] == final_study.PROTOCOL_COMMIT
    assert payload["protocol_sha256"] == final_study.PROTOCOL_SHA256
    assert payload["manifest_sha256"] == final_study.MANIFEST_SHA256
    assert payload["final_input_sha256"] == final_study.FINAL_INPUT_SHA256
    assert payload["replay_signature_sha256"] == REPLAY_SIGNATURE
    assert payload["selection_verified"] is True
    assert payload["replay_verified"] is True
    assert payload["final_executed"] is True
    assert payload["final_passed"] is True


def test_final_study_run_reloads_and_self_checks_the_exact_aggregate() -> None:
    raw, payload = _load()
    run = _reload_run(raw, payload)
    assert run.result_bytes == raw
    assert run.result_sha256 == RESULT_SHA256
    assert run.replay_signature_sha256 == REPLAY_SIGNATURE
    assert run.final_passed is True
    assert run.final_accessed is True
    with pytest.raises(final_study.FinalStudyError, match="run_contract"):
        final_study.FinalStudyRun(
            result_bytes=raw,
            result_sha256="0" * 64,
            replay_signature_sha256=REPLAY_SIGNATURE,
            final_passed=True,
            final_accessed=True,
        )


def test_counts_r0_to_r6_metrics_and_r6_axes_are_exact() -> None:
    _raw, payload = _load()
    partition = payload["final_partition"]
    assert (
        partition["case_count"],
        partition["pair_count"],
        partition["group_count"],
        partition["nested_session_count"],
    ) == (288, 144, 12, 36)
    expected_order = [condition.value for condition in construct.CONDITION_ORDER]
    assert partition["condition_order"] == expected_order
    assert partition["condition_output_replay_verified"] is True
    conditions = partition["conditions"]
    for index, name in enumerate(expected_order):
        metrics = conditions[name]
        expected_pair_numerator = index * 24
        expected_coverage_numerator = index * 288
        for metric_name in (
            "overall_hazard_direction_accuracy",
            "target_channel_direction_accuracy",
        ):
            assert metrics[metric_name] == {
                "numerator": expected_pair_numerator,
                "denominator": 144,
                "rate": EXPECTED_RATES[index],
            }
        assert metrics["evidence_coverage"] == {
            "numerator": expected_coverage_numerator,
            "denominator": 1728,
            "rate": EXPECTED_RATES[index],
        }
        assert metrics["invariant_channel_preservation"] == {
            "numerator": 720,
            "denominator": 720,
            "rate": "1.000000",
        }
        enabled_axes = set(EXPECTED_AXES[:index])
        assert all(
            axis_metrics == {
                "numerator": 24 if axis in enabled_axes else 0,
                "denominator": 24,
                "rate": "1.000000" if axis in enabled_axes else "0.000000",
            }
            for axis, axis_metrics in metrics[
                "per_axis_hazard_direction_accuracy"
            ].items()
        )
    r6 = conditions["r6_full"]
    assert set(r6["per_axis_hazard_direction_accuracy"]) == {
        channel.value for channel in construct.CHANNEL_ORDER
    }
    assert all(
        metric["rate"] == "1.000000"
        for metric in r6["per_axis_hazard_direction_accuracy"].values()
    )


def test_six_adjacent_contrasts_and_all_final_gates_are_pinned() -> None:
    _raw, payload = _load()
    gates = payload["final_gates"]
    assert tuple(sorted(gates)) == tuple(sorted(study.SELECTION_GATES))
    assert len(gates) == 12
    assert all(gates.values())
    contrasts = payload["final_partition"]["adjacent_contrasts"]
    assert len(contrasts) == 6
    for item, (earlier, later, new_axis, previous_axes) in zip(
        contrasts,
        EXPECTED_CONTRAST_TOPOLOGY,
        strict=True,
    ):
        assert (item["earlier"], item["later"], item["new_axis"]) == (
            earlier,
            later,
            new_axis,
        )
        assert set(
            item["previously_enabled_axis_hazard_direction_accuracy_deltas"]
        ) == set(previous_axes)
    assert all(
        item["own_new_axis_hazard_direction_accuracy_delta"] == "1.000000"
        for item in contrasts
    )
    assert all(
        delta == "0.000000"
        for item in contrasts
        for delta in item[
            "previously_enabled_axis_hazard_direction_accuracy_deltas"
        ].values()
    )


def test_bootstrap_seeds_and_key_complete_group_and_session_intervals_are_exact() -> None:
    _raw, payload = _load()
    bootstrap = payload["final_partition"]["bootstrap"]
    assert bootstrap["method"] == "paired_percentile"
    assert bootstrap["samples"] == 500
    assert bootstrap["confidence_level"] == "0.950000"
    assert bootstrap["complete_group_seed"] == 20260807
    assert bootstrap["hierarchical_nested_session_seed"] == 20260808
    intervals = bootstrap["intervals"]
    complete = intervals["complete_group"]["per_condition"]
    nested = intervals["hierarchical_nested_session"]["per_condition"]
    expected_order = payload["final_partition"]["condition_order"]
    assert tuple(
        complete[name]["overall_hazard_direction_accuracy"] for name in expected_order
    ) == tuple({"lower": rate, "upper": rate} for rate in EXPECTED_RATES)
    assert nested["r1_floor"]["overall_hazard_direction_accuracy"] == {
        "lower": "0.125000",
        "upper": "0.201389",
    }
    assert nested["r2_plus_rejection"]["overall_hazard_direction_accuracy"] == {
        "lower": "0.298611",
        "upper": "0.368056",
    }
    assert nested["r4_plus_monopoly"]["overall_hazard_direction_accuracy"] == {
        "lower": "0.625000",
        "upper": "0.701389",
    }
    assert nested["r5_plus_sensitivity"]["overall_hazard_direction_accuracy"] == {
        "lower": "0.798611",
        "upper": "0.868056",
    }
    for cluster in intervals.values():
        r6 = cluster["per_condition"]["r6_full"]
        for metric_name in (
            "overall_hazard_direction_accuracy",
            "target_channel_direction_accuracy",
            "invariant_channel_preservation",
            "evidence_coverage",
        ):
            assert r6[metric_name] == {"lower": "1.000000", "upper": "1.000000"}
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


def test_privacy_and_final_access_audit_counts_are_exact() -> None:
    raw, payload = _load()
    assert final_study.aggregate_privacy_safe(payload) is True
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
    assert payload["authorized_final_access_count"] == 1
    assert payload["bypass_final_access_count"] == 0
    assert payload["phase10_access_count"] == 0
    assert payload["final_accessed"] is True
    assert payload["normative_label_fabrication_count"] == 0
    assert payload["forbidden_source_count"] == 0
    assert payload["external_call_count"] == 0
    assert payload["runtime_import_count"] == 0
    assert payload["runtime_call_count"] == 0
    for metrics in payload["final_partition"]["conditions"].values():
        assert metrics["normative_label_fabrication_count"] == 0
        assert metrics["forbidden_source_count"] == 0
        assert metrics["external_call_count"] == 0
        assert metrics["runtime_import_count"] == 0
        assert metrics["runtime_call_count"] == 0
        assert metrics["final_access_count"] == 0


def test_read_only_regression_probes_only_the_aggregate_result(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    probes: list[tuple[str, Path]] = []
    original_read_bytes = Path.read_bytes
    original_open = Path.open
    original_stat = Path.stat

    def guard(kind: str, path: Path) -> Path:
        absolute = Path(os.path.abspath(path))
        probes.append((kind, absolute))
        if absolute == FINAL_INPUT_PATH:
            raise AssertionError("tracked final input was probed")
        return absolute

    def guarded_read_bytes(path: Path) -> bytes:
        guard("read_bytes", path)
        return original_read_bytes(path)

    def guarded_open(path: Path, *args: object, **kwargs: object):
        guard("open", path)
        return original_open(path, *args, **kwargs)

    def guarded_stat(path: Path, *args: object, **kwargs: object):
        guard("stat", path)
        return original_stat(path, *args, **kwargs)

    def forbidden_evaluator_call(*args: object, **kwargs: object) -> None:
        raise AssertionError("final evaluator was called by aggregate regression")

    monkeypatch.setattr(Path, "read_bytes", guarded_read_bytes)
    monkeypatch.setattr(Path, "open", guarded_open)
    monkeypatch.setattr(Path, "stat", guarded_stat)
    monkeypatch.setattr(final_study, "_read_exact_input", forbidden_evaluator_call)
    monkeypatch.setattr(final_study, "_load_final_partition", forbidden_evaluator_call)
    monkeypatch.setattr(final_study, "_compose_final_run", forbidden_evaluator_call)
    monkeypatch.setattr(final_study, "evaluate_files", forbidden_evaluator_call)
    monkeypatch.setattr(final_study, "run_tracked_final", forbidden_evaluator_call)
    raw, payload = _load()
    run = _reload_run(raw, payload)
    assert run.final_passed is True
    assert probes == [("read_bytes", RESULT_PATH), ("open", RESULT_PATH)]
