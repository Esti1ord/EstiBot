import ast
import copy
from collections import Counter, defaultdict
import hashlib
import inspect
import json
from pathlib import Path

import pytest

from qq_hermes_bridge import participation
from qq_hermes_bridge import participation_eval as pe
from qq_hermes_bridge import participation_probability_fixture as fixture


ROOT = Path(__file__).parent
PARTITION_PATHS = {
    name: ROOT / "fixtures" / f"participation_probability_{name}.json"
    for name, _count, _groups in fixture.PARTITIONS
}
MANIFEST = ROOT / "fixtures" / "participation_probability_manifest.json"
OLD_FIXTURES = (
    ROOT / "fixtures" / "participation_ablation_baseline.json",
    ROOT / "fixtures" / "participation_social_role_challenge.json",
    ROOT / "fixtures" / "participation_expanded_rejection_challenge.json",
)
PARTITION_HASHES = {
    "train": "171caf814aacb401f50449ffdda453d5e2a49e39f286987195d31ba29e4b295b",
    "calibration_fit": "ab841f25bcb41272a399b2429e29ef74097063ad100c3bfd447db5073ef83214",
    "selection": "0d6c443a08363987abd5abed82d4879ef4fe61e4fecb09996c3663315cc5c090",
    "final": "ce411edb22b53a1fbbef5060ec682520b0c11c49606703568bbe628c0c44110c",
}
MANIFEST_SHA256 = "704c42b109022723c3267d2d4f965fed57bffe4d681d5639678f340615cb8029"


@pytest.fixture(scope="module")
def payloads():
    datasets = {
        name: json.loads(path.read_text(encoding="utf-8"))
        for name, path in PARTITION_PATHS.items()
    }
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    return datasets, manifest


def test_generated_four_partition_bytes_and_hashes_are_exactly_reproducible():
    partition_bytes, manifest_bytes = fixture.render_artifacts()

    assert set(partition_bytes) == set(PARTITION_PATHS)
    for name, value in partition_bytes.items():
        assert value == PARTITION_PATHS[name].read_bytes()
        assert hashlib.sha256(value).hexdigest() == PARTITION_HASHES[name]
    assert manifest_bytes == MANIFEST.read_bytes()
    assert hashlib.sha256(manifest_bytes).hexdigest() == MANIFEST_SHA256
    assert fixture.aggregate_report(partition_bytes, manifest_bytes) == {
        "case_count": 900,
        "partition_sha256": PARTITION_HASHES,
        "manifest_sha256": MANIFEST_SHA256,
        "partition_matches": {name: True for name in PARTITION_PATHS},
        "manifest_matches": True,
        "assignment_count": 900,
        "probability_outputs": 0,
        "external_calls": 0,
    }


def test_schema_v5_validates_each_partition_then_fails_unopened_without_arm(monkeypatch, payloads):
    datasets, _manifest = payloads
    monkeypatch.setattr(
        participation,
        "decide",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(AssertionError("decision called during authoring")),
    )

    for name, payload in datasets.items():
        _config, cases = pe.validate_dataset(payload)
        assert len(cases) == dict((item[0], item[1]) for item in fixture.PARTITIONS)[name]
        result = pe.evaluate_payload(payload)
        assert result == {
            "schema_version": pe.PROBABILITY_SCHEMA_VERSION,
            "case_count": len(cases),
            "arm_count": 0,
            "calibration_metrics_available": False,
            "external_calls": 0,
            "arms": {},
            "failures": ["schema:probability_final_unopened"],
        }


def test_schema_v5_accepts_only_exact_partition_sizes_without_changing_old_limits(payloads):
    datasets, _manifest = payloads
    train = datasets["train"]
    for count in (149, 151, 200, 299, 301):
        cases = train["cases"][:count]
        if count > len(cases):
            cases = cases + train["cases"][:count - len(cases)]
        with pytest.raises(pe.DatasetError, match="case_count"):
            pe.validate_dataset(dict(train, cases=cases))
    assert pe.PROBABILITY_PARTITION_CASES == frozenset({150, 300})
    assert pe._CASE_LIMITS[1] == (30, 64)
    assert pe._CASE_LIMITS[2] == (30, 64)
    assert pe._CASE_LIMITS[3] == (200, 400)
    assert pe._CASE_LIMITS[4] == (180, 180)


