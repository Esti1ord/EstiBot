"""Pure standard-library probability contracts for offline participation research."""
from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass, fields
import hashlib
import itertools
import json
import math
import random
import re
from typing import Callable, Iterable, Mapping, Sequence

from . import participation


CLASS_ORDER = ("speak", "silence", "ambiguous")
ACTIONS = ("speak", "silence", "abstain")
CONDITION_IDS = (
    "c0_deterministic_control",
    "c1_raw_component_baseline",
    "c2_structural_uncalibrated",
    "c3_structural_calibrated",
    "c4_no_ambiguity_head",
    "c5_no_risk_head",
    "c6_no_social_hard_gates",
    "c7_full",
)
FEATURE_SCHEMA_VERSION = "participation_snapshot_primitives_v1"
MODEL_VERSION = "phase10b_probability_v1"
SIMPLEX_TOLERANCE = 1e-12
PROBABILITY_FLOOR = 1e-12
SERIALIZATION_ROUND_DIGITS = 12
PHASE09_CANONICAL_RESULT_SHA256 = "42d48d2a14a0fb6e468ec5102957c7f1187a4a96d27d84826519bc608a1a9991"

_LENGTHS = ("empty", "short", "medium", "long")
_MEDIA = ("text", "image", "mixed", "other")
_ADDRESSEES = ("current_sender", "quoted_sender", "group", "unknown")
_CONFIDENCE = ("low", "medium", "high")
_CONTINUITY = ("new_topic", "continuation", "correction", "callback")
_TIMES = ("none", "immediate", "recent", "warm", "old", "stale")
_ROLES = ("helper", "banter_peer", "companion", "observer", "unclear")

FEATURE_ORDER = (
    "message.question", "message.open_question", "message.opinion_request",
    "message.help_request", "message.factual_question", "message.search_question",
    "message.joke", "message.vent", "message.hostile", "message.sensitive",
    *(f"message.length.{value}" for value in _LENGTHS),
    *(f"message.media_kind.{value}" for value in _MEDIA),
    "recent.recent_turn_count", "recent.recent_question_count",
    "recent.recent_joke_count", "recent.recent_vent_count",
    "recent.shared_reaction_speaker_count", "recent.topic_continuity",
    "turn_taking.message_count", "turn_taking.active_speaker_count",
    "turn_taking.dominant_speaker_share", "turn_taking.max_same_speaker_run",
    "turn_taking.current_sender_run", "turn_taking.turn_alternation_rate",
    "turn_taking.reciprocal_dyad_strength", "turn_taking.closed_dyad",
    "addressing.quote_present", "addressing.explicit_group_address",
    *(f"addressing.addressee.{value}" for value in _ADDRESSEES),
    *(f"addressing.confidence.{value}" for value in _CONFIDENCE),
    *(f"addressing.continuity.{value}" for value in _CONTINUITY),
    "addressing.short_followup", "addressing.correction", "addressing.callback",
    "agent.recent_bot_turn_count",
    *(f"agent.seconds_since_bot_reply.{value}" for value in _TIMES),
    "agent.cooldown_active", "agent.direct_pending",
    *(f"agent.candidate_age.{value}" for value in _TIMES),
    "agent.same_topic_bot_response", "agent.recent_bot_rejection",
    *(f"social_role.role.{value}" for value in _ROLES),
    "social_role.open_to_group", "social_role.multiparty_support",
    "social_role.observer_pressure", "social_role.generic_group_question",
    "social_role.companion_context",
)

if len(FEATURE_ORDER) != 75 or len(set(FEATURE_ORDER)) != 75:
    raise RuntimeError("invalid probability feature schema")


def _finite(value: object, name: str) -> float:
    if type(value) not in {int, float} or not math.isfinite(float(value)):
        raise ValueError(f"{name} must be finite")
    return float(value)


def _probability(value: object, name: str) -> float:
    copied = _finite(value, name)
    if not 0.0 <= copied <= 1.0:
        raise ValueError(f"{name} must be a probability")
    return copied


@dataclass(frozen=True, slots=True)
class NotAvailable:
    value: None = None
    reason: str = "metric:not_applicable"

    def __post_init__(self) -> None:
        if self.value is not None or type(self.reason) is not str or not re.fullmatch(r"[a-z0-9_:.-]{3,64}", self.reason):
            raise ValueError("invalid typed N/A")


NA = NotAvailable()


@dataclass(frozen=True, slots=True)
class ProbabilityOutput:
    condition_id: str
    p_speak: float | NotAvailable
    p_silence: float | NotAvailable
    p_ambiguous: float | NotAvailable
    p_high_risk: float | NotAvailable
    action: str
    reason: str
    model_version: str = MODEL_VERSION
    feature_schema_version: str = FEATURE_SCHEMA_VERSION

    def __post_init__(self) -> None:
        if self.condition_id not in CONDITION_IDS:
            raise ValueError("invalid condition")
        if self.action not in ACTIONS or type(self.reason) is not str:
            raise ValueError("invalid action output")
        class_values = (self.p_speak, self.p_silence, self.p_ambiguous)
        available = [type(value) in {int, float} for value in class_values]
        risk_available = type(self.p_high_risk) in {int, float}
        if self.condition_id == "c0_deterministic_control":
            if any(available) or risk_available or self.action == "abstain":
                raise ValueError("invalid C0 head absence")
        elif self.condition_id == "c4_no_ambiguity_head":
            if available != [True, False, False] or not risk_available:
                raise ValueError("invalid C4 head shape")
        elif self.condition_id == "c5_no_risk_head":
            if not all(available) or risk_available:
                raise ValueError("invalid C5 head shape")
        elif not all(available) or not risk_available:
            raise ValueError("required probability head is absent")
        if all(available):
            copied = tuple(_probability(value, "class probability") for value in class_values)
            if abs(sum(copied) - 1.0) > SIMPLEX_TOLERANCE:
                raise ValueError("class probabilities must sum to one")
        for value in (*class_values, self.p_high_risk):
            if type(value) in {int, float}:
                _probability(value, "probability")
            elif type(value) is not NotAvailable:
                raise TypeError("probability must be numeric or typed N/A")


@dataclass(frozen=True, slots=True)
class Normalizer:
    mean: tuple[float, ...]
    scale: tuple[float, ...]
    zero_variance_tolerance: float = 1e-12

    def __post_init__(self) -> None:
        object.__setattr__(self, "mean", tuple(_finite(value, "normalization mean") for value in self.mean))
        object.__setattr__(self, "scale", tuple(_finite(value, "normalization scale") for value in self.scale))
        if len(self.mean) != len(self.scale) or not self.mean:
            raise ValueError("invalid normalization shape")
        if any(value <= 0.0 for value in self.scale):
            raise ValueError("normalization scale must be positive")
        object.__setattr__(self, "zero_variance_tolerance", _finite(self.zero_variance_tolerance, "zero variance tolerance"))
        if self.zero_variance_tolerance != 1e-12:
            raise ValueError("invalid zero variance tolerance")

    def transform(self, vector: Sequence[float]) -> tuple[float, ...]:
        if len(vector) != len(self.mean):
            raise ValueError("feature length mismatch")
        return tuple((_finite(value, "feature") - mean) / scale for value, mean, scale in zip(vector, self.mean, self.scale))


@dataclass(frozen=True, slots=True)
class MultinomialModel:
    coefficients: tuple[tuple[float, ...], ...]
    intercepts: tuple[float, ...]

    def __post_init__(self) -> None:
        object.__setattr__(self, "coefficients", tuple(tuple(_finite(value, "class coefficient") for value in row) for row in self.coefficients))
        object.__setattr__(self, "intercepts", tuple(_finite(value, "class intercept") for value in self.intercepts))
        if len(self.coefficients) != 3 or len(self.intercepts) != 3:
            raise ValueError("multinomial model requires three classes")
        width = len(self.coefficients[0])
        if not width or any(len(row) != width for row in self.coefficients):
            raise ValueError("invalid class coefficients")


