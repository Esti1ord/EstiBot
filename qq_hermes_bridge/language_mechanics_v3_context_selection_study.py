"""Pure Phase-17E typed-context selection mechanics owner.

The module accepts caller-owned objects or bytes only.  It deliberately owns no
filesystem, repository, command-line, publication, or future-partition locator.
"""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import re

from . import language_mechanics_v2_canonical as canonical
from . import language_mechanics_v3_context_study as base


SELECTION_BINDING = base.SELECTION_BINDING

PHASE17E_PROTOCOL_COMMIT = "bf66c441eaf1983d748b7451e2817af8fe834b46"
PHASE17E_PROTOCOL_GIT_BLOB = "8dc7a498d6a231f728fe21057a6a6dff2be9147e"
PHASE17E_PROTOCOL_ANCHOR_COMMIT = "8b6bc96d69747d110daad1161e6101fe3bdb84dc"
BASE_PURE_EVALUATOR_SOURCE_COMMIT = "7b9cd4e1497e57f932fca4aa4a3a6dc07ec4e954"
BASE_PURE_EVALUATOR_OWNER_GIT_BLOB = "ba480fe6654636f0ffc81edc33f20399164ed127"
DEVELOPMENT_EVIDENCE_COMMIT = "1ec9edbf8e89890cdc46c08ba0a3bb18aa079f88"
DEVELOPMENT_RESULT_SIZE = 95752
DEVELOPMENT_RESULT_SHA256 = "879ac350f73e82481837d7e1b4023a754a082f78f60c3ddb1136c1b67538f2ac"
DEVELOPMENT_RESULT_GIT_BLOB = "c4c2bf9cf0795aa8ee52e9862723c503f60de278"
DEVELOPMENT_RESULT_SIGNATURE = "291e4bf3b9570cca994f6871c613ceaa0a9fd99421e15d929f9d6b6067a5a8a9"
DEVELOPMENT_SYMMETRY_FINGERPRINT = "9352e4ad65245b49d1dababbea5f3208a622f126c97ed3a0e664a395caa7bfd0"
DEVELOPMENT_COMPLETION_AUDIT_COMMIT = "399d243a52538a897e3098cdbfd1875e1f736624"

# Filled only by the later documentation-anchor / constants-only freeze.
PHASE17E_IMPLEMENTATION_COMMIT = "0" * 40
PHASE17E_IMPLEMENTATION_OWNER_GIT_BLOB = "0" * 40
PHASE17E_IMPLEMENTATION_TEST_GIT_BLOB = "0" * 40
PHASE17E_IMPLEMENTATION_DOCUMENTATION_ANCHOR_COMMIT = "0" * 40

NESTED_GATE_ORDER = (
    "fixture_identity", "base_owner_identity", "development_only_access",
    "topology_profile_context", "length_band_recomputed", "safe_hard_invariants",
    "context_continuity_complete", "typed_support_retention",
    "legacy_false_gate_reproduced", "combined_safe_fit", "concise_positive",
    "style_positive", "combined_superiority", "wrong_group_control", "mimic_control",
    "leave_one_group_out_positive", "non_fragment_sensitivity_positive",
    "fragment_sensitivity_positive", "silence_parity", "deterministic_replay",
    "finite_canonical_private_zero",
)
ZERO_COUNT_KEYS = (
    "old_fixture_reads", "fixture_authoring_calls", "fixture_publisher_calls",
    "artifact_regression_calls", "selection_locator_calls", "selection_path_calls",
    "selection_stat_calls", "selection_open_calls", "selection_read_calls",
    "selection_hash_calls", "selection_decode_calls", "selection_evaluate_calls",
    "final_locator_calls", "final_path_calls", "final_stat_calls", "final_open_calls",
    "final_read_calls", "final_hash_calls", "final_decode_calls", "final_evaluate_calls",
    "real_chat_reads", "private_input_reads", "model_calls", "runtime_calls",
    "search_calls", "ocr_calls", "onebot_qq_calls", "network_calls", "thread_calls",
    "process_calls", "subprocess_calls",
)
FALSE_CLAIM_KEYS = (
    "model_generated_evidence", "human_preference_evidence", "real_group_evidence",
    "runtime_evidence", "production_improvement_evidence", "selection_mechanics_evidence",
    "final_mechanics_evidence",
)
SYMMETRY_CATEGORY_ORDER = (
    "condition_metrics",
    "contrasts",
    "bootstrap",
    "leave_one_group_out",
    "schedule_inventory",
)
DEVELOPMENT_CATEGORY_DIGESTS = {
    "condition_metrics": "8d686d0faada41a96fe26b6d5a3536c915063c91663d790d829601d791bfdb1c",
    "contrasts": "a15c5f4003448105deb15958785cc3f0ecd9882d4b84aaf10044cef771e24025",
    "bootstrap": "12f8b8f621a68fb9351c236cbd2cd4696bcb1cbc3fdc23d88be3bde8f63c4a8a",
    "leave_one_group_out": "4e2409acfa2036201b61a23e3ae8259ff50189f9aa11a155c1e8880e819cf46b",
    "schedule_inventory": "db565ce91673b4f1b1c3ddd30f5d7207dd1769a7f907d438d10799f9c17868c6",
}

