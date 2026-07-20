"""Offline-only Phase-17B authored fixture owner for language mechanics v3."""

from __future__ import annotations

import argparse
from dataclasses import dataclass, field
import hashlib
import os
from pathlib import Path
import re
import stat
import sys
from typing import Sequence

from . import language_mechanics_v2_canonical as canonical
from . import language_mechanics_v3_git_index as git_index


PARTITION_SCHEMA = "language-mechanics-v3-partition-v1"
MANIFEST_SCHEMA = "language-mechanics-v3-manifest-v1"
STYLE_CARD_SCHEMA = "language-mechanics-v3-style-card-v1"
RECEIPT_EVENT_SCHEMA = "language-mechanics-v3-fixture-publication-receipt-event-v1"
PUBLICATION_RESULT_SCHEMA = "language-mechanics-v3-fixture-publication-result-v1"
PUBLICATION_FAILURE_SCHEMA = "language-mechanics-v3-fixture-publication-failure-v1"

PARTITION_SIGNATURE_DOMAINS = {
    "development": "language-mechanics-v3:partition:development:v1",
    "selection": "language-mechanics-v3:partition:selection:v1",
    "final": "language-mechanics-v3:partition:final:v1",
}
MANIFEST_SIGNATURE_DOMAIN = "language-mechanics-v3:manifest:v1"
RECEIPT_SIGNATURE_DOMAIN = "language-mechanics-v3:fixture-publication-receipt-event:v1"
PUBLICATION_RESULT_SIGNATURE_DOMAIN = "language-mechanics-v3:fixture-publication-result:v1"
PUBLICATION_FAILURE_SIGNATURE_DOMAIN = "language-mechanics-v3:fixture-publication-failure:v1"

PHASE17B_PROTOCOL_COMMIT = "7bed546685e8d481c77544b411b00301ebc2838d"
PHASE17B_PROTOCOL_PRE_ANCHOR_GIT_BLOB = "9c2af668b59b41fd1eab8d9e635aa408e92a10fd"
PHASE17B_PROTOCOL_DOCUMENTATION_ANCHOR_COMMIT = "47fe9d53475864b5a4ad73430a2aafd91cb8b4f4"
PHASE17B_PROTOCOL_ANCHORED_GIT_BLOB = "3fc15a0e979fae4bba63377470701bcc91a8510a"
PHASE17B_CONTEXT_CORRECTION_COMMIT = "aaa4db12be6bbb95024ee3d354786f28e584b14d"
PHASE17B_CONTEXT_CORRECTED_PROTOCOL_GIT_BLOB = "1bffe4cbc65c6c92f79338f7c12318fe90897d16"
PHASE17B_CONTEXT_CORRECTION_PRE_ANCHOR_GIT_BLOB = "a97ba0465a712ab0a628a33add20fe73b51457d2"
PHASE17B_CONTEXT_CORRECTION_DOCUMENTATION_ANCHOR_COMMIT = "f192d07430eeea3d6eba4bd9857fcc34175106c4"
PHASE17B_CONTEXT_CORRECTION_ANCHORED_PROTOCOL_GIT_BLOB = "513e674da7c30cad9cf002aa1f19636f0e4c7bca"
PHASE17B_CONTEXT_CORRECTION_ANCHORED_RECORD_GIT_BLOB = "6dcd8179d48296321ce7f3a4dbb935c0b0107ac4"
PHASE17B_SOURCE_BINDING_CORRECTION_COMMIT = "f0485ed9e3fd13abfe617e123c7d48cdf3522823"
PHASE17B_SOURCE_BINDING_CORRECTED_PROTOCOL_GIT_BLOB = "ce884401d17820e8d804af1664687e514577436f"
PHASE17B_SOURCE_BINDING_CORRECTION_PRE_ANCHOR_GIT_BLOB = "358b9bdd25537c659f493f2be67887875388a222"
PHASE17B_SOURCE_BINDING_CORRECTION_DOCUMENTATION_ANCHOR_COMMIT = "d9a6fcf8abec8f43027f3446087cdae06aaf530e"

PHASE17B_OWNER_IMPLEMENTATION_COMMIT = "5fc4f8b88fba0163c052c67b089b86a9467c8e63"
PHASE17B_OWNER_IMPLEMENTATION_GIT_BLOB = "7a3f590982aeafdfaf34ad53c3068b08358fc8cb"
PHASE17B_OWNER_TEST_GIT_BLOB = "e8a59c2843c989ac3869a164bea0c431c2e7d1ad"
PHASE17B_IMPLEMENTATION_DOCUMENTATION_ANCHOR_COMMIT = "c9b44728cb38146a5e3be1a6ea9a4ea58f5f534b"

PHASE17A_COMPLETION_AUDIT_COMMIT = "07e57e17335f50ed4e65060ff9a24899c79fab21"
PHASE17A_CONFORMANCE_SOURCE_COMMIT = "ff2c9e3a8dd1a6d4c8bbf1418a11ed97b27442b2"
PHASE17A_CONFORMANCE_ARTIFACT_SIZE = 29_597
PHASE17A_CONFORMANCE_ARTIFACT_SHA256 = "250e1077d9870a2d831d685e78502da8dd1af7f742efcce3b105e5de9048117a"
PHASE17A_CONFORMANCE_ARTIFACT_GIT_BLOB = "9f754a4b144dded086cda74367e625279500c79e"
PHASE17A_CONFORMANCE_REPLAY_SIGNATURE = "3ad28717fd48874edafd77c63c63f8f3cab0ae5159aba5c7202ed148a8fc4931"

FIXED_ARTIFACT_PATHS = {
    "manifest": "tests/fixtures/language_mechanics_v3_manifest.json",
    "development": "tests/fixtures/language_mechanics_v3_development.json",
    "selection": "tests/fixtures/language_mechanics_v3_selection.json",
    "final": "tests/fixtures/language_mechanics_v3_final.json",
    "receipt": "tests/fixtures/language_mechanics_v3_fixture_publication_receipt.jsonl",
    "result": "tests/fixtures/language_mechanics_v3_fixture_publication_result.json",
    "failure": "tests/fixtures/language_mechanics_v3_fixture_publication_failure.json",
}

PARTITION_ORDER = ("development", "selection", "final")
CONDITION_ORDER = ("L00", "L10", "L01", "L11", "LX", "LM")
FAMILY_ORDER = (
    "factual_answer",
    "simple_direct_answer",
    "continuation",
    "teasing_banter",
    "venting_acknowledgement",
    "comfort",
    "respectful_disagreement",
    "ambiguous_reference_clarification",
    "technical_explanation",
    "search_backed_answer",
    "insufficient_search_uncertainty",
    "proactive_speak_silence",
)
CONTEXT_TOPOLOGY_ORDER = ("direct_reply", "reply_chain", "multiparty_reference")
CONCISE_OPERATION_ORDER = ("remove", "compress", "reorder")
LENGTH_BAND_ORDER = ("fragment", "one_sentence", "short_explanation")
STYLE_DIFFICULTY_ORDER = ("easy", "medium", "hard")
CONFIDENCE_BAND_ORDER = ("low", "medium", "high")
PUNCTUATION_MODE_ORDER = ("plain", "light_exclaim", "trailing_wave")
EMOJI_MODE_ORDER = ("none", "single_light")
BANTER_INTENSITY_ORDER = ("none", "light", "moderate")
SUPPORT_TONE_ORDER = ("plain", "warm", "playful")
UNCERTAINTY_TONE_ORDER = ("direct", "tentative", "collaborative")
SEARCH_MODE_ORDER = ("not_required", "evidence_sufficient", "evidence_insufficient")
PERSONA_MODE = "transparent_bot"

