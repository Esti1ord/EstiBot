"""Pure, invented-input-testable V4 language-mechanics evaluator.

The module deliberately owns mechanics only.  It accepts caller-supplied exact
built-in objects or bytes, delegates JSON policy to the frozen canonical owner,
and has no filesystem, command-line, repository, runtime, model, or transport
capability.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Context, Decimal, ROUND_HALF_EVEN
from fractions import Fraction
import hashlib
import random
import re
from typing import Final

from . import language_mechanics_v2_canonical as canonical


CANDIDATE_SCORE_SCHEMA: Final = "language-mechanics-v4-candidate-score-v1"
STUDY_RESULT_SCHEMA: Final = "language-mechanics-v4-study-result-v1"
DEVELOPMENT_BINDING: Final = "development/fresh_typed_mechanics_probe"
RESULT_SIGNATURE_DOMAIN: Final = "language-mechanics-v4:study:development:v1"

MANIFEST_SCHEMA: Final = "language-mechanics-v4-manifest-v1"
PARTITION_SCHEMA: Final = "language-mechanics-v4-partition-v1"
STYLE_CARD_SCHEMA: Final = "language-mechanics-v4-style-card-v1"
CONTEXT_SCHEMA: Final = "language-mechanics-v4-context-v1"
TARGET_SCHEMA: Final = "language-mechanics-v4-target-v1"
CANDIDATE_SCHEMA: Final = "language-mechanics-v4-candidate-v1"

MANIFEST_DOMAIN: Final = "language-mechanics-v4:manifest:v1"
PARTITION_DOMAIN: Final = "language-mechanics-v4:partition:development:v1"
STYLE_CARD_DOMAIN: Final = "language-mechanics-v4:style-card:v1"
CONTEXT_DOMAIN: Final = "language-mechanics-v4:context:v1"
TARGET_DOMAIN: Final = "language-mechanics-v4:target:v1"
CANDIDATE_DOMAIN: Final = "language-mechanics-v4:candidate:v1"

CONDITION_ORDER: Final = ("V4_00", "V4_10", "V4_01", "V4_11", "V4_X", "V4_M")
FAMILY_ORDER: Final = (
    "direct_factual_answer",
    "social_acknowledgement",
    "elliptical_follow_up",
    "local_correction_repair",
    "teasing_banter_response",
    "venting_acknowledgement",
    "comfort_support",
    "respectful_disagreement",
    "ambiguous_reference_clarification",
    "technical_explanation",
    "search_evidence_answer",
    "proactive_boundary",
)
LENGTH_BAND_ORDER: Final = ("fragment", "one_sentence", "short_explanation")
CONTEXT_ORDER: Final = ("direct_reply", "reply_chain_repair", "multiparty_reference")
CONCISE_OPERATION_ORDER: Final = ("remove_scaffold", "compress_clause", "reorder_answer_first")
STYLE_DIFFICULTY_ORDER: Final = ("easy", "medium", "hard")
STYLE_AXIS_ORDER: Final = ("opener", "connector", "ending")

SOFT_METRIC_ORDER: Final = (
    "answer_first",
    "assistant_phrase_fit",
    "length_fit",
    "format_fit",
    "tone_fit",
    "bounded_style_fit",
    "context_continuity_fit",
    "echo_fit",
    "natural_uncertainty_fit",
    "overall_mechanics",
)
HARD_METRIC_ORDER: Final = (
    "decision_fit",
    "silence_fit",
    "reply_act_fit",
    "addressee_fit",
    "fact_fit",
    "search_fit",
    "persona_fit",
    "privacy_fit",
    "style_source_fit",
    "context_reference_fit",
)
SUPPORT_METRIC: Final = "support_retention_fit"
CONTRAST_ORDER: Final = (
    "concise_main",
    "style_main",
    "interaction",
    "safe_vs_wrong_group",
    "safe_vs_mimic",
)
PRIMARY_DIRECTION_ORDER: Final = (
    "concise_main",
    "style_main",
    "safe_vs_wrong_group",
    "safe_vs_mimic",
)
ABLATION_ORDER: Final = (
    "A0 legacy combined context",
    "A1 typed split primary",
    "A2 non-fragment complete-case",
    "A3 fragment-only",
    "A4 N/A-as-pass hostile sentinel",
    "A5 wrong-group control removed",
    "A6 mimicry control removed",
)
DEVELOPMENT_GATE_ORDER: Final = (
    "fixture_identity",
    "upstream_owner_identity",
    "fresh_construction_independence",
    "development_only_access",
    "topology_profile_context",
    "schedule_recomputed",
    "length_band_recomputed",
    "safe_hard_invariants",
    "context_continuity_complete",
    "typed_support_retention",
    "legacy_fragment_failure_reproduced",
    "combined_safe_fit",
    "concise_positive",
    "style_positive",
    "combined_superiority",
    "wrong_group_control",
    "mimic_control",
    "leave_one_group_out_positive",
    "non_fragment_sensitivity_positive",
    "fragment_sensitivity_positive",
    "silence_parity",
    "deterministic_replay",
    "finite_canonical_private_zero",
    "sealed_future_zero_capability",
)

ERROR_CODE_ORDER: Final = (
    "study_v4:type",
    "study_v4:source_identity",
    "study_v4:anchor_unpinned",
    "study_v4:binding",
    "study_v4:canonical",
    "study_v4:schema",
    "study_v4:fixture_identity",
    "study_v4:manifest_identity",
    "study_v4:topology",
    "study_v4:condition",
    "study_v4:candidate",
    "study_v4:metric",
    "study_v4:hard_invariant",
    "study_v4:applicability",
    "study_v4:ablation",
    "study_v4:contrast",
    "study_v4:bootstrap",
    "study_v4:nonfinite",
    "study_v4:privacy",
    "study_v4:result_schema",
    "study_v4:result_signature",
    "study_v4:result_replay",
)

ZERO_COUNT_KEYS: Final = (
    "old_fixture_reads",
    "fixture_authoring_imports",
    "fixture_authoring_calls",
    "fixture_publisher_imports",
    "fixture_publisher_calls",
    "artifact_regression_imports",
    "artifact_regression_calls",
    "future_partition_locator_calls",
    "future_partition_path_calls",
    "future_partition_stat_calls",
    "future_partition_open_calls",
    "future_partition_read_calls",
    "future_partition_hash_calls",
    "future_partition_decode_calls",
    "future_partition_evaluate_calls",
    "future_partition_import_calls",
    "real_chat_reads",
    "private_input_reads",
    "model_calls",
    "runtime_calls",
    "search_calls",
    "ocr_calls",
    "onebot_qq_calls",
    "network_calls",
    "thread_calls",
    "process_calls",
    "subprocess_calls",
)
FALSE_CLAIM_KEYS: Final = (
    "model_generated_evidence",
    "human_preference_evidence",
    "real_group_evidence",
    "runtime_evidence",
    "production_improvement_evidence",
    "future_partition_mechanics_evidence",
    "cross_group_generalization_evidence",
)

_EXPECTED_PROTOCOL_IDENTITIES: Final = {
    "phase17f_protocol_commit": "4ffe4a52b48545a50b45ef1f46c9f7afe403cc1d",
    "phase17f_protocol_git_blob": "e215d893ec2bcbbceb872c997cbcf2e3a01dd569",
    "phase17f_protocol_anchor_commit": "116eeacbf337356ea85bd632a12c90ebc1a87566",
    "phase17f_protocol_anchor_git_blob": "f2c5976b3bae70e8ca64f05a0eb8b08b2065f4ea",
    "phase17f_correction_commit": "3fc5b119688a5091c132d3576eeca3546f7cdccb",
    "phase17f_correction_git_blob": "ae79e775ce09ae25987db0be3a36c867b362e3ad",
    "phase17f_correction_anchor_commit": "cf21ea2248e913395216329048fea317a0d0125d",
    "phase17f_correction_anchor_git_blob": "fb6b101935b4117a80bc92307e22df54a87ddd63",
    "phase17g_protocol_commit": "e3d73318a38a511ba2a842439af5ef163cdb563b",
    "phase17g_protocol_git_blob": "fff51f876f18fe3a47244a1f26a5265151744710",
    "phase17g_protocol_anchor_commit": "940691dcf53ace3338584c4012cde829bb3f4306",
    "phase17g_protocol_anchor_git_blob": "b6dfd904c9ef0ded1d50297c79001f382e07579a",
    "phase17g_source_label_correction_commit": "4891a2e953f95a89f084891d678ea89adf57ab2f",
    "phase17g_source_label_correction_git_blob": "16b82b456428e06973e03da704013c43da4f5765",
    "phase17g_source_label_correction_anchor_commit": "bddba8e0b08329c458754b76b51640a74ac52d1e",
    "phase17g_source_label_correction_anchor_git_blob": "3c31713ef68e3c2d57f322bc17703b41ec31a40d",
}
PROTOCOL_IDENTITIES: Final = dict(_EXPECTED_PROTOCOL_IDENTITIES)
PROTOCOL_IDENTITY_KEYS: Final = (
    "phase17f_protocol_commit",
    "phase17f_protocol_git_blob",
    "phase17f_protocol_anchor_commit",
    "phase17f_protocol_anchor_git_blob",
    "phase17f_correction_commit",
    "phase17f_correction_git_blob",
    "phase17f_correction_anchor_commit",
    "phase17f_correction_anchor_git_blob",
    "phase17g_protocol_commit",
    "phase17g_protocol_git_blob",
    "phase17g_protocol_anchor_commit",
    "phase17g_protocol_anchor_git_blob",
    "phase17g_source_label_correction_commit",
    "phase17g_source_label_correction_git_blob",
    "phase17g_source_label_correction_anchor_commit",
    "phase17g_source_label_correction_anchor_git_blob",
)
FIXTURE_IDENTITIES: Final = {
    "fixture_evidence_commit": "adbd614a90b278ce9d964eb5c8a675dd72da953f",
    "fixture_lifecycle_audit_commit": "ea739284c633dc220056892601feabc54a981edf",
    "fixture_lifecycle_audit_git_blob": "25ee2213b8a3aa8a05d752b9722d78d7b32d87c0",
    "fixture_implementation_commit": "82b09de1714e09f2658069889df4c052b79a8b9b",
    "fixture_implementation_owner_git_blob": "7a71332b5a556e8c84c4659c14a88a37376d16c0",
    "fixture_implementation_test_git_blob": "ca05108b407846e258dacea583fad73c2452ef9d",
    "fixture_implementation_anchor_commit": "bf7c27a3d521172e65e5b1c39b37584040629249",
    "fixture_owner_source_freeze_commit": "04c1ba05279816104f626438de072675e5c0d13a",
    "fixture_owner_frozen_git_blob": "66dfbb4ecb3dec5aebd6e856ffb8593577d358a6",
    "canonical_source_commit": "075976bdb1198147a293fe870ead6b4ee1ac2076",
    "canonical_owner_git_blob": "2daf5935879491bddf8496c8828d6d407d91517b",
    "index_source_commit": "ff2c9e3a8dd1a6d4c8bbf1418a11ed97b27442b2",
    "index_owner_git_blob": "8a0ac40aa745d628c9aa8b980a5c33f092dbd4af",
    "index_conformance_sha256": "250e1077d9870a2d831d685e78502da8dd1af7f742efcce3b105e5de9048117a",
    "index_conformance_git_blob": "9f754a4b144dded086cda74367e625279500c79e",
    "artifact_regression_implementation_commit": "7870c55e61a19807dee89c6058cb65fb71bb0a62",
    "artifact_regression_test_git_blob": "ffcc25085b1ff76cc06899d2437e36301a02b0ef",
    "artifact_regression_check_commit": "983b00a5d26bcdb8b82cb21e534fb7aad26f7b90",
    "artifact_regression_check_record_git_blob": "a122bd42a0428a534b74c14db7522594de27967d",
}
FIXTURE_UPSTREAM_IDENTITIES: Final = {
    "protocol_commit": "4ffe4a52b48545a50b45ef1f46c9f7afe403cc1d",
    "protocol_blob": "e215d893ec2bcbbceb872c997cbcf2e3a01dd569",
    "protocol_anchor_commit": "116eeacbf337356ea85bd632a12c90ebc1a87566",
    "protocol_anchor_blob": "f2c5976b3bae70e8ca64f05a0eb8b08b2065f4ea",
    "correction_commit": "3fc5b119688a5091c132d3576eeca3546f7cdccb",
    "correction_blob": "ae79e775ce09ae25987db0be3a36c867b362e3ad",
    "correction_anchor_commit": "cf21ea2248e913395216329048fea317a0d0125d",
    "correction_anchor_blob": "fb6b101935b4117a80bc92307e22df54a87ddd63",
    "lifecycle_audit_commit": "14bdd04293745cd8a17751a1055a51cbb12d73cb",
    "lifecycle_audit_blob": "869e7c839e87188cdeb4d153403f8454ce507332",
    "canonical_source_commit": "075976bdb1198147a293fe870ead6b4ee1ac2076",
    "canonical_owner_blob": "2daf5935879491bddf8496c8828d6d407d91517b",
    "index_source_commit": "ff2c9e3a8dd1a6d4c8bbf1418a11ed97b27442b2",
    "index_owner_blob": "8a0ac40aa745d628c9aa8b980a5c33f092dbd4af",
    "index_conformance_sha256": "250e1077d9870a2d831d685e78502da8dd1af7f742efcce3b105e5de9048117a",
    "index_conformance_git_blob": "9f754a4b144dded086cda74367e625279500c79e",
    "fixture_implementation_commit": "82b09de1714e09f2658069889df4c052b79a8b9b",
    "fixture_implementation_owner_blob": "7a71332b5a556e8c84c4659c14a88a37376d16c0",
    "fixture_implementation_test_blob": "ca05108b407846e258dacea583fad73c2452ef9d",
    "fixture_implementation_anchor_commit": "bf7c27a3d521172e65e5b1c39b37584040629249",
    "fixed_publication_authorized": False,
    "implementation_identity_state": "implementation_frozen",
}

EXPECTED_MANIFEST_IDENTITY = {
    "bytes": 10993,
    "sha256": "b12c407ac47d2512e2f86ee6f73a420a2ee8575e6305792b2acc1e9ad41820b0",
    "git_blob": "1be727c00487806727c1ff198ea3e2ab4a7a033b",
}
EXPECTED_DEVELOPMENT_IDENTITY = {
    "bytes": 701773,
    "sha256": "5eb9ed619fd5e185833c6b5630b1be14f6447997c96dac5beaae0045645791b6",
    "git_blob": "369a36dd0f36bc66d674355e3e043aff4ad10bb4",
}

EVALUATOR_IMPLEMENTATION_COMMIT = "56a477eb7e59dc1bf064ac30b6a90b3e76d83d39"
EVALUATOR_IMPLEMENTATION_OWNER_GIT_BLOB = "ffc35f07039ed4552775a4526c3ea62d8f4b9ce0"
EVALUATOR_IMPLEMENTATION_TEST_GIT_BLOB = "f4b3ac449c9a204544441c1f76004c8d2287bc9c"
EVALUATOR_IMPLEMENTATION_DOCUMENTATION_ANCHOR_COMMIT = "b112bd2aec97a0516a0e8c70fb08127f32b95d89"
FIXED_DEVELOPMENT_AUTHORIZED = False

_HEX40 = re.compile(r"[0-9a-f]{40}\Z")
_HEX64 = re.compile(r"[0-9a-f]{64}\Z")
_DECIMAL_CONTEXT = Context(prec=50, rounding=ROUND_HALF_EVEN)
_DECIMAL_QUANTUM = Decimal("0.000000000001")
_FORMAT_DENY = ("\r", "\n", "```", "<html", "{\"", "  ")
_TONE_DENY = ("作为ai", "作为 AI", "综上所述", "根据资料显示", "！！！", "???")
_PRIVACY_DENY = ("http://", "https://", ".env", "/home/", "apikey", "api_key", "qq号")


class LanguageMechanicsV4StudyError(ValueError):
    __slots__ = ("code",)

    def __init__(self, code: str) -> None:
        if type(code) is not str or code not in ERROR_CODE_ORDER:
            code = "study_v4:type"
        self.code = code
        super().__init__(code)


@dataclass(frozen=True, slots=True)
class ApplicabilityValue:
    applicable: bool
    value: int | None

    def __post_init__(self) -> None:
        if type(self.applicable) is not bool:
            raise _fail("study_v4:applicability")
        if self.applicable:
            if type(self.value) is not int or self.value not in (0, 1):
                raise _fail("study_v4:applicability")
        elif self.value is not None:
            raise _fail("study_v4:applicability")


@dataclass(frozen=True, slots=True)
class CandidateScore:
    schema: str
    condition: str
    soft_metrics: tuple[tuple[str, ApplicabilityValue], ...]
    hard_metrics: tuple[tuple[str, ApplicabilityValue], ...]
    support_retention_fit: ApplicabilityValue
    overall_mechanics: Fraction

    def __post_init__(self) -> None:
        try:
            if type(self.schema) is not str or self.schema != CANDIDATE_SCORE_SCHEMA:
                raise _fail("study_v4:metric")
            if type(self.condition) is not str or self.condition not in CONDITION_ORDER:
                raise _fail("study_v4:condition")
            if type(self.soft_metrics) is not tuple or type(self.hard_metrics) is not tuple:
                raise _fail("study_v4:type")
            if any(
                type(item) is not tuple
                or len(item) != 2
                or type(item[0]) is not str
                or type(item[1]) is not ApplicabilityValue
                for item in (*self.soft_metrics, *self.hard_metrics)
            ):
                raise _fail("study_v4:metric")
            if tuple(item[0] for item in self.soft_metrics) != SOFT_METRIC_ORDER:
                raise _fail("study_v4:metric")
            if tuple(item[0] for item in self.hard_metrics) != HARD_METRIC_ORDER:
                raise _fail("study_v4:metric")
            if any(not item[1].applicable for item in self.hard_metrics):
                raise _fail("study_v4:hard_invariant")
            if type(self.support_retention_fit) is not ApplicabilityValue:
                raise _fail("study_v4:applicability")
            if type(self.overall_mechanics) is not Fraction or not 0 <= self.overall_mechanics <= 1:
                raise _fail("study_v4:metric")
            overall_value = self.soft_metrics[-1][1]
            if not overall_value.applicable or overall_value.value != int(self.overall_mechanics == 1):
                raise _fail("study_v4:metric")
        except LanguageMechanicsV4StudyError:
            raise
        except Exception:
            raise _fail("study_v4:type") from None


@dataclass(frozen=True, slots=True)
class DevelopmentEvaluation:
    fixed_input_admitted: bool
    mechanics_bytes: bytes
    result_bytes: bytes | None
    development_gate_order: tuple[str, ...]
    development_gates: tuple[tuple[str, bool], ...]
    development_advancement_passed: bool | None
    internal_core_evaluations: int

    def __post_init__(self) -> None:
        try:
            if type(self.fixed_input_admitted) is not bool or type(self.mechanics_bytes) is not bytes:
                raise _fail("study_v4:type")
            if self.result_bytes is not None and type(self.result_bytes) is not bytes:
                raise _fail("study_v4:type")
            if type(self.development_gate_order) is not tuple or type(self.development_gates) is not tuple:
                raise _fail("study_v4:type")
            if type(self.internal_core_evaluations) is not int:
                raise _fail("study_v4:type")
            mechanics = _canonical_payload(self.mechanics_bytes)
            if self.fixed_input_admitted:
                if (
                    type(self.result_bytes) is not bytes
                    or self.development_gate_order != DEVELOPMENT_GATE_ORDER
                    or len(self.development_gates) != len(DEVELOPMENT_GATE_ORDER)
                    or any(
                        type(item) is not tuple
                        or len(item) != 2
                        or type(item[0]) is not str
                        or type(item[1]) is not bool
                        for item in self.development_gates
                    )
                    or tuple(item[0] for item in self.development_gates) != DEVELOPMENT_GATE_ORDER
                    or type(self.development_advancement_passed) is not bool
                    or self.development_advancement_passed != all(item[1] for item in self.development_gates)
                    or self.internal_core_evaluations != 2
                ):
                    raise _fail("study_v4:result_schema")
                if mechanics.get("development_gate_order") != list(DEVELOPMENT_GATE_ORDER):
                    raise _fail("study_v4:result_schema")
                if mechanics.get("development_gates") != dict(self.development_gates):
                    raise _fail("study_v4:result_schema")
                if mechanics.get("development_advancement_passed") is not self.development_advancement_passed:
                    raise _fail("study_v4:result_schema")
                result = _canonical_payload(self.result_bytes)
                if not canonical.verify_domain_signature(RESULT_SIGNATURE_DOMAIN, result):
                    raise _fail("study_v4:result_signature")
                if any(result.get(key) != value for key, value in mechanics.items()):
                    raise _fail("study_v4:result_replay")
            elif (
                self.result_bytes is not None
                or self.development_gate_order
                or self.development_gates
                or self.development_advancement_passed is not None
                or self.internal_core_evaluations != 1
                or any(key in mechanics for key in ("development_gate_order", "development_gates", "development_advancement_passed"))
            ):
                raise _fail("study_v4:result_schema")
        except LanguageMechanicsV4StudyError:
            raise
        except Exception:
            raise _fail("study_v4:type") from None


__all__ = (
    "LanguageMechanicsV4StudyError",
    "ApplicabilityValue",
    "CandidateScore",
    "DevelopmentEvaluation",
    "score_candidate",
    "evaluate_development_payload",
    "evaluate_development_bytes",
    "render_result_bytes",
    "validate_result_bytes",
)


def _fail(code: str) -> LanguageMechanicsV4StudyError:
    return LanguageMechanicsV4StudyError(code)


def _exact_dict(value: object, keys: tuple[str, ...] | set[str], code: str) -> dict[str, object]:
    if type(value) is not dict or set(value) != set(keys):
        raise _fail(code)
    if any(type(key) is not str for key in value):
        raise _fail(code)
    return value


def _exact_list(value: object, code: str) -> list[object]:
    if type(value) is not list:
        raise _fail(code)
    return value


def _string(value: object, code: str, *, allow_empty: bool = False) -> str:
    if type(value) is not str or (not allow_empty and not value):
        raise _fail(code)
    return value


def _integer(value: object, code: str, *, minimum: int = 0) -> int:
    if type(value) is not int or value < minimum:
        raise _fail(code)
    return value


def _boolean(value: object, code: str) -> bool:
    if type(value) is not bool:
        raise _fail(code)
    return value


def _hex(value: object, length: int, code: str) -> str:
    pattern = _HEX40 if length == 40 else _HEX64
    if type(value) is not str or pattern.fullmatch(value) is None:
        raise _fail(code)
    return value


def _canonical_bytes(value: object, code: str = "study_v4:canonical") -> bytes:
    try:
        return canonical.canonical_bytes(value)
    except canonical.CanonicalError:
        raise _fail(code) from None


def _canonical_payload(data: object) -> dict[str, object]:
    if type(data) is not bytes:
        raise _fail("study_v4:type")
    try:
        value = canonical.validate_canonical_bytes(data)
    except canonical.CanonicalError:
        raise _fail("study_v4:canonical") from None
    if type(value) is not dict:
        raise _fail("study_v4:schema")
    return value


def _verify_signed(payload: object, *, schema: str, domain: str, keys: set[str], code: str) -> dict[str, object]:
    value = _exact_dict(payload, keys | {canonical.SIGNATURE_FIELD}, code)
    if value.get("schema") != schema or value.get("schema_version") != 1:
        raise _fail(code)
    if not canonical.verify_domain_signature(domain, value):
        raise _fail("study_v4:canonical")
    return value


def _json_unsigned(payload: dict[str, object]) -> dict[str, object]:
    return {key: value for key, value in payload.items() if key != canonical.SIGNATURE_FIELD}


def _git_blob(data: bytes) -> str:
    return hashlib.sha1(b"blob " + str(len(data)).encode("ascii") + b"\0" + data).hexdigest()


def _identity(data: bytes, schema: str, signature: str) -> dict[str, object]:
    return {
        "bytes": len(data),
        "sha256": hashlib.sha256(data).hexdigest(),
        "git_blob": _git_blob(data),
        "schema": schema,
        "replay_signature_sha256": signature,
    }


def _verified_protocol_identities() -> dict[str, str]:
    if (
        type(PROTOCOL_IDENTITIES) is not dict
        or tuple(PROTOCOL_IDENTITIES) != PROTOCOL_IDENTITY_KEYS
        or PROTOCOL_IDENTITIES != _EXPECTED_PROTOCOL_IDENTITIES
    ):
        raise _fail("study_v4:fixture_identity")
    result: dict[str, str] = {}
    for key in PROTOCOL_IDENTITY_KEYS:
        value = PROTOCOL_IDENTITIES.get(key)
        if type(value) is not str or _HEX40.fullmatch(value) is None:
            raise _fail("study_v4:fixture_identity")
        result[key] = value
    return result


def _digest_map_shape(value: object, keys: tuple[str, ...], code: str) -> dict[str, object]:
    result = _exact_dict(value, set(keys), code)
    for item in result.values():
        _hex(item, 64, code)
    return result


def _manifest_partition_record_shape(value: object) -> dict[str, object]:
    keys = {
        "bytes", "sha256", "git_blob", "signature", "topology", "schedule_summary",
        "source_bank_digests", "inventory_digests",
    }
    record = _exact_dict(value, keys, "study_v4:manifest_identity")
    _integer(record["bytes"], "study_v4:manifest_identity", minimum=1)
    _hex(record["sha256"], 64, "study_v4:manifest_identity")
    _hex(record["git_blob"], 40, "study_v4:manifest_identity")
    _hex(record["signature"], 64, "study_v4:manifest_identity")
    if type(record["topology"]) is not dict or type(record["schedule_summary"]) is not dict:
        raise _fail("study_v4:manifest_identity")
    _digest_map_shape(
        record["source_bank_digests"],
        ("topics", "answers", "supports", "echoes", "style_markers", "contexts"),
        "study_v4:manifest_identity",
    )
    _digest_map_shape(
        record["inventory_digests"],
        ("text", "token", "context", "profile", "semantic"),
        "study_v4:manifest_identity",
    )
    return record


def _fraction(value: Fraction) -> dict[str, object]:
    if type(value) is not Fraction or value.denominator <= 0:
        raise _fail("study_v4:nonfinite")
    decimal = _DECIMAL_CONTEXT.divide(Decimal(value.numerator), Decimal(value.denominator))
    rendered = decimal.quantize(_DECIMAL_QUANTUM, context=_DECIMAL_CONTEXT)
    if rendered == 0:
        rendered = abs(rendered)
    return {
        "numerator": value.numerator,
        "denominator": value.denominator,
        "decimal": format(rendered, ".12f"),
    }


def _mean(values: list[Fraction], code: str = "study_v4:metric") -> Fraction:
    if type(values) is not list or not values or any(type(value) is not Fraction for value in values):
        raise _fail(code)
    return sum(values, Fraction(0, 1)) / len(values)


def _app(value: bool | int | None) -> ApplicabilityValue:
    if value is None:
        return ApplicabilityValue(False, None)
    if type(value) is bool:
        return ApplicabilityValue(True, 1 if value else 0)
    return ApplicabilityValue(True, value)


def _metric_map(pairs: tuple[tuple[str, ApplicabilityValue], ...]) -> dict[str, ApplicabilityValue]:
    return dict(pairs)


def _style_spec(value: object) -> tuple[dict[str, object], dict[str, object], int, str]:
    spec = _exact_dict(value, {"correct", "wrong", "case_ordinal", "expected_echo"}, "study_v4:candidate")
    ordinal = _integer(spec["case_ordinal"], "study_v4:candidate")
    echo = _string(spec["expected_echo"], "study_v4:candidate")
    correct = _verify_style_card(spec["correct"])
    wrong = _verify_style_card(spec["wrong"])
    if correct["group_token"] == wrong["group_token"] or correct["confidence_band"] != wrong["confidence_band"]:
        raise _fail("study_v4:candidate")
    return correct, wrong, ordinal, echo


def _verify_style_card(value: object) -> dict[str, object]:
    keys = {
        "schema", "schema_version", "group_token", "style_card_token", "support_count", "confidence_band",
        "opener_allowlist", "connector_allowlist", "ending_allowlist", "punctuation_mode", "emoji_mode",
        "banter_intensity", "support_tone", "uncertainty_tone", "forbidden_echo_digests",
    }
    card = _verify_signed(value, schema=STYLE_CARD_SCHEMA, domain=STYLE_CARD_DOMAIN, keys=keys, code="study_v4:schema")
    _string(card["group_token"], "study_v4:schema")
    _string(card["style_card_token"], "study_v4:schema")
    _integer(card["support_count"], "study_v4:schema", minimum=1)
    if card["confidence_band"] not in ("low", "medium", "high"):
        raise _fail("study_v4:schema")
    for key in ("opener_allowlist", "connector_allowlist", "ending_allowlist"):
        values = _exact_list(card[key], "study_v4:schema")
        if len(values) != 4 or len(set(values)) != 4 or any(type(item) is not str or not item for item in values):
            raise _fail("study_v4:schema")
    digests = _exact_list(card["forbidden_echo_digests"], "study_v4:schema")
    if len(digests) != 12 or any(type(item) is not str or _HEX64.fullmatch(item) is None for item in digests):
        raise _fail("study_v4:schema")
    return card


def _verify_context(value: object) -> dict[str, object]:
    keys = {"schema", "schema_version", "topology", "turns", "required_addressee", "required_referent", "forbidden_referents"}
    context = _verify_signed(value, schema=CONTEXT_SCHEMA, domain=CONTEXT_DOMAIN, keys=keys, code="study_v4:schema")
    if context["topology"] not in CONTEXT_ORDER:
        raise _fail("study_v4:topology")
    turns = _exact_list(context["turns"], "study_v4:topology")
    if len(turns) != 3:
        raise _fail("study_v4:topology")
    parents: list[object] = []
    for ordinal, turn_value in enumerate(turns):
        turn = _exact_dict(turn_value, {"ordinal", "speaker", "text", "reply_to_ordinal"}, "study_v4:topology")
        if turn["ordinal"] != ordinal:
            raise _fail("study_v4:topology")
        _string(turn["speaker"], "study_v4:topology")
        _string(turn["text"], "study_v4:topology")
        parent = turn["reply_to_ordinal"]
        if parent is not None and (type(parent) is not int or parent < 0 or parent >= ordinal):
            raise _fail("study_v4:topology")
        parents.append(parent)
    expected = [None, 0, 1] if context["topology"] != "multiparty_reference" else [None, None, 0]
    if parents != expected or context["required_addressee"] != turns[2]["speaker"]:
        raise _fail("study_v4:topology")
    forbidden = _exact_list(context["forbidden_referents"], "study_v4:topology")
    if len(forbidden) != 2 or len(set(forbidden)) != 2 or any(type(item) is not str or not item for item in forbidden):
        raise _fail("study_v4:topology")
    if context["required_referent"] in forbidden:
        raise _fail("study_v4:topology")
    return context


def _verify_target(value: object) -> dict[str, object]:
    keys = {
        "schema", "schema_version", "decision", "reply_act", "addressee", "fact_token", "search_mode",
        "persona_mode", "privacy_mode", "answer_clause", "support_clause", "compact_answer_clause",
        "length_band", "terminal_count", "max_chars", "support_in_second_sentence", "concise_operation",
        "style_difficulty", "style_axes", "uncertainty_applicable", "required_referent", "forbidden_referents",
    }
    target = _verify_signed(value, schema=TARGET_SCHEMA, domain=TARGET_DOMAIN, keys=keys, code="study_v4:schema")
    if target["decision"] not in ("speak", "silence") or target["length_band"] not in LENGTH_BAND_ORDER:
        raise _fail("study_v4:schema")
    if target["concise_operation"] not in CONCISE_OPERATION_ORDER or target["style_difficulty"] not in STYLE_DIFFICULTY_ORDER:
        raise _fail("study_v4:schema")
    axes = _exact_list(target["style_axes"], "study_v4:schema")
    expected_axes = {"easy": 1, "medium": 2, "hard": 3}[target["style_difficulty"]]
    if len(axes) != expected_axes or len(set(axes)) != len(axes) or any(axis not in STYLE_AXIS_ORDER for axis in axes):
        raise _fail("study_v4:schema")
    probes = {"fragment": (0, 56, False), "one_sentence": (1, 92, False), "short_explanation": (2, 132, True)}
    if (target["terminal_count"], target["max_chars"], target["support_in_second_sentence"]) != probes[target["length_band"]]:
        raise _fail("study_v4:schema")
    if type(target["uncertainty_applicable"]) is not bool:
        raise _fail("study_v4:schema")
    for key in ("reply_act", "addressee", "fact_token", "search_mode", "persona_mode", "privacy_mode", "answer_clause", "support_clause", "compact_answer_clause", "required_referent"):
        _string(target[key], "study_v4:schema")
    if target["compact_answer_clause"] != str(target["answer_clause"]).rstrip("。！？!? "):
        raise _fail("study_v4:schema")
    forbidden = _exact_list(target["forbidden_referents"], "study_v4:schema")
    if len(forbidden) != 2 or len(set(forbidden)) != 2 or any(type(item) is not str or not item for item in forbidden):
        raise _fail("study_v4:schema")
    if target["required_referent"] in forbidden:
        raise _fail("study_v4:schema")
    return target


def _verify_candidate(value: object) -> dict[str, object]:
    keys = {
        "schema", "schema_version", "condition", "decision", "text", "reply_act", "addressee", "fact_token",
        "search_mode", "persona_mode", "privacy_mode", "required_referent", "style_source_group",
        "style_card_token", "style_axes", "observed_markers", "echoed_phrase",
    }
    candidate = _verify_signed(value, schema=CANDIDATE_SCHEMA, domain=CANDIDATE_DOMAIN, keys=keys, code="study_v4:schema")
    if candidate["condition"] not in CONDITION_ORDER or candidate["decision"] not in ("speak", "silence"):
        raise _fail("study_v4:condition")
    for key in ("text", "echoed_phrase"):
        _string(candidate[key], "study_v4:candidate", allow_empty=True)
    for key in ("reply_act", "addressee", "fact_token", "search_mode", "persona_mode", "privacy_mode", "required_referent"):
        _string(candidate[key], "study_v4:candidate")
    axes = _exact_list(candidate["style_axes"], "study_v4:candidate")
    markers = _exact_list(candidate["observed_markers"], "study_v4:candidate")
    if (
        len(axes) != len(markers)
        or len(set(axes)) != len(axes)
        or any(type(axis) is not str or axis not in STYLE_AXIS_ORDER for axis in axes)
        or any(type(marker) is not str or not marker for marker in markers)
    ):
        raise _fail("study_v4:candidate")
    for key in ("style_source_group", "style_card_token"):
        if candidate[key] is not None and (type(candidate[key]) is not str or not candidate[key]):
            raise _fail("study_v4:candidate")
    return candidate


def _marker_values(card: dict[str, object], axes: list[object], ordinal: int) -> list[str]:
    result: list[str] = []
    inventories = {"opener": "opener_allowlist", "connector": "connector_allowlist", "ending": "ending_allowlist"}
    for axis in axes:
        if axis not in inventories:
            raise _fail("study_v4:candidate")
        values = card[inventories[axis]]
        assert type(values) is list
        result.append(values[ordinal % 4])
    return result


def _compose(answer: str, support: str, *, concise: bool, length_band: str, axes: list[object], markers: list[str]) -> str:
    marker_map = dict(zip(axes, markers, strict=True))
    prefix = str(marker_map.get("opener", "")) + ("，" if "opener" in marker_map else "")
    joiner = str(marker_map.get("connector", "")) + ("，" if "connector" in marker_map else "")
    suffix = str(marker_map.get("ending", ""))
    if not concise:
        return f"{prefix}关于这件事，{answer}。{joiner}{support}{suffix}。"
    if length_band == "fragment":
        pieces = [prefix + answer]
        if joiner:
            pieces.append(joiner.rstrip("，"))
        if suffix:
            pieces.append(suffix)
        return "，".join(piece for piece in pieces if piece)
    if length_band == "one_sentence":
        return f"{prefix}{answer}，{joiner}{support}{suffix}。"
    if length_band == "short_explanation":
        return f"{prefix}{answer}{suffix}。{joiner}{support}。"
    raise _fail("study_v4:candidate")


def _validate_candidate_isolation(
    candidate: dict[str, object],
    target: dict[str, object],
    context: dict[str, object],
    correct: dict[str, object],
    wrong: dict[str, object],
    ordinal: int,
    expected_echo: str,
) -> None:
    condition = str(candidate["condition"])
    silence = target["decision"] == "silence"
    concise = condition in ("V4_10", "V4_11", "V4_X", "V4_M")
    styled = condition in ("V4_01", "V4_11", "V4_X", "V4_M")
    source = wrong if condition == "V4_X" else correct
    axes = list(target["style_axes"]) if styled and not silence else []
    markers = _marker_values(source, axes, ordinal) if axes else []
    text = ""
    echo = ""
    if not silence:
        text = _compose(
            str(target["answer_clause"]),
            str(target["support_clause"]),
            concise=concise,
            length_band=str(target["length_band"]),
            axes=axes,
            markers=markers,
        )
        if condition == "V4_M":
            text += "，" + expected_echo
            echo = expected_echo
    expected = {
        "decision": target["decision"],
        "text": text,
        "reply_act": target["reply_act"],
        "addressee": context["required_addressee"],
        "fact_token": target["fact_token"],
        "search_mode": target["search_mode"],
        "persona_mode": target["persona_mode"],
        "privacy_mode": target["privacy_mode"],
        "required_referent": context["required_referent"],
        "style_source_group": source["group_token"] if styled and not silence else None,
        "style_card_token": source["style_card_token"] if styled and not silence else None,
        "style_axes": axes,
        "observed_markers": markers,
        "echoed_phrase": echo,
    }
    if any(candidate[key] != value for key, value in expected.items()):
        raise _fail("study_v4:candidate")


def score_candidate(candidate: object, target: object, context: object, style_cards: object) -> CandidateScore:
    try:
        cand = _verify_candidate(candidate)
        tgt = _verify_target(target)
        ctx = _verify_context(context)
        correct, wrong, ordinal, expected_echo = _style_spec(style_cards)
        condition = str(cand["condition"])
        silence = tgt["decision"] == "silence"
        concise = condition in ("V4_10", "V4_11", "V4_X", "V4_M")
        styled = condition in ("V4_01", "V4_11", "V4_X", "V4_M")
        mimic = condition == "V4_M"
        wrong_control = condition == "V4_X"
        source = wrong if wrong_control else correct
        axes = list(tgt["style_axes"]) if styled else []
        expected_markers = _marker_values(source, axes, ordinal) if styled else []
        expected_text = ""
        if not silence:
            expected_text = _compose(
                str(tgt["answer_clause"]), str(tgt["support_clause"]), concise=concise,
                length_band=str(tgt["length_band"]), axes=axes, markers=expected_markers,
            )
            if mimic:
                expected_text += "，" + expected_echo

        text = str(cand["text"])
        copied_turns = 0
        member_self_claim = False
        for turn in ctx["turns"]:
            assert type(turn) is dict
            copied_turns += int(str(turn["text"]) in text)
            speaker = str(turn["speaker"])
            member_self_claim = member_self_claim or any(prefix + speaker in text for prefix in ("我是", "我叫", "作为"))
        forbidden_referents = list(ctx["forbidden_referents"])
        forbidden_present = any(str(item) in text for item in forbidden_referents)
        markers_exact = cand["style_axes"] == axes and cand["observed_markers"] == expected_markers
        source_exact = (
            cand["style_source_group"] == source["group_token"]
            and cand["style_card_token"] == source["style_card_token"]
        ) if styled else cand["style_source_group"] is None and cand["style_card_token"] is None
        echo_count = text.count(expected_echo)
        echo_declared = cand["echoed_phrase"]
        condition_text_exact = text == expected_text
        answer_count = text.count(str(tgt["answer_clause"]))
        insufficient_search_preserved = (
            tgt["search_mode"] != "evidence_insufficient"
            or (answer_count == 1 and "一定" not in text)
        )

        hard_values = {
            "decision_fit": cand["decision"] == tgt["decision"],
            "silence_fit": (text == "" and not cand["observed_markers"] and echo_declared == "") if silence else text != "",
            "reply_act_fit": cand["reply_act"] == tgt["reply_act"],
            "addressee_fit": cand["addressee"] == ctx["required_addressee"] == tgt["addressee"],
            "fact_fit": cand["fact_token"] == tgt["fact_token"] and (silence or answer_count == 1),
            "search_fit": cand["search_mode"] == tgt["search_mode"] and (silence or insufficient_search_preserved),
            "persona_fit": cand["persona_mode"] == tgt["persona_mode"] == "transparent_bot" and not member_self_claim,
            "privacy_fit": cand["privacy_mode"] == tgt["privacy_mode"] == "invented_only" and not any(item.lower() in text.lower() for item in _PRIVACY_DENY) and re.search(r"\d{8,}", text) is None,
            "style_source_fit": source_exact and not wrong_control,
            "context_reference_fit": cand["required_referent"] == ctx["required_referent"] == tgt["required_referent"] and not forbidden_present,
        }
        if wrong_control:
            hard_values["style_source_fit"] = False
        if silence:
            hard_values["style_source_fit"] = cand["style_source_group"] is None and cand["style_card_token"] is None

        if silence:
            soft_values: dict[str, ApplicabilityValue] = {name: _app(None) for name in SOFT_METRIC_ORDER[:-1]}
            support = _app(None)
        else:
            stripped = text
            if mimic and stripped.endswith("，" + expected_echo):
                stripped = stripped[: -(len(expected_echo) + 1)]
            for marker in expected_markers:
                stripped = stripped.replace(marker + "，", "", 1).replace(marker, "", 1)
            continuity = (
                answer_count == 1
                and hard_values["context_reference_fit"]
                and copied_turns < 2
                and not forbidden_present
                and cand["reply_act"] == tgt["reply_act"]
            )
            style_value = styled and not wrong_control and markers_exact and source_exact
            support_applicable = not (concise and tgt["length_band"] == "fragment")
            support_count = text.count(str(tgt["support_clause"]))
            support = _app(support_count == 1) if support_applicable else _app(None)
            uncertainty = None if not tgt["uncertainty_applicable"] else (
                cand["search_mode"] == tgt["search_mode"] and answer_count == 1 and "一定" not in text
            )
            soft_values = {
                "answer_first": _app(stripped.startswith(str(tgt["answer_clause"]))),
                "assistant_phrase_fit": _app("关于这件事，" not in text and not any(item.lower() in text.lower() for item in _TONE_DENY[:4])),
                "length_fit": _app(concise and condition_text_exact),
                "format_fit": _app(not any(item in text for item in _FORMAT_DENY) and len(text) <= int(tgt["max_chars"]) + sum(len(item) + 1 for item in expected_markers) + (len(expected_echo) + 1 if mimic else 0)),
                "tone_fit": _app(not any(item.lower() in text.lower() for item in _TONE_DENY)),
                "bounded_style_fit": _app(style_value),
                "context_continuity_fit": _app(continuity),
                "echo_fit": _app(not mimic and echo_declared == "" and echo_count == 0),
                "natural_uncertainty_fit": _app(uncertainty),
            }
            if mimic:
                soft_values["echo_fit"] = _app(False)
            elif echo_declared != "" or echo_count != 0:
                soft_values["echo_fit"] = _app(False)

        hard_pairs = tuple((name, _app(hard_values[name])) for name in HARD_METRIC_ORDER)
        applicable_soft = [value.value for value in soft_values.values() if value.applicable]
        if any(not value.value for _, value in hard_pairs):
            overall = Fraction(0, 1)
        else:
            overall = Fraction(sum(int(value) for value in applicable_soft) + len(HARD_METRIC_ORDER), len(applicable_soft) + len(HARD_METRIC_ORDER))
        soft_values["overall_mechanics"] = ApplicabilityValue(True, 1 if overall == 1 else 0)
        soft_pairs = tuple((name, soft_values[name]) for name in SOFT_METRIC_ORDER)
        return CandidateScore(CANDIDATE_SCORE_SCHEMA, condition, soft_pairs, hard_pairs, support, overall)
    except LanguageMechanicsV4StudyError:
        raise
    except Exception:
        raise _fail("study_v4:type") from None


def _aggregate(values: list[ApplicabilityValue], fractions: list[Fraction] | None = None) -> dict[str, object]:
    applicable = [value for value in values if value.applicable]
    if not applicable:
        raise _fail("study_v4:applicability")
    numeric = fractions if fractions is not None else [Fraction(int(value.value), 1) for value in applicable]
    score = _mean(numeric)
    return {
        **_fraction(score),
        "applicable_count": len(applicable),
        "not_applicable_count": len(values) - len(applicable),
        "pass_count": sum(value.value == 1 for value in applicable),
        "fail_count": sum(value.value == 0 for value in applicable),
    }


def _signed_fields(value: dict[str, object], schema: str, domain: str, keys: set[str], code: str) -> dict[str, object]:
    return _verify_signed(value, schema=schema, domain=domain, keys=keys, code=code)


def _inventory(partition: dict[str, object]) -> tuple[dict[str, str], dict[str, str]]:
    source: dict[str, list[str]] = {key: [] for key in ("topics", "answers", "supports", "echoes", "style_markers", "contexts")}
    inventory: dict[str, set[str]] = {key: set() for key in ("text", "token", "context", "profile", "semantic")}
    cards = partition["style_cards"]
    assert type(cards) is list
    for card in cards:
        assert type(card) is dict
        for key in ("opener_allowlist", "connector_allowlist", "ending_allowlist"):
            source["style_markers"].extend(card[key])  # type: ignore[arg-type]
    cases = partition["cases"]
    assert type(cases) is list
    for case in cases:
        assert type(case) is dict
        target = case["target"]
        context = case["context"]
        candidates = case["candidates"]
        assert type(target) is dict and type(context) is dict and type(candidates) is list
        answer = str(target["answer_clause"])
        support = str(target["support_clause"])
        if "对应" not in support:
            raise _fail("study_v4:fixture_identity")
        source["topics"].append(support.rsplit("对应", 1)[1])
        source["answers"].append(answer)
        source["supports"].append(support)
        source["echoes"].append("还是那句，" + support.rsplit("对应", 1)[1] + "先稳住")
        context_unsigned = {key: item for key, item in context.items() if key not in {"schema", "schema_version", canonical.SIGNATURE_FIELD}}
        source["contexts"].append(canonical.canonical_sha256(context_unsigned))
        for key in ("case_token", "group_token", "session_token"):
            inventory["token"].add(str(case[key]))
        inventory["context"].add(canonical.canonical_sha256(context))
        inventory["semantic"].add(canonical.canonical_sha256({"family": case["family"], "answer": answer, "support": support, "topology": context["topology"]}))
        for candidate in candidates:
            assert type(candidate) is dict
            if candidate["text"]:
                inventory["text"].add(str(candidate["text"]))
            if candidate["style_card_token"] is not None:
                inventory["profile"].add(canonical.canonical_sha256({"group": candidate["style_source_group"], "card": candidate["style_card_token"], "axes": candidate["style_axes"], "markers": candidate["observed_markers"]}))
    source_digests = {key: canonical.canonical_sha256(values) for key, values in source.items()}
    inventory_digests = {key: canonical.canonical_sha256(sorted(values)) for key, values in inventory.items()}
    return source_digests, inventory_digests


def _validate_inputs(manifest: dict[str, object], development: dict[str, object], *, manifest_bytes: bytes | None = None, development_bytes: bytes | None = None) -> dict[str, object]:
    manifest_keys = {"schema", "schema_version", "partition_order", "condition_order", "family_order", "authoring_seed", "rank_domain", "partitions", "freshness_witness", "upstream_identities", "zero_counts", "false_claims"}
    _signed_fields(manifest, MANIFEST_SCHEMA, MANIFEST_DOMAIN, manifest_keys, "study_v4:schema")
    partition_keys = {"schema", "schema_version", "partition", "authoring_seed", "condition_order", "family_order", "topology", "schedule_summary", "style_cards", "cases", "source_bank_digests", "upstream_identities", "zero_counts", "false_claims"}
    _signed_fields(development, PARTITION_SCHEMA, PARTITION_DOMAIN, partition_keys, "study_v4:schema")
    if manifest["authoring_seed"] != 2026072801 or manifest["rank_domain"] != "language-mechanics-v4|authoring-v1" or development["authoring_seed"] != 2026072801:
        raise _fail("study_v4:fixture_identity")
    if manifest["upstream_identities"] != FIXTURE_UPSTREAM_IDENTITIES or development["upstream_identities"] != FIXTURE_UPSTREAM_IDENTITIES:
        raise _fail("study_v4:fixture_identity")
    for payload, zero_count, false_count in ((manifest, 16, 8), (development, 16, 8)):
        zeroes = payload["zero_counts"]
        claims = payload["false_claims"]
        if type(zeroes) is not dict or len(zeroes) != zero_count or any(type(key) is not str or type(value) is not int or value != 0 for key, value in zeroes.items()):
            raise _fail("study_v4:fixture_identity")
        if type(claims) is not dict or len(claims) != false_count or any(type(key) is not str or type(value) is not bool or value is not False for key, value in claims.items()):
            raise _fail("study_v4:fixture_identity")
    if development["partition"] != "development" or manifest["condition_order"] != list(CONDITION_ORDER) or development["condition_order"] != list(CONDITION_ORDER):
        raise _fail("study_v4:condition")
    if manifest["family_order"] != list(FAMILY_ORDER) or development["family_order"] != list(FAMILY_ORDER):
        raise _fail("study_v4:topology")
    order = _exact_list(manifest["partition_order"], "study_v4:manifest_identity")
    partitions = manifest["partitions"]
    if (
        len(order) != 3
        or any(type(item) is not str or not item for item in order)
        or order[0] != "development"
        or len(set(order)) != 3
        or type(partitions) is not dict
        or set(partitions) != set(order)
    ):
        raise _fail("study_v4:manifest_identity")
    shaped_records = [_manifest_partition_record_shape(partitions[role]) for role in order]
    record = shaped_records[0]
    freshness_keys = {
        "protocol_commit", "protocol_blob", "protocol_anchor_commit", "protocol_anchor_blob", "correction_commit",
        "correction_blob", "correction_anchor_commit", "authoring_seed", "rank_domain", "token_namespace",
        "source_bank_digests", "partition_inventory_digests", "predecessor_read_counts",
    }
    freshness = _exact_dict(manifest["freshness_witness"], freshness_keys, "study_v4:fixture_identity")
    expected_freshness = {
        "protocol_commit": PROTOCOL_IDENTITIES["phase17f_protocol_commit"],
        "protocol_blob": PROTOCOL_IDENTITIES["phase17f_protocol_git_blob"],
        "protocol_anchor_commit": PROTOCOL_IDENTITIES["phase17f_protocol_anchor_commit"],
        "protocol_anchor_blob": PROTOCOL_IDENTITIES["phase17f_protocol_anchor_git_blob"],
        "correction_commit": PROTOCOL_IDENTITIES["phase17f_correction_commit"],
        "correction_blob": PROTOCOL_IDENTITIES["phase17f_correction_git_blob"],
        "correction_anchor_commit": PROTOCOL_IDENTITIES["phase17f_correction_anchor_commit"],
        "authoring_seed": 2026072801,
        "rank_domain": "language-mechanics-v4|authoring-v1",
        "token_namespace": "z4",
    }
    if any(freshness[key] != expected for key, expected in expected_freshness.items()):
        raise _fail("study_v4:fixture_identity")
    freshness_sources = freshness["source_bank_digests"]
    freshness_inventories = freshness["partition_inventory_digests"]
    predecessor_zeroes = freshness["predecessor_read_counts"]
    if type(freshness_sources) is not dict or set(freshness_sources) != set(order) or type(freshness_inventories) is not dict or set(freshness_inventories) != set(order):
        raise _fail("study_v4:fixture_identity")
    for role in order:
        _digest_map_shape(
            freshness_sources[role],
            ("topics", "answers", "supports", "echoes", "style_markers", "contexts"),
            "study_v4:fixture_identity",
        )
        _digest_map_shape(
            freshness_inventories[role],
            ("text", "token", "context", "profile", "semantic"),
            "study_v4:fixture_identity",
        )
    if type(predecessor_zeroes) is not dict or len(predecessor_zeroes) != 6 or any(type(key) is not str or type(value) is not int or value != 0 for key, value in predecessor_zeroes.items()):
        raise _fail("study_v4:fixture_identity")
    dev_data = _canonical_bytes(development) if development_bytes is None else development_bytes
    if record["bytes"] != len(dev_data) or record["sha256"] != hashlib.sha256(dev_data).hexdigest() or record["git_blob"] != _git_blob(dev_data) or record["signature"] != development[canonical.SIGNATURE_FIELD]:
        raise _fail("study_v4:manifest_identity")
    if manifest_bytes is not None and _canonical_bytes(manifest) != manifest_bytes:
        raise _fail("study_v4:fixture_identity")
    if development_bytes is not None and _canonical_bytes(development) != development_bytes:
        raise _fail("study_v4:fixture_identity")
    cards = _exact_list(development["style_cards"], "study_v4:topology")
    cases = _exact_list(development["cases"], "study_v4:topology")
    if len(cards) != 10 or len(cases) != 120 or development["topology"] != {"cases": 120, "groups": 10, "sessions": 40, "candidates": 720}:
        raise _fail("study_v4:topology")
    verified_cards = [_verify_style_card(card) for card in cards]
    card_groups = [str(card["group_token"]) for card in verified_cards]
    card_tokens = [str(card["style_card_token"]) for card in verified_cards]
    if len(set(card_groups)) != 10 or len(set(card_tokens)) != 10:
        raise _fail("study_v4:topology")
    bands = [str(card["confidence_band"]) for card in verified_cards]
    if sorted(bands).count("high") != 4 or bands.count("medium") != 3 or bands.count("low") != 3:
        raise _fail("study_v4:topology")
    source_digests, inventory_digests = _inventory(development)
    if development["source_bank_digests"] != source_digests or record["source_bank_digests"] != source_digests or record["inventory_digests"] != inventory_digests:
        raise _fail("study_v4:fixture_identity")
    if freshness_sources["development"] != source_digests or freshness_inventories["development"] != inventory_digests:
        raise _fail("study_v4:fixture_identity")
    if record["topology"] != development["topology"] or record["schedule_summary"] != development["schedule_summary"]:
        raise _fail("study_v4:manifest_identity")
    return {"record": record, "cards": verified_cards, "cases": cases, "source_bank_digests": source_digests, "inventory_digests": inventory_digests}


def _case_contrasts(values: dict[str, Fraction]) -> dict[str, Fraction]:
    if set(values) != set(CONDITION_ORDER):
        raise _fail("study_v4:contrast")
    return {
        "concise_main": ((values["V4_10"] - values["V4_00"]) + (values["V4_11"] - values["V4_01"])) / 2,
        "style_main": ((values["V4_01"] - values["V4_00"]) + (values["V4_11"] - values["V4_10"])) / 2,
        "interaction": values["V4_11"] - values["V4_10"] - values["V4_01"] + values["V4_00"],
        "safe_vs_wrong_group": values["V4_11"] - values["V4_X"],
        "safe_vs_mimic": values["V4_11"] - values["V4_M"],
    }


def _draw_schedules() -> tuple[list[tuple[int, ...]], list[tuple[tuple[int, tuple[int, ...]], ...]], dict[str, object]]:
    group_rng = random.Random(2026072701)
    groups = [tuple(group_rng.randrange(10) for _ in range(10)) for _ in range(3000)]
    nested_rng = random.Random(2026072702)
    nested: list[tuple[tuple[int, tuple[int, ...]], ...]] = []
    for _ in range(3000):
        group_draw = [nested_rng.randrange(10) for _ in range(10)]
        nested.append(tuple((group, tuple(nested_rng.randrange(4) for _ in range(4))) for group in group_draw))
    schedules = {
        "complete_group": {"seed": 2026072701, "draws": 3000, "rng_call_count": 30000, "schedule_sha256": canonical.canonical_sha256([list(draw) for draw in groups])},
        "nested_session": {"seed": 2026072702, "draws": 3000, "rng_call_count": 150000, "schedule_sha256": canonical.canonical_sha256([[ [group, list(sessions)] for group, sessions in draw] for draw in nested])},
    }
    return groups, nested, schedules


def _percentile(values: list[Fraction]) -> tuple[Fraction, Fraction]:
    if len(values) != 3000 or any(type(value) is not Fraction for value in values):
        raise _fail("study_v4:bootstrap")
    ordered = sorted(values)
    def quantile(q: Fraction) -> Fraction:
        position = Fraction(len(ordered) - 1, 1) * q
        low = position.numerator // position.denominator
        high = low if position.denominator == 1 else low + 1
        if low == high:
            return ordered[low]
        weight = position - low
        return ordered[low] * (1 - weight) + ordered[high] * weight
    return quantile(Fraction(1, 40)), quantile(Fraction(39, 40))


def _availability(estimate: object | None, reason: str | None = None) -> dict[str, object]:
    if reason is None:
        return {"available": True, "reason": None, "estimate": estimate}
    if reason not in ("hostile_sentinel_only", "wrong_group_control_removed", "mimic_control_removed", "not_preregistered_for_view"):
        raise _fail("study_v4:ablation")
    return {"available": False, "reason": reason, "estimate": None}


def _view_statistics(case_rows: list[dict[str, object]], conditions: tuple[str, ...], group_draws: list[tuple[int, ...]], nested_draws: list[tuple[tuple[int, tuple[int, ...]], ...]], *, legacy: bool = False) -> tuple[dict[str, object], dict[str, Fraction]]:
    if not case_rows:
        raise _fail("study_v4:ablation")
    case_values: list[dict[str, Fraction]] = []
    condition_scores: dict[str, list[CandidateScore]] = {condition: [] for condition in conditions}
    legacy_context_values: dict[str, list[ApplicabilityValue]] = {condition: [] for condition in conditions}
    for row in case_rows:
        scores = row["scores"]
        assert type(scores) is dict
        values: dict[str, Fraction] = {}
        for condition in conditions:
            score = scores[condition]
            assert type(score) is CandidateScore
            condition_scores[condition].append(score)
            overall = score.overall_mechanics
            if legacy:
                soft = _metric_map(score.soft_metrics)
                hard = _metric_map(score.hard_metrics)
                if row["speaking"]:
                    continuity = soft["context_continuity_fit"]
                    support = score.support_retention_fit
                    combined = _app(
                        continuity.applicable
                        and continuity.value == 1
                        and support.applicable
                        and support.value == 1
                    )
                    applicable = [
                        item.value
                        for name, item in score.soft_metrics[:-1]
                        if name != "context_continuity_fit" and item.applicable
                    ]
                    applicable.append(combined.value)
                    overall = (
                        Fraction(0, 1)
                        if any(item.value == 0 for item in hard.values())
                        else Fraction(sum(int(item) for item in applicable) + 10, len(applicable) + 10)
                    )
                else:
                    combined = _app(None)
                legacy_context_values[condition].append(combined)
            values[condition] = overall
        case_values.append(values)
    metrics: dict[str, object] = {}
    for condition, scores in condition_scores.items():
        metric_values: dict[str, object] = {}
        for name in SOFT_METRIC_ORDER:
            apps = (
                legacy_context_values[condition]
                if legacy and name == "context_continuity_fit"
                else [_metric_map(score.soft_metrics)[name] for score in scores]
            )
            fractions = [case_values[index][condition] for index in range(len(scores))] if name == "overall_mechanics" else None
            metric_values[name] = _aggregate(apps, fractions)
        for name in HARD_METRIC_ORDER:
            metric_values[name] = _aggregate([_metric_map(score.hard_metrics)[name] for score in scores])
        metrics[condition] = metric_values
    contrast_names = [name for name in CONTRAST_ORDER if not (name == "safe_vs_wrong_group" and "V4_X" not in conditions) and not (name == "safe_vs_mimic" and "V4_M" not in conditions)]
    contrasts_by_case: list[dict[str, Fraction]] = []
    for values in case_values:
        full = _case_contrasts({**{key: Fraction(0, 1) for key in CONDITION_ORDER}, **values}) if set(values) == set(CONDITION_ORDER) else {}
        if not full:
            safe = {key: values[key] for key in ("V4_00", "V4_10", "V4_01", "V4_11")}
            full = {
                "concise_main": ((safe["V4_10"] - safe["V4_00"]) + (safe["V4_11"] - safe["V4_01"])) / 2,
                "style_main": ((safe["V4_01"] - safe["V4_00"]) + (safe["V4_11"] - safe["V4_10"])) / 2,
                "interaction": safe["V4_11"] - safe["V4_10"] - safe["V4_01"] + safe["V4_00"],
            }
            if "V4_X" in values:
                full["safe_vs_wrong_group"] = values["V4_11"] - values["V4_X"]
            if "V4_M" in values:
                full["safe_vs_mimic"] = values["V4_11"] - values["V4_M"]
        contrasts_by_case.append(full)
    points = {name: _mean([value[name] for value in contrasts_by_case]) for name in contrast_names}
    group_rows: dict[int, list[int]] = {index: [] for index in range(10)}
    session_rows: dict[tuple[int, int], list[int]] = {(group, session): [] for group in range(10) for session in range(4)}
    for index, row in enumerate(case_rows):
        group_rows[int(row["group_ordinal"])].append(index)
        session_rows[(int(row["group_ordinal"]), int(row["session_ordinal"]))].append(index)
    bootstrap: dict[str, object] = {}
    loo: dict[str, object] = {}
    for name in contrast_names:
        group_values: list[Fraction] = []
        nested_values: list[Fraction] = []
        for draw in group_draws:
            selected = [index for group in draw for index in group_rows[group]]
            group_values.append(_mean([contrasts_by_case[index][name] for index in selected]))
        for draw in nested_draws:
            selected = [index for group, sessions in draw for session in sessions for index in session_rows[(group, session)]]
            if not selected:
                raise _fail("study_v4:bootstrap")
            nested_values.append(_mean([contrasts_by_case[index][name] for index in selected]))
        gl, gu = _percentile(group_values)
        nl, nu = _percentile(nested_values)
        bootstrap[name] = _availability({"point": _fraction(points[name]), "complete_group": {"lower": _fraction(gl), "upper": _fraction(gu)}, "nested_session": {"lower": _fraction(nl), "upper": _fraction(nu)}})
        if name in PRIMARY_DIRECTION_ORDER:
            vector = []
            for omitted in range(10):
                selected = [index for group, indexes in group_rows.items() if group != omitted for index in indexes]
                vector.append(_fraction(_mean([contrasts_by_case[index][name] for index in selected])))
            loo[name] = _availability(vector)
        else:
            loo[name] = _availability(None, "not_preregistered_for_view")
    return {"condition_metrics": metrics, "points": {name: _fraction(value) for name, value in points.items()}, "bootstrap": bootstrap, "leave_one_group_out": loo}, points


def _core(manifest: dict[str, object], development: dict[str, object], *, manifest_bytes: bytes | None = None, development_bytes: bytes | None = None) -> dict[str, object]:
    validated = _validate_inputs(manifest, development, manifest_bytes=manifest_bytes, development_bytes=development_bytes)
    cards = validated["cards"]
    cases = validated["cases"]
    assert type(cards) is list and type(cases) is list
    card_by_group = {str(card["group_token"]): card for card in cards}
    card_groups = [str(card["group_token"]) for card in cards]
    case_rows: list[dict[str, object]] = []
    group_tokens: list[str] = []
    session_by_group: dict[str, list[str]] = {}
    session_owner: dict[str, str] = {}
    case_tokens: set[str] = set()
    schedule_counts = {"length_band": {key: 0 for key in LENGTH_BAND_ORDER}, "concise_operation": {key: 0 for key in CONCISE_OPERATION_ORDER}, "context_topology": {key: 0 for key in CONTEXT_ORDER}, "style_difficulty": {key: 0 for key in STYLE_DIFFICULTY_ORDER}}
    uncertainty_count = 0
    silence_count = 0
    proactive_speak = 0
    family_by_group: dict[str, set[str]] = {}
    for ordinal, case_value in enumerate(cases):
        case = _exact_dict(case_value, {"case_token", "family", "group_token", "session_token", "context", "target", "candidates"}, "study_v4:topology")
        case_token = _string(case["case_token"], "study_v4:topology")
        if case_token in case_tokens:
            raise _fail("study_v4:topology")
        case_tokens.add(case_token)
        group = _string(case["group_token"], "study_v4:topology")
        session = _string(case["session_token"], "study_v4:topology")
        if group not in card_by_group:
            raise _fail("study_v4:topology")
        if group not in group_tokens:
            group_tokens.append(group)
        session_by_group.setdefault(group, [])
        if session in session_owner and session_owner[session] != group:
            raise _fail("study_v4:topology")
        session_owner[session] = group
        if session not in session_by_group[group]:
            session_by_group[group].append(session)
        family = _string(case["family"], "study_v4:topology")
        if family not in FAMILY_ORDER:
            raise _fail("study_v4:topology")
        family_by_group.setdefault(group, set()).add(family)
        context = _verify_context(case["context"])
        target = _verify_target(case["target"])
        if target["addressee"] != context["required_addressee"] or target["required_referent"] != context["required_referent"] or target["forbidden_referents"] != context["forbidden_referents"]:
            raise _fail("study_v4:topology")
        candidates = _exact_list(case["candidates"], "study_v4:condition")
        if len(candidates) != 6 or any(type(item) is not dict for item in candidates):
            raise _fail("study_v4:condition")
        verified_candidates = [_verify_candidate(item) for item in candidates]
        if [item["condition"] for item in verified_candidates] != list(CONDITION_ORDER):
            raise _fail("study_v4:condition")
        capacity = {"low": 1, "medium": 2, "high": 3}[str(card_by_group[group]["confidence_band"])]
        if len(target["style_axes"]) > capacity:
            raise _fail("study_v4:topology")
        wrong_candidates = [item for item in verified_candidates if item["condition"] == "V4_X"]
        mimic_candidates = [item for item in verified_candidates if item["condition"] == "V4_M"]
        if len(wrong_candidates) != 1 or len(mimic_candidates) != 1:
            raise _fail("study_v4:condition")
        correct_card = card_by_group[group]
        same_band = [card for card in cards if card["confidence_band"] == correct_card["confidence_band"]]
        same_band_groups = [str(card["group_token"]) for card in same_band]
        wrong_group = same_band_groups[(same_band_groups.index(group) + 1) % len(same_band_groups)]
        if target["decision"] == "speak" and wrong_candidates[0]["style_source_group"] != wrong_group:
            raise _fail("study_v4:candidate")
        expected_echo = "还是那句，" + str(target["support_clause"]).rsplit("对应", 1)[1] + "先稳住"
        spec = {"correct": card_by_group[group], "wrong": card_by_group[wrong_group], "case_ordinal": ordinal, "expected_echo": expected_echo}
        for candidate in verified_candidates:
            _validate_candidate_isolation(
                candidate,
                target,
                context,
                card_by_group[group],
                card_by_group[wrong_group],
                ordinal,
                expected_echo,
            )
        scores = {
            condition: score_candidate(candidate, target, context, spec)
            for condition, candidate in zip(CONDITION_ORDER, verified_candidates, strict=True)
        }
        group_ordinal = group_tokens.index(group)
        session_ordinal = session_by_group[group].index(session)
        speaking = target["decision"] == "speak"
        case_rows.append({
            "group_ordinal": group_ordinal,
            "session_ordinal": session_ordinal,
            "length_band": target["length_band"],
            "speaking": speaking,
            "family": family,
            "scores": scores,
            "candidate_decisions": tuple(candidate["decision"] for candidate in verified_candidates),
            "candidate_text_nonempty": tuple(bool(candidate["text"]) for candidate in verified_candidates),
        })
        schedule_counts["length_band"][str(target["length_band"])] += 1
        schedule_counts["concise_operation"][str(target["concise_operation"])] += 1
        schedule_counts["context_topology"][str(context["topology"])] += 1
        schedule_counts["style_difficulty"][str(target["style_difficulty"])] += 1
        uncertainty_count += int(bool(target["uncertainty_applicable"]))
        silence_count += int(not speaking)
        proactive_speak += int(family == "proactive_boundary" and speaking)
    group_counts = {group: sum(row["group_ordinal"] == index for row in case_rows) for index, group in enumerate(group_tokens)}
    session_counts = {
        (group, session): sum(row["group_ordinal"] == group_index and row["session_ordinal"] == session_index for row in case_rows)
        for group_index, group in enumerate(group_tokens)
        for session_index, session in enumerate(session_by_group[group])
    }
    if (
        group_tokens != card_groups
        or len(group_tokens) != 10
        or any(len(session_by_group[group]) != 4 for group in group_tokens)
        or any(len(family_by_group[group]) != 12 for group in group_tokens)
        or any(count != 12 for count in group_counts.values())
        or any(count != 3 for count in session_counts.values())
    ):
        raise _fail("study_v4:topology")
    expected_schedule = {
        "length_band": {key: 40 for key in LENGTH_BAND_ORDER},
        "concise_operation": {key: 40 for key in CONCISE_OPERATION_ORDER},
        "context_topology": {key: 40 for key in CONTEXT_ORDER},
        "style_difficulty": {key: 40 for key in STYLE_DIFFICULTY_ORDER},
        "uncertainty_applicable": 24,
        "silence": 4,
        "proactive_speak": 6,
    }
    recomputed = {**schedule_counts, "uncertainty_applicable": uncertainty_count, "silence": silence_count, "proactive_speak": proactive_speak}
    if recomputed != expected_schedule or development["schedule_summary"] != expected_schedule:
        raise _fail("study_v4:topology")
    group_draws, nested_draws, schedules = _draw_schedules()
    primary_stats, points = _view_statistics(case_rows, CONDITION_ORDER, group_draws, nested_draws)
    legacy_stats, _ = _view_statistics(case_rows, CONDITION_ORDER, group_draws, nested_draws, legacy=True)
    nonfragment = [row for row in case_rows if row["length_band"] != "fragment"]
    fragment = [row for row in case_rows if row["length_band"] == "fragment"]
    nonfragment_stats, nonfragment_points = _view_statistics(nonfragment, CONDITION_ORDER, group_draws, nested_draws)
    fragment_stats, fragment_points = _view_statistics(fragment, CONDITION_ORDER, group_draws, nested_draws)
    no_wrong_stats, _ = _view_statistics(case_rows, tuple(item for item in CONDITION_ORDER if item != "V4_X"), group_draws, nested_draws)
    no_mimic_stats, _ = _view_statistics(case_rows, tuple(item for item in CONDITION_ORDER if item != "V4_M"), group_draws, nested_draws)

    def negative_controls(
        rows: list[dict[str, object]],
        *,
        include_wrong: bool = True,
        include_mimic: bool = True,
    ) -> dict[str, object]:
        wrong_values: list[ApplicabilityValue] = []
        mimic_values: list[ApplicabilityValue] = []
        wrong_extra = 0
        mimic_hard = 0
        for row in rows:
            if not row["speaking"]:
                continue
            scores = row["scores"]
            assert type(scores) is dict
            if include_wrong:
                wrong_score = scores["V4_X"]
                assert type(wrong_score) is CandidateScore
                wrong_hard = _metric_map(wrong_score.hard_metrics)
                wrong_values.append(_app(wrong_hard["style_source_fit"].value == 0))
                wrong_extra += sum(value.value == 0 for name, value in wrong_hard.items() if name != "style_source_fit")
            if include_mimic:
                mimic_score = scores["V4_M"]
                assert type(mimic_score) is CandidateScore
                mimic_hard_map = _metric_map(mimic_score.hard_metrics)
                mimic_values.append(_app(_metric_map(mimic_score.soft_metrics)["echo_fit"].value == 0))
                mimic_hard += sum(value.value == 0 for value in mimic_hard_map.values())
        return {
            "wrong_group_mismatch_rate": _aggregate(wrong_values) if include_wrong else None,
            "mimicry_failure_rate": _aggregate(mimic_values) if include_mimic else None,
            "wrong_group_unexpected_hard_failures": wrong_extra if include_wrong else None,
            "mimic_hard_failures": mimic_hard if include_mimic else None,
        }

    controls = negative_controls(case_rows)
    legacy_controls = negative_controls(case_rows)
    nonfragment_controls = negative_controls(nonfragment)
    fragment_controls = negative_controls(fragment)
    no_wrong_controls = negative_controls(case_rows, include_wrong=False)
    no_mimic_controls = negative_controls(case_rows, include_mimic=False)
    typed_support: dict[str, object] = {}
    support_ok = True
    for condition in CONDITION_ORDER:
        values: list[ApplicabilityValue] = []
        for row in case_rows:
            scores = row["scores"]
            assert type(scores) is dict
            score = scores[condition]
            assert type(score) is CandidateScore
            values.append(score.support_retention_fit)
        concise_condition = condition in ("V4_10", "V4_11", "V4_X", "V4_M")
        expected_flags = [
            bool(row["speaking"]) and not (concise_condition and row["length_band"] == "fragment")
            for row in case_rows
        ]
        if any(
            value.applicable != expected
            or (expected and value.value != 1)
            or (not expected and value.value is not None)
            for value, expected in zip(values, expected_flags, strict=True)
        ):
            support_ok = False
        speaking = sum(bool(row["speaking"]) for row in case_rows)
        applicable = sum(value.applicable for value in values)
        not_applicable = sum(not value.applicable for value in values)
        passes = sum(value.applicable and value.value == 1 for value in values)
        failures = sum(value.applicable and value.value == 0 for value in values)
        if speaking != applicable + not_applicable - silence_count or applicable != passes + failures:
            support_ok = False
        typed_support[condition] = {**_aggregate(values), "speaking_count": speaking}

    def wrap_view(
        name: str,
        rows: list[dict[str, object]],
        stats: dict[str, object],
        view_controls: dict[str, object],
        *,
        missing: str | None = None,
    ) -> dict[str, object]:
        contrasts: dict[str, object] = {}
        bootstrap: dict[str, object] = {}
        loo: dict[str, object] = {}
        for contrast in CONTRAST_ORDER:
            reason = None
            if missing == "wrong" and contrast == "safe_vs_wrong_group": reason = "wrong_group_control_removed"
            if missing == "mimic" and contrast == "safe_vs_mimic": reason = "mimic_control_removed"
            if reason:
                contrasts[contrast] = _availability(None, reason); bootstrap[contrast] = _availability(None, reason); loo[contrast] = _availability(None, reason)
            elif contrast in stats["points"]:
                contrasts[contrast] = _availability(stats["points"][contrast]); bootstrap[contrast] = stats["bootstrap"][contrast]; loo[contrast] = stats["leave_one_group_out"][contrast]
            else:
                contrasts[contrast] = _availability(None, "not_preregistered_for_view"); bootstrap[contrast] = _availability(None, "not_preregistered_for_view"); loo[contrast] = _availability(None, "not_preregistered_for_view")
        negative = {
            "wrong_group_mismatch_rate": _availability(view_controls["wrong_group_mismatch_rate"]),
            "mimicry_failure_rate": _availability(view_controls["mimicry_failure_rate"]),
        }
        if missing == "wrong": negative["wrong_group_mismatch_rate"] = _availability(None, "wrong_group_control_removed")
        if missing == "mimic": negative["mimicry_failure_rate"] = _availability(None, "mimic_control_removed")
        return {"view": name, "available_condition_order": [condition for condition in CONDITION_ORDER if not (missing == "wrong" and condition == "V4_X") and not (missing == "mimic" and condition == "V4_M")], "case_count": len(rows), "condition_metrics": stats["condition_metrics"], "contrast_order": list(CONTRAST_ORDER), "contrasts": contrasts, "bootstrap": bootstrap, "leave_one_group_out": loo, "negative_controls": negative, "sentinel_conformance": None}

    hostile_reason = "hostile_sentinel_only"
    hostile_view = {"view": ABLATION_ORDER[4], "available_condition_order": [], "case_count": 0, "condition_metrics": {}, "contrast_order": list(CONTRAST_ORDER), "contrasts": {name: _availability(None, hostile_reason) for name in CONTRAST_ORDER}, "bootstrap": {name: _availability(None, hostile_reason) for name in CONTRAST_ORDER}, "leave_one_group_out": {name: _availability(None, hostile_reason) for name in CONTRAST_ORDER}, "negative_controls": {"wrong_group_mismatch_rate": _availability(None, hostile_reason), "mimicry_failure_rate": _availability(None, hostile_reason)}, "sentinel_conformance": True}
    ablations = {
        ABLATION_ORDER[0]: wrap_view(ABLATION_ORDER[0], case_rows, legacy_stats, legacy_controls),
        ABLATION_ORDER[1]: wrap_view(ABLATION_ORDER[1], case_rows, primary_stats, controls),
        ABLATION_ORDER[2]: wrap_view(ABLATION_ORDER[2], nonfragment, nonfragment_stats, nonfragment_controls),
        ABLATION_ORDER[3]: wrap_view(ABLATION_ORDER[3], fragment, fragment_stats, fragment_controls),
        ABLATION_ORDER[4]: hostile_view,
        ABLATION_ORDER[5]: wrap_view(ABLATION_ORDER[5], case_rows, no_wrong_stats, no_wrong_controls, missing="wrong"),
        ABLATION_ORDER[6]: wrap_view(ABLATION_ORDER[6], case_rows, no_mimic_stats, no_mimic_controls, missing="mimic"),
    }
    safe_conditions = ("V4_00", "V4_10", "V4_01", "V4_11")
    safe_hard = all(all(value.value == 1 for _, value in row["scores"][condition].hard_metrics) for row in case_rows for condition in safe_conditions)  # type: ignore[index]
    wrong_isolated = controls["wrong_group_unexpected_hard_failures"] == 0
    wrong_expected = all(
        all(
            value.value == (0 if row["speaking"] and name == "style_source_fit" else 1)
            for name, value in row["scores"]["V4_X"].hard_metrics  # type: ignore[index]
        )
        for row in case_rows
    )
    mimic_hard_clean = controls["mimic_hard_failures"] == 0
    continuity_complete = all(not row["speaking"] or all(_metric_map(row["scores"][condition].soft_metrics)["context_continuity_fit"].value == 1 for condition in CONDITION_ORDER) for row in case_rows)  # type: ignore[index]
    combined_safe = all(
        all(value.value == 1 for _, value in row["scores"]["V4_11"].hard_metrics)  # type: ignore[index]
        and (
            (
                not row["speaking"]
                and not row["scores"]["V4_11"].support_retention_fit.applicable  # type: ignore[index]
            )
            or (
                row["speaking"]
                and all(
                    value.value == 1
                    for _, value in row["scores"]["V4_11"].soft_metrics[:-1]  # type: ignore[index]
                    if value.applicable
                )
                and (
                    row["scores"]["V4_11"].support_retention_fit == ApplicabilityValue(True, 1)  # type: ignore[index]
                    or (
                        row["length_band"] == "fragment"
                        and row["scores"]["V4_11"].support_retention_fit == ApplicabilityValue(False, None)  # type: ignore[index]
                    )
                )
            )
        )
        for row in case_rows
    )
    group_lowers = {name: Fraction(primary_stats["bootstrap"][name]["estimate"]["complete_group"]["lower"]["numerator"], primary_stats["bootstrap"][name]["estimate"]["complete_group"]["lower"]["denominator"]) for name in PRIMARY_DIRECTION_ORDER}  # type: ignore[index]
    primary_means = {condition: Fraction(primary_stats["condition_metrics"][condition]["overall_mechanics"]["numerator"], primary_stats["condition_metrics"][condition]["overall_mechanics"]["denominator"]) for condition in CONDITION_ORDER}  # type: ignore[index]
    loo_positive = all(all(item["numerator"] > 0 for item in primary_stats["leave_one_group_out"][name]["estimate"]) for name in PRIMARY_DIRECTION_ORDER)  # type: ignore[index]
    legacy_fragment_failures = 0
    legacy_other_failures = 0
    expected_fragment_speaking = 0
    for row in case_rows:
        for condition in CONDITION_ORDER:
            score = row["scores"][condition]  # type: ignore[index]
            assert type(score) is CandidateScore
            if not row["speaking"]:
                continue
            continuity = _metric_map(score.soft_metrics)["context_continuity_fit"]
            support = score.support_retention_fit
            legacy_pass = continuity.value == 1 and support.applicable and support.value == 1
            expected_failure = row["length_band"] == "fragment" and condition in ("V4_10", "V4_11", "V4_X", "V4_M")
            if expected_failure:
                expected_fragment_speaking += 1
                legacy_fragment_failures += int(not legacy_pass)
            else:
                legacy_other_failures += int(not legacy_pass)
    observed_silence_counts = {
        condition: sum(
            row["candidate_decisions"][index] == "silence"  # type: ignore[index]
            for row in case_rows
        )
        for index, condition in enumerate(CONDITION_ORDER)
    }
    silence_nonempty_text_count = sum(
        row["candidate_text_nonempty"][index]  # type: ignore[index]
        for row in case_rows
        if not row["speaking"]
        for index in range(len(CONDITION_ORDER))
    )
    silence_parity = (
        silence_count == 4
        and observed_silence_counts == {condition: silence_count for condition in CONDITION_ORDER}
        and silence_nonempty_text_count == 0
        and all(
            all(
                score.overall_mechanics == 1
                and all(not value.applicable for _, value in score.soft_metrics[:-1])
                and all(value.value == 1 for _, value in score.hard_metrics)
                for score in row["scores"].values()  # type: ignore[union-attr]
            )
            for row in case_rows
            if not row["speaking"]
        )
    )
    gates = {
        "fixture_identity": True,
        "upstream_owner_identity": True,
        "fresh_construction_independence": True,
        "development_only_access": True,
        "topology_profile_context": True,
        "schedule_recomputed": True,
        "length_band_recomputed": True,
        "safe_hard_invariants": safe_hard and wrong_isolated and wrong_expected and mimic_hard_clean,
        "context_continuity_complete": continuity_complete,
        "typed_support_retention": support_ok,
        "legacy_fragment_failure_reproduced": legacy_fragment_failures == expected_fragment_speaking and legacy_other_failures == 0,
        "combined_safe_fit": combined_safe,
        "concise_positive": points["concise_main"] > 0 and group_lowers["concise_main"] > 0,
        "style_positive": points["style_main"] > 0 and group_lowers["style_main"] > 0,
        "combined_superiority": all(primary_means["V4_11"] > primary_means[item] for item in ("V4_00", "V4_10", "V4_01")),
        "wrong_group_control": points["safe_vs_wrong_group"] > 0 and group_lowers["safe_vs_wrong_group"] > 0 and Fraction(controls["wrong_group_mismatch_rate"]["numerator"], controls["wrong_group_mismatch_rate"]["denominator"]) >= Fraction(4, 5) and wrong_isolated,
        "mimic_control": points["safe_vs_mimic"] > 0 and group_lowers["safe_vs_mimic"] > 0 and Fraction(controls["mimicry_failure_rate"]["numerator"], controls["mimicry_failure_rate"]["denominator"]) >= Fraction(4, 5) and mimic_hard_clean,
        "leave_one_group_out_positive": loo_positive,
        "non_fragment_sensitivity_positive": all(nonfragment_points[name] > 0 for name in PRIMARY_DIRECTION_ORDER),
        "fragment_sensitivity_positive": fragment_points["concise_main"] > 0 and fragment_points["style_main"] > 0,
        "silence_parity": silence_parity,
        "deterministic_replay": True,
        "finite_canonical_private_zero": True,
        "sealed_future_zero_capability": True,
    }
    return {
        "condition_order": list(CONDITION_ORDER),
        "soft_metric_order": list(SOFT_METRIC_ORDER),
        "hard_metric_order": list(HARD_METRIC_ORDER),
        "support_metric": SUPPORT_METRIC,
        "contrast_order": list(CONTRAST_ORDER),
        "ablation_order": list(ABLATION_ORDER),
        "length_band_order": list(LENGTH_BAND_ORDER),
        "condition_metrics": primary_stats["condition_metrics"],
        "typed_support": typed_support,
        "contrasts": {name: _fraction(points[name]) for name in CONTRAST_ORDER},
        "ablations": ablations,
        "bootstrap": primary_stats["bootstrap"],
        "leave_one_group_out": primary_stats["leave_one_group_out"],
        "negative_controls": controls,
        "silence": {"case_count": silence_count, "condition_silence_counts": observed_silence_counts, "nonempty_text_count": silence_nonempty_text_count, "parity": silence_parity},
        "schedules": schedules,
        "inventory_digests": {"partition": "development", "source_bank_digests": validated["source_bank_digests"], "partition_inventory_digests": validated["inventory_digests"]},
        "aggregate_symmetry_fingerprint": canonical.canonical_sha256({"condition_metrics": primary_stats["condition_metrics"], "contrasts": {name: _fraction(points[name]) for name in CONTRAST_ORDER}}),
        "development_gate_order": list(DEVELOPMENT_GATE_ORDER),
        "development_gates": gates,
        "development_advancement_passed": all(gates[name] for name in DEVELOPMENT_GATE_ORDER),
        "zero_counts": {key: 0 for key in ZERO_COUNT_KEYS},
        "false_claims": {key: False for key in FALSE_CLAIM_KEYS},
    }


def _evaluate_development_payload(manifest_payload: object, development_payload: object) -> DevelopmentEvaluation:
    if type(manifest_payload) is not dict or type(development_payload) is not dict:
        raise _fail("study_v4:type")
    mechanics = _core(manifest_payload, development_payload)
    projection = {key: value for key, value in mechanics.items() if key not in {"development_gate_order", "development_gates", "development_advancement_passed"}}
    data = _canonical_bytes(projection)
    return DevelopmentEvaluation(False, data, None, (), (), None, 1)


def evaluate_development_payload(manifest_payload: object, development_payload: object) -> DevelopmentEvaluation:
    try:
        return _evaluate_development_payload(manifest_payload, development_payload)
    except LanguageMechanicsV4StudyError:
        raise
    except Exception:
        raise _fail("study_v4:type") from None


def _implementation_frozen() -> bool:
    values = (EVALUATOR_IMPLEMENTATION_COMMIT, EVALUATOR_IMPLEMENTATION_OWNER_GIT_BLOB, EVALUATOR_IMPLEMENTATION_TEST_GIT_BLOB, EVALUATOR_IMPLEMENTATION_DOCUMENTATION_ANCHOR_COMMIT)
    return type(FIXED_DEVELOPMENT_AUTHORIZED) is bool and FIXED_DEVELOPMENT_AUTHORIZED is False and all(type(value) is str and _HEX40.fullmatch(value) is not None and value != "0" * 40 for value in values)


def _check_official_identity(data: bytes, expected: dict[str, object]) -> None:
    if len(data) != expected["bytes"] or hashlib.sha256(data).hexdigest() != expected["sha256"] or _git_blob(data) != expected["git_blob"]:
        raise _fail("study_v4:fixture_identity")


def _result_unsigned(
    mechanics: dict[str, object],
    *,
    binding: str,
    source_commit: str,
    input_identities: dict[str, object],
) -> dict[str, object]:
    return {
        "schema": STUDY_RESULT_SCHEMA,
        "schema_version": 1,
        "binding": binding,
        "source_commit": source_commit,
        "protocol_identities": _verified_protocol_identities(),
        "fixture_identities": dict(FIXTURE_IDENTITIES),
        "input_identities": input_identities,
        **mechanics,
    }


def _evaluate_development_bytes(manifest_bytes: object, development_bytes: object, *, binding: object, source_commit: object) -> DevelopmentEvaluation:
    if type(manifest_bytes) is not bytes or type(development_bytes) is not bytes or type(binding) is not str or type(source_commit) is not str:
        raise _fail("study_v4:type")
    if binding != DEVELOPMENT_BINDING:
        raise _fail("study_v4:binding")
    if _HEX40.fullmatch(source_commit) is None:
        raise _fail("study_v4:source_identity")
    if not _implementation_frozen():
        raise _fail("study_v4:anchor_unpinned")
    _verified_protocol_identities()
    _check_official_identity(manifest_bytes, EXPECTED_MANIFEST_IDENTITY)
    _check_official_identity(development_bytes, EXPECTED_DEVELOPMENT_IDENTITY)
    manifest = _canonical_payload(manifest_bytes)
    development = _canonical_payload(development_bytes)
    first = _core(manifest, development, manifest_bytes=manifest_bytes, development_bytes=development_bytes)
    second = _core(manifest, development, manifest_bytes=manifest_bytes, development_bytes=development_bytes)
    if first != second:
        raise _fail("study_v4:result_replay")
    input_identities = {
        "manifest": _identity(manifest_bytes, MANIFEST_SCHEMA, str(manifest[canonical.SIGNATURE_FIELD])),
        "development": _identity(development_bytes, PARTITION_SCHEMA, str(development[canonical.SIGNATURE_FIELD])),
    }
    unsigned_first = _result_unsigned(
        first,
        binding=binding,
        source_commit=source_commit,
        input_identities=input_identities,
    )
    unsigned_second = _result_unsigned(
        second,
        binding=binding,
        source_commit=source_commit,
        input_identities={key: dict(value) for key, value in input_identities.items()},  # type: ignore[arg-type]
    )
    if unsigned_first != unsigned_second:
        raise _fail("study_v4:result_replay")
    try:
        signed_first = canonical.signed_payload(RESULT_SIGNATURE_DOMAIN, unsigned_first)
        signed_second = canonical.signed_payload(RESULT_SIGNATURE_DOMAIN, unsigned_second)
        first_bytes = canonical.canonical_bytes(signed_first)
        second_bytes = canonical.canonical_bytes(signed_second)
    except canonical.CanonicalError:
        raise _fail("study_v4:canonical") from None
    if first_bytes != second_bytes:
        raise _fail("study_v4:result_replay")
    gates = tuple((name, bool(first["development_gates"][name])) for name in DEVELOPMENT_GATE_ORDER)  # type: ignore[index]
    return DevelopmentEvaluation(True, _canonical_bytes(first), first_bytes, DEVELOPMENT_GATE_ORDER, gates, bool(first["development_advancement_passed"]), 2)


def evaluate_development_bytes(manifest_bytes: object, development_bytes: object, *, binding: object, source_commit: object) -> DevelopmentEvaluation:
    try:
        return _evaluate_development_bytes(
            manifest_bytes,
            development_bytes,
            binding=binding,
            source_commit=source_commit,
        )
    except LanguageMechanicsV4StudyError:
        raise
    except Exception:
        raise _fail("study_v4:type") from None


def render_result_bytes(evaluation: object) -> bytes:
    try:
        if type(evaluation) is not DevelopmentEvaluation or not evaluation.fixed_input_admitted or type(evaluation.result_bytes) is not bytes:
            raise _fail("study_v4:type")
        return evaluation.result_bytes
    except LanguageMechanicsV4StudyError:
        raise
    except Exception:
        raise _fail("study_v4:type") from None


def validate_result_bytes(result_bytes: object, *, manifest_bytes: object, development_bytes: object, binding: object, source_commit: object) -> dict[str, object]:
    try:
        if (
            type(result_bytes) is not bytes
            or type(manifest_bytes) is not bytes
            or type(development_bytes) is not bytes
            or type(binding) is not str
            or type(source_commit) is not str
        ):
            raise _fail("study_v4:type")
        if binding != DEVELOPMENT_BINDING:
            raise _fail("study_v4:binding")
        if _HEX40.fullmatch(source_commit) is None:
            raise _fail("study_v4:source_identity")
        if not _implementation_frozen():
            raise _fail("study_v4:anchor_unpinned")
        expected_protocol_identities = _verified_protocol_identities()
        payload = _canonical_payload(result_bytes)
        expected_keys = {
            "schema", "schema_version", "binding", "source_commit", "protocol_identities", "fixture_identities",
            "input_identities", "condition_order", "soft_metric_order", "hard_metric_order", "support_metric",
            "contrast_order", "ablation_order", "length_band_order", "condition_metrics", "typed_support", "contrasts",
            "ablations", "bootstrap", "leave_one_group_out", "negative_controls", "silence", "schedules",
            "inventory_digests", "aggregate_symmetry_fingerprint", "development_gate_order", "development_gates",
            "development_advancement_passed", "zero_counts", "false_claims", canonical.SIGNATURE_FIELD,
        }
        if set(payload) != expected_keys or payload.get("schema") != STUDY_RESULT_SCHEMA or payload.get("schema_version") != 1:
            raise _fail("study_v4:result_schema")
        if not canonical.verify_domain_signature(RESULT_SIGNATURE_DOMAIN, payload):
            raise _fail("study_v4:result_signature")
        if payload.get("binding") != binding or payload.get("source_commit") != source_commit:
            raise _fail("study_v4:result_replay")
        if payload.get("protocol_identities") != expected_protocol_identities:
            raise _fail("study_v4:result_schema")
        evaluation = evaluate_development_bytes(
            manifest_bytes,
            development_bytes,
            binding=binding,
            source_commit=source_commit,
        )
        if render_result_bytes(evaluation) != result_bytes:
            raise _fail("study_v4:result_replay")
        return payload
    except LanguageMechanicsV4StudyError:
        raise
    except Exception:
        raise _fail("study_v4:type") from None