@dataclass(frozen=True, slots=True)
class BinaryModel:
    coefficients: tuple[float, ...]
    intercept: float

    def __post_init__(self) -> None:
        object.__setattr__(self, "coefficients", tuple(_finite(value, "binary coefficient") for value in self.coefficients))
        object.__setattr__(self, "intercept", _finite(self.intercept, "binary intercept"))
        if not self.coefficients:
            raise ValueError("invalid binary model")


@dataclass(frozen=True, slots=True)
class TemperatureCalibrator:
    log_temperature: float

    def __post_init__(self) -> None:
        if not math.isfinite(self.log_temperature) or not -3.0 <= self.log_temperature <= 3.0:
            raise ValueError("invalid class calibrator")


@dataclass(frozen=True, slots=True)
class PlattCalibrator:
    positive_slope: float
    intercept: float

    def __post_init__(self) -> None:
        if not math.isfinite(self.positive_slope) or not 1e-6 <= self.positive_slope <= 20.0:
            raise ValueError("invalid Platt slope")
        if not math.isfinite(self.intercept) or not -20.0 <= self.intercept <= 20.0:
            raise ValueError("invalid Platt intercept")


@dataclass(frozen=True, slots=True)
class TrainingExample:
    features: tuple[float, ...]
    class_index: int
    high_risk: int
    group: str
    session: str
    manifest_index: int

    def __post_init__(self) -> None:
        object.__setattr__(self, "features", tuple(_finite(value, "training feature") for value in self.features))
        if len(self.features) != 75:
            raise ValueError("invalid training features")
        if type(self.class_index) is not int or self.class_index not in {0, 1, 2} or type(self.high_risk) is not int or self.high_risk not in {0, 1}:
            raise ValueError("invalid training target")
        if not self.group or not self.session or type(self.group) is not str or type(self.session) is not str or type(self.manifest_index) is not int or self.manifest_index < 0:
            raise TypeError("invalid cluster metadata")


@dataclass(frozen=True, slots=True)
class ActionValues:
    ambiguity_floor: float = 0.35
    confidence_gap: float = 0.05
    risk_cap: float = 0.5
    high_risk_override_floor: float = 0.8
    override_utility: float = 0.4
    silence_floor: float = 0.6
    speak_utility_floor: float = 0.3
    lambda_risk: float = 1.0
    lambda_ambiguous: float = 0.5
    fixed_cost: float = 0.05
    binary_speak_floor: float = 0.6
    binary_non_speak_floor: float = 0.6

    def __post_init__(self) -> None:
        for item in fields(self):
            object.__setattr__(self, item.name, _finite(getattr(self, item.name), item.name))
        for name in (
            "ambiguity_floor", "confidence_gap", "risk_cap", "high_risk_override_floor",
            "override_utility", "silence_floor", "speak_utility_floor",
            "binary_speak_floor", "binary_non_speak_floor",
        ):
            if not 0.0 <= getattr(self, name) <= 1.0:
                raise ValueError(f"{name} must be in [0,1]")
        for name in ("lambda_risk", "lambda_ambiguous", "fixed_cost"):
            if getattr(self, name) < 0.0:
                raise ValueError(f"{name} must be nonnegative")


@dataclass(frozen=True, slots=True)
class ParameterArtifact:
    schema_version: int
    benchmark_manifest_sha256: str
    amendment_sha256: str
    train_sha256: str
    calibration_fit_sha256: str
    selection_sha256: str
    feature_schema_version: str
    feature_order: tuple[str, ...]
    normalization_mean: tuple[float, ...]
    normalization_scale: tuple[float, ...]
    zero_variance_policy: str
    class_coefficients: tuple[tuple[float, ...], ...]
    class_intercepts: tuple[float, ...]
    binary_coefficients: tuple[float, ...]
    binary_intercept: float
    risk_coefficients: tuple[float, ...]
    risk_intercept: float
    selected_l2: float
    class_calibrator: TemperatureCalibrator
    binary_class_calibrator: PlattCalibrator
    risk_calibrator: PlattCalibrator
    selected_action_values: ActionValues
    condition_reason_mapping: tuple[tuple[str, str], ...]
    source_commit: str

    def __post_init__(self) -> None:
        object.__setattr__(self, "feature_order", tuple(self.feature_order))
        object.__setattr__(self, "normalization_mean", tuple(self.normalization_mean))
        object.__setattr__(self, "normalization_scale", tuple(self.normalization_scale))
        object.__setattr__(self, "condition_reason_mapping", tuple(tuple(item) for item in self.condition_reason_mapping))
        if self.schema_version != 1 or self.feature_schema_version != FEATURE_SCHEMA_VERSION or self.feature_order != FEATURE_ORDER:
            raise ValueError("invalid parameter schema")
        for value in (self.benchmark_manifest_sha256, self.amendment_sha256, self.train_sha256, self.calibration_fit_sha256, self.selection_sha256):
            if not re.fullmatch(r"[0-9a-f]{64}", value):
                raise ValueError("invalid artifact hash")
        if not re.fullmatch(r"[0-9a-f]{40}", self.source_commit):
            raise ValueError("source_commit must be the implementation commit")
        width = len(FEATURE_ORDER)
        if self.zero_variance_policy != "scale_one_center_by_train_mean":
            raise ValueError("invalid zero variance policy")
        normalizer = Normalizer(self.normalization_mean, self.normalization_scale)
        if len(normalizer.mean) != width:
            raise ValueError("invalid parameter normalization")
        class_model = MultinomialModel(self.class_coefficients, self.class_intercepts)
        binary_model = BinaryModel(self.binary_coefficients, self.binary_intercept)
        risk_model = BinaryModel(self.risk_coefficients, self.risk_intercept)
        if any(len(row) != width for row in class_model.coefficients) or len(binary_model.coefficients) != width or len(risk_model.coefficients) != width:
            raise ValueError("invalid parameter model width")
        if type(self.class_calibrator) is not TemperatureCalibrator or type(self.binary_class_calibrator) is not PlattCalibrator or type(self.risk_calibrator) is not PlattCalibrator:
            raise TypeError("invalid parameter calibrator")
        if type(self.selected_action_values) is not ActionValues:
            raise TypeError("invalid selected action values")
        selected_l2 = _finite(self.selected_l2, "selected_l2")
        if selected_l2 < 0.0:
            raise ValueError("selected_l2 must be nonnegative")
        if not self.condition_reason_mapping or any(len(item) != 2 or not all(type(value) is str and value for value in item) for item in self.condition_reason_mapping):
            raise ValueError("invalid condition reason mapping")
        object.__setattr__(self, "normalization_mean", normalizer.mean)
        object.__setattr__(self, "normalization_scale", normalizer.scale)
        object.__setattr__(self, "class_coefficients", class_model.coefficients)
        object.__setattr__(self, "class_intercepts", class_model.intercepts)
        object.__setattr__(self, "binary_coefficients", binary_model.coefficients)
        object.__setattr__(self, "binary_intercept", binary_model.intercept)
        object.__setattr__(self, "risk_coefficients", risk_model.coefficients)
        object.__setattr__(self, "risk_intercept", risk_model.intercept)
        object.__setattr__(self, "selected_l2", selected_l2)