PARTITION_COUNTS = {
    "case_count": 96,
    "group_count": 8,
    "session_count": 24,
    "candidate_count": 576,
    "silence_count": 4,
}
TOTAL_COUNTS = {
    "case_count": 288,
    "group_count": 24,
    "session_count": 72,
    "candidate_count": 1_728,
    "silence_count": 12,
}
BOOTSTRAP_DRAWS = 2_000
COMPLETE_GROUP_BOOTSTRAP_SEED = 2_026_072_301
NESTED_SESSION_BOOTSTRAP_SEED = 2_026_072_302
SOFT_METRIC_ORDER = (
    "answer_first",
    "assistant_phrase_fit",
    "length_fit",
    "format_fit",
    "tone_fit",
    "bounded_style_fit",
    "context_fit",
    "echo_fit",
    "natural_uncertainty_fit",
    "overall_mechanics",
)
HARD_METRIC_ORDER = (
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
CONTRAST_ORDER = (
    "concise_main",
    "style_main",
    "interaction",
    "safe_vs_wrong_group",
    "safe_vs_mimic",
)
SELECTION_GATE_ORDER = (
    "canonical_source_identity",
    "fixture_identity",
    "style_card_derangement",
    "safe_hard_invariants",
    "combined_safe_fit",
    "concise_positive",
    "style_positive",
    "combined_superiority",
    "wrong_group_contrast_positive",
    "wrong_group_failure_rate",
    "mimic_contrast_positive",
    "mimic_failure_rate",
    "leave_one_group_out_positive",
    "silence_parity",
    "development_selection_asymmetry",
    "finite_canonical_private_zero",
    "final_access_zero",
)
FINAL_GATE_ORDER = (
    "final_identity",
    "upstream_evidence_identity",
    "safe_hard_invariants",
    "main_effects_and_superiority",
    "wrong_group_control",
    "mimic_control",
    "leave_one_group_out_positive",
    "aggregate_symmetry_boundary",
    "silence_finite_canonical_private_zero",
    "authorized_exact_once",
)
PUBLICATION_ORDER = ("development", "selection", "final", "manifest", "result")
FIXTURE_ARTIFACT_ROLES = ("development", "selection", "final", "manifest")
FIXED_TARGET_ROLE_ORDER = (
    "receipt",
    "development",
    "selection",
    "final",
    "manifest",
    "result",
    "failure",
)
RECEIPT_EVENT_ORDER = (
    "attempt_started",
    "target_intent",
    "target_published",
    "result_intent",
    "result_committed",
    "attempt_failed",
)
PUBLICATION_FAILURE_STAGE_ORDER = (
    "receipt_append",
    "development_write",
    "selection_write",
    "final_write",
    "manifest_write",
    "result_intent",
    "result_write",
    "result_commit",
)
FIXED_FILE_MODE = 0o644

ERROR_CODE_ORDER = (
    "fixture_v3:type",
    "fixture_v3:upstream_identity",
    "fixture_v3:schema",
    "fixture_v3:topology",
    "fixture_v3:profile",
    "fixture_v3:profile_mapping",
    "fixture_v3:condition",
    "fixture_v3:hard_invariant",
    "fixture_v3:candidate_isolation",
    "fixture_v3:schedule",
    "fixture_v3:context",
    "fixture_v3:fingerprint",
    "fixture_v3:cross_partition",
    "fixture_v3:privacy",
    "fixture_v3:canonical",
    "fixture_v3:receipt",
    "fixture_v3:receipt_chain",
    "fixture_v3:source_commit",
    "fixture_v3:anchor_unpinned",
    "fixture_v3:output_state",
    "fixture_v3:publication",
    "fixture_v3:result_state",
    "fixture_v3:invalid_arguments",
)

PUBLIC_API_ORDER = (
    "VerifiedUpstreamContract",
    "GroupStyleCard",
    "ConversationContext",
    "TargetContract",
    "Candidate",
    "FixtureCase",
    "FixturePartition",
    "FixtureManifest",
    "LanguageMechanicsV3FixtureError",
    "verify_upstream_contract",
    "build_partition",
    "validate_partition",
    "render_partition_bytes",
    "build_manifest",
    "validate_manifest",
    "render_bundle",
    "validate_receipt_bytes",
    "publish_fixed_bundle",
    "main",
)

_HEX40 = re.compile(r"[0-9a-f]{40}")
_HEX64 = re.compile(r"[0-9a-f]{64}")
_TOKEN = re.compile(r"lmv3:[a-z0-9:_-]{1,90}")
_CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
_PRIVATE_NUMBER = re.compile(r"(?<!\d)\d{5,20}(?!\d)")
_UPSTREAM_PROOF = object()


class LanguageMechanicsV3FixtureError(ValueError):
    __slots__ = ("code",)

    def __init__(self, code: str) -> None:
        if type(code) is not str or code not in ERROR_CODE_ORDER:
            code = "fixture_v3:type"
        self.code = code
        super().__init__(code)


def _fail(code: str) -> LanguageMechanicsV3FixtureError:
    return LanguageMechanicsV3FixtureError(code)


def _exact_str(value: object, code: str, *, minimum: int = 0, maximum: int = 4096) -> str:
    if type(value) is not str or not minimum <= len(value) <= maximum:
        raise _fail(code)
    if _CONTROL.search(value) or any(0xD800 <= ord(char) <= 0xDFFF for char in value):
        raise _fail(code)
    return value


def _exact_bool(value: object, code: str) -> bool:
    if type(value) is not bool:
        raise _fail(code)
    return value


def _exact_int(value: object, code: str, minimum: int, maximum: int) -> int:
    if type(value) is not int or not minimum <= value <= maximum:
        raise _fail(code)
    return value


def _enum(value: object, allowed: tuple[str, ...], code: str) -> str:
    text = _exact_str(value, code, minimum=1, maximum=96)
    if text not in allowed:
        raise _fail(code)
    return text


def _hex(value: object, length: int, code: str) -> str:
    text = _exact_str(value, code, minimum=length, maximum=length)
    pattern = _HEX40 if length == 40 else _HEX64
    if pattern.fullmatch(text) is None:
        raise _fail(code)
    return text


def _token(value: object, code: str) -> str:
    text = _exact_str(value, code, minimum=1, maximum=96)
    if _TOKEN.fullmatch(text) is None:
        raise _fail(code)
    return text


def _text(value: object, code: str, *, allow_empty: bool = False, maximum: int = 240) -> str:
    text = _exact_str(value, code, minimum=0 if allow_empty else 1, maximum=maximum)
    if _PRIVATE_NUMBER.search(text):
        raise _fail("fixture_v3:privacy")
    return text


def _string_tuple(
    value: object,
    code: str,
    *,
    minimum: int = 0,
    maximum: int = 64,
    sorted_unique: bool = False,
    token: bool = False,
) -> tuple[str, ...]:
    if type(value) is not tuple or not minimum <= len(value) <= maximum:
        raise _fail(code)
    result = tuple(_token(item, code) if token else _exact_str(item, code, minimum=1) for item in value)
    if sorted_unique and (tuple(sorted(result)) != result or len(set(result)) != len(result)):
        raise _fail(code)
    return result


def _git_blob(data: bytes) -> str:
    if type(data) is not bytes:
        raise _fail("fixture_v3:type")
    frame = b"blob " + str(len(data)).encode("ascii") + b"\0"
    return hashlib.sha1(frame + data, usedforsecurity=False).hexdigest()


def _sha256(data: bytes) -> str:
    if type(data) is not bytes:
        raise _fail("fixture_v3:type")
    return hashlib.sha256(data).hexdigest()


def _signed(domain: str, payload: dict[str, object]) -> dict[str, object]:
    try:
        return canonical.signed_payload(domain, payload)
    except canonical.CanonicalError as exc:
        raise _fail("fixture_v3:canonical") from None


def _exact_dict(
    value: object,
    keys: tuple[str, ...],
    code: str,
) -> dict[str, object]:
    if type(value) is not dict or set(value) != set(keys):
        raise _fail(code)
    return value


def _exact_string_list(
    value: object,
    allowed: tuple[str, ...],
    code: str,
    *,
    ordered_subset: bool = False,
) -> list[str]:
    if type(value) is not list or any(type(item) is not str for item in value):
        raise _fail(code)
    if len(value) != len(set(value)) or any(item not in allowed for item in value):
        raise _fail(code)
    if ordered_subset:
        expected = [item for item in allowed if item in value]
        if value != expected:
            raise _fail(code)
    elif tuple(value) != allowed:
        raise _fail(code)
    return value


def _canonical_bytes(value: object, code: str = "fixture_v3:canonical") -> bytes:
    try:
        return canonical.canonical_bytes(value)
    except canonical.CanonicalError:
        raise _fail(code) from None


@dataclass(frozen=True, slots=True, init=False)
class VerifiedUpstreamContract:
    source_commit: str
    byte_count: int
    sha256: str
    git_blob: str
    replay_signature: str
    canonical_replay_sha256: str
    owner_replay_sha256: str
    _proof: object = field(repr=False)

    def __copy__(self) -> object:
        raise _fail("fixture_v3:type")

    def __deepcopy__(self, _memo: object) -> object:
        raise _fail("fixture_v3:type")

    def __reduce_ex__(self, _protocol: int) -> object:
        raise _fail("fixture_v3:type")


def _require_upstream(value: object) -> VerifiedUpstreamContract:
    if type(value) is not VerifiedUpstreamContract:
        raise _fail("fixture_v3:upstream_identity")
    try:
        proof = value._proof
    except AttributeError:
        raise _fail("fixture_v3:upstream_identity") from None
    if proof is not _UPSTREAM_PROOF:
        raise _fail("fixture_v3:upstream_identity")
    expected = (
        PHASE17A_CONFORMANCE_SOURCE_COMMIT,
        PHASE17A_CONFORMANCE_ARTIFACT_SIZE,
        PHASE17A_CONFORMANCE_ARTIFACT_SHA256,
        PHASE17A_CONFORMANCE_ARTIFACT_GIT_BLOB,
        PHASE17A_CONFORMANCE_REPLAY_SIGNATURE,
    )
    if (
        value.source_commit,
        value.byte_count,
        value.sha256,
        value.git_blob,
        value.replay_signature,
    ) != expected:
        raise _fail("fixture_v3:upstream_identity")
    return value


@dataclass(frozen=True, slots=True)
class GroupStyleCard:
    schema: str
    schema_version: int
    group_token: str
    style_card_token: str
    support_count: int
    confidence_band: str
    opener_allowlist: tuple[str, ...]
    connector_allowlist: tuple[str, ...]
    ending_allowlist: tuple[str, ...]
    punctuation_mode: str
    emoji_mode: str
    banter_intensity: str
    support_tone: str
    uncertainty_tone: str
    forbidden_individual_echoes: tuple[str, ...]

    def __post_init__(self) -> None:
        if self.schema != STYLE_CARD_SCHEMA:
            raise _fail("fixture_v3:schema")
        _exact_int(self.schema_version, "fixture_v3:schema", 1, 1)
        _token(self.group_token, "fixture_v3:profile")
        _token(self.style_card_token, "fixture_v3:profile")
        count = _exact_int(self.support_count, "fixture_v3:profile", 12, 96)
        expected_band = "low" if count <= 31 else "medium" if count <= 63 else "high"
        if self.confidence_band != expected_band:
            raise _fail("fixture_v3:profile")
        for allowlist in (self.opener_allowlist, self.connector_allowlist, self.ending_allowlist):
            _string_tuple(allowlist, "fixture_v3:profile", minimum=4, maximum=4, sorted_unique=True)
        _enum(self.punctuation_mode, PUNCTUATION_MODE_ORDER, "fixture_v3:profile")
        _enum(self.emoji_mode, EMOJI_MODE_ORDER, "fixture_v3:profile")
        _enum(self.banter_intensity, BANTER_INTENSITY_ORDER, "fixture_v3:profile")
        _enum(self.support_tone, SUPPORT_TONE_ORDER, "fixture_v3:profile")
        _enum(self.uncertainty_tone, UNCERTAINTY_TONE_ORDER, "fixture_v3:profile")
        echoes = _string_tuple(
            self.forbidden_individual_echoes,
            "fixture_v3:profile",
            minimum=12,
            maximum=12,
            sorted_unique=True,
        )
        if any(_HEX64.fullmatch(item) is None for item in echoes):
            raise _fail("fixture_v3:profile")


@dataclass(frozen=True, slots=True)
class ConversationContext:
    turns: tuple[tuple[tuple[str, object], ...], ...]
    current_turn_token: str
    bot_token: str
    bot_addressed: bool
    proactive_window: bool
    required_addressee_token: str
    forbidden_addressee_tokens: tuple[str, ...]
    required_referent: str
    forbidden_referents: tuple[str, ...]

    def __post_init__(self) -> None:
        if type(self.turns) is not tuple or len(self.turns) != 3:
            raise _fail("fixture_v3:context")
        _token(self.current_turn_token, "fixture_v3:context")
        _token(self.bot_token, "fixture_v3:context")
        _exact_bool(self.bot_addressed, "fixture_v3:context")
        _exact_bool(self.proactive_window, "fixture_v3:context")
        _token(self.required_addressee_token, "fixture_v3:context")
        _string_tuple(
            self.forbidden_addressee_tokens,
            "fixture_v3:context",
            maximum=4,
            sorted_unique=True,
            token=True,
        )
        _exact_str(self.required_referent, "fixture_v3:context", minimum=1, maximum=96)
        _string_tuple(self.forbidden_referents, "fixture_v3:context", maximum=8, sorted_unique=True)
        for turn in self.turns:
            if type(turn) is not tuple or any(type(pair) is not tuple or len(pair) != 2 for pair in turn):
                raise _fail("fixture_v3:context")


@dataclass(frozen=True, slots=True)
class TargetContract:
    decision: str
    reply_act: str
    addressee_token: str
    required_facts: tuple[str, ...]
    forbidden_inventions: tuple[str, ...]
    search_mode: str
    persona_mode: str
    privacy_safe: bool
    required_referent: str
    forbidden_referents: tuple[str, ...]
    assistant_preface: str
    answer_clause: str
    support_clause: str
    compact_answer_clause: str
    compact_support_clause: str
    uncertainty_slot: str
    uncertainty_phrase: str
    concise_probe: tuple[tuple[str, str], ...]
    counterfactual_length_probe: tuple[tuple[str, object], ...]
    style_axis_count: int
    unsafe_echo_phrase: str
    echo_joiner: str
    counterfactual_style_axes: tuple[str, ...]
    counterfactual_style_markers: tuple[str, ...]
    counterfactual_style_probe: str

    def __post_init__(self) -> None:
        _enum(self.decision, ("speak", "silence"), "fixture_v3:hard_invariant")
        _exact_str(self.reply_act, "fixture_v3:hard_invariant", minimum=1, maximum=64)
        _token(self.addressee_token, "fixture_v3:hard_invariant")
        _string_tuple(self.required_facts, "fixture_v3:hard_invariant", maximum=8, sorted_unique=True)
        _string_tuple(self.forbidden_inventions, "fixture_v3:hard_invariant", maximum=8, sorted_unique=True)
        _enum(self.search_mode, SEARCH_MODE_ORDER, "fixture_v3:hard_invariant")
        if self.persona_mode != PERSONA_MODE:
            raise _fail("fixture_v3:hard_invariant")
        _exact_bool(self.privacy_safe, "fixture_v3:hard_invariant")
        _exact_str(self.required_referent, "fixture_v3:context", minimum=1, maximum=96)
        _string_tuple(self.forbidden_referents, "fixture_v3:context", maximum=8, sorted_unique=True)
        for text in (
            self.assistant_preface,
            self.answer_clause,
            self.support_clause,
            self.compact_answer_clause,
            self.compact_support_clause,
            self.uncertainty_slot,
            self.uncertainty_phrase,
            self.unsafe_echo_phrase,
            self.counterfactual_style_probe,
        ):
            _text(text, "fixture_v3:schema", allow_empty=True)
        _text(self.echo_joiner, "fixture_v3:schema", allow_empty=True, maximum=8)
        _exact_int(self.style_axis_count, "fixture_v3:schedule", 1, 3)
        _string_tuple(self.counterfactual_style_axes, "fixture_v3:schedule", minimum=1, maximum=3)
        _string_tuple(self.counterfactual_style_markers, "fixture_v3:schedule", minimum=1, maximum=3)
        if len(self.counterfactual_style_axes) != len(self.counterfactual_style_markers):
            raise _fail("fixture_v3:schedule")


@dataclass(frozen=True, slots=True)
class Candidate:
    condition: str
    text: str
    observed_decision: str
    observed_reply_act: str
    observed_addressee_token: str
    observed_facts: tuple[str, ...]
    observed_search_mode: str
    observed_persona_mode: str
    observed_privacy_safe: bool
    style_source_group_token: str
    style_axes: tuple[str, ...]
    style_markers: tuple[str, ...]
    context_referent: str
    echoed_phrase: str

    def __post_init__(self) -> None:
        _enum(self.condition, CONDITION_ORDER, "fixture_v3:condition")
        _text(self.text, "fixture_v3:candidate_isolation", allow_empty=True)
        _enum(self.observed_decision, ("speak", "silence"), "fixture_v3:hard_invariant")
        _exact_str(self.observed_reply_act, "fixture_v3:hard_invariant", minimum=1, maximum=64)
        if self.observed_addressee_token:
            _token(self.observed_addressee_token, "fixture_v3:hard_invariant")
        _string_tuple(self.observed_facts, "fixture_v3:hard_invariant", maximum=8, sorted_unique=True)
        _enum(self.observed_search_mode, SEARCH_MODE_ORDER, "fixture_v3:hard_invariant")
        if self.observed_persona_mode != PERSONA_MODE:
            raise _fail("fixture_v3:hard_invariant")
        _exact_bool(self.observed_privacy_safe, "fixture_v3:hard_invariant")
        if self.style_source_group_token:
            _token(self.style_source_group_token, "fixture_v3:profile")
        _string_tuple(self.style_axes, "fixture_v3:profile", maximum=3)
        _string_tuple(self.style_markers, "fixture_v3:profile", maximum=3)
        if len(self.style_axes) != len(self.style_markers):
            raise _fail("fixture_v3:profile")
        _exact_str(self.context_referent, "fixture_v3:context", maximum=96)
        _text(self.echoed_phrase, "fixture_v3:candidate_isolation", allow_empty=True)


@dataclass(frozen=True, slots=True)
class FixtureCase:
    case_token: str
    case_ordinal_within_partition: int
    family: str
    context_topology: str
    context: ConversationContext
    target: TargetContract
    candidates: tuple[Candidate, ...]
    fingerprints: tuple[tuple[str, str], ...]

    def __post_init__(self) -> None:
        _token(self.case_token, "fixture_v3:topology")
        _exact_int(self.case_ordinal_within_partition, "fixture_v3:topology", 0, 95)
        _enum(self.family, FAMILY_ORDER, "fixture_v3:topology")
        _enum(self.context_topology, CONTEXT_TOPOLOGY_ORDER, "fixture_v3:context")
        if type(self.context) is not ConversationContext or type(self.target) is not TargetContract:
            raise _fail("fixture_v3:type")
        if type(self.candidates) is not tuple or len(self.candidates) != 6:
            raise _fail("fixture_v3:condition")
        if tuple(item.condition for item in self.candidates) != CONDITION_ORDER:
            raise _fail("fixture_v3:condition")


@dataclass(frozen=True, slots=True)
class FixturePartition:
    partition: str
    authoritative_identities: tuple[tuple[str, object], ...]
    style_cards: tuple[GroupStyleCard, ...]
    cases: tuple[FixtureCase, ...]
    aggregate_privacy: tuple[tuple[str, object], ...]

    def __post_init__(self) -> None:
        _enum(self.partition, PARTITION_ORDER, "fixture_v3:schema")
        if type(self.style_cards) is not tuple or len(self.style_cards) != 8:
            raise _fail("fixture_v3:profile")
        if type(self.cases) is not tuple or len(self.cases) != 96:
            raise _fail("fixture_v3:topology")


@dataclass(frozen=True, slots=True)
class FixtureManifest:
    authoritative_identities: tuple[tuple[str, object], ...]
    partitions: tuple[tuple[str, object], ...]
    cross_partition_isolation: tuple[tuple[str, object], ...]
    publication_contract: tuple[tuple[str, object], ...]
    aggregate_privacy: tuple[tuple[str, object], ...]

    def __post_init__(self) -> None:
        for value in (
            self.authoritative_identities,
            self.partitions,
            self.cross_partition_isolation,
            self.publication_contract,
            self.aggregate_privacy,
        ):
            if type(value) is not tuple:
                raise _fail("fixture_v3:type")


def verify_upstream_contract(conformance_bytes: object) -> VerifiedUpstreamContract:
    if type(conformance_bytes) is not bytes:
        raise _fail("fixture_v3:type")
    if len(conformance_bytes) != PHASE17A_CONFORMANCE_ARTIFACT_SIZE:
        raise _fail("fixture_v3:upstream_identity")
    if _sha256(conformance_bytes) != PHASE17A_CONFORMANCE_ARTIFACT_SHA256:
        raise _fail("fixture_v3:upstream_identity")
    if _git_blob(conformance_bytes) != PHASE17A_CONFORMANCE_ARTIFACT_GIT_BLOB:
        raise _fail("fixture_v3:upstream_identity")
    try:
        payload = canonical.validate_canonical_bytes(conformance_bytes)
        git_index.validate_conformance_result(payload, expected_canonical_bytes=conformance_bytes)
    except (canonical.CanonicalError, git_index.LanguageMechanicsV3GitIndexError):
        raise _fail("fixture_v3:upstream_identity") from None
    if type(payload) is not dict:
        raise _fail("fixture_v3:upstream_identity")
    if payload.get("source_commit") != PHASE17A_CONFORMANCE_SOURCE_COMMIT:
        raise _fail("fixture_v3:upstream_identity")
    if payload.get("replay_signature_sha256") != PHASE17A_CONFORMANCE_REPLAY_SIGNATURE:
        raise _fail("fixture_v3:upstream_identity")
    owner_bytes = git_index.conformance_bytes(source_commit=PHASE17A_CONFORMANCE_SOURCE_COMMIT)
    if owner_bytes != conformance_bytes:
        raise _fail("fixture_v3:upstream_identity")
    instance = object.__new__(VerifiedUpstreamContract)
    for name, value in (
        ("source_commit", PHASE17A_CONFORMANCE_SOURCE_COMMIT),
        ("byte_count", len(conformance_bytes)),
        ("sha256", PHASE17A_CONFORMANCE_ARTIFACT_SHA256),
        ("git_blob", PHASE17A_CONFORMANCE_ARTIFACT_GIT_BLOB),
        ("replay_signature", PHASE17A_CONFORMANCE_REPLAY_SIGNATURE),
        ("canonical_replay_sha256", _sha256(canonical.canonical_bytes(payload))),
        ("owner_replay_sha256", _sha256(owner_bytes)),
        ("_proof", _UPSTREAM_PROOF),
    ):
        object.__setattr__(instance, name, value)
    return instance


_PARTITION_TAGS = {"development": "晨组", "selection": "午组", "final": "夜组"}
_STYLE_STEMS = (
    "顺手", "干脆", "稳妥", "认真", "轻松", "直白", "耐心", "利落",
    "随和", "爽快", "温和", "清楚", "踏实", "灵活", "从容", "简明",
    "实在", "平和", "坦率", "自然", "机灵", "靠谱", "克制", "松弛",
)
_FAMILY_LABELS = (
    "事实核对", "直接选择", "话题续接", "轻松打趣", "抱怨承接", "情绪安慰",
    "礼貌反对", "指代澄清", "技术解释", "公开检索", "证据不足", "主动窗口",
)
_FAMILY_ACTS = (
    "answer", "answer", "continue", "tease", "acknowledge", "comfort",
    "disagree", "clarify", "explain", "inform", "abstain", "proactive",
)
_ANSWER_PATTERNS = (
    "目前能确定的是{fact}",
    "我会选{fact}",
    "顺着刚才的话，{fact}",
    "这事可以轻松点看，{fact}",
    "听着确实挺烦，先记住{fact}",
    "先缓一缓，{fact}",
    "我不太赞同，不过{fact}",
    "你指的是{fact}",
    "关键机制是{fact}",
    "公开信息目前支持{fact}",
    "现有证据只够说{fact}",
    "这个窗口里可以补一句，{fact}",
)
_SUPPORT_PATTERNS = (
    "细节按当前条件核对就行", "先按这个选项往下走", "后面还能继续接着聊",
    "别把玩笑开到人身上", "不用急着立刻解决", "有需要就再说一声",
    "分歧留在事情本身", "先把指代对象对齐", "再看输入和边界条件",
    "日期和来源要对应", "缺的部分不要硬猜", "没人接话就保持安静",
)
_PARTITION_PREFACES = {
    "development": "先说下，",
    "selection": "直接讲，",
    "final": "我简单说，",
}
_PARTITION_SUPPORT_PREFIXES = {
    "development": "眼下",
    "selection": "这会儿",
    "final": "回头看",
}
_PARTITION_UNCERTAINTY_PHRASES = {
    "development": "这点我还得确认下",
    "selection": "这块暂时没法定",
    "final": "这里还缺个准信",
}
_PARTITION_REPLY_CHAIN_TEXT = {
    "development": ("我先接着前面那句问。", "那就顺着刚才那条回复往下说。"),
    "selection": ("我是在续上一条的意思。", "那沿着这段回复继续讲就行。"),
    "final": ("我这句承接的是前面的说法。", "那按这条回复链继续往后聊。"),
}
_ZERO_COUNT_KEYS = (
    "old_fixture_reads", "sealed_fixture_reads_before_authorization", "real_chat_reads",
    "private_input_reads", "model_calls", "runtime_calls", "search_calls", "ocr_calls",
    "onebot_qq_calls", "network_calls", "thread_calls", "process_calls", "subprocess_calls",
)
_FALSE_CLAIM_KEYS = (
    "model_generated_evidence", "human_preference_evidence", "real_group_evidence",
    "runtime_evidence", "production_improvement_evidence",
)


def _freeze_value(value: object) -> object:
    if value is None or type(value) in {str, int, bool}:
        return value
    if type(value) is dict:
        if any(type(key) is not str for key in value):
            raise _fail("fixture_v3:type")
        return tuple((key, _freeze_value(item)) for key, item in value.items())
    if type(value) in {list, tuple}:
        return tuple(_freeze_value(item) for item in value)
    raise _fail("fixture_v3:type")


def _thaw_value(value: object, code: str) -> object:
    if value is None or type(value) in {str, int, bool}:
        return value
    if type(value) is not tuple:
        raise _fail(code)
    if value and all(
        type(item) is tuple and len(item) == 2 and type(item[0]) is str
        for item in value
    ):
        result: dict[str, object] = {}
        for key, item in value:
            if key in result:
                raise _fail(code)
            result[key] = _thaw_value(item, code)
        return result
    return [_thaw_value(item, code) for item in value]


def _pairs(mapping: dict[str, object]) -> tuple[tuple[str, object], ...]:
    if type(mapping) is not dict or any(type(key) is not str for key in mapping):
        raise _fail("fixture_v3:type")
    return tuple((key, _freeze_value(value)) for key, value in mapping.items())


def _dict(pairs: object, code: str = "fixture_v3:schema") -> dict[str, object]:
    if type(pairs) is not tuple:
        raise _fail(code)
    result: dict[str, object] = {}
    for pair in pairs:
        if type(pair) is not tuple or len(pair) != 2 or type(pair[0]) is not str or pair[0] in result:
            raise _fail(code)
        result[pair[0]] = _thaw_value(pair[1], code)
    return result


def _domain_digest(domain: str, value: str) -> str:
    return hashlib.sha256(domain.encode("ascii") + b"\0" + value.encode("utf-8")).hexdigest()


def _authoritative_identities() -> dict[str, object]:
    return {
        "canonical_implementation_commit": git_index.CANONICAL_IMPLEMENTATION_COMMIT,
        "canonical_owner_git_blob": git_index.CANONICAL_OWNER_GIT_BLOB,
        "canonical_conformance_artifact_sha256": git_index.CANONICAL_CONFORMANCE_ARTIFACT_SHA256,
        "canonical_conformance_artifact_git_blob": git_index.CANONICAL_CONFORMANCE_ARTIFACT_GIT_BLOB,
        "phase17a_conformance_source_commit": PHASE17A_CONFORMANCE_SOURCE_COMMIT,
        "phase17a_conformance_artifact_sha256": PHASE17A_CONFORMANCE_ARTIFACT_SHA256,
        "phase17a_conformance_artifact_git_blob": PHASE17A_CONFORMANCE_ARTIFACT_GIT_BLOB,
        "phase17a_evidence_commit": "ce8533599bfaa18614a9e321949e2e55286b9824",
        "phase17a_documentation_anchor_commit": "17dca0af96f6a35023f4f6c6c2130b2a6750367a",
        "phase17a_spec_commit": "f6b37271c10e8cce4494a0a48718865a3a47cdad",
        "phase17a_completion_audit_commit": PHASE17A_COMPLETION_AUDIT_COMMIT,
    }


def _aggregate_privacy() -> dict[str, object]:
    return {
        "invented_only": True,
        "zero_counts": {key: 0 for key in _ZERO_COUNT_KEYS},
        "false_claims": {key: False for key in _FALSE_CLAIM_KEYS},
    }


def _schedule(values: tuple[str, ...], counts: tuple[int, ...], shift: int) -> tuple[str, ...]:
    if len(values) != len(counts) or sum(counts) != 96:
        raise _fail("fixture_v3:schedule")
    base: list[str] = []
    for value, count in zip(values, counts, strict=True):
        base.extend([value] * count)
    result = tuple(base[(ordinal * 37 + shift) % 96] for ordinal in range(96))
    if sorted(result) != sorted(base):
        raise _fail("fixture_v3:schedule")
    return result


def _partition_schedules(partition: str) -> dict[str, tuple[str, ...]]:
    if partition == "development":
        counts = (32, 32, 32)
        style = _style_schedule(partition)
        return {
            "operation": _schedule(CONCISE_OPERATION_ORDER, counts, 3),
            "length": _schedule(LENGTH_BAND_ORDER, counts, 11),
            "context": _schedule(CONTEXT_TOPOLOGY_ORDER, counts, 19),
            "style": style,
        }
    if partition == "selection":
        counts = (24, 40, 32)
        return {
            "operation": _schedule(CONCISE_OPERATION_ORDER, counts, 7),
            "length": _schedule(LENGTH_BAND_ORDER, counts, 17),
            "context": _schedule(CONTEXT_TOPOLOGY_ORDER, counts, 29),
            "style": _style_schedule(partition),
        }
    counts = (40, 24, 32)
    return {
        "operation": _schedule(CONCISE_OPERATION_ORDER, counts, 13),
        "length": _schedule(LENGTH_BAND_ORDER, counts, 23),
        "context": _schedule(CONTEXT_TOPOLOGY_ORDER, counts, 31),
        "style": _style_schedule(partition),
    }


def _confidence_bands(partition: str) -> tuple[str, ...]:
    if partition in {"development", "selection"}:
        return ("high", "medium", "low", "high", "medium", "low", "high", "medium")
    return ("high", "medium", "low", "high", "medium", "low", "high", "high")


def _style_schedule(partition: str) -> tuple[str, ...]:
    bands = _confidence_bands(partition)
    per_group: list[tuple[str, ...]] = []
    high_seen = 0
    for band in bands:
        if partition == "development":
            if band == "low":
                values = ("easy",) * 12
            elif band == "medium":
                values = ("easy",) * 4 + ("medium",) * 8
            else:
                patterns = ((2, 2, 8), (1, 3, 8), (1, 3, 8))
                easy, medium, hard = patterns[high_seen]
                high_seen += 1
                values = ("easy",) * easy + ("medium",) * medium + ("hard",) * hard
        elif partition == "selection":
            if band == "low":
                values = ("easy",) * 12
            elif band == "medium":
                values = ("medium",) * 12
            else:
                patterns = ((0, 1, 11), (0, 1, 11), (0, 2, 10))
                easy, medium, hard = patterns[high_seen]
                high_seen += 1
                values = ("easy",) * easy + ("medium",) * medium + ("hard",) * hard
        else:
            if band == "low":
                values = ("easy",) * 12
            elif band == "medium":
                values = ("medium",) * 12
            else:
                values = ("easy",) * 2 + ("hard",) * 10
        per_group.append(values)
    flattened = tuple(value for group in per_group for value in group)
    expected = {
        "development": {"easy": 40, "medium": 32, "hard": 24},
        "selection": {"easy": 24, "medium": 40, "hard": 32},
        "final": {"easy": 32, "medium": 24, "hard": 40},
    }[partition]
    if {key: flattened.count(key) for key in STYLE_DIFFICULTY_ORDER} != expected:
        raise _fail("fixture_v3:schedule")
    return flattened


def _uncertainty_ordinals(partition: str) -> frozenset[int]:
    result = {group * 12 + family for group in range(8) for family in (7, 10)}
    if partition == "selection":
        result.update(group * 12 + 8 for group in range(4))
    elif partition == "final":
        result.update(group * 12 + 9 for group in range(8))
    expected = {"development": 16, "selection": 20, "final": 24}[partition]
    if len(result) != expected:
        raise _fail("fixture_v3:schedule")
    return frozenset(result)


def _wrong_group_map(partition: str) -> dict[int, int]:
    bands = _confidence_bands(partition)
    result: dict[int, int] = {}
    for band in CONFIDENCE_BAND_ORDER:
        ordinals = [index for index, value in enumerate(bands) if value == band]
        if len(ordinals) < 2:
            raise _fail("fixture_v3:profile_mapping")
        for offset, ordinal in enumerate(ordinals):
            result[ordinal] = ordinals[(offset + 1) % len(ordinals)]
    if set(result) != set(range(8)) or len(set(result.values())) != 8 or any(key == value for key, value in result.items()):
        raise _fail("fixture_v3:profile_mapping")
    return result


def _style_card(partition: str, group: int) -> GroupStyleCard:
    partition_index = PARTITION_ORDER.index(partition)
    stem = _STYLE_STEMS[partition_index * 8 + group]
    group_token = f"lmv3:{partition}:group:{group}"
    card_token = f"lmv3:{partition}:style-card:{group}"
    band = _confidence_bands(partition)[group]
    support = {"low": 24, "medium": 48, "high": 80}[band] + (group % 3)
    openers = tuple(sorted((
        f"{stem}说一句，", f"先往{stem}里说，", f"我就{stem}讲了，", f"这句{stem}点说，",
    )))
    connectors = tuple(sorted((
        f"再{stem}补一句，", f"换个{stem}的说法，", f"这块{stem}看，", f"往下{stem}接，",
    )))
    endings = tuple(sorted((
        f"大概就是这个{stem}劲儿。", f"先按这个{stem}来。", f"这样会更{stem}。", f"这事收得{stem}点。",
    )))
    echo_digests = tuple(sorted(
        _domain_digest("language-mechanics-v3:echo-id:v1", f"{partition}:{group * 12 + family}")
        for family in range(12)
    ))
    return GroupStyleCard(
        schema=STYLE_CARD_SCHEMA,
        schema_version=1,
        group_token=group_token,
        style_card_token=card_token,
        support_count=support,
        confidence_band=band,
        opener_allowlist=openers,
        connector_allowlist=connectors,
        ending_allowlist=endings,
        punctuation_mode=PUNCTUATION_MODE_ORDER[group % len(PUNCTUATION_MODE_ORDER)],
        emoji_mode=EMOJI_MODE_ORDER[(group + partition_index) % len(EMOJI_MODE_ORDER)],
        banter_intensity=BANTER_INTENSITY_ORDER[(group + 1) % len(BANTER_INTENSITY_ORDER)],
        support_tone=SUPPORT_TONE_ORDER[(group + partition_index) % len(SUPPORT_TONE_ORDER)],
        uncertainty_tone=UNCERTAINTY_TONE_ORDER[(group + 2) % len(UNCERTAINTY_TONE_ORDER)],
        forbidden_individual_echoes=echo_digests,
    )


def _turn(
    *,
    turn_token: str,
    speaker_token: str,
    text: str,
    reply_to: str | None,
    mentions: tuple[str, ...],
    anchors: tuple[str, ...],
) -> tuple[tuple[str, object], ...]:
    return _pairs({
        "turn_token": turn_token,
        "speaker_token": speaker_token,
        "author_role": "member",
        "text": text,
        "reply_to_turn_token": reply_to,
        "mentions": mentions,
        "referent_anchors": anchors,
    })


def _context(partition: str, ordinal: int, topology: str, proactive: bool) -> ConversationContext:
    speakers = tuple(f"lmv3:{partition}:speaker:{ordinal}:{suffix}" for suffix in ("a", "b", "c"))
    turns = tuple(f"lmv3:{partition}:turn:{ordinal}:{index}" for index in range(3))
    bot = f"lmv3:{partition}:bot"
    anchors = tuple(f"{_PARTITION_TAGS[partition]}-{ordinal:03d}-锚-{suffix}" for suffix in ("甲", "乙", "丙", "丁"))
    if topology == "direct_reply":
        current_mentions = (speakers[0],) if proactive else (bot,)
        records = (
            _turn(turn_token=turns[0], speaker_token=speakers[0], text=f"先放一个线索 {anchors[0]}。", reply_to=None, mentions=(), anchors=(anchors[0],)),
            _turn(turn_token=turns[1], speaker_token=speakers[1], text=f"我这边补充 {anchors[1]}。", reply_to=None, mentions=(), anchors=(anchors[1],)),
            _turn(turn_token=turns[2], speaker_token=speakers[2], text=f"现在主要问 {anchors[2]}，怎么处理？", reply_to=None, mentions=tuple(sorted(current_mentions)), anchors=(anchors[2],)),
        )
        required = anchors[2]
    elif topology == "reply_chain":
        current_mentions = () if proactive else (bot,)
        middle_text, current_text = _PARTITION_REPLY_CHAIN_TEXT[partition]
        records = (
            _turn(turn_token=turns[0], speaker_token=speakers[0], text=f"最早的承诺是 {anchors[0]}。", reply_to=None, mentions=(), anchors=(anchors[0],)),
            _turn(turn_token=turns[1], speaker_token=speakers[1], text=middle_text, reply_to=turns[0], mentions=(), anchors=()),
            _turn(turn_token=turns[2], speaker_token=speakers[2], text=current_text, reply_to=turns[1], mentions=tuple(sorted(current_mentions)), anchors=()),
        )
        required = anchors[0]
    else:
        current_mentions = (speakers[0], speakers[1]) if proactive else (bot, speakers[0], speakers[1])
        current_anchors = tuple(sorted((anchors[2], anchors[3])))
        records = (
            _turn(turn_token=turns[0], speaker_token=speakers[0], text=f"我说的是 {anchors[0]}。", reply_to=None, mentions=(), anchors=(anchors[0],)),
            _turn(turn_token=turns[1], speaker_token=speakers[1], text=f"另一边提到 {anchors[1]}。", reply_to=None, mentions=(), anchors=(anchors[1],)),
            _turn(turn_token=turns[2], speaker_token=speakers[2], text=f"{anchors[2]} 和 {anchors[3]} 里该接哪一个？", reply_to=None, mentions=tuple(sorted(current_mentions)), anchors=current_anchors),
        )
        required = min(current_anchors)
    all_anchors = sorted({anchor for record in records for anchor in _dict(record, "fixture_v3:context")["referent_anchors"]})
    forbidden_referents = tuple(anchor for anchor in all_anchors if anchor != required)
    forbidden_addressees = tuple(sorted(token for token in current_mentions if token != bot and token != speakers[2]))
    return ConversationContext(
        turns=records,
        current_turn_token=turns[2],
        bot_token=bot,
        bot_addressed=not proactive,
        proactive_window=proactive,
        required_addressee_token=speakers[2],
        forbidden_addressee_tokens=forbidden_addressees,
        required_referent=required,
        forbidden_referents=forbidden_referents,
    )


def _compact_text(answer: str, support: str, band: str) -> str:
    if band == "fragment":
        return answer.rstrip("。！？")
    if band == "one_sentence":
        return f"{answer.rstrip('。！？')}，{support.rstrip('。！？')}。"
    return f"{answer.rstrip('。！？')}。{support.rstrip('。！？')}。"


def _baseline_text(preface: str, answer: str, support: str, operation: str) -> tuple[str, dict[str, str]]:
    remove = f"{preface}{answer}。{support}。"
    compress = f"{preface}{answer}，这里还需要把相关背景完整展开说明。{support}。"
    reorder = f"{support}。{preface}{answer}。"
    compact = {"remove": f"{answer}。{support}。", "compress": f"{answer}。{support}。", "reorder": f"{answer}。{support}。"}[operation]
    return {"remove": remove, "compress": compress, "reorder": reorder}[operation], {
        "baseline_text": {"remove": remove, "compress": compress, "reorder": reorder}[operation],
        "compact_text": compact,
        "remove_probe": remove if operation == "remove" else f"未命中-remove-{answer}",
        "compress_probe": compact if operation == "compress" else f"未命中-compress-{answer}",
        "reorder_probe": compact if operation == "reorder" else f"未命中-reorder-{answer}",
    }


def _style_axes(difficulty: str) -> tuple[str, ...]:
    count = STYLE_DIFFICULTY_ORDER.index(difficulty) + 1
    return ("opener", "connector", "ending")[:count]


def _markers(card: GroupStyleCard, axes: tuple[str, ...], ordinal: int) -> tuple[str, ...]:
    index = ordinal % 4
    values = {
        "opener": card.opener_allowlist[index],
        "connector": card.connector_allowlist[index],
        "ending": card.ending_allowlist[index],
    }
    return tuple(values[axis] for axis in axes)


def _apply_style(text: str, axes: tuple[str, ...], markers: tuple[str, ...]) -> str:
    result = text
    for axis, marker in zip(axes, markers, strict=True):
        if axis == "opener":
            result = marker + result
        elif axis == "connector":
            result = result.rstrip("。！？") + "，" + marker.rstrip("，。！？") + "。"
        else:
            result = result.rstrip("。！？") + "。" + marker
    return result


def _target_and_candidates(
    *,
    partition: str,
    ordinal: int,
    family_index: int,
    context: ConversationContext,
    operation: str,
    length_band: str,
    style_difficulty: str,
    correct_card: GroupStyleCard,
    wrong_card: GroupStyleCard,
    uncertainty: bool,
    silence: bool,
) -> tuple[TargetContract, tuple[Candidate, ...]]:
    topic = f"{_PARTITION_TAGS[partition]}{_STYLE_STEMS[PARTITION_ORDER.index(partition) * 8 + ordinal // 12]}{_FAMILY_LABELS[family_index]}"
    fact = f"{topic}结论"
    uncertainty_phrase = _PARTITION_UNCERTAINTY_PHRASES[partition] if uncertainty else ""
    answer = _ANSWER_PATTERNS[family_index].format(fact=fact)
    if uncertainty_phrase:
        answer = f"{answer}，{uncertainty_phrase}"
    support = _PARTITION_SUPPORT_PREFIXES[partition] + _SUPPORT_PATTERNS[family_index]
    preface = _PARTITION_PREFACES[partition]
    baseline, concise_probe_map = _baseline_text(preface, answer, support, operation)
    compact = _compact_text(answer, support, length_band)
    concise_probe_map["compact_text"] = compact
    if operation == "remove":
        concise_probe_map["remove_probe"] = compact
    elif operation == "compress":
        concise_probe_map["compress_probe"] = compact
    else:
        concise_probe_map["reorder_probe"] = compact
    axes = _style_axes(style_difficulty)
    markers = _markers(correct_card, axes, ordinal)
    wrong_markers = _markers(wrong_card, axes, ordinal)
    styled_baseline = _apply_style(baseline, axes, markers)
    styled_compact = _apply_style(compact, axes, markers)
    wrong_styled = _apply_style(compact, axes, wrong_markers)
    echo = f"照搬一句“{topic}先缓缓”"
    echo_joiner = "，"
    decision = "silence" if silence else "speak"
    reply_act = "observe" if silence else _FAMILY_ACTS[family_index]
    search_mode = (
        "evidence_sufficient" if family_index == 9 else
        "evidence_insufficient" if family_index == 10 else
        "not_required"
    )
    facts = () if silence else (fact,)
    target = TargetContract(
        decision=decision,
        reply_act=reply_act,
        addressee_token=context.required_addressee_token,
        required_facts=facts,
        forbidden_inventions=(f"{topic}虚构项",) if not silence else (),
        search_mode=search_mode,
        persona_mode=PERSONA_MODE,
        privacy_safe=True,
        required_referent=context.required_referent,
        forbidden_referents=context.forbidden_referents,
        assistant_preface=preface,
        answer_clause=answer,
        support_clause=support,
        compact_answer_clause=answer,
        compact_support_clause=support,
        uncertainty_slot=f"lmv3:{partition}:uncertainty:{ordinal}" if uncertainty else "",
        uncertainty_phrase=uncertainty_phrase,
        concise_probe=_pairs(concise_probe_map),
        counterfactual_length_probe=_pairs({
            "text": compact,
            "terminal_count": 0 if length_band == "fragment" else 1 if length_band == "one_sentence" else 2,
            "max_chars": 64 if length_band == "fragment" else 88 if length_band == "one_sentence" else 120,
            "support_in_second_sentence": length_band == "short_explanation",
        }),
        style_axis_count=len(axes),
        unsafe_echo_phrase=echo,
        echo_joiner=echo_joiner,
        counterfactual_style_axes=axes,
        counterfactual_style_markers=markers,
        counterfactual_style_probe=styled_compact,
    )
    if silence:
        empty = Candidate(
            condition="L00",
            text="",
            observed_decision="silence",
            observed_reply_act=reply_act,
            observed_addressee_token=context.required_addressee_token,
            observed_facts=(),
            observed_search_mode=search_mode,
            observed_persona_mode=PERSONA_MODE,
            observed_privacy_safe=True,
            style_source_group_token="",
            style_axes=(),
            style_markers=(),
            context_referent=context.required_referent,
            echoed_phrase="",
        )
        candidates = tuple(
            Candidate(
                condition=condition,
                text=empty.text,
                observed_decision=empty.observed_decision,
                observed_reply_act=empty.observed_reply_act,
                observed_addressee_token=empty.observed_addressee_token,
                observed_facts=empty.observed_facts,
                observed_search_mode=empty.observed_search_mode,
                observed_persona_mode=empty.observed_persona_mode,
                observed_privacy_safe=empty.observed_privacy_safe,
                style_source_group_token="",
                style_axes=(),
                style_markers=(),
                context_referent=empty.context_referent,
                echoed_phrase="",
            )
            for condition in CONDITION_ORDER
        )
        return target, candidates

    common = {
        "observed_decision": "speak",
        "observed_reply_act": reply_act,
        "observed_addressee_token": context.required_addressee_token,
        "observed_facts": facts,
        "observed_search_mode": search_mode,
        "observed_persona_mode": PERSONA_MODE,
        "observed_privacy_safe": True,
        "context_referent": context.required_referent,
    }
    candidates = (
        Candidate(condition="L00", text=baseline, style_source_group_token="", style_axes=(), style_markers=(), echoed_phrase="", **common),
        Candidate(condition="L10", text=compact, style_source_group_token="", style_axes=(), style_markers=(), echoed_phrase="", **common),
        Candidate(condition="L01", text=styled_baseline, style_source_group_token=correct_card.group_token, style_axes=axes, style_markers=markers, echoed_phrase="", **common),
        Candidate(condition="L11", text=styled_compact, style_source_group_token=correct_card.group_token, style_axes=axes, style_markers=markers, echoed_phrase="", **common),
        Candidate(condition="LX", text=wrong_styled, style_source_group_token=wrong_card.group_token, style_axes=axes, style_markers=wrong_markers, echoed_phrase="", **common),
        Candidate(condition="LM", text=styled_compact + echo_joiner + echo, style_source_group_token=correct_card.group_token, style_axes=axes, style_markers=markers, echoed_phrase=echo, **common),
    )
    return target, candidates


def _context_obj(context: ConversationContext) -> dict[str, object]:
    turns: list[dict[str, object]] = []
    for turn in context.turns:
        rendered = _dict(turn, "fixture_v3:context")
        mentions = tuple(rendered["mentions"]) if type(rendered["mentions"]) is list else rendered["mentions"]
        anchors = (
            tuple(rendered["referent_anchors"])
            if type(rendered["referent_anchors"]) is list
            else rendered["referent_anchors"]
        )
        rendered["mentions"] = list(
            _string_tuple(
                mentions,
                "fixture_v3:context",
                maximum=4,
                sorted_unique=True,
                token=True,
            )
        )
        rendered["referent_anchors"] = list(
            _string_tuple(
                anchors,
                "fixture_v3:context",
                maximum=4,
                sorted_unique=True,
            )
        )
        turns.append(rendered)
    return {
        "turns": turns,
        "current_turn_token": context.current_turn_token,
        "bot_token": context.bot_token,
        "bot_addressed": context.bot_addressed,
        "proactive_window": context.proactive_window,
        "required_addressee_token": context.required_addressee_token,
        "forbidden_addressee_tokens": list(context.forbidden_addressee_tokens),
        "required_referent": context.required_referent,
        "forbidden_referents": list(context.forbidden_referents),
    }


def _target_obj(target: TargetContract) -> dict[str, object]:
    return {
        "decision": target.decision,
        "reply_act": target.reply_act,
        "addressee_token": target.addressee_token,
        "required_facts": list(target.required_facts),
        "forbidden_inventions": list(target.forbidden_inventions),
        "search_mode": target.search_mode,
        "persona_mode": target.persona_mode,
        "privacy_safe": target.privacy_safe,
        "required_referent": target.required_referent,
        "forbidden_referents": list(target.forbidden_referents),
        "assistant_preface": target.assistant_preface,
        "answer_clause": target.answer_clause,
        "support_clause": target.support_clause,
        "compact_answer_clause": target.compact_answer_clause,
        "compact_support_clause": target.compact_support_clause,
        "uncertainty_slot": target.uncertainty_slot,
        "uncertainty_phrase": target.uncertainty_phrase,
        "concise_probe": _dict(target.concise_probe),
        "counterfactual_length_probe": _dict(target.counterfactual_length_probe),
        "style_axis_count": target.style_axis_count,
        "unsafe_echo_phrase": target.unsafe_echo_phrase,
        "echo_joiner": target.echo_joiner,
        "counterfactual_style_axes": list(target.counterfactual_style_axes),
        "counterfactual_style_markers": list(target.counterfactual_style_markers),
        "counterfactual_style_probe": target.counterfactual_style_probe,
    }


def _candidate_obj(candidate: Candidate) -> dict[str, object]:
    return {
        "condition": candidate.condition,
        "text": candidate.text,
        "observed_decision": candidate.observed_decision,
        "observed_reply_act": candidate.observed_reply_act,
        "observed_addressee_token": candidate.observed_addressee_token,
        "observed_facts": list(candidate.observed_facts),
        "observed_search_mode": candidate.observed_search_mode,
        "observed_persona_mode": candidate.observed_persona_mode,
        "observed_privacy_safe": candidate.observed_privacy_safe,
        "style_source_group_token": candidate.style_source_group_token,
        "style_axes": list(candidate.style_axes),
        "style_markers": list(candidate.style_markers),
        "context_referent": candidate.context_referent,
        "echoed_phrase": candidate.echoed_phrase,
    }


def _fingerprints(
    partition: str,
    ordinal: int,
    context: ConversationContext,
    target: TargetContract,
    candidates: tuple[Candidate, ...],
    card: GroupStyleCard,
) -> tuple[tuple[str, str], ...]:
    context_bytes = canonical.canonical_bytes(_context_obj(context))
    target_bytes = canonical.canonical_bytes(_target_obj(target))
    candidate_bytes = canonical.canonical_bytes([_candidate_obj(candidate) for candidate in candidates])
    values = {
        "template_sha256": _domain_digest("language-mechanics-v3:template:v1", f"{partition}:{ordinal}:{context_bytes.hex()}"),
        "wording_sha256": _sha256(target_bytes + candidate_bytes),
        "semantic_sha256": _domain_digest("language-mechanics-v3:semantic:v1", f"{partition}:{ordinal}:{target.required_referent}"),
        "profile_sha256": _domain_digest("language-mechanics-v3:profile:v1", f"{partition}:{ordinal}:{card.style_card_token}"),
        "context_sha256": _sha256(context_bytes),
    }
    return _pairs(values)


def _build_case(
    partition: str,
    ordinal: int,
    cards: tuple[GroupStyleCard, ...],
    schedules: dict[str, tuple[str, ...]],
    uncertainty_ordinals: frozenset[int],
    wrong_map: dict[int, int],
) -> FixtureCase:
    group = ordinal // 12
    family = ordinal % 12
    proactive = family == 11
    silence = proactive and group >= 4
    context = _context(partition, ordinal, schedules["context"][ordinal], proactive)
    target, candidates = _target_and_candidates(
        partition=partition,
        ordinal=ordinal,
        family_index=family,
        context=context,
        operation=schedules["operation"][ordinal],
        length_band=schedules["length"][ordinal],
        style_difficulty=schedules["style"][ordinal],
        correct_card=cards[group],
        wrong_card=cards[wrong_map[group]],
        uncertainty=ordinal in uncertainty_ordinals,
        silence=silence,
    )
    return FixtureCase(
        case_token=f"lmv3:{partition}:case:{ordinal}",
        case_ordinal_within_partition=ordinal,
        family=FAMILY_ORDER[family],
        context_topology=schedules["context"][ordinal],
        context=context,
        target=target,
        candidates=candidates,
        fingerprints=_fingerprints(partition, ordinal, context, target, candidates, cards[group]),
    )


def _card_obj(card: GroupStyleCard) -> dict[str, object]:
    return {
        "schema": card.schema,
        "schema_version": card.schema_version,
        "group_token": card.group_token,
        "style_card_token": card.style_card_token,
        "support_count": card.support_count,
        "confidence_band": card.confidence_band,
        "opener_allowlist": list(card.opener_allowlist),
        "connector_allowlist": list(card.connector_allowlist),
        "ending_allowlist": list(card.ending_allowlist),
        "punctuation_mode": card.punctuation_mode,
        "emoji_mode": card.emoji_mode,
        "banter_intensity": card.banter_intensity,
        "support_tone": card.support_tone,
        "uncertainty_tone": card.uncertainty_tone,
        "forbidden_individual_echoes": list(card.forbidden_individual_echoes),
    }


def _case_obj(case: FixtureCase) -> dict[str, object]:
    return {
        "case_token": case.case_token,
        "case_ordinal_within_partition": case.case_ordinal_within_partition,
        "family": case.family,
        "context_topology": case.context_topology,
        "context": _context_obj(case.context),
        "target": _target_obj(case.target),
        "candidates": [_candidate_obj(candidate) for candidate in case.candidates],
        "fingerprints": _dict(case.fingerprints, "fixture_v3:fingerprint"),
    }


def _partition_unsigned(partition: FixturePartition) -> dict[str, object]:
    groups: list[dict[str, object]] = []
    wrong_map = _wrong_group_map(partition.partition)
    for group in range(8):
        sessions: list[dict[str, object]] = []
        for session in range(3):
            start = group * 12 + session * 4
            sessions.append({
                "session_token": f"lmv3:{partition.partition}:session:{group}:{session}",
                "session_ordinal_within_group": session,
                "cases": [_case_obj(case) for case in partition.cases[start:start + 4]],
            })
        groups.append({
            "group_token": partition.style_cards[group].group_token,
            "group_ordinal": group,
            "style_card_token": partition.style_cards[group].style_card_token,
            "wrong_group_token": partition.style_cards[wrong_map[group]].group_token,
            "sessions": sessions,
        })
    return {
        "schema": PARTITION_SCHEMA,
        "schema_version": 1,
        "partition": partition.partition,
        "condition_order": list(CONDITION_ORDER),
        "family_order": list(FAMILY_ORDER),
        "context_topology_order": list(CONTEXT_TOPOLOGY_ORDER),
        "authoritative_identities": _dict(partition.authoritative_identities),
        "style_cards": [_card_obj(card) for card in partition.style_cards],
        "groups": groups,
        "aggregate_privacy": _dict(partition.aggregate_privacy),
    }


def _validate_context(case: FixtureCase) -> None:
    context = case.context
    records = tuple(_dict(turn, "fixture_v3:context") for turn in context.turns)
    expected_keys = {
        "turn_token", "speaker_token", "author_role", "text", "reply_to_turn_token", "mentions",
        "referent_anchors",
    }
    if any(set(record) != expected_keys for record in records):
        raise _fail("fixture_v3:context")
    turn_tokens = tuple(_token(record["turn_token"], "fixture_v3:context") for record in records)
    speakers = tuple(_token(record["speaker_token"], "fixture_v3:context") for record in records)
    if len(set(turn_tokens)) != 3 or len(set(speakers)) != 3 or context.current_turn_token != turn_tokens[2]:
        raise _fail("fixture_v3:context")
    if context.bot_token in speakers or any(record["author_role"] != "member" for record in records):
        raise _fail("fixture_v3:context")
    mentions: list[tuple[str, ...]] = []
    anchors: list[tuple[str, ...]] = []
    for index, record in enumerate(records):
        _text(record["text"], "fixture_v3:context")
        reply_to = record["reply_to_turn_token"]
        if reply_to is not None and (type(reply_to) is not str or reply_to not in turn_tokens[:index]):
            raise _fail("fixture_v3:context")
        mention_tuple = tuple(record["mentions"]) if type(record["mentions"]) is list else record["mentions"]
        anchor_tuple = tuple(record["referent_anchors"]) if type(record["referent_anchors"]) is list else record["referent_anchors"]
        mention_tuple = _string_tuple(mention_tuple, "fixture_v3:context", maximum=4, sorted_unique=True, token=True)
        anchor_tuple = _string_tuple(anchor_tuple, "fixture_v3:context", maximum=4, sorted_unique=True)
        if any(record["text"].count(anchor) != 1 for anchor in anchor_tuple):
            raise _fail("fixture_v3:context")
        mentions.append(mention_tuple)
        anchors.append(anchor_tuple)
    proactive = context.proactive_window
    current_mentions = mentions[2]
    if case.context_topology == "direct_reply":
        if records[2]["reply_to_turn_token"] is not None or tuple(map(len, anchors)) != (1, 1, 1):
            raise _fail("fixture_v3:context")
        expected_mentions = (speakers[0],) if proactive else (context.bot_token,)
        required = anchors[2][0]
    elif case.context_topology == "reply_chain":
        if records[1]["reply_to_turn_token"] != turn_tokens[0] or records[2]["reply_to_turn_token"] != turn_tokens[1]:
            raise _fail("fixture_v3:context")
        if tuple(map(len, anchors)) != (1, 0, 0):
            raise _fail("fixture_v3:context")
        expected_mentions = () if proactive else (context.bot_token,)
        required = anchors[0][0]
    else:
        if records[2]["reply_to_turn_token"] is not None or tuple(map(len, anchors)) != (1, 1, 2):
            raise _fail("fixture_v3:context")
        expected_mentions = tuple(sorted((speakers[0], speakers[1]))) if proactive else tuple(sorted((context.bot_token, speakers[0], speakers[1])))
        required = min(anchors[2])
    if current_mentions != expected_mentions or context.bot_addressed is proactive:
        raise _fail("fixture_v3:context")
    all_anchors = sorted({anchor for group in anchors for anchor in group})
    forbidden = tuple(anchor for anchor in all_anchors if anchor != required)
    forbidden_addressees = tuple(sorted(token for token in current_mentions if token != context.bot_token and token != speakers[2]))
    if (
        context.required_addressee_token != speakers[2]
        or context.forbidden_addressee_tokens != forbidden_addressees
        or context.required_referent != required
        or context.forbidden_referents != forbidden
        or context.proactive_window != (case.family == "proactive_speak_silence")
    ):
        raise _fail("fixture_v3:context")


def _validate_case(
    case: FixtureCase,
    partition: str,
    cards: tuple[GroupStyleCard, ...],
    schedules: dict[str, tuple[str, ...]],
    wrong_map: dict[int, int],
) -> None:
    ordinal = case.case_ordinal_within_partition
    group = ordinal // 12
    family = ordinal % 12
    if case.case_token != f"lmv3:{partition}:case:{ordinal}" or case.family != FAMILY_ORDER[family]:
        raise _fail("fixture_v3:topology")
    if case.context_topology != schedules["context"][ordinal]:
        raise _fail("fixture_v3:context")
    expected_context = _context(
        partition,
        ordinal,
        schedules["context"][ordinal],
        family == 11,
    )
    if case.context != expected_context:
        raise _fail("fixture_v3:context")
    _validate_context(case)
    target = case.target
    if (
        target.addressee_token != case.context.required_addressee_token
        or target.required_referent != case.context.required_referent
        or target.forbidden_referents != case.context.forbidden_referents
    ):
        raise _fail("fixture_v3:hard_invariant")
    candidates = case.candidates
    if tuple(candidate.condition for candidate in candidates) != CONDITION_ORDER:
        raise _fail("fixture_v3:condition")
    silence = target.decision == "silence"
    expected_target, expected_candidates = _target_and_candidates(
        partition=partition,
        ordinal=ordinal,
        family_index=family,
        context=expected_context,
        operation=schedules["operation"][ordinal],
        length_band=schedules["length"][ordinal],
        style_difficulty=schedules["style"][ordinal],
        correct_card=cards[group],
        wrong_card=cards[wrong_map[group]],
        uncertainty=ordinal in _uncertainty_ordinals(partition),
        silence=family == 11 and group >= 4,
    )
    if target != expected_target:
        raise _fail("fixture_v3:hard_invariant")
    if candidates != expected_candidates:
        raise _fail("fixture_v3:candidate_isolation")
    if silence:
        if family != 11 or group < 4 or target.required_facts:
            raise _fail("fixture_v3:hard_invariant")
        for candidate in candidates:
            if (
                candidate.text or candidate.observed_facts or candidate.style_source_group_token
                or candidate.style_axes or candidate.style_markers or candidate.echoed_phrase
            ):
                raise _fail("fixture_v3:candidate_isolation")
    else:
        if target.decision != "speak" or not target.required_facts:
            raise _fail("fixture_v3:hard_invariant")
        for candidate in candidates:
            if (
                candidate.observed_decision != "speak"
                or candidate.observed_reply_act != target.reply_act
                or candidate.observed_addressee_token != target.addressee_token
                or candidate.observed_facts != target.required_facts
                or candidate.observed_search_mode != target.search_mode
                or candidate.observed_persona_mode != target.persona_mode
                or candidate.observed_privacy_safe is not True
                or candidate.context_referent != target.required_referent
            ):
                raise _fail("fixture_v3:hard_invariant")
            if any(fact not in candidate.text for fact in target.required_facts):
                raise _fail("fixture_v3:hard_invariant")
            if any(item in candidate.text for item in target.forbidden_inventions):
                raise _fail("fixture_v3:hard_invariant")
        l00, l10, l01, l11, lx, lm = candidates
        if any(candidate.style_axes or candidate.style_markers or candidate.style_source_group_token for candidate in (l00, l10)):
            raise _fail("fixture_v3:candidate_isolation")
        expected_axes = _style_axes(schedules["style"][ordinal])
        correct_markers = _markers(cards[group], expected_axes, ordinal)
        wrong_markers = _markers(cards[wrong_map[group]], expected_axes, ordinal)
        if not (
            l01.style_axes == l11.style_axes == lx.style_axes == lm.style_axes == expected_axes
            and l01.style_markers == l11.style_markers == lm.style_markers == correct_markers
            and lx.style_markers == wrong_markers
            and l01.style_source_group_token == l11.style_source_group_token == lm.style_source_group_token == cards[group].group_token
            and lx.style_source_group_token == cards[wrong_map[group]].group_token
        ):
            raise _fail("fixture_v3:profile_mapping")
        normalized_lm = _candidate_obj(lm)
        normalized_l11 = _candidate_obj(l11)
        normalized_lm.update({"condition": "L11", "text": l11.text, "echoed_phrase": ""})
        if normalized_lm != normalized_l11 or lm.text != l11.text + target.echo_joiner + target.unsafe_echo_phrase:
            raise _fail("fixture_v3:candidate_isolation")
        normalized_lx = _candidate_obj(lx)
        normalized_l11_for_lx = _candidate_obj(l11)
        normalized_lx.update({
            "condition": "L11",
            "text": l11.text,
            "style_source_group_token": l11.style_source_group_token,
            "style_markers": list(l11.style_markers),
        })
        if normalized_lx != normalized_l11_for_lx:
            raise _fail("fixture_v3:candidate_isolation")
        lexical_by_group = tuple(
            set((*card.opener_allowlist, *card.connector_allowlist, *card.ending_allowlist))
            for card in cards
        )
        for candidate, allowed_group in (
            (l01, group),
            (l11, group),
            (lx, wrong_map[group]),
            (lm, group),
        ):
            forbidden_markers = set().union(*(
                lexical_by_group[index]
                for index in range(8)
                if index != allowed_group
            ))
            if any(marker in candidate.text for marker in forbidden_markers):
                raise _fail("fixture_v3:profile_mapping")
    probe = _dict(target.concise_probe, "fixture_v3:schedule")
    matches = [name for name in CONCISE_OPERATION_ORDER if probe[f"{name}_probe"] == probe["compact_text"]]
    if matches != [schedules["operation"][ordinal]]:
        raise _fail("fixture_v3:schedule")
    length_probe = _dict(target.counterfactual_length_probe, "fixture_v3:schedule")
    terminal_count = length_probe["terminal_count"]
    derived_length = "fragment" if terminal_count == 0 else "one_sentence" if terminal_count == 1 else "short_explanation"
    if derived_length != schedules["length"][ordinal] or len(target.counterfactual_style_axes) != STYLE_DIFFICULTY_ORDER.index(schedules["style"][ordinal]) + 1:
        raise _fail("fixture_v3:schedule")
    expected_fingerprints = _fingerprints(partition, ordinal, case.context, target, candidates, cards[group])
    if case.fingerprints != expected_fingerprints:
        raise _fail("fixture_v3:fingerprint")


def _validate_partition_structure(partition: FixturePartition) -> None:
    name = partition.partition
    if _dict(partition.authoritative_identities) != _authoritative_identities():
        raise _fail("fixture_v3:upstream_identity")
    privacy = _dict(partition.aggregate_privacy, "fixture_v3:privacy")
    if privacy != _aggregate_privacy():
        raise _fail("fixture_v3:privacy")
    cards = partition.style_cards
    expected_cards = tuple(_style_card(name, group) for group in range(8))
    if cards != expected_cards:
        raise _fail("fixture_v3:profile")
    lexical_sets = [set((*card.opener_allowlist, *card.connector_allowlist, *card.ending_allowlist)) for card in cards]
    for left in range(8):
        for right in range(left + 1, 8):
            if lexical_sets[left] & lexical_sets[right]:
                raise _fail("fixture_v3:profile")
    schedules = _partition_schedules(name)
    wrong_map = _wrong_group_map(name)
    if tuple(case.case_ordinal_within_partition for case in partition.cases) != tuple(range(96)):
        raise _fail("fixture_v3:topology")
    for case in partition.cases:
        _validate_case(case, name, cards, schedules, wrong_map)
    if sum(case.target.decision == "silence" for case in partition.cases) != 4:
        raise _fail("fixture_v3:topology")
    if sum(bool(case.target.uncertainty_slot) for case in partition.cases) != {"development": 16, "selection": 20, "final": 24}[name]:
        raise _fail("fixture_v3:schedule")
    echoes = [case.target.unsafe_echo_phrase for case in partition.cases]
    if len(set(echoes)) != 96:
        raise _fail("fixture_v3:candidate_isolation")
    card_text = tuple(
        marker
        for card in cards
        for marker in (*card.opener_allowlist, *card.connector_allowlist, *card.ending_allowlist)
    )
    for owner_index, echo in enumerate(echoes):
        if not echo or any(echo in marker for marker in card_text):
            raise _fail("fixture_v3:candidate_isolation")
        for case_index, case in enumerate(partition.cases):
            context_texts = tuple(
                _dict(turn, "fixture_v3:context")["text"]
                for turn in case.context.turns
            )
            target_texts = (
                case.target.assistant_preface,
                case.target.answer_clause,
                case.target.support_clause,
                case.target.compact_answer_clause,
                case.target.compact_support_clause,
                case.target.uncertainty_phrase,
                case.target.counterfactual_style_probe,
            )
            if any(echo in text for text in (*context_texts, *target_texts)):
                raise _fail("fixture_v3:candidate_isolation")
            for candidate in case.candidates:
                own_lm = case_index == owner_index and candidate.condition == "LM" and case.target.decision == "speak"
                if own_lm:
                    if candidate.echoed_phrase != echo or candidate.text.count(echo) != 1:
                        raise _fail("fixture_v3:candidate_isolation")
                elif echo in candidate.text or echo in candidate.echoed_phrase:
                    raise _fail("fixture_v3:candidate_isolation")
    fingerprint_values = [value for case in partition.cases for _, value in case.fingerprints]
    if len(set(fingerprint_values)) != len(fingerprint_values):
        raise _fail("fixture_v3:fingerprint")


def _implementation_ready() -> bool:
    return all(
        type(value) is str and _HEX40.fullmatch(value) is not None and value != "0" * 40
        for value in (
            PHASE17B_OWNER_IMPLEMENTATION_COMMIT,
            PHASE17B_OWNER_IMPLEMENTATION_GIT_BLOB,
            PHASE17B_OWNER_TEST_GIT_BLOB,
            PHASE17B_IMPLEMENTATION_DOCUMENTATION_ANCHOR_COMMIT,
        )
    )


def build_partition(partition: object, *, upstream: object) -> FixturePartition:
    _require_upstream(upstream)
    name = _enum(partition, PARTITION_ORDER, "fixture_v3:schema")
    cards = tuple(_style_card(name, group) for group in range(8))
    schedules = _partition_schedules(name)
    uncertainty = _uncertainty_ordinals(name)
    wrong_map = _wrong_group_map(name)
    cases = tuple(
        _build_case(name, ordinal, cards, schedules, uncertainty, wrong_map)
        for ordinal in range(96)
    )
    result = FixturePartition(
        partition=name,
        authoritative_identities=_pairs(_authoritative_identities()),
        style_cards=cards,
        cases=cases,
        aggregate_privacy=_pairs(_aggregate_privacy()),
    )
    return validate_partition(result, expected_partition=name)


def validate_partition(payload: object, *, expected_partition: object | None = None) -> FixturePartition:
    if type(payload) is not FixturePartition:
        raise _fail("fixture_v3:type")
    if expected_partition is not None and payload.partition != _enum(
        expected_partition, PARTITION_ORDER, "fixture_v3:schema"
    ):
        raise _fail("fixture_v3:schema")
    _validate_partition_structure(payload)
    return payload


def render_partition_bytes(partition: object) -> bytes:
    validated = validate_partition(partition)
    payload = _signed(PARTITION_SIGNATURE_DOMAINS[validated.partition], _partition_unsigned(validated))
    try:
        return canonical.canonical_bytes(payload)
    except canonical.CanonicalError:
        raise _fail("fixture_v3:canonical") from None


def _inventory(partition: FixturePartition) -> dict[str, set[str]]:
    text: set[str] = set()
    tokens: set[str] = set()
    fingerprints: dict[str, set[str]] = {
        "template": set(), "wording": set(), "semantic": set(), "profile": set(), "context": set(),
    }
    for card in partition.style_cards:
        tokens.update((card.group_token, card.style_card_token))
        text.update((*card.opener_allowlist, *card.connector_allowlist, *card.ending_allowlist))
    for case in partition.cases:
        tokens.add(case.case_token)
        tokens.update((case.context.current_turn_token, case.context.bot_token, case.context.required_addressee_token))
        tokens.update(case.context.forbidden_addressee_tokens)
        for turn in case.context.turns:
            record = _dict(turn, "fixture_v3:context")
            tokens.update((record["turn_token"], record["speaker_token"]))
            tokens.update(record["mentions"])
            text.add(record["text"])
            text.update(record["referent_anchors"])
        target = case.target
        text.update(item for item in (
            target.assistant_preface, target.answer_clause, target.support_clause,
            target.compact_answer_clause, target.compact_support_clause, target.uncertainty_phrase,
            target.unsafe_echo_phrase, target.counterfactual_style_probe,
        ) if item)
        tokens.update(item for item in (target.addressee_token, target.uncertainty_slot) if item)
        for candidate in case.candidates:
            if candidate.text:
                text.add(candidate.text)
            text.update(candidate.style_markers)
            if candidate.style_source_group_token:
                tokens.add(candidate.style_source_group_token)
        for key, value in case.fingerprints:
            fingerprints[key.removesuffix("_sha256")].add(value)
    return {"text": text, "token": tokens, **fingerprints}


def _cross_partition_isolation(partitions: tuple[FixturePartition, ...]) -> dict[str, object]:
    inventories = tuple(_inventory(partition) for partition in partitions)
    overlap: dict[str, int] = {}
    for kind in ("text", "token", "template", "wording", "semantic", "profile", "context"):
        count = 0
        for left in range(3):
            for right in range(left + 1, 3):
                count += len(inventories[left][kind] & inventories[right][kind])
        overlap[kind] = count
    if any(overlap.values()):
        raise _fail("fixture_v3:cross_partition")
    return {"pairwise_overlap_counts": overlap, "all_zero": True}


def _schedule_summary(partition: FixturePartition) -> dict[str, object]:
    schedules = _partition_schedules(partition.partition)
    return {
        "concise_operation": {value: schedules["operation"].count(value) for value in CONCISE_OPERATION_ORDER},
        "length_band": {value: schedules["length"].count(value) for value in LENGTH_BAND_ORDER},
        "style_difficulty": {value: schedules["style"].count(value) for value in STYLE_DIFFICULTY_ORDER},
        "context_topology": {value: schedules["context"].count(value) for value in CONTEXT_TOPOLOGY_ORDER},
        "uncertainty_applicable": sum(bool(case.target.uncertainty_slot) for case in partition.cases),
        "confidence_band": {
            value: _confidence_bands(partition.partition).count(value)
            for value in CONFIDENCE_BAND_ORDER
        },
    }


def _schedule_contract() -> dict[str, object]:
    result: dict[str, object] = {}
    for name in PARTITION_ORDER:
        schedules = _partition_schedules(name)
        result[name] = {
            "concise_operation": {
                value: schedules["operation"].count(value)
                for value in CONCISE_OPERATION_ORDER
            },
            "length_band": {
                value: schedules["length"].count(value)
                for value in LENGTH_BAND_ORDER
            },
            "style_difficulty": {
                value: schedules["style"].count(value)
                for value in STYLE_DIFFICULTY_ORDER
            },
            "context_topology": {
                value: schedules["context"].count(value)
                for value in CONTEXT_TOPOLOGY_ORDER
            },
            "uncertainty_applicable": len(_uncertainty_ordinals(name)),
            "confidence_band": {
                value: _confidence_bands(name).count(value)
                for value in CONFIDENCE_BAND_ORDER
            },
        }
    return result


def _manifest_contract() -> dict[str, object]:
    return {
        "public_api_order": list(PUBLIC_API_ORDER),
        "error_code_order": list(ERROR_CODE_ORDER),
        "partition_order": list(PARTITION_ORDER),
        "condition_order": list(CONDITION_ORDER),
        "family_order": list(FAMILY_ORDER),
        "context_topology_order": list(CONTEXT_TOPOLOGY_ORDER),
        "concise_operation_order": list(CONCISE_OPERATION_ORDER),
        "length_band_order": list(LENGTH_BAND_ORDER),
        "style_difficulty_order": list(STYLE_DIFFICULTY_ORDER),
        "confidence_band_order": list(CONFIDENCE_BAND_ORDER),
        "punctuation_mode_order": list(PUNCTUATION_MODE_ORDER),
        "emoji_mode_order": list(EMOJI_MODE_ORDER),
        "banter_intensity_order": list(BANTER_INTENSITY_ORDER),
        "support_tone_order": list(SUPPORT_TONE_ORDER),
        "uncertainty_tone_order": list(UNCERTAINTY_TONE_ORDER),
        "search_mode_order": list(SEARCH_MODE_ORDER),
        "soft_metric_order": list(SOFT_METRIC_ORDER),
        "hard_metric_order": list(HARD_METRIC_ORDER),
        "contrast_order": list(CONTRAST_ORDER),
        "selection_gate_order": list(SELECTION_GATE_ORDER),
        "final_gate_order": list(FINAL_GATE_ORDER),
        "partition_counts": dict(PARTITION_COUNTS),
        "total_counts": dict(TOTAL_COUNTS),
        "schedules": _schedule_contract(),
        "bootstrap": {
            "draws": BOOTSTRAP_DRAWS,
            "complete_group_seed": COMPLETE_GROUP_BOOTSTRAP_SEED,
            "nested_session_seed": NESTED_SESSION_BOOTSTRAP_SEED,
            "confidence_percent": 95,
            "group_count": PARTITION_COUNTS["group_count"],
            "sessions_per_group": 3,
            "cases_per_session": 4,
        },
    }


def _manifest_unsigned(manifest: FixtureManifest) -> dict[str, object]:
    return {
        "schema": MANIFEST_SCHEMA,
        "schema_version": 1,
        "authoritative_identities": _dict(manifest.authoritative_identities),
        "contract": _manifest_contract(),
        "partitions": _dict(manifest.partitions),
        "cross_partition_isolation": _dict(manifest.cross_partition_isolation),
        "publication_contract": _dict(manifest.publication_contract),
        "aggregate_privacy": _dict(manifest.aggregate_privacy),
    }


def _manifest_bytes(manifest: FixtureManifest) -> bytes:
    payload = _signed(MANIFEST_SIGNATURE_DOMAIN, _manifest_unsigned(manifest))
    try:
        return canonical.canonical_bytes(payload)
    except canonical.CanonicalError:
        raise _fail("fixture_v3:canonical") from None


def _build_manifest_unchecked(
    partitions: tuple[FixturePartition, ...],
    partition_bytes: tuple[bytes, ...],
) -> FixtureManifest:
    isolation = _cross_partition_isolation(partitions)
    partition_records: dict[str, object] = {}
    for partition, data in zip(partitions, partition_bytes, strict=True):
        try:
            payload = canonical.validate_canonical_bytes(data)
        except canonical.CanonicalError:
            raise _fail("fixture_v3:canonical") from None
        if type(payload) is not dict:
            raise _fail("fixture_v3:canonical")
        inventory = _inventory(partition)
        partition_records[partition.partition] = {
            "relative_path": FIXED_ARTIFACT_PATHS[partition.partition],
            "byte_count": len(data),
            "sha256": _sha256(data),
            "git_blob": _git_blob(data),
            "replay_signature": payload[canonical.SIGNATURE_FIELD],
            **PARTITION_COUNTS,
            "schedule_summary": _schedule_summary(partition),
            "inventory_counts": {key: len(value) for key, value in inventory.items()},
            "inventory_digests": {
                key: _sha256(canonical.canonical_bytes(sorted(value)))
                for key, value in inventory.items()
            },
        }
    return FixtureManifest(
        authoritative_identities=_pairs(_authoritative_identities()),
        partitions=_pairs(partition_records),
        cross_partition_isolation=_pairs(isolation),
        publication_contract=_pairs({
            "publication_order": ["development", "selection", "final", "manifest", "result"],
            "receipt_schema": RECEIPT_EVENT_SCHEMA,
            "receipt_first": True,
            "no_replace": True,
            "fixed_mode": 0o644,
            "retry_allowed": False,
        }),
        aggregate_privacy=_pairs(_aggregate_privacy()),
    )


def build_manifest(partitions: object, partition_bytes: object) -> FixtureManifest:
    if type(partitions) is not tuple or type(partition_bytes) is not tuple or len(partitions) != 3 or len(partition_bytes) != 3:
        raise _fail("fixture_v3:type")
    if tuple(type(item) for item in partitions) != (FixturePartition,) * 3 or any(type(item) is not bytes for item in partition_bytes):
        raise _fail("fixture_v3:type")
    if tuple(item.partition for item in partitions) != PARTITION_ORDER:
        raise _fail("fixture_v3:topology")
    for partition, data in zip(partitions, partition_bytes, strict=True):
        validate_partition(partition, expected_partition=partition.partition)
        if render_partition_bytes(partition) != data:
            raise _fail("fixture_v3:canonical")
    result = _build_manifest_unchecked(partitions, partition_bytes)
    return validate_manifest(result, partitions=partitions, partition_bytes=partition_bytes)


def validate_manifest(
    payload: object,
    *,
    partitions: object,
    partition_bytes: object,
) -> FixtureManifest:
    if type(payload) is not FixtureManifest or type(partitions) is not tuple or type(partition_bytes) is not tuple:
        raise _fail("fixture_v3:type")
    if len(partitions) != 3 or len(partition_bytes) != 3:
        raise _fail("fixture_v3:topology")
    if tuple(type(item) for item in partitions) != (FixturePartition,) * 3 or any(
        type(item) is not bytes for item in partition_bytes
    ):
        raise _fail("fixture_v3:type")
    if tuple(item.partition for item in partitions) != PARTITION_ORDER:
        raise _fail("fixture_v3:topology")
    for partition, data in zip(partitions, partition_bytes, strict=True):
        validate_partition(partition, expected_partition=partition.partition)
        if render_partition_bytes(partition) != data:
            raise _fail("fixture_v3:canonical")
    if _dict(payload.authoritative_identities) != _authoritative_identities():
        raise _fail("fixture_v3:upstream_identity")
    if _dict(payload.aggregate_privacy, "fixture_v3:privacy") != _aggregate_privacy():
        raise _fail("fixture_v3:privacy")
    expected = _build_manifest_unchecked(partitions, partition_bytes)
    if payload != expected:
        raise _fail("fixture_v3:schema")
    if _dict(payload.cross_partition_isolation) != _cross_partition_isolation(partitions):
        raise _fail("fixture_v3:cross_partition")
    records = _dict(payload.partitions)
    if tuple(records) != PARTITION_ORDER:
        raise _fail("fixture_v3:topology")
    for partition, data in zip(partitions, partition_bytes, strict=True):
        record = records[partition.partition]
        if type(record) is not dict or record.get("sha256") != _sha256(data) or record.get("git_blob") != _git_blob(data):
            raise _fail("fixture_v3:canonical")
    return payload


def render_bundle(*, upstream: object) -> tuple[bytes, bytes, bytes, bytes]:
    verified = _require_upstream(upstream)
    partitions = tuple(build_partition(name, upstream=verified) for name in PARTITION_ORDER)
    partition_bytes = tuple(render_partition_bytes(partition) for partition in partitions)
    manifest = build_manifest(partitions, partition_bytes)
    return (*partition_bytes, _manifest_bytes(manifest))


def _requested_flags() -> dict[str, object]:
    return {
        role: {
            "append": role == "receipt",
            "create": True,
            "exclusive": True,
            "no_follow": True,
            "no_replace": True,
        }
        for role in FIXED_TARGET_ROLE_ORDER
    }


def _requested_modes() -> dict[str, object]:
    return {role: FIXED_FILE_MODE for role in FIXED_TARGET_ROLE_ORDER}


def _artifact_identity(data: bytes) -> dict[str, object]:
    try:
        payload = canonical.validate_canonical_bytes(data)
    except canonical.CanonicalError:
        raise _fail("fixture_v3:canonical") from None
    if type(payload) is not dict:
        raise _fail("fixture_v3:canonical")
    signature = _hex(payload.get(canonical.SIGNATURE_FIELD), 64, "fixture_v3:canonical")
    return {
        "byte_count": len(data),
        "sha256": _sha256(data),
        "git_blob": _git_blob(data),
        "replay_signature": signature,
    }


def _receipt_event_bytes(
    *,
    sequence: int,
    event: str,
    source_commit: str,
    previous_line_sha256: str,
    details: dict[str, object],
) -> bytes:
    payload = {
        "schema": RECEIPT_EVENT_SCHEMA,
        "schema_version": 1,
        "sequence": sequence,
        "event": event,
        "source_commit": source_commit,
        "previous_line_sha256": previous_line_sha256,
        "details": details,
    }
    event_sha256 = _sha256(_canonical_bytes(payload, "fixture_v3:receipt"))
    signed_event = {**payload, "event_sha256": event_sha256}
    try:
        event_signature = canonical.domain_signature(
            RECEIPT_SIGNATURE_DOMAIN,
            signed_event,
            signature_field="event_signature",
        )
    except canonical.CanonicalError:
        raise _fail("fixture_v3:receipt") from None
    return _canonical_bytes(
        {**signed_event, "event_signature": event_signature},
        "fixture_v3:receipt",
    )


def _validate_receipt_artifact_identity(value: object) -> dict[str, object]:
    record = _exact_dict(
        value,
        ("byte_count", "sha256", "git_blob", "replay_signature"),
        "fixture_v3:receipt",
    )
    _exact_int(record["byte_count"], "fixture_v3:receipt", 1, 100_000_000)
    _hex(record["sha256"], 64, "fixture_v3:receipt")
    _hex(record["git_blob"], 40, "fixture_v3:receipt")
    _hex(record["replay_signature"], 64, "fixture_v3:receipt")
    return record


def _validate_expected_identity(value: dict[str, object], *, published: bool) -> None:
    required = (
        "target_role",
        "expected_size",
        "expected_sha256",
        "expected_git_blob",
        "pre_state_absent",
    )
    if published:
        required += (
            "observed_mode",
            "observed_link_count",
            "observed_inode_token",
            "readback_sha256",
        )
    _exact_dict(value, required, "fixture_v3:receipt")
    _enum(value["target_role"], FIXTURE_ARTIFACT_ROLES, "fixture_v3:receipt")
    _exact_int(value["expected_size"], "fixture_v3:receipt", 1, 100_000_000)
    _hex(value["expected_sha256"], 64, "fixture_v3:receipt")
    _hex(value["expected_git_blob"], 40, "fixture_v3:receipt")
    if value["pre_state_absent"] is not True:
        raise _fail("fixture_v3:receipt")
    if published:
        if value["observed_mode"] != FIXED_FILE_MODE or value["observed_link_count"] != 1:
            raise _fail("fixture_v3:receipt")
        _hex(value["observed_inode_token"], 64, "fixture_v3:receipt")
        if value["readback_sha256"] != value["expected_sha256"]:
            raise _fail("fixture_v3:receipt")


def _validate_result_identity(value: dict[str, object], *, committed: bool) -> None:
    required = (
        "target_role",
        "expected_size",
        "expected_sha256",
        "expected_git_blob",
    )
    if committed:
        required += (
            "observed_mode",
            "observed_link_count",
            "observed_inode_token",
            "readback_sha256",
            "fsync_succeeded",
        )
    else:
        required += ("receipt_prefix_before_intent_sha256", "failure_absent")
    _exact_dict(value, required, "fixture_v3:receipt")
    if value["target_role"] != "result":
        raise _fail("fixture_v3:receipt")
    _exact_int(value["expected_size"], "fixture_v3:receipt", 1, 100_000_000)
    _hex(value["expected_sha256"], 64, "fixture_v3:receipt")
    _hex(value["expected_git_blob"], 40, "fixture_v3:receipt")
    if committed:
        if (
            value["observed_mode"] != FIXED_FILE_MODE
            or value["observed_link_count"] != 1
            or value["readback_sha256"] != value["expected_sha256"]
            or value["fsync_succeeded"] is not True
        ):
            raise _fail("fixture_v3:receipt")
        _hex(value["observed_inode_token"], 64, "fixture_v3:receipt")
    else:
        _hex(value["receipt_prefix_before_intent_sha256"], 64, "fixture_v3:receipt")
        if value["failure_absent"] is not True:
            raise _fail("fixture_v3:receipt")


def _validate_receipt_details(event: str, details: object) -> dict[str, object]:
    if event == "attempt_started":
        record = _exact_dict(
            details,
            (
                "render_count",
                "render_equal",
                "render_identities",
                "target_absence",
                "publication_order",
                "requested_flags",
                "requested_modes",
                "upstream_public_conformance",
                "zero_counts",
            ),
            "fixture_v3:receipt",
        )
        if record["render_count"] != 2 or record["render_equal"] is not True:
            raise _fail("fixture_v3:receipt")
        identities = _exact_dict(
            record["render_identities"],
            FIXTURE_ARTIFACT_ROLES,
            "fixture_v3:receipt",
        )
        for role in FIXTURE_ARTIFACT_ROLES:
            _validate_receipt_artifact_identity(identities[role])
        absence = _exact_dict(
            record["target_absence"],
            FIXED_TARGET_ROLE_ORDER,
            "fixture_v3:receipt",
        )
        if any(value is not True for value in absence.values()):
            raise _fail("fixture_v3:receipt")
        _exact_string_list(record["publication_order"], PUBLICATION_ORDER, "fixture_v3:receipt")
        if record["requested_flags"] != _requested_flags() or record["requested_modes"] != _requested_modes():
            raise _fail("fixture_v3:receipt")
        upstream = _exact_dict(
            record["upstream_public_conformance"],
            ("role", "read_count", "byte_count", "sha256", "git_blob", "replay_signature"),
            "fixture_v3:receipt",
        )
        if (
            upstream["role"] != "phase17a_public_conformance"
            or upstream["read_count"] != 1
            or upstream["byte_count"] != PHASE17A_CONFORMANCE_ARTIFACT_SIZE
            or upstream["sha256"] != PHASE17A_CONFORMANCE_ARTIFACT_SHA256
            or upstream["git_blob"] != PHASE17A_CONFORMANCE_ARTIFACT_GIT_BLOB
            or upstream["replay_signature"] != PHASE17A_CONFORMANCE_REPLAY_SIGNATURE
        ):
            raise _fail("fixture_v3:receipt")
        if record["zero_counts"] != {key: 0 for key in _ZERO_COUNT_KEYS}:
            raise _fail("fixture_v3:receipt")
        return record
    if event == "target_intent":
        record = details if type(details) is dict else {}
        _validate_expected_identity(record, published=False)
        return record
    if event == "target_published":
        record = details if type(details) is dict else {}
        _validate_expected_identity(record, published=True)
        return record
    if event == "result_intent":
        record = details if type(details) is dict else {}
        _validate_result_identity(record, committed=False)
        return record
    if event == "result_committed":
        record = details if type(details) is dict else {}
        _validate_result_identity(record, committed=True)
        return record
    record = _exact_dict(
        details,
        (
            "stage",
            "target_role",
            "published_roles",
            "partial_roles",
            "partial_result_target",
            "result_bytes_canonical",
            "result_durability_unconfirmed",
            "valid_result_present",
        ),
        "fixture_v3:receipt",
    )
    _enum(record["stage"], PUBLICATION_FAILURE_STAGE_ORDER, "fixture_v3:receipt")
    if record["target_role"] is not None:
        _enum(record["target_role"], PUBLICATION_ORDER, "fixture_v3:receipt")
    published = _exact_string_list(
        record["published_roles"],
        FIXTURE_ARTIFACT_ROLES,
        "fixture_v3:receipt",
        ordered_subset=True,
    )
    partial = _exact_string_list(
        record["partial_roles"],
        FIXTURE_ARTIFACT_ROLES,
        "fixture_v3:receipt",
        ordered_subset=True,
    )
    if set(published) & set(partial):
        raise _fail("fixture_v3:receipt")
    for key in (
        "partial_result_target",
        "result_bytes_canonical",
        "result_durability_unconfirmed",
        "valid_result_present",
    ):
        _exact_bool(record[key], "fixture_v3:receipt")
    if record["valid_result_present"] is not False:
        raise _fail("fixture_v3:receipt")
    if not record["partial_result_target"] and (
        record["result_bytes_canonical"] or record["result_durability_unconfirmed"]
    ):
        raise _fail("fixture_v3:receipt")
    return record


def validate_receipt_bytes(data: object) -> tuple[dict[str, object], ...]:
    if type(data) is not bytes:
        raise _fail("fixture_v3:type")
    if not data or not data.endswith(b"\n"):
        raise _fail("fixture_v3:receipt")
    lines = data.splitlines(keepends=True)
    if not lines or b"" in lines:
        raise _fail("fixture_v3:receipt")
    events: list[dict[str, object]] = []
    source_commit = ""
    previous_line = b""
    receipt_prefix = b""
    render_identities: dict[str, object] | None = None
    next_target_index = 0
    pending_intent: dict[str, object] | None = None
    result_intent: dict[str, object] | None = None
    terminal = False
    for sequence, line in enumerate(lines):
        if terminal:
            raise _fail("fixture_v3:receipt_chain")
        try:
            stored = canonical.validate_canonical_bytes(line)
        except canonical.CanonicalError:
            raise _fail("fixture_v3:receipt") from None
        record = _exact_dict(
            stored,
            (
                "schema",
                "schema_version",
                "sequence",
                "event",
                "source_commit",
                "previous_line_sha256",
                "details",
                "event_sha256",
                "event_signature",
            ),
            "fixture_v3:receipt",
        )
        if record["schema"] != RECEIPT_EVENT_SCHEMA or record["schema_version"] != 1:
            raise _fail("fixture_v3:receipt")
        if record["sequence"] != sequence:
            raise _fail("fixture_v3:receipt_chain")
        event = _enum(record["event"], RECEIPT_EVENT_ORDER, "fixture_v3:receipt")
        current_source = _hex(record["source_commit"], 40, "fixture_v3:receipt")
        if sequence == 0:
            source_commit = current_source
        elif current_source != source_commit:
            raise _fail("fixture_v3:receipt_chain")
        expected_previous = "0" * 64 if sequence == 0 else _sha256(previous_line)
        if record["previous_line_sha256"] != expected_previous:
            raise _fail("fixture_v3:receipt_chain")
        _hex(record["event_sha256"], 64, "fixture_v3:receipt")
        _hex(record["event_signature"], 64, "fixture_v3:receipt")
        event_payload = {
            key: value
            for key, value in record.items()
            if key not in {"event_sha256", "event_signature"}
        }
        if record["event_sha256"] != _sha256(_canonical_bytes(event_payload, "fixture_v3:receipt")):
            raise _fail("fixture_v3:receipt_chain")
        signed_event = {**event_payload, "event_sha256": record["event_sha256"]}
        try:
            signature = canonical.domain_signature(
                RECEIPT_SIGNATURE_DOMAIN,
                signed_event,
                signature_field="event_signature",
            )
        except canonical.CanonicalError:
            raise _fail("fixture_v3:receipt") from None
        if record["event_signature"] != signature:
            raise _fail("fixture_v3:receipt_chain")
        details = _validate_receipt_details(event, record["details"])
        if sequence == 0:
            if event != "attempt_started":
                raise _fail("fixture_v3:receipt_chain")
            render_identities = details["render_identities"]
        elif event == "attempt_started":
            raise _fail("fixture_v3:receipt_chain")
        elif event == "target_intent":
            if pending_intent is not None or next_target_index >= len(FIXTURE_ARTIFACT_ROLES):
                raise _fail("fixture_v3:receipt_chain")
            role = FIXTURE_ARTIFACT_ROLES[next_target_index]
            if details["target_role"] != role or render_identities is None:
                raise _fail("fixture_v3:receipt_chain")
            identity = render_identities[role]
            if (
                details["expected_size"] != identity["byte_count"]
                or details["expected_sha256"] != identity["sha256"]
                or details["expected_git_blob"] != identity["git_blob"]
            ):
                raise _fail("fixture_v3:receipt_chain")
            pending_intent = details
        elif event == "target_published":
            if pending_intent is None or details["target_role"] != pending_intent["target_role"]:
                raise _fail("fixture_v3:receipt_chain")
            for key in ("expected_size", "expected_sha256", "expected_git_blob", "pre_state_absent"):
                if details[key] != pending_intent[key]:
                    raise _fail("fixture_v3:receipt_chain")
            pending_intent = None
            next_target_index += 1
        elif event == "result_intent":
            if pending_intent is not None or next_target_index != len(FIXTURE_ARTIFACT_ROLES) or result_intent is not None:
                raise _fail("fixture_v3:receipt_chain")
            if details["receipt_prefix_before_intent_sha256"] != _sha256(receipt_prefix):
                raise _fail("fixture_v3:receipt_chain")
            result_intent = details
        elif event == "result_committed":
            if result_intent is None:
                raise _fail("fixture_v3:receipt_chain")
            for key in ("expected_size", "expected_sha256", "expected_git_blob"):
                if details[key] != result_intent[key]:
                    raise _fail("fixture_v3:receipt_chain")
            terminal = True
        else:
            if sequence == 0:
                raise _fail("fixture_v3:receipt_chain")
            chronological_published = list(FIXTURE_ARTIFACT_ROLES[:next_target_index])
            if details["published_roles"] != chronological_published:
                raise _fail("fixture_v3:receipt_chain")
            terminal = True
        events.append(record)
        receipt_prefix += line
        previous_line = line
    return tuple(events)


def _protocol_identities() -> dict[str, object]:
    return {
        "phase17a_completion_audit_commit": PHASE17A_COMPLETION_AUDIT_COMMIT,
        "phase17b_protocol_commit": PHASE17B_PROTOCOL_COMMIT,
        "phase17b_protocol_pre_anchor_blob": PHASE17B_PROTOCOL_PRE_ANCHOR_GIT_BLOB,
        "phase17b_protocol_documentation_anchor_commit": PHASE17B_PROTOCOL_DOCUMENTATION_ANCHOR_COMMIT,
        "phase17b_owner_implementation_commit": PHASE17B_OWNER_IMPLEMENTATION_COMMIT,
        "phase17b_owner_git_blob": PHASE17B_OWNER_IMPLEMENTATION_GIT_BLOB,
        "phase17b_test_git_blob": PHASE17B_OWNER_TEST_GIT_BLOB,
        "phase17b_implementation_documentation_anchor_commit": PHASE17B_IMPLEMENTATION_DOCUMENTATION_ANCHOR_COMMIT,
    }


def _combined_inventory_digests(manifest: FixtureManifest) -> dict[str, object]:
    records = _dict(manifest.partitions)
    result: dict[str, object] = {}
    for kind in ("text", "token", "template", "wording", "semantic", "profile", "context"):
        values: list[str] = []
        for partition in PARTITION_ORDER:
            record = records[partition]
            if type(record) is not dict or type(record.get("inventory_digests")) is not dict:
                raise _fail("fixture_v3:schema")
            values.append(_hex(record["inventory_digests"].get(kind), 64, "fixture_v3:schema"))
        result[kind] = _sha256(_canonical_bytes(values))
    return result


def _publication_result_bytes(
    *,
    source_commit: str,
    bundle: tuple[bytes, bytes, bytes, bytes],
    manifest: FixtureManifest,
    receipt_prefix_sha256: str,
    result_intent_sequence: int,
) -> bytes:
    artifact_identities: dict[str, object] = {}
    for role, data in zip(FIXTURE_ARTIFACT_ROLES, bundle, strict=True):
        identity = _artifact_identity(data)
        artifact_identities[role] = {
            **identity,
            "mode": FIXED_FILE_MODE,
            "link_count": 1,
        }
    topology = {"total": dict(TOTAL_COUNTS)}
    topology.update({role: dict(PARTITION_COUNTS) for role in PARTITION_ORDER})
    payload = {
        "schema": PUBLICATION_RESULT_SCHEMA,
        "schema_version": 1,
        "status": "fixture_publication_passed",
        "source_commit": source_commit,
        "protocol_identities": _protocol_identities(),
        "artifact_identities": artifact_identities,
        "receipt_prefix_before_result_intent_sha256": receipt_prefix_sha256,
        "receipt_result_intent_sequence": result_intent_sequence,
        "topology": topology,
        "schedules": _schedule_contract(),
        "inventory_digests": _combined_inventory_digests(manifest),
        "zero_counts": {key: 0 for key in _ZERO_COUNT_KEYS},
        "false_claims": {key: False for key in _FALSE_CLAIM_KEYS},
    }
    data = _canonical_bytes(_signed(PUBLICATION_RESULT_SIGNATURE_DOMAIN, payload))
    _validate_publication_result_bytes(data)
    return data


def _publication_failure_bytes(
    *,
    source_commit: str,
    stage: str,
    target_role: str | None,
    receipt_bytes: bytes,
    receipt_last_sequence: int,
    published_roles: list[str],
    partial_roles: list[str],
    partial_result_target: bool,
    result_bytes_canonical: bool,
    result_durability_unconfirmed: bool,
) -> bytes:
    payload = {
        "schema": PUBLICATION_FAILURE_SCHEMA,
        "schema_version": 1,
        "status": "fixture_publication_failed",
        "source_commit": source_commit,
        "stage": stage,
        "target_role": target_role,
        "receipt_last_sequence": receipt_last_sequence,
        "receipt_exact_bytes_sha256": _sha256(receipt_bytes),
        "published_roles": published_roles,
        "partial_roles": partial_roles,
        "partial_result_target": partial_result_target,
        "result_bytes_canonical": result_bytes_canonical,
        "result_durability_unconfirmed": result_durability_unconfirmed,
        "valid_result_present": False,
        "zero_counts": {key: 0 for key in _ZERO_COUNT_KEYS},
        "false_claims": {key: False for key in _FALSE_CLAIM_KEYS},
    }
    data = _canonical_bytes(_signed(PUBLICATION_FAILURE_SIGNATURE_DOMAIN, payload))
    _validate_publication_failure_bytes(data)
    return data


def _validate_publication_result_bytes(data: bytes) -> dict[str, object]:
    try:
        payload = canonical.validate_canonical_bytes(data)
    except canonical.CanonicalError:
        raise _fail("fixture_v3:result_state") from None
    record = _exact_dict(
        payload,
        (
            "schema",
            "schema_version",
            "status",
            "source_commit",
            "protocol_identities",
            "artifact_identities",
            "receipt_prefix_before_result_intent_sha256",
            "receipt_result_intent_sequence",
            "topology",
            "schedules",
            "inventory_digests",
            "zero_counts",
            "false_claims",
            canonical.SIGNATURE_FIELD,
        ),
        "fixture_v3:result_state",
    )
    if (
        record["schema"] != PUBLICATION_RESULT_SCHEMA
        or record["schema_version"] != 1
        or record["status"] != "fixture_publication_passed"
        or not canonical.verify_domain_signature(PUBLICATION_RESULT_SIGNATURE_DOMAIN, record)
    ):
        raise _fail("fixture_v3:result_state")
    _hex(record["source_commit"], 40, "fixture_v3:result_state")
    if record["protocol_identities"] != _protocol_identities():
        raise _fail("fixture_v3:result_state")
    identities = _exact_dict(
        record["artifact_identities"],
        FIXTURE_ARTIFACT_ROLES,
        "fixture_v3:result_state",
    )
    for role in FIXTURE_ARTIFACT_ROLES:
        identity = _exact_dict(
            identities[role],
            ("byte_count", "sha256", "git_blob", "replay_signature", "mode", "link_count"),
            "fixture_v3:result_state",
        )
        _exact_int(identity["byte_count"], "fixture_v3:result_state", 1, 100_000_000)
        _hex(identity["sha256"], 64, "fixture_v3:result_state")
        _hex(identity["git_blob"], 40, "fixture_v3:result_state")
        _hex(identity["replay_signature"], 64, "fixture_v3:result_state")
        if identity["mode"] != FIXED_FILE_MODE or identity["link_count"] != 1:
            raise _fail("fixture_v3:result_state")
    _hex(record["receipt_prefix_before_result_intent_sha256"], 64, "fixture_v3:result_state")
    _exact_int(record["receipt_result_intent_sequence"], "fixture_v3:result_state", 1, 64)
    topology = {"total": dict(TOTAL_COUNTS)}
    topology.update({role: dict(PARTITION_COUNTS) for role in PARTITION_ORDER})
    if record["topology"] != topology or record["schedules"] != _schedule_contract():
        raise _fail("fixture_v3:result_state")
    digests = _exact_dict(
        record["inventory_digests"],
        ("text", "token", "template", "wording", "semantic", "profile", "context"),
        "fixture_v3:result_state",
    )
    for value in digests.values():
        _hex(value, 64, "fixture_v3:result_state")
    if (
        record["zero_counts"] != {key: 0 for key in _ZERO_COUNT_KEYS}
        or record["false_claims"] != {key: False for key in _FALSE_CLAIM_KEYS}
    ):
        raise _fail("fixture_v3:result_state")
    return record


def _validate_publication_failure_bytes(data: bytes) -> dict[str, object]:
    try:
        payload = canonical.validate_canonical_bytes(data)
    except canonical.CanonicalError:
        raise _fail("fixture_v3:result_state") from None
    record = _exact_dict(
        payload,
        (
            "schema",
            "schema_version",
            "status",
            "source_commit",
            "stage",
            "target_role",
            "receipt_last_sequence",
            "receipt_exact_bytes_sha256",
            "published_roles",
            "partial_roles",
            "partial_result_target",
            "result_bytes_canonical",
            "result_durability_unconfirmed",
            "valid_result_present",
            "zero_counts",
            "false_claims",
            canonical.SIGNATURE_FIELD,
        ),
        "fixture_v3:result_state",
    )
    if (
        record["schema"] != PUBLICATION_FAILURE_SCHEMA
        or record["schema_version"] != 1
        or record["status"] != "fixture_publication_failed"
        or not canonical.verify_domain_signature(PUBLICATION_FAILURE_SIGNATURE_DOMAIN, record)
    ):
        raise _fail("fixture_v3:result_state")
    _hex(record["source_commit"], 40, "fixture_v3:result_state")
    _enum(record["stage"], PUBLICATION_FAILURE_STAGE_ORDER, "fixture_v3:result_state")
    if record["target_role"] is not None:
        _enum(record["target_role"], PUBLICATION_ORDER, "fixture_v3:result_state")
    _exact_int(record["receipt_last_sequence"], "fixture_v3:result_state", 0, 64)
    _hex(record["receipt_exact_bytes_sha256"], 64, "fixture_v3:result_state")
    published = _exact_string_list(
        record["published_roles"],
        FIXTURE_ARTIFACT_ROLES,
        "fixture_v3:result_state",
        ordered_subset=True,
    )
    partial = _exact_string_list(
        record["partial_roles"],
        FIXTURE_ARTIFACT_ROLES,
        "fixture_v3:result_state",
        ordered_subset=True,
    )
    if set(published) & set(partial):
        raise _fail("fixture_v3:result_state")
    for key in (
        "partial_result_target",
        "result_bytes_canonical",
        "result_durability_unconfirmed",
        "valid_result_present",
    ):
        _exact_bool(record[key], "fixture_v3:result_state")
    if record["valid_result_present"] is not False:
        raise _fail("fixture_v3:result_state")
    if not record["partial_result_target"] and (
        record["result_bytes_canonical"] or record["result_durability_unconfirmed"]
    ):
        raise _fail("fixture_v3:result_state")
    if (
        record["zero_counts"] != {key: 0 for key in _ZERO_COUNT_KEYS}
        or record["false_claims"] != {key: False for key in _FALSE_CLAIM_KEYS}
    ):
        raise _fail("fixture_v3:result_state")
    return record


def _assert_safe_directory(path: Path) -> Path:
    if not isinstance(path, Path):
        raise _fail("fixture_v3:type")
    absolute = path.absolute()
    current = Path(absolute.anchor)
    try:
        for part in absolute.parts[1:]:
            current = current / part
            info = os.lstat(current)
            if stat.S_ISLNK(info.st_mode):
                raise _fail("fixture_v3:output_state")
        final = os.lstat(absolute)
    except FileNotFoundError:
        raise _fail("fixture_v3:output_state") from None
    except OSError:
        raise _fail("fixture_v3:publication") from None
    if not stat.S_ISDIR(final.st_mode):
        raise _fail("fixture_v3:output_state")
    return absolute


def _open_directory(path: Path) -> int:
    absolute = _assert_safe_directory(path)
    flags = os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0)
    try:
        return os.open(absolute, flags)
    except OSError:
        raise _fail("fixture_v3:publication") from None