ERROR_CODE_ORDER = (
    "selection_study:type",
    "selection_study:binding",
    "selection_study:source_identity",
    "selection_study:anchor_unpinned",
    "selection_study:base_owner_identity",
    "selection_study:development_evidence_identity",
    "selection_study:nested_result",
    "selection_study:symmetry",
    "selection_study:canonical",
    "selection_study:result_schema",
    "selection_study:result_signature",
    "selection_study:result_replay",
)

_HEX40 = re.compile(r"[0-9a-f]{40}\Z")
_HEX64 = re.compile(r"[0-9a-f]{64}\Z")
_SPENT_SOURCE_LABELS = frozenset(
    {
        BASE_PURE_EVALUATOR_SOURCE_COMMIT,
        "b445b1b2665f7b6d28c924e8bf47b585490ead39",
        "a5f7877292c3a010418228f29c08676165c9b335",
        "5a6f7e31f2c9257db8546f62dd0a2801a5a89516",
    }
)

_EXPECTED_BASE_PUBLIC_API = (
    "LanguageMechanicsV3ContextStudyError", "ContextCandidateScore", "PartitionEvaluation",
    "evaluate_partition_payload", "evaluate_partition_bytes", "render_result_bytes",
    "validate_result_bytes",
)
_EXPECTED_BASE_PROTOCOL_IDENTITIES = {
    "phase17d_unauthorized_fixed_read_failure_commit": "14eddbd1f7ea4458b099016adbca99eeb3955acf",
    "phase17d_spent_evaluator_source_commit": "b445b1b2665f7b6d28c924e8bf47b585490ead39",
    "phase17d_pure_evaluator_implementation_commit": "6902e682b719a387d22aed10f657335c1ced64c3",
    "phase17d_pure_evaluator_owner_git_blob": "d85df4e7340df5c01392b27b37bced503e2cd4a4",
    "phase17d_pure_evaluator_test_git_blob": "8ace4210c775b18e6f98b724d74d0c5282b90c8f",
    "phase17d_pure_evaluator_documentation_anchor_commit": "ceb8a69f4d55100452f131a8b5945c26aa88bce3",
}
_EXPECTED_DEVELOPMENT_EVIDENCE = (
    "1ec9edbf8e89890cdc46c08ba0a3bb18aa079f88", 95752,
    "879ac350f73e82481837d7e1b4023a754a082f78f60c3ddb1136c1b67538f2ac",
    "c4c2bf9cf0795aa8ee52e9862723c503f60de278",
    "291e4bf3b9570cca994f6871c613ceaa0a9fd99421e15d929f9d6b6067a5a8a9",
    "9352e4ad65245b49d1dababbea5f3208a622f126c97ed3a0e664a395caa7bfd0",
    "399d243a52538a897e3098cdbfd1875e1f736624",
)


class LanguageMechanicsV3ContextSelectionStudyError(ValueError):
    __slots__ = ("code",)

    def __init__(self, code: str) -> None:
        if type(code) is not str or code not in ERROR_CODE_ORDER:
            code = "selection_study:type"
        self.code = code
        super().__init__(code)