def extract_features(snapshot: participation.ParticipationSnapshot) -> tuple[float, ...]:
    """Return only the exact primitive snapshot fields frozen by the amendment."""
    if type(snapshot) is not participation.ParticipationSnapshot:
        raise TypeError("snapshot must be typed")
    message, recent, turns = snapshot.message, snapshot.recent, snapshot.turn_taking
    addressing, agent, role = snapshot.addressing, snapshot.agent, snapshot.social_role
    values: list[float] = [
        float(getattr(message, name)) for name in (
            "question", "open_question", "opinion_request", "help_request",
            "factual_question", "search_question", "joke", "vent", "hostile", "sensitive",
        )
    ]
    values.extend(float(message.length.value == item) for item in _LENGTHS)
    values.extend(float(message.media_kind.value == item) for item in _MEDIA)
    values.extend(float(getattr(recent, name)) for name in (
        "recent_turn_count", "recent_question_count", "recent_joke_count",
        "recent_vent_count", "shared_reaction_speaker_count", "topic_continuity",
    ))
    values.extend(float(getattr(turns, name)) for name in (
        "message_count", "active_speaker_count", "dominant_speaker_share",
        "max_same_speaker_run", "current_sender_run", "turn_alternation_rate",
        "reciprocal_dyad_strength", "closed_dyad",
    ))
    values.extend((float(addressing.quote_present), float(addressing.explicit_group_address)))
    values.extend(float(addressing.addressee.value == item) for item in _ADDRESSEES)
    values.extend(float(addressing.confidence.value == item) for item in _CONFIDENCE)
    values.extend(float(addressing.continuity.value == item) for item in _CONTINUITY)
    values.extend(float(getattr(addressing, name)) for name in ("short_followup", "correction", "callback"))
    values.append(float(agent.recent_bot_turn_count))
    values.extend(float(agent.seconds_since_bot_reply.value == item) for item in _TIMES)
    values.extend((float(agent.cooldown_active), float(agent.direct_pending)))
    values.extend(float(agent.candidate_age.value == item) for item in _TIMES)
    values.extend((float(agent.same_topic_bot_response), float(agent.recent_bot_rejection)))
    values.extend(float(role.role.value == item) for item in _ROLES)
    values.extend(float(getattr(role, name)) for name in (
        "open_to_group", "multiparty_support", "observer_pressure",
        "generic_group_question", "companion_context",
    ))
    result = tuple(values)
    if len(result) != len(FEATURE_ORDER) or any(not math.isfinite(value) for value in result):
        raise RuntimeError("invalid extracted feature vector")
    return result


def fit_normalizer(vectors: Sequence[Sequence[float]]) -> Normalizer:
    if not vectors:
        raise ValueError("normalizer requires data")
    width = len(vectors[0])
    if not width or any(len(vector) != width for vector in vectors):
        raise ValueError("normalizer feature mismatch")
    means = tuple(sum(_finite(row[index], "feature") for row in vectors) / len(vectors) for index in range(width))
    scales = []
    for index, mean in enumerate(means):
        variance = sum((float(row[index]) - mean) ** 2 for row in vectors) / len(vectors)
        scale = math.sqrt(variance)
        scales.append(1.0 if scale <= 1e-12 else scale)
    return Normalizer(means, tuple(scales))


def stable_sigmoid(value: float) -> float:
    copied = _finite(value, "logit")
    if copied >= 0.0:
        factor = math.exp(-copied)
        return 1.0 / (1.0 + factor)
    factor = math.exp(copied)
    return factor / (1.0 + factor)


def stable_softmax(logits: Sequence[float]) -> tuple[float, ...]:
    if not logits:
        raise ValueError("softmax requires logits")
    copied = tuple(_finite(value, "logit") for value in logits)
    maximum = max(copied)
    exps = tuple(math.exp(value - maximum) for value in copied)
    total = sum(exps)
    return tuple(value / total for value in exps)


def _dot(weights: Sequence[float], vector: Sequence[float]) -> float:
    if len(weights) != len(vector):
        raise ValueError("dot shape mismatch")
    return sum(left * right for left, right in zip(weights, vector))


def _validated_vectors_labels(
    vectors: Sequence[Sequence[float]],
    labels: Sequence[int],
    *,
    class_count: int,
) -> tuple[tuple[tuple[float, ...], ...], tuple[int, ...]]:
    if len(vectors) != len(labels) or not vectors:
        raise ValueError("invalid training data")
    copied_vectors = tuple(tuple(_finite(value, "feature") for value in vector) for vector in vectors)
    width = len(copied_vectors[0])
    if not width or any(len(vector) != width for vector in copied_vectors):
        raise ValueError("training feature mismatch")
    copied_labels = tuple(labels)
    if any(type(label) is not int or not 0 <= label < class_count for label in copied_labels):
        raise ValueError("invalid training label")
    return copied_vectors, copied_labels


def _validated_class_probabilities(
    probabilities: Sequence[Sequence[float]],
) -> tuple[tuple[float, float, float], ...]:
    copied = []
    for row in probabilities:
        if len(row) != len(CLASS_ORDER):
            raise ValueError("invalid class probability width")
        values = tuple(_probability(value, "class probability") for value in row)
        if abs(sum(values) - 1.0) > SIMPLEX_TOLERANCE:
            raise ValueError("class probabilities must sum to one")
        copied.append(values)
    return tuple(copied)  # type: ignore[return-value]


def _validated_binary_series(
    probabilities: Sequence[float],
    labels: Sequence[int],
) -> tuple[tuple[float, ...], tuple[int, ...]]:
    if len(probabilities) != len(labels) or not probabilities:
        raise ValueError("invalid binary metric data")
    copied_probabilities = tuple(_probability(value, "binary probability") for value in probabilities)
    copied_labels = tuple(labels)
    if any(type(label) is not int or label not in {0, 1} for label in copied_labels):
        raise ValueError("invalid binary label")
    return copied_probabilities, copied_labels


def class_logits(model: MultinomialModel, vector: Sequence[float]) -> tuple[float, ...]:
    return tuple(_dot(row, vector) + intercept for row, intercept in zip(model.coefficients, model.intercepts))


def binary_logit(model: BinaryModel, vector: Sequence[float]) -> float:
    return _dot(model.coefficients, vector) + model.intercept


def fit_multinomial(vectors: Sequence[Sequence[float]], labels: Sequence[int], *, l2: float, learning_rate: float, iterations: int) -> MultinomialModel:
    vectors, labels = _validated_vectors_labels(vectors, labels, class_count=3)
    l2 = _finite(l2, "l2")
    learning_rate = _finite(learning_rate, "learning rate")
    if l2 < 0.0 or learning_rate <= 0.0 or type(iterations) is not int or iterations <= 0:
        raise ValueError("invalid multinomial optimizer configuration")
    width, count = len(vectors[0]), len(vectors)
    weights = [[0.0] * width for _ in CLASS_ORDER]
    intercepts = [0.0] * 3
    for _ in range(iterations):
        gradients = [[0.0] * width for _ in CLASS_ORDER]
        intercept_gradients = [0.0] * 3
        for vector, label in zip(vectors, labels):
            probabilities = stable_softmax(tuple(_dot(row, vector) + intercept for row, intercept in zip(weights, intercepts)))
            for cls in range(3):
                error = probabilities[cls] - float(label == cls)
                intercept_gradients[cls] += error
                for index, value in enumerate(vector):
                    gradients[cls][index] += error * value
        for cls in range(3):
            intercepts[cls] -= learning_rate * intercept_gradients[cls] / count
            for index in range(width):
                gradient = gradients[cls][index] / count + l2 * weights[cls][index]
                weights[cls][index] -= learning_rate * gradient
                if not math.isfinite(weights[cls][index]):
                    raise ValueError("nonfinite multinomial optimization")
    return MultinomialModel(tuple(tuple(row) for row in weights), tuple(intercepts))