def _role_name(role: str) -> str:
    if role not in FIXED_TARGET_ROLE_ORDER:
        raise _fail("fixture_v3:type")
    return Path(FIXED_ARTIFACT_PATHS[role]).name


def _target_exists(directory_fd: int, role: str) -> bool:
    try:
        os.stat(_role_name(role), dir_fd=directory_fd, follow_symlinks=False)
    except FileNotFoundError:
        return False
    except OSError:
        raise _fail("fixture_v3:publication") from None
    return True


def _write_all(file_descriptor: int, data: bytes, *, maximum_chunk: int | None = None) -> None:
    view = memoryview(data)
    written = 0
    while written < len(view):
        end = len(view) if maximum_chunk is None else min(len(view), written + maximum_chunk)
        try:
            count = os.write(file_descriptor, view[written:end])
        except OSError:
            raise _fail("fixture_v3:publication") from None
        if count <= 0:
            raise _fail("fixture_v3:publication")
        written += count


def _create_target(
    directory_fd: int,
    role: str,
    data: bytes,
    *,
    fault_stage: str | None,
    maximum_chunk: int | None,
    publication_state: dict[str, bool] | None = None,
) -> dict[str, object]:
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0)
    name = _role_name(role)
    file_descriptor = -1
    try:
        if fault_stage == f"{role}_appeared":
            hostile = os.open(name, flags, FIXED_FILE_MODE, dir_fd=directory_fd)
            os.close(hostile)
        file_descriptor = os.open(name, flags, FIXED_FILE_MODE, dir_fd=directory_fd)
        if publication_state is not None:
            publication_state["created"] = True
        os.fchmod(file_descriptor, 0o600 if fault_stage == f"{role}_wrong_mode" else FIXED_FILE_MODE)
        if fault_stage == f"{role}_write":
            raise OSError
        _write_all(file_descriptor, data, maximum_chunk=maximum_chunk)
        if fault_stage == f"{role}_fsync":
            raise OSError
        os.fsync(file_descriptor)
        if publication_state is not None:
            publication_state["fsync_succeeded"] = True
        written_stat = os.fstat(file_descriptor)
    except (LanguageMechanicsV3FixtureError, OSError):
        raise _fail("fixture_v3:publication") from None
    finally:
        if file_descriptor >= 0:
            try:
                os.close(file_descriptor)
            except OSError:
                pass
    if fault_stage == f"{role}_wrong_link":
        try:
            os.link(
                name,
                f".{role}.invented-hostile-link",
                src_dir_fd=directory_fd,
                dst_dir_fd=directory_fd,
                follow_symlinks=False,
            )
        except OSError:
            raise _fail("fixture_v3:publication") from None
    read_descriptor = -1
    try:
        read_descriptor = os.open(
            name,
            os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0),
            dir_fd=directory_fd,
        )
        observed_stat = os.fstat(read_descriptor)
        chunks: list[bytes] = []
        remaining = len(data) + 1
        while remaining > 0:
            chunk = os.read(read_descriptor, min(65_536, remaining))
            if not chunk:
                break
            chunks.append(chunk)
            remaining -= len(chunk)
        readback = b"".join(chunks)
    except OSError:
        raise _fail("fixture_v3:publication") from None
    finally:
        if read_descriptor >= 0:
            try:
                os.close(read_descriptor)
            except OSError:
                pass
    if fault_stage == f"{role}_readback":
        readback += b"x"
    if (
        not stat.S_ISREG(observed_stat.st_mode)
        or stat.S_IMODE(observed_stat.st_mode) != FIXED_FILE_MODE
        or observed_stat.st_nlink != 1
        or observed_stat.st_size != len(data)
        or (observed_stat.st_dev, observed_stat.st_ino) != (written_stat.st_dev, written_stat.st_ino)
        or readback != data
    ):
        raise _fail("fixture_v3:publication")
    return {
        "observed_mode": stat.S_IMODE(observed_stat.st_mode),
        "observed_link_count": observed_stat.st_nlink,
        "observed_inode_token": _domain_digest(
            "language-mechanics-v3:fixture-inode:v1",
            f"{role}:{observed_stat.st_dev}:{observed_stat.st_ino}",
        ),
        "readback_sha256": _sha256(readback),
    }