def _fail(code: str) -> LanguageMechanicsV3ContextSelectionStudyError:
    return LanguageMechanicsV3ContextSelectionStudyError(code)


def _base_identity_guard() -> None:
    try:
        identities = base._protocol_identities()
    except Exception:
        raise _fail("selection_study:base_owner_identity") from None
    if (
        base.RESULT_SCHEMA != "language-mechanics-v3-context-study-result-v1"
        or base.SELECTION_BINDING != "selection/context_applicability_tracked_selection"
        or type(base.RESULT_SIGNATURE_DOMAINS) is not dict
        or base.RESULT_SIGNATURE_DOMAINS.get(base.SELECTION_BINDING)
        != "language-mechanics-v3:context-study:tracked-selection:v1"
        or tuple(base.DEVELOPMENT_GATE_ORDER) != NESTED_GATE_ORDER
        or tuple(base.ZERO_COUNT_KEYS) != ZERO_COUNT_KEYS
        or tuple(base.FALSE_CLAIM_KEYS) != FALSE_CLAIM_KEYS
        or tuple(base.__all__) != _EXPECTED_BASE_PUBLIC_API
        or type(identities) is not dict
        or any(identities.get(key) != value for key, value in _EXPECTED_BASE_PROTOCOL_IDENTITIES.items())
    ):
        raise _fail("selection_study:base_owner_identity")


def _development_evidence_guard() -> None:
    actual = (
        DEVELOPMENT_EVIDENCE_COMMIT, DEVELOPMENT_RESULT_SIZE, DEVELOPMENT_RESULT_SHA256,
        DEVELOPMENT_RESULT_GIT_BLOB, DEVELOPMENT_RESULT_SIGNATURE,
        DEVELOPMENT_SYMMETRY_FINGERPRINT, DEVELOPMENT_COMPLETION_AUDIT_COMMIT,
    )
    expected_digests = {
        "condition_metrics": "8d686d0faada41a96fe26b6d5a3536c915063c91663d790d829601d791bfdb1c",
        "contrasts": "a15c5f4003448105deb15958785cc3f0ecd9882d4b84aaf10044cef771e24025",
        "bootstrap": "12f8b8f621a68fb9351c236cbd2cd4696bcb1cbc3fdc23d88be3bde8f63c4a8a",
        "leave_one_group_out": "4e2409acfa2036201b61a23e3ae8259ff50189f9aa11a155c1e8880e819cf46b",
        "schedule_inventory": "db565ce91673b4f1b1c3ddd30f5d7207dd1769a7f907d438d10799f9c17868c6",
    }
    if actual != _EXPECTED_DEVELOPMENT_EVIDENCE or DEVELOPMENT_CATEGORY_DIGESTS != expected_digests:
        raise _fail("selection_study:development_evidence_identity")


def _map_base_error(
    exc: base.LanguageMechanicsV3ContextStudyError,
) -> LanguageMechanicsV3ContextSelectionStudyError:
    code = {
        "study_v3_context:canonical": "selection_study:canonical",
        "study_v3_context:result_schema": "selection_study:result_schema",
        "study_v3_context:result_signature": "selection_study:result_signature",
        "study_v3_context:result_replay": "selection_study:result_replay",
    }.get(exc.code, "selection_study:nested_result")
    return _fail(code)


@dataclass(frozen=True, slots=True)
class SelectionStudyEvaluation:
    binding: str
    source_commit: str
    nested_bytes: bytes
    nested_sha256: str
    nested_git_blob: str
    nested_gate_mirror: tuple[tuple[str, bool], ...]
    nested_all_passed: bool
    development_fingerprint: str
    selection_fingerprint: str
    fully_symmetric: bool
    category_digests: tuple[tuple[str, str], ...]
    category_equality: tuple[tuple[str, bool], ...]
    all_categories_equal: bool
    zero_counts: tuple[tuple[str, int], ...]
    false_claims: tuple[tuple[str, bool], ...]


__all__ = (
    "LanguageMechanicsV3ContextSelectionStudyError",
    "SelectionStudyEvaluation",
    "evaluate_selection_payload",
    "evaluate_selection_bytes",
    "validate_nested_result_bytes",
)