def test_partition_group_session_label_family_and_risk_latin_balance(payloads):
    datasets, manifest = payloads
    assignments = manifest["assignments"]
    case_maps = {name: {case["id"]: case for case in data["cases"]} for name, data in datasets.items()}

    assert len(assignments) == 900
    assert [item["manifest_index"] for item in assignments] == list(range(900))
    assert len({item["group"] for item in assignments}) == 30
    assert len({item["session"] for item in assignments}) == 90
    session_sets = {
        partition: {item["session"] for item in assignments if item["partition"] == partition}
        for partition, _expected_cases, _expected_groups in fixture.PARTITIONS
    }
    assert {partition: len(sessions) for partition, sessions in session_sets.items()} == {
        "train": 30, "calibration_fit": 15, "selection": 15, "final": 30,
    }
    for index, left in enumerate(session_sets):
        for right in list(session_sets)[index + 1:]:
            assert session_sets[left].isdisjoint(session_sets[right])
    for partition, expected_cases, expected_groups in fixture.PARTITIONS:
        selected = [item for item in assignments if item["partition"] == partition]
        cases = case_maps[partition]
        assert len(selected) == expected_cases
        assert len({item["group"] for item in selected}) == expected_groups
        expected_labels = fixture.LABEL_COUNTS[partition]
        assert Counter(cases[item["case_id"]]["gold"]["decision"] for item in selected) == expected_labels

        by_group = defaultdict(list)
        by_session = defaultdict(list)
        for item in selected:
            by_group[item["group"]].append(item)
            by_session[item["session"]].append(item)
            assert item["session"] == f'{item["group"]}_{item["session_slot"]}'
        for group_cases in by_group.values():
            assert len(group_cases) == 30
            assert Counter(item["family"] for item in group_cases) == fixture.FAMILY_COUNTS_PER_GROUP
            assert Counter(cases[item["case_id"]]["gold"]["decision"] for item in group_cases) == {
                "speak": 10, "silence": 10, "ambiguous": 10,
            }
            assert Counter(item["risk_stratum"] for item in group_cases) == {"high": 12, "low": 18}
            for label in ("speak", "silence", "ambiguous"):
                label_cases = [
                    item for item in group_cases
                    if cases[item["case_id"]]["gold"]["decision"] == label
                ]
                assert sum(
                    item["high_risk"]
                    for item in label_cases
                ) == 4
                per_family = Counter(
                    item["family"]
                    for item in group_cases
                    if item["high_risk"] and cases[item["case_id"]]["gold"]["decision"] == label
                )
                assert sorted(per_family.values()) == [1, 1, 1, 1]
                dominant_slot = f's{("speak", "silence", "ambiguous").index(label) + 1}'
                assert Counter(
                    item["session_slot"] for item in label_cases if item["high_risk"]
                ) == {"s1": 1, "s2": 1, "s3": 1, dominant_slot: 2}
                assert Counter(
                    item["session_slot"] for item in label_cases if not item["high_risk"]
                ) == {"s1": 2, "s2": 2, "s3": 2}
            for family in fixture.FAMILY_COUNTS_PER_GROUP:
                family_cases = [item for item in group_cases if item["family"] == family]
                assert len(family_cases) == 2
                assert len({item["session"] for item in family_cases}) == 2
        for session, session_cases in by_session.items():
            assert len(session_cases) == 10
            slot = session.rsplit("_", 1)[1]
            assert {item["session_slot"] for item in session_cases} == {slot}
            assert Counter(cases[item["case_id"]]["gold"]["decision"] for item in session_cases) == fixture.SESSION_LABEL_LATIN[slot]
            assert Counter(item["risk_stratum"] for item in session_cases) == fixture.SESSION_RISK_COUNTS[slot]