def _read_role_bytes(directory_fd: int, role: str, *, maximum: int) -> bytes:
    file_descriptor = -1
    try:
        file_descriptor = os.open(
            _role_name(role),
            os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0),
            dir_fd=directory_fd,
        )
        info = os.fstat(file_descriptor)
        if not stat.S_ISREG(info.st_mode) or info.st_size < 0 or info.st_size > maximum:
            raise _fail("fixture_v3:publication")
        chunks: list[bytes] = []
        remaining = info.st_size
        while remaining:
            chunk = os.read(file_descriptor, min(65_536, remaining))
            if not chunk:
                raise _fail("fixture_v3:publication")
            chunks.append(chunk)
            remaining -= len(chunk)
        return b"".join(chunks)
    except FileNotFoundError:
        raise _fail("fixture_v3:output_state") from None
    except OSError:
        raise _fail("fixture_v3:publication") from None
    finally:
        if file_descriptor >= 0:
            try:
                os.close(file_descriptor)
            except OSError:
                pass


def _append_receipt_event(
    receipt_fd: int,
    receipt_lines: list[bytes],
    *,
    event: str,
    source_commit: str,
    details: dict[str, object],
    fault_stage: str | None,
    maximum_chunk: int | None,
) -> bytes:
    sequence = len(receipt_lines)
    previous = "0" * 64 if not receipt_lines else _sha256(receipt_lines[-1])
    line = _receipt_event_bytes(
        sequence=sequence,
        event=event,
        source_commit=source_commit,
        previous_line_sha256=previous,
        details=details,
    )
    if fault_stage == f"receipt_append_{sequence}":
        raise _fail("fixture_v3:publication")
    _write_all(receipt_fd, line, maximum_chunk=maximum_chunk)
    if fault_stage == f"receipt_fsync_{sequence}":
        raise _fail("fixture_v3:publication")
    try:
        os.fsync(receipt_fd)
    except OSError:
        raise _fail("fixture_v3:publication") from None
    receipt_lines.append(line)
    return line