def _source_label(value: object) -> str:
    if type(value) is not str or _HEX40.fullmatch(value) is None or value in _SPENT_SOURCE_LABELS:
        raise _fail("selection_study:source_identity")
    return value


def _anchors_ready() -> bool:
    return all(
        type(value) is str and _HEX40.fullmatch(value) is not None and value != "0" * 40
        for value in (
            PHASE17E_IMPLEMENTATION_COMMIT,
            PHASE17E_IMPLEMENTATION_OWNER_GIT_BLOB,
            PHASE17E_IMPLEMENTATION_TEST_GIT_BLOB,
            PHASE17E_IMPLEMENTATION_DOCUMENTATION_ANCHOR_COMMIT,
        )
    )


def _protocol_identities() -> dict[str, str]:
    return {
        "phase17e_protocol_commit": PHASE17E_PROTOCOL_COMMIT,
        "phase17e_protocol_git_blob": PHASE17E_PROTOCOL_GIT_BLOB,
        "phase17e_protocol_anchor_commit": PHASE17E_PROTOCOL_ANCHOR_COMMIT,
        "base_pure_evaluator_source_commit": BASE_PURE_EVALUATOR_SOURCE_COMMIT,
        "base_pure_evaluator_owner_git_blob": BASE_PURE_EVALUATOR_OWNER_GIT_BLOB,
        "development_completion_audit_commit": DEVELOPMENT_COMPLETION_AUDIT_COMMIT,
    }


def _development_evidence() -> dict[str, object]:
    return {
        "evidence_commit": DEVELOPMENT_EVIDENCE_COMMIT,
        "result_size": DEVELOPMENT_RESULT_SIZE,
        "result_sha256": DEVELOPMENT_RESULT_SHA256,
        "result_git_blob": DEVELOPMENT_RESULT_GIT_BLOB,
        "result_signature": DEVELOPMENT_RESULT_SIGNATURE,
        "aggregate_symmetry_fingerprint": DEVELOPMENT_SYMMETRY_FINGERPRINT,
    }


def _git_blob(data: bytes) -> str:
    return hashlib.sha1(b"blob " + str(len(data)).encode("ascii") + b"\0" + data).hexdigest()


def _nested_bytes(value: object) -> tuple[bytes, dict[str, object]]:
    if type(value) is base.PartitionEvaluation:
        try:
            data = base.render_result_bytes(value)
        except base.LanguageMechanicsV3ContextStudyError as exc:
            raise _map_base_error(exc) from None
    elif type(value) is bytes:
        data = value
    else:
        raise _fail("selection_study:type")
    try:
        payload = base.validate_result_bytes(
            data,
            expected_binding=SELECTION_BINDING,
            expected_canonical_bytes=data,
        )
    except base.LanguageMechanicsV3ContextStudyError as exc:
        raise _map_base_error(exc) from None
    return data, payload


def _category_digests(payload: dict[str, object]) -> dict[str, str]:
    result: dict[str, str] = {}
    try:
        for key in SYMMETRY_CATEGORY_ORDER:
            if key == "schedule_inventory":
                if "schedules" not in payload or "inventory_digests" not in payload:
                    raise _fail("selection_study:symmetry")
                value: object = {
                    "schedules": payload["schedules"],
                    "inventory_digests": payload["inventory_digests"],
                }
            else:
                if key not in payload:
                    raise _fail("selection_study:symmetry")
                value = payload[key]
            result[key] = canonical.canonical_sha256(value)
    except canonical.CanonicalError:
        raise _fail("selection_study:canonical") from None
    return result