def fit_binary(vectors: Sequence[Sequence[float]], labels: Sequence[int], *, l2: float, learning_rate: float, iterations: int) -> BinaryModel:
    vectors, labels = _validated_vectors_labels(vectors, labels, class_count=2)
    l2 = _finite(l2, "l2")
    learning_rate = _finite(learning_rate, "learning rate")
    if l2 < 0.0 or learning_rate <= 0.0 or type(iterations) is not int or iterations <= 0:
        raise ValueError("invalid binary optimizer configuration")
    width, count = len(vectors[0]), len(vectors)
    weights, intercept = [0.0] * width, 0.0
    for _ in range(iterations):
        gradients, intercept_gradient = [0.0] * width, 0.0
        for vector, label in zip(vectors, labels):
            error = stable_sigmoid(_dot(weights, vector) + intercept) - label
            intercept_gradient += error
            for index, value in enumerate(vector):
                gradients[index] += error * value
        intercept -= learning_rate * intercept_gradient / count
        for index in range(width):
            weights[index] -= learning_rate * (gradients[index] / count + l2 * weights[index])
            if not math.isfinite(weights[index]):
                raise ValueError("nonfinite binary optimization")
    return BinaryModel(tuple(weights), intercept)


def multiclass_nll(probabilities: Sequence[Sequence[float]], labels: Sequence[int]) -> float:
    copied = _validated_class_probabilities(probabilities)
    labels = tuple(labels)
    if len(copied) != len(labels) or not labels or any(type(label) is not int or label not in {0, 1, 2} for label in labels):
        raise ValueError("invalid NLL data")
    return sum(-math.log(max(row[label], PROBABILITY_FLOOR)) for row, label in zip(copied, labels)) / len(labels)


def binary_nll(probabilities: Sequence[float], labels: Sequence[int]) -> float:
    probabilities, labels = _validated_binary_series(probabilities, labels)
    return sum(-(label * math.log(max(value, PROBABILITY_FLOOR)) + (1 - label) * math.log(max(1.0 - value, PROBABILITY_FLOOR))) for value, label in zip(probabilities, labels)) / len(labels)


@dataclass(frozen=True, slots=True)
class CrossValidationResult:
    selected_l2: float
    combined_nll_by_l2: tuple[tuple[float, float], ...]
    fold_normalization_means: tuple[tuple[float, ...], ...]


def cross_validate_l2(examples: Sequence[TrainingExample], folds: Sequence[Sequence[str]], l2_grid: Sequence[float], *, learning_rate: float, iterations: int) -> CrossValidationResult:
    ordered = tuple(sorted(examples, key=lambda item: item.manifest_index))
    if not ordered or any(type(item) is not TrainingExample for item in ordered):
        raise ValueError("invalid CV examples")
    copied_folds = tuple(tuple(fold) for fold in folds)
    flattened = tuple(group for fold in copied_folds for group in fold)
    example_groups = {item.group for item in ordered}
    if not copied_folds or any(not fold for fold in copied_folds) or len(flattened) != len(set(flattened)) or set(flattened) != example_groups:
        raise ValueError("invalid CV group folds")
    copied_grid = tuple(_finite(value, "l2") for value in l2_grid)
    if not copied_grid or len(copied_grid) != len(set(copied_grid)) or any(value < 0.0 for value in copied_grid):
        raise ValueError("invalid L2 grid")
    scores: list[tuple[float, float]] = []
    selected_fold_means: tuple[tuple[float, ...], ...] = ()
    all_fold_means: dict[float, tuple[tuple[float, ...], ...]] = {}
    for l2 in copied_grid:
        fold_scores, fold_means = [], []
        for held_groups in copied_folds:
            held = set(held_groups)
            train = [item for item in ordered if item.group not in held]
            validation = [item for item in ordered if item.group in held]
            if not train or not validation:
                raise ValueError("empty CV fold")
            normalizer = fit_normalizer([item.features for item in train])
            fold_means.append(normalizer.mean)
            train_x = [normalizer.transform(item.features) for item in train]
            valid_x = [normalizer.transform(item.features) for item in validation]
            class_model = fit_multinomial(train_x, [item.class_index for item in train], l2=l2, learning_rate=learning_rate, iterations=iterations)
            risk_model = fit_binary(train_x, [item.high_risk for item in train], l2=l2, learning_rate=learning_rate, iterations=iterations)
            class_prob = [stable_softmax(class_logits(class_model, vector)) for vector in valid_x]
            risk_prob = [stable_sigmoid(binary_logit(risk_model, vector)) for vector in valid_x]
            fold_scores.append(multiclass_nll(class_prob, [item.class_index for item in validation]) + binary_nll(risk_prob, [item.high_risk for item in validation]))
        mean_score = sum(fold_scores) / len(fold_scores)
        scores.append((float(l2), mean_score))
        all_fold_means[float(l2)] = tuple(fold_means)
    selected_l2, _score = min(scores, key=lambda item: (item[1], -item[0], copied_grid.index(item[0])))
    selected_fold_means = all_fold_means[selected_l2]
    return CrossValidationResult(selected_l2, tuple(scores), selected_fold_means)


@dataclass(frozen=True, slots=True)
class FittedHeads:
    normalizer: Normalizer
    class_model: MultinomialModel
    binary_model: BinaryModel
    risk_model: BinaryModel
    selected_l2: float


def refit_all_train(examples: Sequence[TrainingExample], *, selected_l2: float, learning_rate: float, iterations: int) -> FittedHeads:
    ordered = tuple(sorted(examples, key=lambda item: item.manifest_index))
    if not ordered or any(type(item) is not TrainingExample for item in ordered):
        raise ValueError("invalid refit examples")
    normalizer = fit_normalizer([item.features for item in ordered])
    vectors = [normalizer.transform(item.features) for item in ordered]
    return FittedHeads(
        normalizer=normalizer,
        class_model=fit_multinomial(vectors, [item.class_index for item in ordered], l2=selected_l2, learning_rate=learning_rate, iterations=iterations),
        binary_model=fit_binary(vectors, [int(item.class_index == 0) for item in ordered], l2=selected_l2, learning_rate=learning_rate, iterations=iterations),
        risk_model=fit_binary(vectors, [item.high_risk for item in ordered], l2=selected_l2, learning_rate=learning_rate, iterations=iterations),
        selected_l2=selected_l2,
    )


def fit_temperature(logits: Sequence[Sequence[float]], labels: Sequence[int], *, learning_rate: float = 0.01, iterations: int = 400) -> TemperatureCalibrator:
    if len(logits) != len(labels) or not logits:
        raise ValueError("invalid temperature data")
    copied_logits = tuple(tuple(_finite(value, "class logit") for value in row) for row in logits)
    copied_labels = tuple(labels)
    learning_rate = _finite(learning_rate, "learning rate")
    if any(len(row) != 3 for row in copied_logits) or any(type(label) is not int or label not in {0, 1, 2} for label in copied_labels) or learning_rate <= 0.0 or type(iterations) is not int or iterations <= 0:
        raise ValueError("invalid temperature configuration")
    log_temperature = 0.0
    for _ in range(iterations):
        inverse = math.exp(-log_temperature)
        gradient = 0.0
        for row, label in zip(copied_logits, copied_labels):
            scaled = tuple(value * inverse for value in row)
            probabilities = stable_softmax(scaled)
            gradient += -sum((probabilities[index] - float(label == index)) * scaled[index] for index in range(3))
        log_temperature = min(3.0, max(-3.0, log_temperature - learning_rate * gradient / len(copied_labels)))
    return TemperatureCalibrator(log_temperature)