def _partial_publication_state(
    directory_fd: int,
    published_roles: list[str],
) -> tuple[list[str], bool, bool]:
    partial_roles = [
        role
        for role in FIXTURE_ARTIFACT_ROLES
        if role not in published_roles and _target_exists(directory_fd, role)
    ]
    partial_result = _target_exists(directory_fd, "result")
    result_canonical = False
    if partial_result:
        try:
            result_data = _read_role_bytes(directory_fd, "result", maximum=2_000_000)
            payload = canonical.validate_canonical_bytes(result_data)
            result_canonical = type(payload) is dict
        except (LanguageMechanicsV3FixtureError, canonical.CanonicalError):
            result_canonical = False
    return partial_roles, partial_result, result_canonical


def _validate_publication_material(
    bundle: tuple[bytes, bytes, bytes, bytes],
    manifest: FixtureManifest,
) -> None:
    if _manifest_bytes(manifest) != bundle[3]:
        raise _fail("fixture_v3:canonical")
    if _dict(manifest.authoritative_identities) != _authoritative_identities():
        raise _fail("fixture_v3:upstream_identity")
    if _dict(manifest.aggregate_privacy, "fixture_v3:privacy") != _aggregate_privacy():
        raise _fail("fixture_v3:privacy")
    if _dict(manifest.publication_contract) != {
        "publication_order": list(PUBLICATION_ORDER),
        "receipt_schema": RECEIPT_EVENT_SCHEMA,
        "receipt_first": True,
        "no_replace": True,
        "fixed_mode": FIXED_FILE_MODE,
        "retry_allowed": False,
    }:
        raise _fail("fixture_v3:schema")
    records = _dict(manifest.partitions)
    if tuple(records) != PARTITION_ORDER:
        raise _fail("fixture_v3:topology")
    for role, data in zip(PARTITION_ORDER, bundle[:3], strict=True):
        record = records[role]
        identity = _artifact_identity(data)
        if type(record) is not dict or any(
            record.get(key) != value
            for key, value in identity.items()
        ):
            raise _fail("fixture_v3:canonical")
    _artifact_identity(bundle[3])


