"""Hash-gated Phase-10B development loader and condition orchestration."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from dataclasses import asdict, dataclass, fields, is_dataclass
import hashlib
import json
import math
import os
from pathlib import Path
import re
import secrets
from typing import Mapping, Sequence

from . import participation
from . import participation_eval
from . import participation_probability as probability


PHASE10A_COMMIT = "04ee21d54e6da056bf9f3d683266cc8af97be994"
AMENDMENT_COMMIT = "1dd03d315a08f5b05d88ea911f06db30457e15a0"
MANIFEST_SHA256 = "704c42b109022723c3267d2d4f965fed57bffe4d681d5639678f340615cb8029"
AMENDMENT_SHA256 = "edfd296bd60a712a0b91b5226cf97a2a33995aa9abaf25ed8d6cb1bb09de49ca"
PARTITION_SHA256 = {
    "train": "171caf814aacb401f50449ffdda453d5e2a49e39f286987195d31ba29e4b295b",
    "calibration_fit": "ab841f25bcb41272a399b2429e29ef74097063ad100c3bfd447db5073ef83214",
    "selection": "0d6c443a08363987abd5abed82d4879ef4fe61e4fecb09996c3663315cc5c090",
}

_ROOT = Path(__file__).absolute().parent.parent
_RELATIVE_PATHS = {
    "manifest": "tests/fixtures/participation_probability_manifest.json",
    "amendment": "tests/fixtures/participation_probability_phase10b_protocol.json",
    "train": "tests/fixtures/participation_probability_train.json",
    "calibration_fit": "tests/fixtures/participation_probability_calibration_fit.json",
    "selection": "tests/fixtures/participation_probability_selection.json",
}
_ALLOWED = {name: os.path.abspath(os.path.join(str(_ROOT), relative)) for name, relative in _RELATIVE_PATHS.items()}
_FORBIDDEN_PATH_TOKENS = ("probability_final", "schema_v4", "schema-v4", "participation_final", "opened_final")


class StudyError(ValueError):
    pass


def _failure(code: str) -> StudyError:
    return StudyError(f"probability_study:{code}")


def _lexical_absolute(value: str | os.PathLike[str]) -> str:
    try:
        raw = os.fspath(value)
    except TypeError as exc:
        raise _failure("path") from exc
    if type(raw) is not str or not raw or "\x00" in raw:
        raise _failure("path")
    lowered = raw.casefold().replace("\\", "/")
    if any(token in lowered for token in _FORBIDDEN_PATH_TOKENS):
        raise _failure("forbidden_path")
    return os.path.abspath(os.path.normpath(raw))


def read_allowed_bytes(kind: str, path: str | os.PathLike[str]) -> bytes:
    if kind not in _ALLOWED:
        raise _failure("partition")
    absolute = _lexical_absolute(path)
    if absolute != _ALLOWED[kind]:
        raise _failure("not_allowlisted")
    try:
        return Path(absolute).read_bytes()
    except Exception as exc:
        raise _failure("read") from exc


def _load_json(kind: str, expected_hash: str) -> tuple[bytes, dict[str, object]]:
    raw = read_allowed_bytes(kind, _ALLOWED[kind])
    if hashlib.sha256(raw).hexdigest() != expected_hash:
        raise _failure(f"{kind}_hash_mismatch")
    try:
        payload = json.loads(raw)
    except Exception as exc:
        raise _failure(f"{kind}_json") from exc
    if type(payload) is not dict:
        raise _failure(f"{kind}_root")
    return raw, payload


@dataclass(frozen=True, slots=True)
class DevelopmentInputs:
    manifest: dict[str, object]
    amendment: dict[str, object]
    datasets: tuple[tuple[str, dict[str, object]], ...]

    def dataset(self, name: str) -> dict[str, object]:
        return dict(self.datasets)[name]


def _manifest_schema_valid(manifest: Mapping[str, object]) -> bool:
    try:
        return (
            manifest.get("schema_version") == 1
            and manifest.get("dataset_schema_version") == 5
            and manifest.get("status") == "probability_benchmark_frozen_unopened"
            and type(manifest.get("conditions")) is list
            and len(manifest["conditions"]) == 8
            and type(manifest.get("action_grid")) is dict
            and probability.manifest_c7_grid_count(manifest["action_grid"]) == 82944
        )
    except (KeyError, TypeError, ValueError):
        return False


def _amendment_schema_valid(amendment: Mapping[str, object]) -> bool:
    feature_schema = amendment.get("feature_schema")
    return (
        amendment.get("schema_version") == 1
        and amendment.get("status") == "phase10b_protocol_amendment_frozen_pre_model"
        and amendment.get("phase10a_commit") == PHASE10A_COMMIT
        and amendment.get("benchmark_manifest_sha256") == MANIFEST_SHA256
        and type(feature_schema) is dict
        and feature_schema.get("feature_count") == len(probability.FEATURE_ORDER)
        and feature_schema.get("feature_order") == list(probability.FEATURE_ORDER)
    )


def load_development_inputs() -> DevelopmentInputs:
    _manifest_raw, manifest = _load_json("manifest", MANIFEST_SHA256)
    _amendment_raw, amendment = _load_json("amendment", AMENDMENT_SHA256)
    if not _manifest_schema_valid(manifest):
        raise _failure("manifest_schema")
    if not _amendment_schema_valid(amendment):
        raise _failure("amendment_anchor")
    datasets = []
    for name in ("train", "calibration_fit", "selection"):
        _raw, payload = _load_json(name, PARTITION_SHA256[name])
        participation_eval.validate_dataset(payload)
        datasets.append((name, payload))
    return DevelopmentInputs(manifest, amendment, tuple(datasets))


def build_examples(inputs: DevelopmentInputs, partition: str) -> tuple[probability.TrainingExample, ...]:
    if partition not in PARTITION_SHA256:
        raise _failure("partition")
    payload = inputs.dataset(partition)
    _config, validated = participation_eval.validate_dataset(payload)
    assignments = {
        item["case_id"]: item
        for item in inputs.manifest["assignments"]
        if item["partition"] == partition
    }
    examples = []
    for case, (candidate, gold, _stratum) in zip(payload["cases"], validated):
        assignment = assignments[case["id"]]
        examples.append(probability.TrainingExample(
            features=probability.extract_features(participation.build_snapshot(candidate)),
            class_index=probability.CLASS_ORDER.index(gold["decision"]),
            high_risk=int(gold["interruption_risk"] >= 4),
            group=assignment["group"],
            session=assignment["session"],
            manifest_index=assignment["manifest_index"],
        ))
    return tuple(sorted(examples, key=lambda item: item.manifest_index))


@dataclass(frozen=True, slots=True)
class StudyCase:
    example: probability.TrainingExample
    candidate: participation.CandidateInput
    snapshot: participation.ParticipationSnapshot
    family: str
    stratum: str
    subtype: str = "base"
    risk_stratum: str = "low"


@dataclass(frozen=True, slots=True)
class SelectionData:
    manifest: dict[str, object]
    train: tuple[StudyCase, ...]
    calibration_fit: tuple[StudyCase, ...]
    selection: tuple[StudyCase, ...]


def build_cases(inputs: DevelopmentInputs, partition: str) -> tuple[StudyCase, ...]:
    if partition not in PARTITION_SHA256:
        raise _failure("partition")
    payload = inputs.dataset(partition)
    _config, validated = participation_eval.validate_dataset(payload)
    assignments = {
        item["case_id"]: item
        for item in inputs.manifest["assignments"]
        if item["partition"] == partition
    }
    cases = []
    for case, (candidate, gold, stratum) in zip(payload["cases"], validated):
        assignment = assignments[case["id"]]
        snapshot = participation.build_snapshot(candidate)
        example = probability.TrainingExample(
            features=probability.extract_features(snapshot),
            class_index=probability.CLASS_ORDER.index(gold["decision"]),
            high_risk=int(gold["interruption_risk"] >= 4),
            group=assignment["group"],
            session=assignment["session"],
            manifest_index=assignment["manifest_index"],
        )
        cases.append(StudyCase(
            example, candidate, snapshot, assignment["family"], stratum,
            assignment["subtype"], assignment["risk_stratum"],
        ))
    return tuple(sorted(cases, key=lambda item: item.example.manifest_index))


def prepare_selection_data(inputs: DevelopmentInputs | None = None) -> SelectionData:
    loaded = load_development_inputs() if inputs is None else inputs
    return SelectionData(
        manifest=loaded.manifest,
        train=build_cases(loaded, "train"),
        calibration_fit=build_cases(loaded, "calibration_fit"),
        selection=build_cases(loaded, "selection"),
    )


@dataclass(frozen=True, slots=True)
class FittedCalibrators:
    class_temperature: probability.TemperatureCalibrator
    binary_class_platt: probability.PlattCalibrator
    risk_platt: probability.PlattCalibrator


@dataclass(frozen=True, slots=True)
class Pipeline:
    cv: probability.CrossValidationResult
    heads: probability.FittedHeads
    calibrators: FittedCalibrators
    calibration_evidence: dict[str, object]


def _head_values(snapshot: participation.ParticipationSnapshot, heads: probability.FittedHeads) -> tuple[tuple[float, ...], float, float]:
    vector = heads.normalizer.transform(probability.extract_features(snapshot))
    class_raw = probability.class_logits(heads.class_model, vector)
    binary_raw = probability.binary_logit(heads.binary_model, vector)
    risk_raw = probability.binary_logit(heads.risk_model, vector)
    return class_raw, binary_raw, risk_raw


def evaluate_conditions(
    candidate: participation.CandidateInput,
    snapshot: participation.ParticipationSnapshot,
    heads: probability.FittedHeads,
    calibrators: FittedCalibrators,
    c7_values: probability.ActionValues,
    c4_values: probability.ActionValues,
) -> tuple[probability.ProbabilityOutput, ...]:
    class_logits, binary_logit, risk_logit = _head_values(snapshot, heads)
    class_uncalibrated = probability.stable_softmax(class_logits)
    class_calibrated = probability.apply_temperature(class_logits, calibrators.class_temperature)
    risk_uncalibrated = probability.stable_sigmoid(risk_logit)
    risk_calibrated = probability.apply_platt(risk_logit, calibrators.risk_platt)
    binary_calibrated = probability.apply_platt(binary_logit, calibrators.binary_class_platt)
    candidate_hard = probability.candidate_hard_reason(snapshot)
    social_hard = probability.social_hard_reason(snapshot)
    combined_hard = candidate_hard or social_hard
    outputs = [probability.c0_output(candidate, snapshot)]

    components = probability.revised_a5_components(candidate, snapshot)
    c1_class, c1_risk = probability.c1_probabilities(components)
    action, reason = probability.full_selective_action(c1_class, c1_risk, c7_values, hard_reason=combined_hard)
    outputs.append(probability.ProbabilityOutput("c1_raw_component_baseline", *c1_class, c1_risk, action, reason))

    action, reason = probability.conservative_top_label_action(class_uncalibrated, candidate_hard)
    outputs.append(probability.ProbabilityOutput("c2_structural_uncalibrated", *class_uncalibrated, risk_uncalibrated, action, reason))
    action, reason = probability.conservative_top_label_action(class_calibrated, candidate_hard)
    outputs.append(probability.ProbabilityOutput("c3_structural_calibrated", *class_calibrated, risk_calibrated, action, reason))

    action, reason = probability.binary_selective_action(binary_calibrated, risk_calibrated, c4_values, hard_reason=combined_hard)
    outputs.append(probability.ProbabilityOutput("c4_no_ambiguity_head", binary_calibrated, probability.NA, probability.NA, risk_calibrated, action, reason))

    action, reason = probability.full_selective_action(class_calibrated, probability.NA, c7_values, hard_reason=combined_hard)
    outputs.append(probability.ProbabilityOutput("c5_no_risk_head", *class_calibrated, probability.NA, action, reason))
    action, reason = probability.full_selective_action(class_calibrated, risk_calibrated, c7_values, hard_reason=candidate_hard)
    outputs.append(probability.ProbabilityOutput("c6_no_social_hard_gates", *class_calibrated, risk_calibrated, action, reason))
    action, reason = probability.full_selective_action(class_calibrated, risk_calibrated, c7_values, hard_reason=combined_hard)
    outputs.append(probability.ProbabilityOutput("c7_full", *class_calibrated, risk_calibrated, action, reason))
    return tuple(outputs)


def build_parameter_artifact(
    heads: probability.FittedHeads,
    calibrators: FittedCalibrators,
    c7_values: probability.ActionValues,
    *,
    source_commit: str,
) -> probability.ParameterArtifact:
    return probability.ParameterArtifact(
        schema_version=1,
        benchmark_manifest_sha256=MANIFEST_SHA256,
        amendment_sha256=AMENDMENT_SHA256,
        train_sha256=PARTITION_SHA256["train"],
        calibration_fit_sha256=PARTITION_SHA256["calibration_fit"],
        selection_sha256=PARTITION_SHA256["selection"],
        feature_schema_version=probability.FEATURE_SCHEMA_VERSION,
        feature_order=probability.FEATURE_ORDER,
        normalization_mean=heads.normalizer.mean,
        normalization_scale=heads.normalizer.scale,
        zero_variance_policy="scale_one_center_by_train_mean",
        class_coefficients=heads.class_model.coefficients,
        class_intercepts=heads.class_model.intercepts,
        binary_coefficients=heads.binary_model.coefficients,
        binary_intercept=heads.binary_model.intercept,
        risk_coefficients=heads.risk_model.coefficients,
        risk_intercept=heads.risk_model.intercept,
        selected_l2=heads.selected_l2,
        class_calibrator=calibrators.class_temperature,
        binary_class_calibrator=calibrators.binary_class_platt,
        risk_calibrator=calibrators.risk_platt,
        selected_action_values=c7_values,
        condition_reason_mapping=(
            ("candidate", "candidate:<fixed>"),
            ("social", "social:<fixed>"),
            ("top", "top:<fixed>"),
            ("selective", "selective:<fixed>"),
            ("binary", "binary:<fixed>"),
        ),
        source_commit=source_commit,
    )


def _binary_probability_metrics(values: Sequence[float], labels: Sequence[int]) -> dict[str, object]:
    table = probability.reliability(values, labels)
    ece, mce = probability.ece_from_reliability(table)
    return {
        "brier": sum((value - label) ** 2 for value, label in zip(values, labels)) / len(labels),
        "nll": probability.binary_nll(values, labels),
        "ece": ece,
        "mce": mce,
        "reliability": table,
        "auprc": probability.average_precision(values, labels),
    }


def _calibration_evidence(data: SelectionData, heads: probability.FittedHeads, calibrators: FittedCalibrators) -> dict[str, object]:
    calibration_vectors = [heads.normalizer.transform(item.example.features) for item in data.calibration_fit]
    class_logits = [probability.class_logits(heads.class_model, vector) for vector in calibration_vectors]
    binary_logits = [probability.binary_logit(heads.binary_model, vector) for vector in calibration_vectors]
    risk_logits = [probability.binary_logit(heads.risk_model, vector) for vector in calibration_vectors]
    class_labels = [item.example.class_index for item in data.calibration_fit]
    speak_labels = [int(label == 0) for label in class_labels]
    risk_labels = [item.example.high_risk for item in data.calibration_fit]
    raw_class = [probability.stable_softmax(row) for row in class_logits]
    calibrated_class = [probability.apply_temperature(row, calibrators.class_temperature) for row in class_logits]
    raw_binary = [probability.stable_sigmoid(value) for value in binary_logits]
    calibrated_binary = [probability.apply_platt(value, calibrators.binary_class_platt) for value in binary_logits]
    raw_risk = [probability.stable_sigmoid(value) for value in risk_logits]
    calibrated_risk = [probability.apply_platt(value, calibrators.risk_platt) for value in risk_logits]
    indices = [item.example.manifest_index for item in data.calibration_fit]
    return {
        "class_before": probability.probability_metrics(raw_class, None, class_labels, risk_labels, indices)["class"],
        "class_after": probability.probability_metrics(calibrated_class, None, class_labels, risk_labels, indices)["class"],
        "binary_before": _binary_probability_metrics(raw_binary, speak_labels),
        "binary_after": _binary_probability_metrics(calibrated_binary, speak_labels),
        "risk_before": probability.probability_metrics(None, raw_risk, class_labels, risk_labels, indices)["risk"],
        "risk_after": probability.probability_metrics(None, calibrated_risk, class_labels, risk_labels, indices)["risk"],
    }


def fit_pipeline(data: SelectionData, *, optimizer_overrides: Mapping[str, object] | None = None) -> Pipeline:
    model_boundary = data.manifest["model_boundary"]
    optimizer = dict(model_boundary["optimizer"])
    class_calibrator = dict(data.manifest["calibrator_contract"]["class_temperature"])
    binary_calibrator = dict(data.manifest["calibrator_contract"]["binary_platt"])
    if optimizer_overrides:
        optimizer.update({key: value for key, value in optimizer_overrides.items() if key in {"learning_rate", "iterations"}})
        if "calibrator_iterations" in optimizer_overrides:
            class_calibrator["iterations"] = optimizer_overrides["calibrator_iterations"]
            binary_calibrator["iterations"] = optimizer_overrides["calibrator_iterations"]
    train_examples = tuple(item.example for item in data.train)
    cv = probability.cross_validate_l2(
        train_examples,
        model_boundary["train_group_cv_folds"],
        model_boundary["l2_grid"],
        learning_rate=float(optimizer["learning_rate"]),
        iterations=int(optimizer["iterations"]),
    )
    heads = probability.refit_all_train(
        train_examples,
        selected_l2=cv.selected_l2,
        learning_rate=float(optimizer["learning_rate"]),
        iterations=int(optimizer["iterations"]),
    )
    calibration_vectors = [heads.normalizer.transform(item.example.features) for item in data.calibration_fit]
    class_logits = [probability.class_logits(heads.class_model, vector) for vector in calibration_vectors]
    binary_logits = [probability.binary_logit(heads.binary_model, vector) for vector in calibration_vectors]
    risk_logits = [probability.binary_logit(heads.risk_model, vector) for vector in calibration_vectors]
    class_labels = [item.example.class_index for item in data.calibration_fit]
    speak_labels = [int(label == 0) for label in class_labels]
    risk_labels = [item.example.high_risk for item in data.calibration_fit]
    calibrators = FittedCalibrators(
        class_temperature=probability.fit_temperature(
            class_logits, class_labels,
            learning_rate=float(class_calibrator["learning_rate"]),
            iterations=int(class_calibrator["iterations"]),
        ),
        binary_class_platt=probability.fit_platt(
            binary_logits, speak_labels,
            learning_rate=float(binary_calibrator["learning_rate"]),
            iterations=int(binary_calibrator["iterations"]),
        ),
        risk_platt=probability.fit_platt(
            risk_logits, risk_labels,
            learning_rate=float(binary_calibrator["learning_rate"]),
            iterations=int(binary_calibrator["iterations"]),
        ),
    )
    return Pipeline(cv, heads, calibrators, _calibration_evidence(data, heads, calibrators))


def _round_parameter(value: float) -> float:
    return round(float(value), probability.SERIALIZATION_ROUND_DIGITS)


def canonicalize_pipeline(data: SelectionData, pipeline: Pipeline) -> Pipeline:
    """Reload the exact 12-digit model state before any selection computation."""
    heads = probability.FittedHeads(
        normalizer=probability.Normalizer(
            tuple(_round_parameter(value) for value in pipeline.heads.normalizer.mean),
            tuple(_round_parameter(value) for value in pipeline.heads.normalizer.scale),
        ),
        class_model=probability.MultinomialModel(
            tuple(tuple(_round_parameter(value) for value in row) for row in pipeline.heads.class_model.coefficients),
            tuple(_round_parameter(value) for value in pipeline.heads.class_model.intercepts),
        ),
        binary_model=probability.BinaryModel(
            tuple(_round_parameter(value) for value in pipeline.heads.binary_model.coefficients),
            _round_parameter(pipeline.heads.binary_model.intercept),
        ),
        risk_model=probability.BinaryModel(
            tuple(_round_parameter(value) for value in pipeline.heads.risk_model.coefficients),
            _round_parameter(pipeline.heads.risk_model.intercept),
        ),
        selected_l2=_round_parameter(pipeline.heads.selected_l2),
    )
    calibrators = FittedCalibrators(
        probability.TemperatureCalibrator(_round_parameter(pipeline.calibrators.class_temperature.log_temperature)),
        probability.PlattCalibrator(
            _round_parameter(pipeline.calibrators.binary_class_platt.positive_slope),
            _round_parameter(pipeline.calibrators.binary_class_platt.intercept),
        ),
        probability.PlattCalibrator(
            _round_parameter(pipeline.calibrators.risk_platt.positive_slope),
            _round_parameter(pipeline.calibrators.risk_platt.intercept),
        ),
    )
    return Pipeline(pipeline.cv, heads, calibrators, _calibration_evidence(data, heads, calibrators))


@dataclass(frozen=True, slots=True)
class SelectionCache:
    class_uncalibrated: tuple[tuple[float, ...], ...]
    class_calibrated: tuple[tuple[float, ...], ...]
    binary_calibrated: tuple[float, ...]
    risk_uncalibrated: tuple[float, ...]
    risk_calibrated: tuple[float, ...]
    c0_actions: tuple[str, ...]
    c1_class: tuple[tuple[float, ...], ...]
    c1_risk: tuple[float, ...]
    candidate_hard: tuple[str | None, ...]
    combined_hard: tuple[str | None, ...]


def build_selection_cache(cases: Sequence[StudyCase], pipeline: Pipeline) -> SelectionCache:
    class_uncalibrated, class_calibrated = [], []
    binary_calibrated, risk_uncalibrated, risk_calibrated = [], [], []
    c0_actions, c1_class, c1_risk, candidate_hard, combined_hard = [], [], [], [], []
    for item in cases:
        class_logits, binary_logit, risk_logit = _head_values(item.snapshot, pipeline.heads)
        class_uncalibrated.append(probability.stable_softmax(class_logits))
        class_calibrated.append(probability.apply_temperature(class_logits, pipeline.calibrators.class_temperature))
        binary_calibrated.append(probability.apply_platt(binary_logit, pipeline.calibrators.binary_class_platt))
        risk_uncalibrated.append(probability.stable_sigmoid(risk_logit))
        risk_calibrated.append(probability.apply_platt(risk_logit, pipeline.calibrators.risk_platt))
        c0_actions.append(probability.c0_output(item.candidate, item.snapshot).action)
        components = probability.revised_a5_components(item.candidate, item.snapshot)
        class_values, risk_value = probability.c1_probabilities(components)
        c1_class.append(class_values)
        c1_risk.append(risk_value)
        candidate_reason = probability.candidate_hard_reason(item.snapshot)
        candidate_hard.append(candidate_reason)
        combined_hard.append(candidate_reason or probability.social_hard_reason(item.snapshot))
    return SelectionCache(
        tuple(class_uncalibrated), tuple(class_calibrated), tuple(binary_calibrated),
        tuple(risk_uncalibrated), tuple(risk_calibrated), tuple(c0_actions),
        tuple(c1_class), tuple(c1_risk), tuple(candidate_hard), tuple(combined_hard),
    )


def _head_nondegenerate(probability_result: Mapping[str, object]) -> bool:
    for head_name in ("class", "risk"):
        head = probability_result[head_name]
        if type(head) is probability.NotAvailable:
            continue
        if head_name == "class":
            tables = [head["classwise"][name]["reliability"] for name in probability.CLASS_ORDER]
            values = [head["classwise"][name]["brier"] for name in probability.CLASS_ORDER]
            auprcs = [head["classwise"][name]["auprc"] for name in probability.CLASS_ORDER]
        else:
            tables = [head["reliability"]]
            values = [head["brier"]]
            auprcs = [head["auprc"]]
        if any(type(value) is probability.NotAvailable for value in auprcs):
            return False
        if any(sum(1 for row in table if row["count"]) < 3 for table in tables):
            return False
        if any(
            max(float(row["mean_confidence"]) for row in table if row["count"])
            - min(float(row["mean_confidence"]) for row in table if row["count"])
            <= 1e-12
            for table in tables
        ):
            return False
        if any(not math.isfinite(float(value)) for value in values):
            return False
    return True


def _binary_head_nondegenerate(metrics: Mapping[str, object]) -> bool:
    table = metrics["reliability"]
    nonempty = [row for row in table if row["count"]]
    return (
        type(metrics["auprc"]) is not probability.NotAvailable
        and len(nonempty) >= 3
        and max(float(row["mean_confidence"]) for row in nonempty)
        - min(float(row["mean_confidence"]) for row in nonempty) > 1e-12
    )


def _all_probability_heads_nondegenerate(
    fixed: Mapping[str, Mapping[str, object]],
    binary_metrics: Mapping[str, object],
) -> bool:
    return all(_head_nondegenerate(result) for result in fixed.values()) and _binary_head_nondegenerate(binary_metrics)


def _fixed_probability_metrics(cases: Sequence[StudyCase], cache: SelectionCache) -> dict[str, dict[str, object]]:
    labels = [item.example.class_index for item in cases]
    risks = [item.example.high_risk for item in cases]
    indices = [item.example.manifest_index for item in cases]
    return {
        "c1_raw_component_baseline": probability.probability_metrics(cache.c1_class, cache.c1_risk, labels, risks, indices),
        "c2_structural_uncalibrated": probability.probability_metrics(cache.class_uncalibrated, cache.risk_uncalibrated, labels, risks, indices),
        "c3_structural_calibrated": probability.probability_metrics(cache.class_calibrated, cache.risk_calibrated, labels, risks, indices),
        "c5_no_risk_head": probability.probability_metrics(cache.class_calibrated, None, labels, risks, indices),
        "c6_no_social_hard_gates": probability.probability_metrics(cache.class_calibrated, cache.risk_calibrated, labels, risks, indices),
        "c7_full": probability.probability_metrics(cache.class_calibrated, cache.risk_calibrated, labels, risks, indices),
    }


def select_action_values(data: SelectionData, pipeline: Pipeline, cache: SelectionCache) -> tuple[probability.ActionValues, probability.ActionValues, dict[str, object]]:
    cases = data.selection
    manifest = data.manifest
    labels = [item.example.class_index for item in cases]
    risks = [item.example.high_risk for item in cases]
    snapshots = [item.snapshot for item in cases]
    fixed = _fixed_probability_metrics(cases, cache)
    c0_action = probability.action_metrics(cache.c0_actions, labels, risks)
    binary_labels = [int(label == 0) for label in labels]
    binary_metrics = _binary_probability_metrics(cache.binary_calibrated, binary_labels)
    all_heads_nondegenerate = _all_probability_heads_nondegenerate(fixed, binary_metrics)

    def score_c7(values: probability.ActionValues) -> tuple[bool, float, float, float, float]:
        actions = [
            probability.full_selective_action(class_values, risk, values, hard_reason=hard)[0]
            for class_values, risk, hard in zip(cache.class_calibrated, cache.risk_calibrated, cache.combined_hard)
        ]
        action = probability.action_metrics(actions, labels, risks)
        preliminary = probability.evaluate_gate_checks(
            fixed["c7_full"], fixed["c2_structural_uncalibrated"], fixed["c1_raw_component_baseline"],
            action, c0_action, risk_dominance=True,
            nondegenerate=all_heads_nondegenerate,
            parity=probability.PHASE09_CANONICAL_RESULT_SHA256 == manifest["phase09_parity"]["canonical_result_sha256"],
        )
        without_dominance = all(value for key, value in preliminary.items() if key != "c7_risk_coverage_weakly_dominates_c1")
        dominance = False
        if without_dominance:
            treatment_curve = probability.risk_coverage_curve(
                cache.class_calibrated, cache.risk_calibrated, snapshots, labels, risks, values,
                manifest["risk_coverage"]["confidence_floors"], manifest["risk_coverage"]["risk_caps"],
            )
            control_curve = probability.risk_coverage_curve(
                cache.c1_class, cache.c1_risk, snapshots, labels, risks, values,
                manifest["risk_coverage"]["confidence_floors"], manifest["risk_coverage"]["risk_caps"],
            )
            dominance = probability.weakly_dominates(
                treatment_curve, control_curve,
                tolerance=manifest["risk_coverage"]["weak_dominance_tolerance"],
                maximum_coverage_drop=manifest["risk_coverage"]["maximum_coverage_drop"],
            )
        preliminary["c7_risk_coverage_weakly_dominates_c1"] = dominance
        class_metrics = fixed["c7_full"]["class"]
        return all(preliminary.values()), class_metrics["top_label_ece"], class_metrics["multiclass_brier"], action["f0_5"], action["coverage"]

    c7_values, c7_count = probability.select_c7_values(manifest["action_grid"], score_c7)
    def score_c4(values: probability.ActionValues) -> tuple[bool, float, float, float, float]:
        actions = [
            probability.binary_selective_action(speak, risk, values, hard_reason=hard)[0]
            for speak, risk, hard in zip(cache.binary_calibrated, cache.risk_calibrated, cache.combined_hard)
        ]
        action = probability.action_metrics(actions, labels, risks)
        return _binary_head_nondegenerate(binary_metrics), binary_metrics["ece"], binary_metrics["brier"], action["f0_5"], action["coverage"]

    c4_values, c4_count = probability.select_c4_floors(manifest["action_grid"], c7_values, score_c4)
    return c7_values, c4_values, {
        "c7_candidates": c7_count,
        "c4_candidates": c4_count,
        "fixed_probability_metrics_computed_once": True,
        "bootstrap_inside_candidate_loop": False,
    }


def _public(value: object) -> object:
    if type(value) is float:
        if not math.isfinite(value):
            raise ValueError("nonfinite public result")
        return round(value, 6)
    if type(value) is probability.NotAvailable:
        return {"value": None, "reason": value.reason}
    if is_dataclass(value):
        return {item.name: _public(getattr(value, item.name)) for item in fields(value)}
    if isinstance(value, Mapping):
        return {str(key): _public(item) for key, item in value.items()}
    if isinstance(value, (tuple, list)):
        return [_public(item) for item in value]
    return value


def _diagnostics(cases: Sequence[StudyCase], outputs: Sequence[Sequence[probability.ProbabilityOutput]]) -> dict[str, object]:
    if len(cases) != len(outputs):
        raise ValueError("diagnostic length mismatch")
    family: dict[str, Counter[str]] = defaultdict(Counter)
    strata: dict[str, Counter[str]] = defaultdict(Counter)
    subtypes: dict[str, Counter[str]] = defaultdict(Counter)
    risk_strata: dict[str, Counter[str]] = defaultdict(Counter)
    for case, row in zip(cases, outputs):
        if len(row) != len(probability.CONDITION_IDS):
            raise ValueError("diagnostic condition mismatch")
        gold = probability.CLASS_ORDER[case.example.class_index]
        family[case.family][f"gold:{gold}"] += 1
        strata[case.stratum][f"gold:{gold}"] += 1
        subtypes[case.subtype][f"gold:{gold}"] += 1
        risk_strata[case.risk_stratum][f"gold:{gold}"] += 1
        for output in row:
            family[case.family][f"{output.condition_id}:{output.action}"] += 1
            strata[case.stratum][f"{output.condition_id}:{output.action}"] += 1
            subtypes[case.subtype][f"{output.condition_id}:{output.action}"] += 1
            risk_strata[case.risk_stratum][f"{output.condition_id}:{output.action}"] += 1
    return {
        "family": {key: dict(sorted(value.items())) for key, value in sorted(family.items())},
        "strata": {key: dict(sorted(value.items())) for key, value in sorted(strata.items())},
        "subtype": {key: dict(sorted(value.items())) for key, value in sorted(subtypes.items())},
        "risk_stratum": {key: dict(sorted(value.items())) for key, value in sorted(risk_strata.items())},
    }


def evaluate_selected(
    data: SelectionData,
    pipeline: Pipeline,
    cache: SelectionCache,
    c7_values: probability.ActionValues,
    c4_values: probability.ActionValues,
    *,
    bootstrap_overrides: Mapping[str, object] | None = None,
    include_bootstrap: bool = True,
) -> dict[str, object]:
    cases = data.selection
    labels = [item.example.class_index for item in cases]
    risks = [item.example.high_risk for item in cases]
    indices = [item.example.manifest_index for item in cases]
    outputs = [evaluate_conditions(item.candidate, item.snapshot, pipeline.heads, pipeline.calibrators, c7_values, c4_values) for item in cases]
    by_condition = {condition["id"]: [] for condition in data.manifest["conditions"]}
    for row in outputs:
        for output in row:
            by_condition[output.condition_id].append(output)
    fixed = _fixed_probability_metrics(cases, cache)
    conditions: dict[str, dict[str, object]] = {}
    action_only = {}
    for condition in data.manifest["conditions"]:
        condition_id = condition["id"]
        condition_outputs = by_condition[condition_id]
        actions = [item.action for item in condition_outputs]
        action = probability.action_metrics(actions, labels, risks)
        action_only[condition_id] = action
        if condition_id == "c0_deterministic_control":
            probability_result: object = probability.NotAvailable(reason="metric:all_probability_metrics_absent")
            binary_result: object = probability.NotAvailable(reason="metric:head_absent")
        elif condition_id == "c4_no_ambiguity_head":
            probability_result = {
                "class": probability.NotAvailable(reason="metric:multiclass_head_absent"),
                "risk": probability.probability_metrics(None, cache.risk_calibrated, labels, risks, indices)["risk"],
            }
            binary_result = _binary_probability_metrics(cache.binary_calibrated, [int(label == 0) for label in labels])
        else:
            probability_result = fixed[condition_id]
            binary_result = probability.NotAvailable(reason="metric:binary_head_absent")
        transitions = Counter(f"{control}->{current}" for control, current in zip(cache.c0_actions, actions))
        conditions[condition_id] = {
            "probability": probability_result,
            "binary_class": binary_result,
            "action": action,
            "transitions_from_c0": dict(sorted(transitions.items())),
        }
    treatment_curve = probability.risk_coverage_curve(
        cache.class_calibrated, cache.risk_calibrated, [item.snapshot for item in cases], labels, risks,
        c7_values, data.manifest["risk_coverage"]["confidence_floors"], data.manifest["risk_coverage"]["risk_caps"],
    )
    control_curve = probability.risk_coverage_curve(
        cache.c1_class, cache.c1_risk, [item.snapshot for item in cases], labels, risks,
        c7_values, data.manifest["risk_coverage"]["confidence_floors"], data.manifest["risk_coverage"]["risk_caps"],
    )
    dominance = probability.weakly_dominates(
        treatment_curve, control_curve,
        tolerance=data.manifest["risk_coverage"]["weak_dominance_tolerance"],
        maximum_coverage_drop=data.manifest["risk_coverage"]["maximum_coverage_drop"],
    )
    binary_metrics = _binary_probability_metrics(cache.binary_calibrated, [int(label == 0) for label in labels])
    gates = probability.evaluate_gate_checks(
        fixed["c7_full"], fixed["c2_structural_uncalibrated"], fixed["c1_raw_component_baseline"],
        action_only["c7_full"], action_only["c0_deterministic_control"],
        risk_dominance=dominance,
        nondegenerate=_all_probability_heads_nondegenerate(fixed, binary_metrics),
        parity=probability.PHASE09_CANONICAL_RESULT_SHA256 == data.manifest["phase09_parity"]["canonical_result_sha256"],
    )
    hard_claim = {
        "strictly_lower_high_risk_false_speak_than_c6": action_only["c7_full"]["high_risk_false_speak"] < action_only["c6_no_social_hard_gates"]["high_risk_false_speak"],
        "recall_loss_within_0_02": action_only["c6_no_social_hard_gates"]["recall"] - action_only["c7_full"]["recall"] <= 0.02,
    }
    contrast_specs = data.manifest["contrasts"]
    contrasts = probability.condition_contrasts(action_only, contrast_specs)
    bootstrap = dict(data.manifest["bootstrap"])
    if bootstrap_overrides:
        bootstrap.update(bootstrap_overrides)
    intervals: object = probability.NotAvailable(reason="metric:reload_recompute_skips_bootstrap")
    if include_bootstrap:
        intervals = {}
        examples = [item.example for item in cases]
        for contrast in contrast_specs:
            treatment_actions = [item.action for item in by_condition[contrast["treatment"]]]
            control_actions = [item.action for item in by_condition[contrast["control"]]]
            metric_intervals = {}
            for metric in ("precision", "recall", "f0_5", "coverage", "useful_miss"):
                metric_intervals[metric] = {
                    "group": probability.paired_bootstrap_interval(
                        examples, treatment_actions, control_actions, metric=metric,
                        samples=int(bootstrap["samples"]), confidence_level=float(bootstrap["confidence_level"]),
                        seed=int(bootstrap["selection_group_seed"]), hierarchical_sessions=False,
                    ),
                    "hierarchical_session": probability.paired_bootstrap_interval(
                        examples, treatment_actions, control_actions, metric=metric,
                        samples=int(bootstrap["samples"]), confidence_level=float(bootstrap["confidence_level"]),
                        seed=int(bootstrap["selection_session_seed"]), hierarchical_sessions=True,
                    ),
                }
            intervals[contrast["id"]] = metric_intervals
    return {
        "conditions": conditions,
        "contrasts": contrasts,
        "risk_coverage": {"c1": control_curve, "c7": treatment_curve, "c7_weakly_dominates_c1": dominance},
        "hard_gate_claim": hard_claim,
        "selection_gates": gates,
        "selection_passed": all(gates.values()),
        "diagnostics": _diagnostics(cases, outputs),
        "bootstrap_intervals": intervals,
    }


def _artifact_components(payload: Mapping[str, object]) -> tuple[probability.FittedHeads, FittedCalibrators, probability.ActionValues]:
    normalizer = probability.Normalizer(tuple(payload["normalization_mean"]), tuple(payload["normalization_scale"]))
    heads = probability.FittedHeads(
        normalizer=normalizer,
        class_model=probability.MultinomialModel(tuple(tuple(row) for row in payload["class_coefficients"]), tuple(payload["class_intercepts"])),
        binary_model=probability.BinaryModel(tuple(payload["binary_coefficients"]), float(payload["binary_intercept"])),
        risk_model=probability.BinaryModel(tuple(payload["risk_coefficients"]), float(payload["risk_intercept"])),
        selected_l2=float(payload["selected_l2"]),
    )
    calibrators = FittedCalibrators(
        probability.TemperatureCalibrator(float(payload["class_calibrator"]["log_temperature"])),
        probability.PlattCalibrator(float(payload["binary_class_calibrator"]["positive_slope"]), float(payload["binary_class_calibrator"]["intercept"])),
        probability.PlattCalibrator(float(payload["risk_calibrator"]["positive_slope"]), float(payload["risk_calibrator"]["intercept"])),
    )
    values = probability.ActionValues(**{key: float(value) for key, value in payload["selected_action_values"].items()})
    return heads, calibrators, values


def selection_replay_core(
    report: Mapping[str, object],
    c7_values: probability.ActionValues,
    c4_values: probability.ActionValues,
) -> dict[str, object]:
    core_report = {key: value for key, value in report.items() if key != "bootstrap_intervals"}
    c7_fields = (
        "ambiguity_floor", "confidence_gap", "risk_cap", "high_risk_override_floor",
        "override_utility", "silence_floor", "speak_utility_floor", "lambda_risk",
        "lambda_ambiguous", "fixed_cost",
    )
    c4_fields = (
        "risk_cap", "high_risk_override_floor", "override_utility", "lambda_risk",
        "fixed_cost", "binary_speak_floor", "binary_non_speak_floor",
    )
    return {
        "report": core_report,
        "c7_action_values": {name: getattr(c7_values, name) for name in c7_fields},
        "c4_action_values": {name: getattr(c4_values, name) for name in c4_fields},
    }


def _aggregate_hash(value: object) -> str:
    return hashlib.sha256(
        json.dumps(_public(value), ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")
    ).hexdigest()


def _safe_replay_key(value: object) -> str:
    """Represent a mapping key without exposing its text in mismatch output."""
    return "key_" + hashlib.sha256(str(value).encode("utf-8", errors="replace")).hexdigest()[:12]


def first_replay_difference(
    left: object,
    right: object,
    *,
    path: str = "selection_core",
) -> dict[str, str] | None:
    """Return only a content-safe aggregate path and hashes for the first mismatch."""
    if type(left) is probability.NotAvailable and type(right) is probability.NotAvailable:
        if left.reason == right.reason:
            return None
    elif is_dataclass(left) and is_dataclass(right) and type(left) is type(right):
        return first_replay_difference(
            {item.name: getattr(left, item.name) for item in fields(left)},
            {item.name: getattr(right, item.name) for item in fields(right)},
            path=path,
        )
    elif isinstance(left, Mapping) and isinstance(right, Mapping):
        left_keys, right_keys = set(left), set(right)
        if left_keys == right_keys:
            for key in sorted(left_keys, key=str):
                difference = first_replay_difference(
                    left[key], right[key], path=f"{path}.{_safe_replay_key(key)}"
                )
                if difference is not None:
                    return difference
            return None
    elif isinstance(left, (tuple, list)) and isinstance(right, (tuple, list)):
        if len(left) == len(right):
            for index, (left_item, right_item) in enumerate(zip(left, right)):
                difference = first_replay_difference(
                    left_item, right_item, path=f"{path}[{index}]"
                )
                if difference is not None:
                    return difference
            return None
    elif left == right:
        return None
    return {"path": path, "left_sha256": _aggregate_hash(left), "right_sha256": _aggregate_hash(right)}


def selection_signature(
    report: Mapping[str, object],
    c7_values: probability.ActionValues,
    c4_values: probability.ActionValues,
) -> str:
    return _aggregate_hash(selection_replay_core(report, c7_values, c4_values))


@dataclass(frozen=True, slots=True)
class SelectionRun:
    parameter_bytes: bytes
    result_bytes: bytes
    parameter_sha256: str
    selection_signature: str
    selection_passed: bool


@dataclass(frozen=True, slots=True)
class OutputPaths:
    parameter: str | os.PathLike[str]
    result: str | os.PathLike[str]


def _output_path(value: str | os.PathLike[str]) -> Path:
    try:
        raw = os.fspath(value)
    except TypeError as exc:
        raise _failure("output_path") from exc
    if type(raw) is not str or not raw or "\x00" in raw:
        raise _failure("output_path")
    lowered = raw.casefold().replace("\\", "/")
    if any(token in lowered for token in _FORBIDDEN_PATH_TOKENS):
        raise _failure("forbidden_output_path")
    return Path(os.path.abspath(os.path.normpath(raw)))


def _repository_head_commit() -> str:
    marker = _ROOT / ".git"
    if marker.is_dir():
        git_directory = marker
    elif marker.is_file():
        text = marker.read_text(encoding="utf-8").strip()
        if not text.startswith("gitdir: "):
            raise _failure("source_commit_repository")
        git_directory = Path(text[8:])
        if not git_directory.is_absolute():
            git_directory = (_ROOT / git_directory).resolve()
    else:
        raise _failure("source_commit_repository")
    head = (git_directory / "HEAD").read_text(encoding="ascii").strip()
    if re.fullmatch(r"[0-9a-f]{40}", head):
        return head
    if not head.startswith("ref: "):
        raise _failure("source_commit_repository")
    reference = head[5:]
    loose = git_directory / reference
    if loose.is_file():
        value = loose.read_text(encoding="ascii").strip()
        if re.fullmatch(r"[0-9a-f]{40}", value):
            return value
    packed = git_directory / "packed-refs"
    if packed.is_file():
        for line in packed.read_text(encoding="ascii").splitlines():
            if line.startswith(("#", "^")):
                continue
            value, separator, name = line.partition(" ")
            if separator and name == reference and re.fullmatch(r"[0-9a-f]{40}", value):
                return value
    raise _failure("source_commit_repository")


def _stage_atomic_write(path: Path, data: bytes) -> Path:
    if type(data) is not bytes or not path.parent.is_dir() or path.is_symlink() or (path.exists() and not path.is_file()):
        raise _failure("unsafe_output")
    temporary = path.parent / f".{path.name}.{secrets.token_hex(12)}.tmp"
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    descriptor = -1
    try:
        descriptor = os.open(temporary, flags, 0o600)
        view = memoryview(data)
        while view:
            written = os.write(descriptor, view)
            if written <= 0:
                raise OSError("short output write")
            view = view[written:]
        os.fsync(descriptor)
        os.close(descriptor)
        descriptor = -1
        return temporary
    except Exception as exc:
        if descriptor >= 0:
            os.close(descriptor)
        try:
            temporary.unlink(missing_ok=True)
        except Exception:
            pass
        raise _failure("output_write") from exc


def _write_outputs_atomic(paths: OutputPaths, parameter_bytes: bytes, result_bytes: bytes) -> None:
    parameter_path = _output_path(paths.parameter)
    result_path = _output_path(paths.result)
    if parameter_path == result_path:
        raise _failure("duplicate_output_path")
    staged: list[tuple[Path, Path]] = []
    try:
        staged.append((_stage_atomic_write(parameter_path, parameter_bytes), parameter_path))
        staged.append((_stage_atomic_write(result_path, result_bytes), result_path))
        for temporary, target in staged:
            os.replace(temporary, target)
    finally:
        for temporary, _target in staged:
            try:
                temporary.unlink(missing_ok=True)
            except Exception:
                pass


def run_selection(
    source_commit: str,
    output_paths: OutputPaths | None = None,
    *,
    data: SelectionData | None = None,
    optimizer_overrides: Mapping[str, object] | None = None,
    bootstrap_overrides: Mapping[str, object] | None = None,
) -> SelectionRun:
    if not re.fullmatch(r"[0-9a-f]{40}", source_commit):
        raise _failure("source_commit")
    if data is None and source_commit != _repository_head_commit():
        raise _failure("source_commit_mismatch")
    if output_paths is not None:
        if type(output_paths) is not OutputPaths:
            raise TypeError("output_paths must be OutputPaths")
        if _output_path(output_paths.parameter) == _output_path(output_paths.result):
            raise _failure("duplicate_output_path")
    prepared = prepare_selection_data() if data is None else data
    fitted_pipeline = fit_pipeline(prepared, optimizer_overrides=optimizer_overrides)
    pipeline = canonicalize_pipeline(prepared, fitted_pipeline)
    cache = build_selection_cache(prepared.selection, pipeline)
    c7_values, c4_values, selection_search = select_action_values(prepared, pipeline, cache)
    report = evaluate_selected(prepared, pipeline, cache, c7_values, c4_values, bootstrap_overrides=bootstrap_overrides)
    artifact = build_parameter_artifact(pipeline.heads, pipeline.calibrators, c4_values, source_commit=source_commit)
    parameter_bytes = probability.canonical_parameter_bytes(artifact)
    parameter_payload = probability.reload_parameter_payload(parameter_bytes)
    reloaded_heads, reloaded_calibrators, reloaded_values = _artifact_components(parameter_payload)
    reloaded_pipeline = Pipeline(pipeline.cv, reloaded_heads, reloaded_calibrators, pipeline.calibration_evidence)
    reloaded_cache = build_selection_cache(prepared.selection, reloaded_pipeline)
    reloaded_report = evaluate_selected(
        prepared, reloaded_pipeline, reloaded_cache, reloaded_values, reloaded_values,
        bootstrap_overrides=bootstrap_overrides,
        include_bootstrap=False,
    )
    original_core = selection_replay_core(report, c7_values, c4_values)
    reloaded_core = selection_replay_core(reloaded_report, reloaded_values, reloaded_values)
    difference = first_replay_difference(original_core, reloaded_core)
    if difference is not None:
        raise _failure(
            "reload_recompute_mismatch:"
            f"{difference['path']}:{difference['left_sha256']}:{difference['right_sha256']}"
        )
    reloaded_signature = _aggregate_hash(reloaded_core)
    canonical_report = dict(reloaded_report)
    canonical_report["bootstrap_intervals"] = report["bootstrap_intervals"]
    parameter_hash = hashlib.sha256(parameter_bytes).hexdigest()
    result = {
        "schema_version": 1,
        "status": "selection_passed" if report["selection_passed"] else "selection_failed",
        "phase10a_commit": PHASE10A_COMMIT,
        "amendment_commit": AMENDMENT_COMMIT,
        "source_commit": source_commit,
        "manifest_sha256": MANIFEST_SHA256,
        "amendment_sha256": AMENDMENT_SHA256,
        "parameter_sha256": parameter_hash,
        "selection_signature": reloaded_signature,
        "training_cv": {
            "selected_l2": pipeline.cv.selected_l2,
            "combined_nll_by_l2": pipeline.cv.combined_nll_by_l2,
        },
        "calibration_fit": pipeline.calibration_evidence,
        "selection_search": selection_search,
        "selected_action_values": {
            "c7": {
                name: getattr(c7_values, name)
                for name in (
                    "ambiguity_floor", "confidence_gap", "risk_cap", "high_risk_override_floor",
                    "override_utility", "silence_floor", "speak_utility_floor", "lambda_risk",
                    "lambda_ambiguous", "fixed_cost",
                )
            },
            "c4": {
                name: getattr(c4_values, name)
                for name in (
                    "risk_cap", "high_risk_override_floor", "override_utility", "lambda_risk",
                    "fixed_cost", "binary_speak_floor", "binary_non_speak_floor",
                )
            },
            "parameter_merged": c4_values,
        },
        **canonical_report,
        "reload_recompute_verified": True,
        "selection_executed": True,
        "final_accessed": False,
        "external_calls": 0,
    }
    result_bytes = (json.dumps(_public(result), ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False) + "\n").encode("utf-8")
    if output_paths is not None:
        _write_outputs_atomic(output_paths, parameter_bytes, result_bytes)
    return SelectionRun(parameter_bytes, result_bytes, parameter_hash, reloaded_signature, bool(canonical_report["selection_passed"]))


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run the explicit Phase-10B tracked selection workflow.")
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--source-commit")
    parser.add_argument("--parameter-output")
    parser.add_argument("--result-output")
    args = parser.parse_args(argv)
    if not args.execute:
        print(json.dumps({"status": "disabled", "selection_executed": False, "final_accessed": False}, sort_keys=True))
        return 2
    if not all((args.source_commit, args.parameter_output, args.result_output)):
        print(json.dumps({"status": "invalid_arguments", "selection_executed": False, "final_accessed": False}, sort_keys=True))
        return 2
    try:
        run = run_selection(
            args.source_commit,
            OutputPaths(args.parameter_output, args.result_output),
        )
    except StudyError as exc:
        print(json.dumps({"status": str(exc), "selection_executed": False, "final_accessed": False}, sort_keys=True))
        return 2
    print(json.dumps({
        "status": "selection_passed" if run.selection_passed else "selection_failed",
        "parameter_sha256": run.parameter_sha256,
        "selection_signature": run.selection_signature,
        "selection_executed": True,
        "final_accessed": False,
    }, sort_keys=True))
    return 0 if run.selection_passed else 1


def tracked_selection_is_not_an_import_side_effect() -> bool:
    return True


if __name__ == "__main__":
    raise SystemExit(main())