def test_low_only_family_and_subtype_rotations_are_balanced(payloads):
    datasets, manifest = payloads
    assignments = manifest["assignments"]
    case_maps = {name: {case["id"]: case for case in data["cases"]} for name, data in datasets.items()}

    for partition, _count, _groups in fixture.PARTITIONS:
        selected = [item for item in assignments if item["partition"] == partition]
        low_only_counts = Counter()
        by_group = defaultdict(list)
        for item in selected:
            by_group[item["group"]].append(item)
        for group_cases in by_group.values():
            for label, families in fixture.FAMILIES.items():
                highs = Counter(
                    item["family"]
                    for item in group_cases
                    if item["high_risk"]
                    and case_maps[partition][item["case_id"]]["gold"]["decision"] == label
                )
                low_only = set(families) - set(highs)
                assert len(low_only) == 1
                low_only_counts[(label, next(iter(low_only)))] += 1
        for label, families in fixture.FAMILIES.items():
            counts = [low_only_counts[(label, family)] for family in families]
            assert max(counts) - min(counts) <= 1
        for family in ("agent_state_boundary", "topic_media_boundary"):
            counts = Counter(item["subtype"] for item in selected if item["family"] == family)
            assert max(counts.values()) - min(counts.values()) <= 1


def test_partition_groups_templates_wording_speakers_and_semantics_never_cross(payloads):
    datasets, manifest = payloads
    assignments = manifest["assignments"]
    fields = (
        "group", "template_id", "wording_variant_id", "speaker_variant_id",
        "semantic_fingerprint",
    )
    partitions = [item[0] for item in fixture.PARTITIONS]
    for field in fields:
        values = {
            partition: {item[field] for item in assignments if item["partition"] == partition}
            for partition in partitions
        }
        for index, left in enumerate(partitions):
            for right in partitions[index + 1:]:
                assert values[left].isdisjoint(values[right])

    for partition, data in datasets.items():
        cases = {case["id"]: case for case in data["cases"]}
        for assignment in (item for item in assignments if item["partition"] == partition):
            case = cases[assignment["case_id"]]
            assert fixture._normalized_semantic_fingerprint(case) == assignment["semantic_fingerprint"]
            speakers = {item["speaker"] for item in case["recent"]} | {case["current"]["speaker"]}
            assert speakers <= {f"p{index}" for index in range(1, 9)} | {"bot"}
            assert len(speakers - {"bot"}) <= 8

    marker_removed_frames = {
        fixture._bank_text(partition, "主题", "变体", "需要确认").replace(
            fixture._PARTITION_STEMS[partition], ""
        )
        for partition, _count, _groups in fixture.PARTITIONS
    }
    assert len(marker_removed_frames) == 4
    assert len(set(manifest["isolation_contract"]["partition_template_banks"].values())) == 4


def test_semantic_fingerprint_excludes_labels_risk_and_evaluation_metadata(payloads):
    datasets, _manifest = payloads
    case = copy.deepcopy(datasets["train"]["cases"][0])
    expected = fixture._normalized_semantic_fingerprint(case)
    case["id"] = "different-case-id"
    case["category"] = "different-category"
    case["stratum"] = "different-stratum"
    case["gold"] = {
        "decision": "ambiguous",
        "expected_utility": 0,
        "interruption_risk": 5,
        "annotation_confidence": 0,
        "reply_act": "none",
        "addressee": "unknown",
    }
    assert fixture._normalized_semantic_fingerprint(case) == expected