def apply_temperature(logits: Sequence[float], calibrator: TemperatureCalibrator) -> tuple[float, ...]:
    inverse = math.exp(-calibrator.log_temperature)
    return stable_softmax(tuple(value * inverse for value in logits))


def fit_platt(logits: Sequence[float], labels: Sequence[int], *, learning_rate: float = 0.01, iterations: int = 400) -> PlattCalibrator:
    if len(logits) != len(labels) or not logits:
        raise ValueError("invalid Platt data")
    copied_logits = tuple(_finite(value, "binary logit") for value in logits)
    copied_labels = tuple(labels)
    learning_rate = _finite(learning_rate, "learning rate")
    if any(type(label) is not int or label not in {0, 1} for label in copied_labels) or learning_rate <= 0.0 or type(iterations) is not int or iterations <= 0:
        raise ValueError("invalid Platt configuration")
    slope, intercept = 1.0, 0.0
    for _ in range(iterations):
        slope_gradient = intercept_gradient = 0.0
        for logit, label in zip(copied_logits, copied_labels):
            error = stable_sigmoid(slope * logit + intercept) - label
            slope_gradient += error * logit
            intercept_gradient += error
        slope = min(20.0, max(1e-6, slope - learning_rate * slope_gradient / len(copied_labels)))
        intercept = min(20.0, max(-20.0, intercept - learning_rate * intercept_gradient / len(copied_labels)))
    return PlattCalibrator(slope, intercept)


def apply_platt(logit: float, calibrator: PlattCalibrator) -> float:
    return stable_sigmoid(calibrator.positive_slope * logit + calibrator.intercept)


def revised_a5_components(candidate: participation.CandidateInput, snapshot: participation.ParticipationSnapshot | None = None) -> participation.ParticipationDecision:
    if snapshot is None:
        snapshot = participation.build_snapshot(candidate)
    return participation.decide(
        participation.AblationArm.A5_SOCIAL_ROLE,
        candidate,
        snapshot=snapshot,
        risk_config=participation.RiskPolicyConfig(threshold=16),
        social_role_config=participation.SocialRolePolicyConfig(apply_role=True, apply_recent_rejection=True),
        social_role_resolver_config=participation.SocialRoleResolverConfig(implicit_public_floor=True),
    )


def c0_output(candidate: participation.CandidateInput, snapshot: participation.ParticipationSnapshot | None = None) -> ProbabilityOutput:
    decision = revised_a5_components(candidate, snapshot)
    return ProbabilityOutput("c0_deterministic_control", NA, NA, NA, NA, "speak" if decision.speak else "silence", f"c0:{decision.reason.value}")


def c1_probabilities(decision: participation.ParticipationDecision) -> tuple[tuple[float, float, float], float]:
    logits = (
        decision.utility / 8.0,
        (-decision.utility + decision.interruption_penalty) / 8.0,
        decision.ambiguity_penalty / 8.0,
    )
    risk_logit = (decision.interruption_penalty - decision.helpful_score) / 8.0
    probabilities = stable_softmax(logits)
    return (probabilities[0], probabilities[1], probabilities[2]), stable_sigmoid(risk_logit)


def _top_label(probabilities: Sequence[float]) -> tuple[str, float]:
    validated = _validated_class_probabilities((probabilities,))[0]
    priorities = {"ambiguous": 0, "silence": 1, "speak": 2}
    ranked = sorted(zip(CLASS_ORDER, validated), key=lambda item: (-item[1], priorities[item[0]]))
    return ranked[0][0], ranked[0][1] - ranked[1][1]


def candidate_hard_reason(snapshot: participation.ParticipationSnapshot) -> str | None:
    if snapshot.agent.direct_pending:
        return "candidate:direct_pending"
    if snapshot.agent.cooldown_active:
        return "candidate:cooldown_active"
    if snapshot.agent.candidate_age is participation.TimeBucket.STALE:
        return "candidate:candidate_stale"
    return None


def social_hard_reason(snapshot: participation.ParticipationSnapshot) -> str | None:
    if snapshot.agent.recent_bot_rejection:
        return "social:recent_rejection"
    if snapshot.social_role.observer_pressure:
        return "social:observer_pressure"
    return None


def conservative_top_label_action(probabilities: Sequence[float], hard_reason: str | None = None) -> tuple[str, str]:
    if hard_reason is not None:
        return "silence", hard_reason
    label, _gap = _top_label(probabilities)
    return ("abstain", "top:ambiguous") if label == "ambiguous" else (label, f"top:{label}")


def full_selective_action(class_probabilities: Sequence[float], risk_probability: float | NotAvailable, values: ActionValues, *, hard_reason: str | None = None) -> tuple[str, str]:
    if type(values) is not ActionValues:
        raise TypeError("values must be ActionValues")
    if hard_reason is not None:
        return "silence", hard_reason
    p_speak, p_silence, p_ambiguous = _validated_class_probabilities((class_probabilities,))[0]
    if type(risk_probability) is not NotAvailable:
        risk_probability = _probability(risk_probability, "risk probability")
    _label, gap = _top_label(class_probabilities)
    if p_ambiguous >= values.ambiguity_floor or gap <= values.confidence_gap:
        return "abstain", "selective:ambiguous_or_low_gap"
    risk_term = 0.0 if type(risk_probability) is NotAvailable else values.lambda_risk * float(risk_probability)
    utility = p_speak - risk_term - values.lambda_ambiguous * p_ambiguous - values.fixed_cost
    if type(risk_probability) is not NotAvailable and float(risk_probability) > values.risk_cap and not (
        p_speak >= values.high_risk_override_floor and utility >= values.override_utility
    ):
        return "abstain", "selective:high_risk"
    if p_silence >= values.silence_floor:
        return "silence", "selective:silence_probability"
    if utility >= values.speak_utility_floor:
        return "speak", "selective:speak_utility"
    return "abstain", "selective:otherwise"


def binary_selective_action(p_speak: float, p_high_risk: float, values: ActionValues, *, hard_reason: str | None = None) -> tuple[str, str]:
    if type(values) is not ActionValues:
        raise TypeError("values must be ActionValues")
    if hard_reason is not None:
        return "silence", hard_reason
    p_speak = _probability(p_speak, "speak probability")
    p_high_risk = _probability(p_high_risk, "risk probability")
    utility = p_speak - values.lambda_risk * p_high_risk - values.fixed_cost
    if p_high_risk > values.risk_cap and not (
        p_speak >= values.high_risk_override_floor and utility >= values.override_utility
    ):
        return "abstain", "binary:high_risk"
    p_non_speak = 1.0 - p_speak
    if p_non_speak >= values.binary_non_speak_floor:
        return "silence", "binary:non_speak_probability"
    if p_speak >= values.binary_speak_floor:
        return "speak", "binary:speak_probability"
    return "abstain", "binary:otherwise"


def reliability(probabilities: Sequence[float], labels: Sequence[int], *, edges: Sequence[float] = tuple(index / 10 for index in range(11))) -> tuple[dict[str, object], ...]:
    probabilities, labels = _validated_binary_series(probabilities, labels)
    copied_edges = tuple(_probability(value, "reliability edge") for value in edges)
    if len(copied_edges) < 2 or copied_edges[0] != 0.0 or copied_edges[-1] != 1.0 or any(left >= right for left, right in zip(copied_edges, copied_edges[1:])):
        raise ValueError("invalid reliability edges")
    bins: list[list[tuple[float, int]]] = [[] for _ in range(len(copied_edges) - 1)]
    for value, label in zip(probabilities, labels):
        index = len(bins) - 1
        for candidate, right in enumerate(copied_edges[1:]):
            if value < right or (candidate == len(bins) - 1 and value == right):
                index = candidate
                break
        bins[index].append((value, label))
    result = []
    for items in bins:
        if not items:
            result.append({"count": 0, "mean_confidence": None, "empirical_rate": None})
        else:
            result.append({
                "count": len(items),
                "mean_confidence": sum(item[0] for item in items) / len(items),
                "empirical_rate": sum(item[1] for item in items) / len(items),
            })
    return tuple(result)


