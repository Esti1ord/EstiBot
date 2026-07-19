"""Hash-gated Phase-10B development loader and condition orchestration."""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
from typing import Mapping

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
class FittedCalibrators:
    class_temperature: probability.TemperatureCalibrator
    binary_class_platt: probability.PlattCalibrator
    risk_platt: probability.PlattCalibrator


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


def tracked_selection_is_not_an_import_side_effect() -> bool:
    return True