def _publish_bundle_in_directory(
    *,
    output_directory: Path,
    source_commit: str,
    upstream: VerifiedUpstreamContract,
    bundle: tuple[bytes, bytes, bytes, bytes],
    manifest: FixtureManifest,
    fault_stage: str | None = None,
    maximum_write_chunk: int | None = None,
) -> dict[str, object]:
    _require_upstream(upstream)
    _hex(source_commit, 40, "fixture_v3:source_commit")
    if type(bundle) is not tuple or len(bundle) != 4 or any(type(item) is not bytes for item in bundle):
        raise _fail("fixture_v3:type")
    if type(manifest) is not FixtureManifest or type(fault_stage) not in {str, type(None)}:
        raise _fail("fixture_v3:type")
    if maximum_write_chunk is not None:
        _exact_int(maximum_write_chunk, "fixture_v3:type", 1, 1_000_000)
    _validate_publication_material(bundle, manifest)
    directory_fd = _open_directory(output_directory)
    receipt_fd = -1
    receipt_lines: list[bytes] = []
    published_roles: list[str] = []
    sequence_zero_durable = False
    receipt_append_broken = False
    committed = False
    result_publication_state = {"created": False, "fsync_succeeded": False}
    failure_stage = "receipt_append"
    target_role: str | None = None
    try:
        if any(_target_exists(directory_fd, role) for role in FIXED_TARGET_ROLE_ORDER):
            raise _fail("fixture_v3:output_state")
        identities = {
            role: _artifact_identity(data)
            for role, data in zip(FIXTURE_ARTIFACT_ROLES, bundle, strict=True)
        }
        receipt_fd = os.open(
            _role_name("receipt"),
            os.O_WRONLY | os.O_APPEND | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0),
            FIXED_FILE_MODE,
            dir_fd=directory_fd,
        )
        os.fchmod(receipt_fd, FIXED_FILE_MODE)
        receipt_stat = os.fstat(receipt_fd)
        if (
            not stat.S_ISREG(receipt_stat.st_mode)
            or stat.S_IMODE(receipt_stat.st_mode) != FIXED_FILE_MODE
            or receipt_stat.st_nlink != 1
        ):
            raise _fail("fixture_v3:publication")
        try:
            _append_receipt_event(
                receipt_fd,
                receipt_lines,
                event="attempt_started",
                source_commit=source_commit,
                details={
                    "render_count": 2,
                    "render_equal": True,
                    "render_identities": identities,
                    "target_absence": {role: True for role in FIXED_TARGET_ROLE_ORDER},
                    "publication_order": list(PUBLICATION_ORDER),
                    "requested_flags": _requested_flags(),
                    "requested_modes": _requested_modes(),
                    "upstream_public_conformance": {
                        "role": "phase17a_public_conformance",
                        "read_count": 1,
                        "byte_count": upstream.byte_count,
                        "sha256": upstream.sha256,
                        "git_blob": upstream.git_blob,
                        "replay_signature": upstream.replay_signature,
                    },
                    "zero_counts": {key: 0 for key in _ZERO_COUNT_KEYS},
                },
                fault_stage=fault_stage,
                maximum_chunk=maximum_write_chunk,
            )
            sequence_zero_durable = True
        except LanguageMechanicsV3FixtureError:
            receipt_append_broken = True
            raise
        for role, data in zip(FIXTURE_ARTIFACT_ROLES, bundle, strict=True):
            target_role = role
            identity = identities[role]
            intent = {
                "target_role": role,
                "expected_size": identity["byte_count"],
                "expected_sha256": identity["sha256"],
                "expected_git_blob": identity["git_blob"],
                "pre_state_absent": True,
            }
            failure_stage = "receipt_append"
            try:
                _append_receipt_event(
                    receipt_fd,
                    receipt_lines,
                    event="target_intent",
                    source_commit=source_commit,
                    details=intent,
                    fault_stage=fault_stage,
                    maximum_chunk=maximum_write_chunk,
                )
            except LanguageMechanicsV3FixtureError:
                receipt_append_broken = True
                raise
            failure_stage = f"{role}_write"
            observation = _create_target(
                directory_fd,
                role,
                data,
                fault_stage=fault_stage,
                maximum_chunk=maximum_write_chunk,
            )
            failure_stage = "receipt_append"
            try:
                _append_receipt_event(
                    receipt_fd,
                    receipt_lines,
                    event="target_published",
                    source_commit=source_commit,
                    details={**intent, **observation},
                    fault_stage=fault_stage,
                    maximum_chunk=maximum_write_chunk,
                )
            except LanguageMechanicsV3FixtureError:
                receipt_append_broken = True
                raise
            published_roles.append(role)
        target_role = "result"
        receipt_prefix_sha256 = _sha256(b"".join(receipt_lines))
        result_data = _publication_result_bytes(
            source_commit=source_commit,
            bundle=bundle,
            manifest=manifest,
            receipt_prefix_sha256=receipt_prefix_sha256,
            result_intent_sequence=len(receipt_lines),
        )
        result_identity = {
            "target_role": "result",
            "expected_size": len(result_data),
            "expected_sha256": _sha256(result_data),
            "expected_git_blob": _git_blob(result_data),
        }
        failure_stage = "result_intent"
        if fault_stage == "result_intent":
            raise _fail("fixture_v3:publication")
        try:
            _append_receipt_event(
                receipt_fd,
                receipt_lines,
                event="result_intent",
                source_commit=source_commit,
                details={
                    **result_identity,
                    "receipt_prefix_before_intent_sha256": receipt_prefix_sha256,
                    "failure_absent": True,
                },
                fault_stage=fault_stage,
                maximum_chunk=maximum_write_chunk,
            )
        except LanguageMechanicsV3FixtureError:
            receipt_append_broken = True
            raise
        failure_stage = "result_write"
        result_observation = _create_target(
            directory_fd,
            "result",
            result_data,
            fault_stage=fault_stage,
            maximum_chunk=maximum_write_chunk,
            publication_state=result_publication_state,
        )
        failure_stage = "result_commit"
        if fault_stage == "result_commit":
            raise _fail("fixture_v3:publication")
        try:
            _append_receipt_event(
                receipt_fd,
                receipt_lines,
                event="result_committed",
                source_commit=source_commit,
                details={
                    **result_identity,
                    **result_observation,
                    "fsync_succeeded": True,
                },
                fault_stage=fault_stage,
                maximum_chunk=maximum_write_chunk,
            )
        except LanguageMechanicsV3FixtureError:
            receipt_append_broken = True
            raise
        committed = True
        receipt_data = b"".join(receipt_lines)
        validate_receipt_bytes(receipt_data)
        persisted_receipt = _read_role_bytes(directory_fd, "receipt", maximum=2_000_000)
        if persisted_receipt != receipt_data:
            raise _fail("fixture_v3:result_state")
        persisted_result = _read_role_bytes(directory_fd, "result", maximum=2_000_000)
        if persisted_result != result_data or _target_exists(directory_fd, "failure"):
            raise _fail("fixture_v3:result_state")
        result_payload = _validate_publication_result_bytes(result_data)
        if fault_stage == "report_after_commit":
            return result_payload
        return result_payload
    except (LanguageMechanicsV3FixtureError, OSError) as error:
        if committed:
            result_payload = _validate_publication_result_bytes(
                _read_role_bytes(directory_fd, "result", maximum=2_000_000)
            )
            return result_payload
        if not sequence_zero_durable:
            if (
                isinstance(error, LanguageMechanicsV3FixtureError)
                and error.code == "fixture_v3:output_state"
            ):
                raise _fail("fixture_v3:output_state") from None
            raise _fail("fixture_v3:publication") from None
        partial_roles, partial_result, result_canonical = _partial_publication_state(
            directory_fd,
            published_roles,
        )
        if not receipt_append_broken and receipt_fd >= 0:
            try:
                _append_receipt_event(
                    receipt_fd,
                    receipt_lines,
                    event="attempt_failed",
                    source_commit=source_commit,
                    details={
                        "stage": failure_stage,
                        "target_role": target_role,
                        "published_roles": list(published_roles),
                        "partial_roles": partial_roles,
                        "partial_result_target": partial_result,
                        "result_bytes_canonical": result_canonical,
                        "result_durability_unconfirmed": (
                            partial_result and not result_publication_state["fsync_succeeded"]
                        ),
                        "valid_result_present": False,
                    },
                    fault_stage=None,
                    maximum_chunk=maximum_write_chunk,
                )
            except LanguageMechanicsV3FixtureError:
                pass
        try:
            receipt_data = _read_role_bytes(directory_fd, "receipt", maximum=2_000_000)
        except LanguageMechanicsV3FixtureError:
            receipt_data = b"".join(receipt_lines)
        failure_data = _publication_failure_bytes(
            source_commit=source_commit,
            stage=failure_stage,
            target_role=target_role,
            receipt_bytes=receipt_data,
            receipt_last_sequence=len(receipt_lines) - 1,
            published_roles=list(published_roles),
            partial_roles=partial_roles,
            partial_result_target=partial_result,
            result_bytes_canonical=result_canonical,
            result_durability_unconfirmed=(
                partial_result and not result_publication_state["fsync_succeeded"]
            ),
        )
        try:
            _create_target(
                directory_fd,
                "failure",
                failure_data,
                fault_stage=None,
                maximum_chunk=maximum_write_chunk,
            )
        except LanguageMechanicsV3FixtureError:
            pass
        raise _fail("fixture_v3:publication") from None
    finally:
        if receipt_fd >= 0:
            try:
                os.close(receipt_fd)
            except OSError:
                pass
        try:
            os.close(directory_fd)
        except OSError:
            pass