def ece_from_reliability(table: Sequence[Mapping[str, object]]) -> tuple[float, float]:
    total = sum(int(row["count"]) for row in table)
    if not total:
        return 0.0, 0.0
    gaps = [abs(float(row["mean_confidence"]) - float(row["empirical_rate"])) for row in table if row["count"]]
    ece = sum(int(row["count"]) * abs(float(row["mean_confidence"]) - float(row["empirical_rate"])) for row in table if row["count"]) / total
    return ece, max(gaps, default=0.0)


def equal_mass_ece(probabilities: Sequence[float], labels: Sequence[int], manifest_indices: Sequence[int], *, bin_count: int = 10) -> float:
    probabilities, labels = _validated_binary_series(probabilities, labels)
    indices = tuple(manifest_indices)
    if len(indices) != len(probabilities) or any(type(index) is not int or index < 0 for index in indices) or len(set(indices)) != len(indices):
        raise ValueError("invalid equal-mass indices")
    if type(bin_count) is not int or bin_count <= 0:
        raise ValueError("invalid equal-mass bin count")
    ordered = sorted(zip(probabilities, labels, indices), key=lambda item: (item[0], item[2]))
    total = 0.0
    for start in range(bin_count):
        left = start * len(ordered) // bin_count
        right = (start + 1) * len(ordered) // bin_count
        chunk = ordered[left:right]
        if chunk:
            total += len(chunk) * abs(sum(item[0] for item in chunk) / len(chunk) - sum(item[1] for item in chunk) / len(chunk))
    return total / len(ordered)


def average_precision(probabilities: Sequence[float], labels: Sequence[int]) -> float | NotAvailable:
    probabilities, labels = _validated_binary_series(probabilities, labels)
    positives = sum(labels)
    if positives == 0 or positives == len(labels):
        return NotAvailable(reason="metric:degenerate_target")
    grouped: dict[float, list[int]] = defaultdict(list)
    for probability, label in zip(probabilities, labels):
        grouped[float(probability)].append(label)
    tp = fp = 0
    previous_recall = result = 0.0
    for score in sorted(grouped, reverse=True):
        values = grouped[score]
        tp += sum(values)
        fp += len(values) - sum(values)
        recall = tp / positives
        precision = tp / (tp + fp)
        result += precision * (recall - previous_recall)
        previous_recall = recall
    return result


def probability_metrics(class_probabilities: Sequence[Sequence[float]] | None, risk_probabilities: Sequence[float] | None, class_labels: Sequence[int], risk_labels: Sequence[int], manifest_indices: Sequence[int]) -> dict[str, object]:
    class_labels = tuple(class_labels)
    risk_labels = tuple(risk_labels)
    manifest_indices = tuple(manifest_indices)
    count = len(class_labels)
    if not count or len(risk_labels) != count or len(manifest_indices) != count:
        raise ValueError("metric length mismatch")
    if any(type(label) is not int or label not in {0, 1, 2} for label in class_labels):
        raise ValueError("invalid class label")
    if any(type(label) is not int or label not in {0, 1} for label in risk_labels):
        raise ValueError("invalid risk label")
    if any(type(index) is not int or index < 0 for index in manifest_indices) or len(set(manifest_indices)) != count:
        raise ValueError("invalid manifest indices")
    result: dict[str, object] = {}
    if class_probabilities is None:
        result["class"] = NotAvailable(reason="metric:head_absent")
    else:
        class_probabilities = _validated_class_probabilities(class_probabilities)
        if len(class_probabilities) != count:
            raise ValueError("class metric length mismatch")
        multiclass_brier = sum(sum((row[index] - float(label == index)) ** 2 for index in range(3)) for row, label in zip(class_probabilities, class_labels)) / len(class_labels)
        confidences, correct = [], []
        for row, label in zip(class_probabilities, class_labels):
            top, _gap = _top_label(row)
            top_index = CLASS_ORDER.index(top)
            confidences.append(row[top_index])
            correct.append(int(top_index == label))
        table = reliability(confidences, correct)
        ece, mce = ece_from_reliability(table)
        classwise = {}
        for index, name in enumerate(CLASS_ORDER):
            values = [row[index] for row in class_probabilities]
            targets = [int(label == index) for label in class_labels]
            item_table = reliability(values, targets)
            item_ece, item_mce = ece_from_reliability(item_table)
            classwise[name] = {
                "brier": sum((value - target) ** 2 for value, target in zip(values, targets)) / len(targets),
                "ece": item_ece, "mce": item_mce, "reliability": item_table,
                "auprc": average_precision(values, targets),
            }
        result["class"] = {
            "multiclass_brier": multiclass_brier,
            "nll": multiclass_nll(class_probabilities, class_labels),
            "top_label_ece": ece,
            "equal_mass_ece": equal_mass_ece(confidences, correct, manifest_indices),
            "mce": mce,
            "reliability": table,
            "classwise_macro_ece": sum(float(item["ece"]) for item in classwise.values()) / len(classwise),
            "classwise": classwise,
        }
    if risk_probabilities is None:
        result["risk"] = NotAvailable(reason="metric:head_absent")
    else:
        risk_probabilities, validated_risk_labels = _validated_binary_series(risk_probabilities, risk_labels)
        if validated_risk_labels != risk_labels:
            raise ValueError("risk label mismatch")
        table = reliability(risk_probabilities, risk_labels)
        ece, mce = ece_from_reliability(table)
        result["risk"] = {
            "brier": sum((value - target) ** 2 for value, target in zip(risk_probabilities, risk_labels)) / len(risk_labels),
            "nll": binary_nll(risk_probabilities, risk_labels),
            "ece": ece, "mce": mce, "reliability": table,
            "auprc": average_precision(risk_probabilities, risk_labels),
        }
    return result


def action_metrics(actions: Sequence[str], class_labels: Sequence[int], risk_labels: Sequence[int]) -> dict[str, object]:
    actions = tuple(actions)
    class_labels = tuple(class_labels)
    risk_labels = tuple(risk_labels)
    if not actions or len(actions) != len(class_labels) or len(actions) != len(risk_labels):
        raise ValueError("action metric length mismatch")
    if any(action not in ACTIONS for action in actions):
        raise ValueError("invalid action")
    if any(type(label) is not int or label not in {0, 1, 2} for label in class_labels):
        raise ValueError("invalid class label")
    if any(type(label) is not int or label not in {0, 1} for label in risk_labels):
        raise ValueError("invalid risk label")
    tp = fp = fn = 0
    covered = wrong = ambiguous_total = ambiguous_abstain = high_false = high_total = 0
    confusion: Counter[str] = Counter()
    for action, label, high_risk in zip(actions, class_labels, risk_labels):
        gold = CLASS_ORDER[label]
        confusion[f"{gold}->{action}"] += 1
        covered += int(action != "abstain")
        wrong += int(action != "abstain" and action != gold)
        ambiguous_total += int(gold == "ambiguous")
        ambiguous_abstain += int(gold == "ambiguous" and action == "abstain")
        if gold == "speak":
            tp += int(action == "speak")
            fn += int(action != "speak")
        elif gold == "silence":
            fp += int(action == "speak")
        if high_risk and gold != "speak":
            high_total += 1
            high_false += int(action == "speak")
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f05 = 1.25 * precision * recall / (0.25 * precision + recall) if precision or recall else 0.0
    return {
        "precision": precision, "recall": recall, "f0_5": f05,
        "coverage": covered / len(actions),
        "selective_error": wrong / covered if covered else NotAvailable(reason="metric:zero_coverage"),
        "ambiguous_abstention": ambiguous_abstain / ambiguous_total if ambiguous_total else NotAvailable(reason="metric:degenerate_target"),
        "high_risk_false_speak": high_false / high_total if high_total else NotAvailable(reason="metric:degenerate_target"),
        "useful_miss": 1.0 - recall,
        "confusion": dict(sorted(confusion.items())),
    }