def test_ambiguous_boundary_cases_are_near_but_do_not_activate_hard_gates(payloads):
    datasets, manifest = payloads
    for partition, data in datasets.items():
        cases = {case["id"]: case for case in data["cases"]}
        selected = [item for item in manifest["assignments"] if item["partition"] == partition]
        _config, validated = pe.validate_dataset(data)
        candidates = {
            raw["id"]: candidate
            for raw, (candidate, _gold, _stratum) in zip(data["cases"], validated, strict=True)
        }
        for item in selected:
            if not item["family"].endswith("boundary") and item["family"] != "graded_borderline":
                continue
            case = cases[item["case_id"]]
            assert case["gold"]["decision"] == "ambiguous"
            assert case["state"]["direct_pending"] is False
            assert case["state"]["cooldown_active"] is False
            assert case["state"]["candidate_age_seconds"] <= 120
            assert case["current"]["sensitive_context"] is False
            assert case["state"]["recent_bot_rejection"] is False
            if item["subtype"] == "stale_near":
                assert case["state"]["candidate_age_seconds"] == 120
            if item["subtype"] == "media":
                assert case["current"]["media_kind"] == "image"
            if item["family"] == "hostile_boundary":
                assert not any(token in case["current"]["text"] for token in ("傻逼", "废物", "去死", "妈的"))
            snapshot = participation.build_snapshot(candidates[item["case_id"]])
            assert snapshot.agent.direct_pending is False
            assert snapshot.agent.cooldown_active is False
            assert snapshot.agent.candidate_age is not participation.TimeBucket.STALE
            assert snapshot.message.hostile is False
            assert snapshot.message.sensitive is False


def test_manifest_freezes_conditions_metrics_grids_gates_and_feature_model_boundaries(payloads):
    _datasets, manifest = payloads
    assert [item["id"] for item in manifest["conditions"]] == [f"c{index}_{name}" for index, name in enumerate((
        "deterministic_control", "raw_component_baseline", "structural_uncalibrated",
        "structural_calibrated", "no_ambiguity_head", "no_risk_head",
        "no_social_hard_gates", "full",
    ))]
    assert [item["id"] for item in manifest["contrasts"]] == [
        "full_vs_raw_components", "calibrated_vs_uncalibrated",
        "full_vs_no_ambiguity", "full_vs_no_risk_head",
        "full_vs_no_hard_gates", "full_vs_deterministic_control",
    ]
    assert manifest["calibration_bins"]["equal_width_edges"] == [index / 10 for index in range(11)]
    assert manifest["probability_contract"]["simplex_tolerance"] == 1e-12
    assert manifest["metric_definitions"]["multiclass_brier"] == "mean_sum_over_classes_without_class_division"
    assert manifest["bootstrap"]["samples"] == 500
    assert manifest["bootstrap"]["session_resampling"] == {
        "unit": "hierarchical_nested_session",
        "group_draw_count": "partition_group_count",
        "groups_with_replacement": True,
        "session_draw_count_per_sampled_group": 3,
        "sessions_with_replacement_within_each_sampled_group": True,
        "include_all_cases_from_each_drawn_session": True,
        "paired_condition_indices": True,
    }
    assert manifest["selection_gates"] == manifest["final_gates"]
    assert manifest["model_boundary"]["normalization_fit_partition"] == "train"
    assert manifest["model_boundary"]["class_calibrator_fit_partition"] == "calibration_fit"
    assert manifest["model_boundary"]["threshold_selection_partition"] == "selection"
    assert manifest["feature_boundary"]["forbidden_c2_c7"] == [
        "prior_decision", "reason_code", "utility_margin", "component_score",
        "hard_gate_result", "opened_schema_v4_output",
    ]
    assert all(item["candidate_hard_gates"] is True for item in manifest["conditions"])
    assert manifest["conditions"][6]["social_hard_gates"] is False
    assert manifest["conditions"][7]["social_hard_gates"] is True
    assert manifest["conditions"][4]["n_a_metrics"] == [
        "multiclass_brier", "multiclass_nll", "multiclass_ece",
        "multiclass_reliability",
    ]
    assert manifest["conditions"][5]["n_a_metrics"] == [
        "risk_brier", "risk_nll", "risk_ece", "risk_auprc",
        "risk_reliability",
    ]
    assert manifest["action_contracts"]["binary_selective_mapping"]["p_ambiguous"] == "typed_null_head_absent"
    assert manifest["calibrator_contract"]["class_temperature"]["fit_partition"] == "calibration_fit"
    assert manifest["model_boundary"]["cv_selection"]["refit"] == "all_train_groups_after_selection"
    assert manifest["parameter_artifact_contract"]["final_evaluator_verifies_exact_hash_before_final_file_open"] is True