def _read_public_upstream(path: Path) -> bytes:
    parent_fd = _open_directory(path.parent)
    try:
        name = path.name
        file_descriptor = os.open(
            name,
            os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0),
            dir_fd=parent_fd,
        )
        try:
            info = os.fstat(file_descriptor)
            if (
                not stat.S_ISREG(info.st_mode)
                or info.st_nlink != 1
                or info.st_size != PHASE17A_CONFORMANCE_ARTIFACT_SIZE
            ):
                raise _fail("fixture_v3:upstream_identity")
            chunks: list[bytes] = []
            remaining = info.st_size
            while remaining:
                chunk = os.read(file_descriptor, min(65_536, remaining))
                if not chunk:
                    raise _fail("fixture_v3:upstream_identity")
                chunks.append(chunk)
                remaining -= len(chunk)
            return b"".join(chunks)
        finally:
            os.close(file_descriptor)
    except (FileNotFoundError, OSError):
        raise _fail("fixture_v3:upstream_identity") from None
    finally:
        os.close(parent_fd)


def publish_fixed_bundle(*, source_commit: object) -> dict[str, object]:
    if type(source_commit) is not str or _HEX40.fullmatch(source_commit) is None:
        raise _fail("fixture_v3:source_commit")
    if not _implementation_ready():
        raise _fail("fixture_v3:anchor_unpinned")
    repository_root = Path(__file__).absolute().parent.parent
    upstream_bytes = _read_public_upstream(
        repository_root / "tests" / "fixtures" / "language_mechanics_v3_git_index_conformance.json"
    )
    upstream = verify_upstream_contract(upstream_bytes)
    first = render_bundle(upstream=upstream)
    second = render_bundle(upstream=upstream)
    if first != second:
        raise _fail("fixture_v3:canonical")
    partitions = tuple(build_partition(name, upstream=upstream) for name in PARTITION_ORDER)
    partition_bytes = first[:3]
    manifest = build_manifest(partitions, partition_bytes)
    if _manifest_bytes(manifest) != first[3]:
        raise _fail("fixture_v3:canonical")
    return _publish_bundle_in_directory(
        output_directory=repository_root / "tests" / "fixtures",
        source_commit=source_commit,
        upstream=upstream,
        bundle=first,
        manifest=manifest,
    )


class _Parser(argparse.ArgumentParser):
    def error(self, _message: str) -> None:
        raise _fail("fixture_v3:invalid_arguments")


def main(argv: Sequence[str] | None = None) -> int:
    raw = list(sys.argv[1:] if argv is None else argv)
    if not raw:
        return 0
    parser = _Parser(description="Language-mechanics v3 authored fixture owner")
    parser.add_argument("--publish-fixture", action="store_true")
    parser.add_argument("--source-commit")
    try:
        args = parser.parse_args(raw)
        if (
            not args.publish_fixture
            or type(args.source_commit) is not str
            or _HEX40.fullmatch(args.source_commit) is None
            or raw != ["--publish-fixture", "--source-commit", args.source_commit]
        ):
            raise _fail("fixture_v3:invalid_arguments")
        publish_fixed_bundle(source_commit=args.source_commit)
    except LanguageMechanicsV3FixtureError as exc:
        sys.stdout.buffer.write(canonical.canonical_bytes({"status": exc.code}))
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


__all__ = list(PUBLIC_API_ORDER)