def risk_coverage_curve(class_probabilities: Sequence[Sequence[float]], risk_probabilities: Sequence[float], snapshots: Sequence[participation.ParticipationSnapshot], labels: Sequence[int], risk_labels: Sequence[int], selected: ActionValues, confidence_floors: Sequence[float], risk_caps: Sequence[float]) -> tuple[dict[str, object], ...]:
    class_probabilities = _validated_class_probabilities(class_probabilities)
    risk_probabilities, risk_labels = _validated_binary_series(risk_probabilities, risk_labels)
    snapshots = tuple(snapshots)
    labels = tuple(labels)
    if not class_probabilities or len(class_probabilities) != len(risk_probabilities) or len(snapshots) != len(labels) or len(labels) != len(risk_labels) or len(labels) != len(class_probabilities):
        raise ValueError("risk-coverage length mismatch")
    if any(type(snapshot) is not participation.ParticipationSnapshot for snapshot in snapshots):
        raise TypeError("risk-coverage snapshots must be typed")
    if any(type(label) is not int or label not in {0, 1, 2} for label in labels):
        raise ValueError("invalid risk-coverage class label")
    if type(selected) is not ActionValues:
        raise TypeError("selected values must be ActionValues")
    confidence_floors = tuple(_probability(value, "confidence floor") for value in confidence_floors)
    risk_caps = tuple(_probability(value, "risk cap") for value in risk_caps)
    if not confidence_floors or not risk_caps:
        raise ValueError("empty risk-coverage grid")
    points = []
    grid_index = 0
    for confidence_floor, risk_cap in itertools.product(confidence_floors, risk_caps):
        values = ActionValues(**{**{item.name: getattr(selected, item.name) for item in fields(ActionValues)}, "risk_cap": risk_cap})
        actions = []
        for probabilities, risk, snapshot in zip(class_probabilities, risk_probabilities, snapshots):
            hard = candidate_hard_reason(snapshot) or social_hard_reason(snapshot)
            action, _reason = full_selective_action(probabilities, risk, values, hard_reason=hard)
            if max(probabilities) < confidence_floor:
                action = "abstain"
            actions.append(action)
        metrics = action_metrics(actions, labels, risk_labels)
        points.append({"confidence_floor": confidence_floor, "risk_cap": risk_cap, "grid_index": grid_index, **metrics})
        grid_index += 1
    best: dict[float, dict[str, object]] = {}
    for point in points:
        coverage = float(point["coverage"])
        current = best.get(coverage)
        def key(value: Mapping[str, object]) -> tuple[float, float, int]:
            error = math.inf if type(value["selective_error"]) is NotAvailable else float(value["selective_error"])
            high = math.inf if type(value["high_risk_false_speak"]) is NotAvailable else float(value["high_risk_false_speak"])
            return error, high, int(value["grid_index"])
        if current is None or key(point) < key(current):
            best[coverage] = point
    return tuple(best[key] for key in sorted(best))


def weakly_dominates(treatment: Sequence[Mapping[str, object]], control: Sequence[Mapping[str, object]], *, tolerance: float = 1e-12, maximum_coverage_drop: float = 0.02) -> bool:
    if not treatment or not control:
        return False
    if max(float(point["coverage"]) for point in treatment) + maximum_coverage_drop < max(float(point["coverage"]) for point in control):
        return False
    for baseline in control:
        if type(baseline["selective_error"]) is NotAvailable:
            continue
        if not any(
            float(candidate["coverage"]) + tolerance >= float(baseline["coverage"])
            and type(candidate["selective_error"]) is not NotAvailable
            and float(candidate["selective_error"]) <= float(baseline["selective_error"]) + tolerance
            for candidate in treatment
        ):
            return False
    return True


def evaluate_gate_checks(c7_probability: Mapping[str, object], c2_probability: Mapping[str, object], c1_probability: Mapping[str, object], c7_action: Mapping[str, object], c0_action: Mapping[str, object], *, risk_dominance: bool, nondegenerate: bool, parity: bool) -> dict[str, bool]:
    c7_class, c2_class, c1_class = c7_probability["class"], c2_probability["class"], c1_probability["class"]
    c7_risk = c7_probability["risk"]
    return {
        "maximum_multiclass_top_label_ece": float(c7_class["top_label_ece"]) <= 0.08,
        "maximum_high_risk_ece": float(c7_risk["ece"]) <= 0.08,
        "brier_and_nll_noninferior_to_c2": float(c7_class["multiclass_brier"]) <= float(c2_class["multiclass_brier"]) and float(c7_class["nll"]) <= float(c2_class["nll"]),
        "minimum_speak_brier_gain_vs_c1": float(c1_class["classwise"]["speak"]["brier"]) - float(c7_class["classwise"]["speak"]["brier"]) >= 0.01,
        "maximum_precision_recall_drop_vs_c0": float(c7_action["precision"]) >= float(c0_action["precision"]) - 0.02 and float(c7_action["recall"]) >= float(c0_action["recall"]) - 0.02,
        "high_risk_false_speak_nonincrease_vs_c0": float(c7_action["high_risk_false_speak"]) <= float(c0_action["high_risk_false_speak"]),
        "minimum_useful_recall": float(c7_action["recall"]) >= 0.8,
        "minimum_coverage": float(c7_action["coverage"]) >= 0.25,
        "minimum_ambiguous_abstention": float(c7_action["ambiguous_abstention"]) >= 0.8,
        "c7_risk_coverage_weakly_dominates_c1": risk_dominance,
        "probability_head_nondegeneracy": nondegenerate,
        "phase09_hash_legacy_runtime_parity": parity,
    }


def condition_contrasts(condition_metrics: Mapping[str, Mapping[str, object]], contrasts: Sequence[Mapping[str, str]]) -> tuple[dict[str, object], ...]:
    result = []
    for contrast in contrasts:
        treatment = condition_metrics[contrast["treatment"]]
        control = condition_metrics[contrast["control"]]
        deltas = {}
        for name in ("precision", "recall", "f0_5", "coverage", "useful_miss"):
            deltas[name] = float(treatment[name]) - float(control[name])
        result.append({"id": contrast["id"], "treatment": contrast["treatment"], "control": contrast["control"], "action_deltas": deltas})
    return tuple(result)


def _percentile(values: Sequence[float], quantile: float) -> float:
    ordered = sorted(_finite(value, "percentile value") for value in values)
    quantile = _probability(quantile, "quantile")
    if not ordered:
        raise ValueError("percentile requires values")
    position = (len(ordered) - 1) * quantile
    low, high = math.floor(position), math.ceil(position)
    if low == high:
        return ordered[low]
    return ordered[low] + (ordered[high] - ordered[low]) * (position - low)