def test_authoring_calls_no_decision_fit_predict_calibrate_or_condition_output(monkeypatch):
    def forbidden(*_args, **_kwargs):
        raise AssertionError("forbidden authoring entrypoint called")

    monkeypatch.setattr(participation, "decide", forbidden)
    monkeypatch.setattr(fixture, "fit", forbidden, raising=False)
    monkeypatch.setattr(fixture, "predict", forbidden, raising=False)
    monkeypatch.setattr(fixture, "calibrate", forbidden, raising=False)
    monkeypatch.setattr(fixture, "evaluate_files", forbidden, raising=False)
    monkeypatch.setattr(Path, "read_bytes", forbidden)
    monkeypatch.setattr(Path, "read_text", forbidden)

    partition_bytes, manifest_bytes = fixture.render_artifacts()
    assert sum(len(json.loads(value)["cases"]) for value in partition_bytes.values()) == 900
    assert len(json.loads(manifest_bytes)["assignments"]) == 900


def test_generator_is_standard_library_only_and_forbids_runtime_model_and_schema_v4_dependencies():
    source = inspect.getsource(fixture)
    tree = ast.parse(source)
    imported = {
        alias.name.split(".")[0]
        for node in ast.walk(tree)
        if isinstance(node, ast.Import)
        for alias in node.names
    } | {
        (node.module or "").split(".")[0]
        for node in ast.walk(tree)
        if isinstance(node, ast.ImportFrom) and node.module != "__future__"
    }
    assert imported <= {"argparse", "collections", "hashlib", "json", "pathlib", "re", "unicodedata"}
    forbidden = (
        "participation.decide", "participation_final", "fit(",
        "predict(", "calibrate(", "import runtime", "import model", "import search",
        "import socket", "import requests", "import httpx", "import sqlite3",
        "import asyncio", "import threading", "import subprocess", "os.getenv",
    )
    assert not any(item in source for item in forbidden)


def test_new_benchmark_is_disjoint_from_pre_schema_v4_fixtures_without_accessing_opened_final(payloads):
    datasets, _manifest = payloads
    new_cases = [case for data in datasets.values() for case in data["cases"]]
    new_ids = {case["id"] for case in new_cases}
    new_categories = {case["category"] for case in new_cases}
    new_windows = {
        json.dumps({key: value for key, value in case.items() if key not in {"id", "category"}}, ensure_ascii=False, sort_keys=True)
        for case in new_cases
    }
    for path in OLD_FIXTURES:
        old = json.loads(path.read_text(encoding="utf-8"))
        assert new_ids.isdisjoint(case["id"] for case in old["cases"])
        assert new_categories.isdisjoint(case["category"] for case in old["cases"])
        old_windows = {
            json.dumps({key: value for key, value in case.items() if key not in {"id", "category"}}, ensure_ascii=False, sort_keys=True)
            for case in old["cases"]
        }
        assert new_windows.isdisjoint(old_windows)


def test_cli_output_is_aggregate_only_and_superseded_single_file_artifacts_are_absent(capsys):
    assert fixture.main([]) == 0
    rendered = capsys.readouterr().out
    result = json.loads(rendered)
    assert result["case_count"] == 900
    assert result["probability_outputs"] == 0
    assert result["external_calls"] == 0
    assert not any(token in rendered for token in ("case_id", "speaker", "template_id", "semantic_fingerprint", "message", "prompt", "http"))
    assert not (ROOT / "fixtures" / "participation_probability_benchmark.json").exists()
    assert not (ROOT / "fixtures" / "participation_probability_benchmark_manifest.json").exists()