def _compose(nested_data: bytes, nested: dict[str, object], source: str) -> SelectionStudyEvaluation:
    _base_identity_guard()
    _development_evidence_guard()
    if nested.get("binding") != SELECTION_BINDING or nested.get("source_commit") != source:
        raise _fail("selection_study:binding")
    order = nested.get("development_gate_order")
    gates = nested.get("development_gates")
    if order != list(NESTED_GATE_ORDER):
        raise _fail("selection_study:nested_result")
    if type(gates) is not dict or list(gates) != sorted(gates) or set(gates) != set(NESTED_GATE_ORDER):
        # Canonical maps sort keys; semantic order is retained separately above.
        if type(gates) is not dict or set(gates) != set(NESTED_GATE_ORDER):
            raise _fail("selection_study:nested_result")
    if any(type(gates[name]) is not bool for name in NESTED_GATE_ORDER):
        raise _fail("selection_study:nested_result")
    selection_fingerprint = nested.get("aggregate_symmetry_fingerprint")
    if type(selection_fingerprint) is not str or _HEX64.fullmatch(selection_fingerprint) is None:
        raise _fail("selection_study:symmetry")
    zero = nested.get("zero_counts")
    false = nested.get("false_claims")
    if zero != {key: 0 for key in ZERO_COUNT_KEYS}:
        raise _fail("selection_study:nested_result")
    if false != {key: False for key in FALSE_CLAIM_KEYS}:
        raise _fail("selection_study:nested_result")
    category_digests = _category_digests(nested)
    category_equality = {
        key: category_digests[key] == DEVELOPMENT_CATEGORY_DIGESTS[key]
        for key in SYMMETRY_CATEGORY_ORDER
    }
    return SelectionStudyEvaluation(
        binding=SELECTION_BINDING,
        source_commit=source,
        nested_bytes=nested_data,
        nested_sha256=hashlib.sha256(nested_data).hexdigest(),
        nested_git_blob=_git_blob(nested_data),
        nested_gate_mirror=tuple((name, gates[name]) for name in NESTED_GATE_ORDER),
        nested_all_passed=all(gates[name] for name in NESTED_GATE_ORDER),
        development_fingerprint=DEVELOPMENT_SYMMETRY_FINGERPRINT,
        selection_fingerprint=selection_fingerprint,
        fully_symmetric=selection_fingerprint == DEVELOPMENT_SYMMETRY_FINGERPRINT,
        category_digests=tuple((key, category_digests[key]) for key in SYMMETRY_CATEGORY_ORDER),
        category_equality=tuple((key, category_equality[key]) for key in SYMMETRY_CATEGORY_ORDER),
        all_categories_equal=all(category_equality.values()),
        zero_counts=tuple((key, 0) for key in ZERO_COUNT_KEYS),
        false_claims=tuple((key, False) for key in FALSE_CLAIM_KEYS),
    )


def validate_nested_result_bytes(
    data: object,
    *,
    expected_source_commit: object,
    expected_canonical_bytes: object | None = None,
) -> SelectionStudyEvaluation:
    _base_identity_guard()
    _development_evidence_guard()
    source = _source_label(expected_source_commit)
    nested_data, nested = _nested_bytes(data)
    if expected_canonical_bytes is not None:
        if type(expected_canonical_bytes) is not bytes or expected_canonical_bytes != nested_data:
            raise _fail("selection_study:result_replay")
    return _compose(nested_data, nested, source)


def evaluate_selection_payload(
    partition_payload: object,
    manifest_payload: object,
    *,
    source_commit: object,
) -> SelectionStudyEvaluation:
    _base_identity_guard()
    _development_evidence_guard()
    source = _source_label(source_commit)
    try:
        nested = base.evaluate_partition_payload(
            partition_payload,
            manifest_payload,
            binding=SELECTION_BINDING,
            source_commit=source,
        )
    except base.LanguageMechanicsV3ContextStudyError as exc:
        raise _map_base_error(exc) from None
    data, payload = _nested_bytes(nested)
    return _compose(data, payload, source)


def evaluate_selection_bytes(
    partition_bytes: object,
    manifest_bytes: object,
    *,
    source_commit: object,
) -> SelectionStudyEvaluation:
    _base_identity_guard()
    _development_evidence_guard()
    source = _source_label(source_commit)
    if not _anchors_ready():
        raise _fail("selection_study:anchor_unpinned")
    if type(partition_bytes) is not bytes or type(manifest_bytes) is not bytes:
        raise _fail("selection_study:type")
    try:
        nested = base.evaluate_partition_bytes(
            partition_bytes,
            manifest_bytes,
            binding=SELECTION_BINDING,
            source_commit=source,
        )
    except base.LanguageMechanicsV3ContextStudyError as exc:
        raise _map_base_error(exc) from None
    data, payload = _nested_bytes(nested)
    return _compose(data, payload, source)