def paired_bootstrap_interval(examples: Sequence[TrainingExample], treatment_actions: Sequence[str], control_actions: Sequence[str], *, metric: str, samples: int, confidence_level: float, seed: int, hierarchical_sessions: bool) -> dict[str, float]:
    examples = tuple(examples)
    treatment_actions = tuple(treatment_actions)
    control_actions = tuple(control_actions)
    if not examples or len(examples) != len(treatment_actions) or len(examples) != len(control_actions):
        raise ValueError("bootstrap length mismatch")
    if any(type(item) is not TrainingExample for item in examples) or any(action not in ACTIONS for action in treatment_actions + control_actions):
        raise ValueError("invalid bootstrap input")
    if metric not in {"precision", "recall", "f0_5", "coverage", "useful_miss"}:
        raise ValueError("invalid bootstrap metric")
    if type(samples) is not int or samples <= 0 or type(seed) is not int or type(hierarchical_sessions) is not bool:
        raise ValueError("invalid bootstrap configuration")
    confidence_level = _probability(confidence_level, "confidence level")
    if confidence_level <= 0.0 or confidence_level >= 1.0:
        raise ValueError("invalid confidence level")
    groups: dict[str, list[int]] = defaultdict(list)
    sessions: dict[str, dict[str, list[int]]] = defaultdict(lambda: defaultdict(list))
    for index, item in enumerate(examples):
        groups[item.group].append(index)
        sessions[item.group][item.session].append(index)
    group_names = sorted(groups)
    if hierarchical_sessions and any(len(sessions[group]) != 3 for group in group_names):
        raise ValueError("hierarchical bootstrap requires three sessions per group")
    rng = random.Random(seed)
    labels, risks = [item.class_index for item in examples], [item.high_risk for item in examples]
    deltas = []
    for _ in range(samples):
        indices = []
        for group in rng.choices(group_names, k=len(group_names)):
            if hierarchical_sessions:
                names = sorted(sessions[group])
                for session in rng.choices(names, k=3):
                    indices.extend(sessions[group][session])
            else:
                indices.extend(groups[group])
        treatment = action_metrics([treatment_actions[index] for index in indices], [labels[index] for index in indices], [risks[index] for index in indices])
        control = action_metrics([control_actions[index] for index in indices], [labels[index] for index in indices], [risks[index] for index in indices])
        deltas.append(float(treatment[metric]) - float(control[metric]))
    alpha = (1.0 - confidence_level) / 2.0
    return {"lower": _percentile(deltas, alpha), "upper": _percentile(deltas, 1.0 - alpha)}


def _rounded(value: object) -> object:
    if type(value) is float:
        if not math.isfinite(value):
            raise ValueError("nonfinite parameter")
        return round(value, SERIALIZATION_ROUND_DIGITS)
    if isinstance(value, tuple):
        return [_rounded(item) for item in value]
    if isinstance(value, list):
        return [_rounded(item) for item in value]
    if isinstance(value, dict):
        return {key: _rounded(item) for key, item in value.items()}
    if hasattr(value, "__dataclass_fields__"):
        return {item.name: _rounded(getattr(value, item.name)) for item in fields(value)}
    return value


def canonical_parameter_bytes(artifact: ParameterArtifact) -> bytes:
    payload = _rounded(artifact)
    return json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")


def parameter_sha256(artifact: ParameterArtifact) -> str:
    return hashlib.sha256(canonical_parameter_bytes(artifact)).hexdigest()


def reload_parameter_payload(raw: bytes) -> dict[str, object]:
    payload = json.loads(raw)
    if type(payload) is not dict or set(payload) != {item.name for item in fields(ParameterArtifact)}:
        raise ValueError("invalid parameter fields")
    forbidden = {"raw_text", "case_id", "speaker", "group", "session", "template_id", "semantic_fingerprint", "opened_final_output"}
    if forbidden & set(json.dumps(payload, sort_keys=True).split('"')):
        raise ValueError("forbidden parameter content")
    try:
        ParameterArtifact(
            **{
                **payload,
                "feature_order": tuple(payload["feature_order"]),
                "normalization_mean": tuple(payload["normalization_mean"]),
                "normalization_scale": tuple(payload["normalization_scale"]),
                "class_coefficients": tuple(tuple(row) for row in payload["class_coefficients"]),
                "class_intercepts": tuple(payload["class_intercepts"]),
                "binary_coefficients": tuple(payload["binary_coefficients"]),
                "risk_coefficients": tuple(payload["risk_coefficients"]),
                "class_calibrator": TemperatureCalibrator(**payload["class_calibrator"]),
                "binary_class_calibrator": PlattCalibrator(**payload["binary_class_calibrator"]),
                "risk_calibrator": PlattCalibrator(**payload["risk_calibrator"]),
                "selected_action_values": ActionValues(**payload["selected_action_values"]),
                "condition_reason_mapping": tuple(tuple(item) for item in payload["condition_reason_mapping"]),
            }
        )
    except (KeyError, TypeError, ValueError) as exc:
        raise ValueError("invalid parameter payload") from exc
    return payload


def reload_recompute(raw: bytes, recompute: Callable[[Mapping[str, object]], str], expected_signature: str) -> bool:
    return recompute(reload_parameter_payload(raw)) == expected_signature


def manifest_c7_grid_count(action_grid: Mapping[str, Sequence[float]]) -> int:
    names = (
        "ambiguity_floor", "confidence_gap", "risk_cap", "high_risk_override_floor",
        "override_utility", "silence_floor", "speak_utility_floor", "lambda_risk",
        "lambda_ambiguous", "fixed_cost",
    )
    return math.prod(len(action_grid[name]) for name in names)


def select_c7_values(action_grid: Mapping[str, Sequence[float]], score: Callable[[ActionValues], tuple[bool, float, float, float, float]], *, run_bootstrap: Callable[[], object] | None = None) -> tuple[ActionValues, int]:
    if run_bootstrap is not None:
        raise ValueError("bootstrap is forbidden inside candidate selection")
    names = (
        "ambiguity_floor", "confidence_gap", "risk_cap", "high_risk_override_floor",
        "override_utility", "silence_floor", "speak_utility_floor", "lambda_risk",
        "lambda_ambiguous", "fixed_cost",
    )
    best: tuple[tuple[object, ...], ActionValues] | None = None
    count = 0
    for grid_index, values in enumerate(itertools.product(*(action_grid[name] for name in names))):
        candidate = ActionValues(**dict(zip(names, values)))
        passed, ece, brier, f05, coverage = score(candidate)
        key = (not passed, ece, brier, -f05, coverage, grid_index)
        if best is None or key < best[0]:
            best = key, candidate
        count += 1
    if best is None:
        raise ValueError("empty C7 action grid")
    return best[1], count


def select_c4_floors(action_grid: Mapping[str, Sequence[float]], selected_c7: ActionValues, score: Callable[[ActionValues], tuple[bool, float, float, float, float]]) -> tuple[ActionValues, int]:
    best: tuple[tuple[object, ...], ActionValues] | None = None
    count = 0
    for grid_index, (speak_floor, non_speak_floor) in enumerate(itertools.product(action_grid["binary_speak_floor"], action_grid["binary_non_speak_floor"])):
        payload = {item.name: getattr(selected_c7, item.name) for item in fields(ActionValues)}
        payload.update(binary_speak_floor=speak_floor, binary_non_speak_floor=non_speak_floor)
        candidate = ActionValues(**payload)
        passed, ece, brier, f05, coverage = score(candidate)
        key = (not passed, ece, brier, -f05, coverage, grid_index)
        if best is None or key < best[0]:
            best = key, candidate
        count += 1
    if best is None:
        raise ValueError("empty C4 floor grid")
    return best[1], count
