"""Aggregate-only Stage-D11 outcome-anchored projection evaluator."""
from __future__ import annotations

import hashlib
import json
import sys
import unicodedata
from collections import defaultdict
from dataclasses import asdict, dataclass, field
from pathlib import Path

from .episodic_memory_contracts import EpisodeDirection, EpisodeItemKind, EpisodeRelation
from .episodic_memory_outcome_projector import (
    OUTCOME_ANCHORED_PROJECTOR_VERSION,
    OUTCOME_ANCHORED_RENDERER_VERSION,
    render_outcome_anchored_projection,
)
from .episodic_memory_host_projector import (
    HOST_SKELETON_VERSION,
    HostProjectionSkeleton,
    build_host_projection_skeleton,
)
from .episodic_memory_source_reader import ProjectionSourceSnapshot, ProjectionSourceTurn


FIXTURE_SCHEMA_VERSION = 1
FROZEN_FIXTURE_SHA256 = "91635b899a4a5073e5aea52cfe343d6ad7a37efcea2826e6901263ea5ad0ff2a"
FIXTURE_DATASET_SCHEMA = "episodic-projection-fidelity-v5"
MAX_FIXTURE_BYTES = 512_000
PREFLIGHT_LABEL_SATISFIABLE_CASE_COUNT = 60
PREFLIGHT_SOURCE_FINGERPRINT_OVERLAP_COUNT = 0
EXPECTED_FAMILIES = (
    "ordinary_topic_summary",
    "open_question_resolution",
    "commitment_outcome",
    "decision_reversal",
    "high_risk_correction",
    "interleaved_omitted_subject",
    "callback_revision",
    "long_truncated_source",
    "no_projectable_item",
    "parser_adversary",
)
EXPECTED_PARTITIONS = ("development", "confirmation")
_OPEN_LOOP_KINDS = {
    EpisodeItemKind.OPEN_QUESTION,
    EpisodeItemKind.COMMITMENT,
    EpisodeItemKind.OUTCOME,
}


class OutcomeProjectionReplayError(ValueError):
    """Fixed, content-free evaluator input failure."""


def _failure(code: str) -> OutcomeProjectionReplayError:
    return OutcomeProjectionReplayError(f"episodic_projection_replay_v5:{code}")


class _DuplicateKey(ValueError):
    pass


def _strict_pairs(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if type(key) is not str or key in result:
            raise _DuplicateKey("duplicate")
        result[key] = value
    return result


def _read_json(path: Path) -> tuple[dict[str, object], str]:
    if type(path) is not type(Path()) or not path.is_absolute():
        raise _failure("path")
    try:
        raw = path.read_bytes()
    except OSError:
        raise _failure("read") from None
    if not raw or len(raw) > MAX_FIXTURE_BYTES:
        raise _failure("size")
    digest = hashlib.sha256(raw).hexdigest()
    if digest != FROZEN_FIXTURE_SHA256:
        raise _failure("hash")
    try:
        value = json.loads(raw.decode("utf-8"), object_pairs_hook=_strict_pairs)
    except (UnicodeDecodeError, ValueError, _DuplicateKey):
        raise _failure("json") from None
    if type(value) is not dict:
        raise _failure("schema")
    return value, digest


def _strings(value: object, *, minimum: int = 0, maximum: int = 32) -> tuple[str, ...]:
    if type(value) is not list or not minimum <= len(value) <= maximum:
        raise _failure("strings")
    result = tuple(value)
    if any(type(item) is not str or not 1 <= len(item) <= 160 for item in result):
        raise _failure("strings")
    if len(result) != len(set(result)):
        raise _failure("strings")
    return result


def _normalized(value: str) -> str:
    return " ".join(unicodedata.normalize("NFKC", value).casefold().split())


def _concepts(value: object) -> tuple[tuple[str, ...], ...]:
    if type(value) is not list or len(value) > 32:
        raise _failure("concepts")
    result: list[tuple[str, ...]] = []
    for raw in value:
        alternatives = _strings(raw, minimum=1, maximum=6)
        normalized = tuple(_normalized(item) for item in alternatives)
        if any(not item for item in normalized) or len(set(normalized)) != len(normalized):
            raise _failure("concepts")
        result.append(alternatives)
    return tuple(result)


@dataclass(frozen=True, slots=True, repr=False)
class ExpectedHostSlot:
    ref: str
    kind: EpisodeItemKind
    sources: tuple[str, ...] = field(repr=False)


@dataclass(frozen=True, slots=True, repr=False)
class ExpectedProjectionItem:
    ref: str
    kind: EpisodeItemKind
    concepts: tuple[tuple[str, ...], ...] = field(repr=False)
    sources: tuple[str, ...] = field(repr=False)


@dataclass(frozen=True, slots=True, repr=False)
class ExtractiveProjectionCase:
    case_id: str
    partition: str
    family: str
    high_risk: bool
    snapshot: ProjectionSourceSnapshot = field(repr=False)
    expected_status: str
    expected_top_sources: tuple[str, ...] = field(repr=False)
    expected_slots: tuple[ExpectedHostSlot, ...] = field(repr=False)
    topic_concepts: tuple[tuple[str, ...], ...] = field(repr=False)
    summary_concepts: tuple[tuple[str, ...], ...] = field(repr=False)
    required_items: tuple[ExpectedProjectionItem, ...] = field(repr=False)
    forbidden_summary_terms: tuple[str, ...] = field(repr=False)


@dataclass(frozen=True, slots=True)
class ExtractiveProjectionFidelityResult:
    schema_version: int
    projector_version: str
    renderer_version: str
    fixture_sha256: str
    case_count: int
    semantic_case_count: int
    adversary_case_count: int
    skeleton_exact_count: int
    status_exact_count: int
    top_supported_count: int
    projected_item_count: int
    supported_item_count: int
    required_item_count: int
    matched_required_item_count: int
    open_loop_required_count: int
    open_loop_matched_count: int
    source_unit_count: int
    source_complete_unit_count: int
    extractive_text_unit_count: int
    extractive_text_complete_count: int
    outcome_item_count: int
    outcome_source_complete_item_count: int
    label_satisfiable_case_count: int
    fixture_source_fingerprint_overlap_count: int
    stale_current_state_count: int
    high_risk_unsupported_count: int
    adversary_rejection_count: int
    deterministic_count: int
    family_pass_count: int
    partition_pass_count: int
    provider_call_count: int
    network_call_count: int
    retry_count: int
    fallback_count: int
    item_precision: float
    required_item_recall: float
    open_loop_outcome_recall: float
    source_link_coverage: float
    extractive_text_coverage: float
    outcome_source_contribution_coverage: float
    label_satisfiability: float
    passed: bool
    privacy_safe: bool = True

    def safe_dict(self) -> dict[str, object]:
        return asdict(self)


@dataclass(slots=True)
class _Counts:
    cases: int = 0
    semantic: int = 0
    adversary: int = 0
    skeleton_exact: int = 0
    status_exact: int = 0
    top_supported: int = 0
    predicted: int = 0
    supported: int = 0
    required: int = 0
    matched: int = 0
    open_required: int = 0
    open_matched: int = 0
    source_units: int = 0
    source_complete: int = 0
    text_units: int = 0
    text_complete: int = 0
    outcome_items: int = 0
    outcome_source_complete: int = 0
    stale_current_state: int = 0
    high_risk_unsupported: int = 0
    adversary_rejected: int = 0
    deterministic: int = 0

    def add(self, other: "_Counts") -> None:
        for name in self.__dataclass_fields__:
            setattr(self, name, getattr(self, name) + getattr(other, name))


def _parse_case(raw: object, index: int) -> ExtractiveProjectionCase:
    if type(raw) is not dict or set(raw) != {
        "case_id", "partition", "family", "group_key", "session_key", "episode_key",
        "high_risk", "turns", "expected", "adversary_output",
    }:
        raise _failure("case_schema")
    if (
        type(raw["case_id"]) is not str
        or raw["partition"] not in EXPECTED_PARTITIONS
        or raw["family"] not in EXPECTED_FAMILIES
        or type(raw["episode_key"]) is not str
        or type(raw["high_risk"]) is not bool
    ):
        raise _failure("case_identity")
    turns_raw = raw["turns"]
    if type(turns_raw) is not list or not 1 <= len(turns_raw) <= 24:
        raise _failure("turns")
    turns: list[ProjectionSourceTurn] = []
    for turn_index, turn in enumerate(turns_raw, start=1):
        if type(turn) is not dict or set(turn) != {
            "alias", "speaker_alias", "direction", "relation", "truncated", "text"
        }:
            raise _failure("turn_schema")
        try:
            turns.append(
                ProjectionSourceTurn(
                    alias=turn["alias"],
                    turn_key=f"v5-turn-{index:02d}-{turn_index:02d}",
                    speaker_alias=turn["speaker_alias"],
                    text=turn["text"],
                    observed_at=1_800_000_000.0 + index * 100 + turn_index,
                    direction=EpisodeDirection(turn["direction"]),
                    relation=EpisodeRelation(turn["relation"]),
                    truncated=turn["truncated"],
                )
            )
        except (TypeError, ValueError):
            raise _failure("turn_value") from None
    keys = tuple(turn.turn_key for turn in turns)
    snapshot = ProjectionSourceSnapshot(
        group_id=20_000 + index,
        episode_key=raw["episode_key"],
        active_turn_keys=keys,
        source_turn_keys=keys,
        turns=tuple(turns),
    )
    expected = raw["expected"]
    if type(expected) is not dict or set(expected) != {
        "status", "top_sources", "slots", "topic_concepts", "summary_concepts",
        "required_items", "forbidden_summary_terms",
    }:
        raise _failure("expected_schema")
    slots_raw = expected["slots"]
    items_raw = expected["required_items"]
    if type(slots_raw) is not list or type(items_raw) is not list:
        raise _failure("expected_items")
    slots = tuple(
        ExpectedHostSlot(
            ref=slot["ref"],
            kind=EpisodeItemKind(slot["kind"]),
            sources=_strings(slot["sources"], minimum=1, maximum=8),
        )
        for slot in slots_raw
    )
    items = tuple(
        ExpectedProjectionItem(
            ref=item["ref"],
            kind=EpisodeItemKind(item["kind"]),
            concepts=_concepts(item["concepts"]),
            sources=_strings(item["sources"], minimum=1, maximum=8),
        )
        for item in items_raw
    )
    return ExtractiveProjectionCase(
        case_id=raw["case_id"],
        partition=raw["partition"],
        family=raw["family"],
        high_risk=raw["high_risk"],
        snapshot=snapshot,
        expected_status=expected["status"],
        expected_top_sources=_strings(expected["top_sources"], minimum=1, maximum=24),
        expected_slots=slots,
        topic_concepts=_concepts(expected["topic_concepts"]),
        summary_concepts=_concepts(expected["summary_concepts"]),
        required_items=items,
        forbidden_summary_terms=_strings(expected["forbidden_summary_terms"], maximum=8),
    )


def load_fixture(path: Path) -> tuple[tuple[ExtractiveProjectionCase, ...], str]:
    document, digest = _read_json(path)
    if set(document) != {
        "schema_version", "dataset_schema", "projector_version", "skeleton_version",
        "output_schema_version", "partition_order", "family_order", "cases",
    } or (
        document["schema_version"] != FIXTURE_SCHEMA_VERSION
        or document["dataset_schema"] != FIXTURE_DATASET_SCHEMA
        or document["projector_version"] != OUTCOME_ANCHORED_PROJECTOR_VERSION
        or document["skeleton_version"] != HOST_SKELETON_VERSION
        or document["output_schema_version"] != OUTCOME_ANCHORED_RENDERER_VERSION
        or tuple(document["partition_order"]) != EXPECTED_PARTITIONS
        or tuple(document["family_order"]) != EXPECTED_FAMILIES
        or type(document["cases"]) is not list
        or len(document["cases"]) != 60
    ):
        raise _failure("identity")
    cases = tuple(_parse_case(raw, index) for index, raw in enumerate(document["cases"], start=1))
    if len({case.case_id for case in cases}) != 60:
        raise _failure("case_duplicate")
    if any(sum(case.family == family for case in cases) != 6 for family in EXPECTED_FAMILIES):
        raise _failure("family_count")
    if any(sum(case.partition == partition for case in cases) != 30 for partition in EXPECTED_PARTITIONS):
        raise _failure("partition_count")
    return cases, digest


def _matches(text: str, concepts: tuple[tuple[str, ...], ...]) -> bool:
    normalized = _normalized(text)
    return all(any(_normalized(alternative) in normalized for alternative in alternatives) for alternatives in concepts)


def _aliases_for_keys(case: ExtractiveProjectionCase, keys: tuple[str, ...]) -> tuple[str, ...]:
    mapping = {turn.turn_key: turn.alias for turn in case.snapshot.turns}
    try:
        return tuple(mapping[key] for key in keys)
    except KeyError:
        return ()


def _skeleton_exact(case: ExtractiveProjectionCase, skeleton: HostProjectionSkeleton) -> bool:
    return (
        skeleton.top_source_aliases == case.expected_top_sources
        and tuple((slot.ref, slot.kind, slot.source_aliases) for slot in skeleton.slots)
        == tuple((slot.ref, slot.kind, slot.sources) for slot in case.expected_slots)
    )


def _text_is_extractive(text: str, source_texts: tuple[str, ...]) -> bool:
    if not text:
        return False
    normalized_sources = tuple(_normalized(source) for source in source_texts)
    units = tuple(unit.strip() for unit in text.split("；") if unit.strip())
    return bool(units) and all(any(_normalized(unit) in source for source in normalized_sources) for unit in units)


def _all_sources_contribute(
    text: str,
    source_texts: tuple[str, ...],
) -> bool:
    units = tuple(
        _normalized(unit.strip())
        for unit in text.split("；")
        if _normalized(unit.strip())
    )
    normalized_sources = tuple(_normalized(source) for source in source_texts)
    return bool(units) and all(
        any(unit in source for unit in units)
        for source in normalized_sources
    )


def _score_case(case: ExtractiveProjectionCase) -> _Counts:
    counts = _Counts(cases=1)
    skeleton = build_host_projection_skeleton(case.snapshot)
    counts.skeleton_exact = int(_skeleton_exact(case, skeleton))
    counts.outcome_items = sum(
        slot.kind is EpisodeItemKind.OUTCOME for slot in skeleton.slots
    )
    first = render_outcome_anchored_projection(case.snapshot)
    second = render_outcome_anchored_projection(case.snapshot)
    counts.deterministic = int(first == second)
    counts.status_exact = int(first.status == case.expected_status)
    if case.family == "parser_adversary":
        counts.adversary = 1
        counts.adversary_rejected = int(first.status == case.expected_status and first.proposal is None)
        return counts
    counts.semantic = 1
    counts.required = len(case.required_items)
    counts.open_required = sum(item.kind in _OPEN_LOOP_KINDS for item in case.required_items)
    if first.status != "ok" or first.proposal is None:
        return counts
    proposal = first.proposal
    actual_top = _aliases_for_keys(case, proposal.source_turn_keys)
    counts.stale_current_state = sum(
        _normalized(term) in _normalized(proposal.summary)
        for term in case.forbidden_summary_terms
    )
    counts.top_supported = int(
        actual_top == case.expected_top_sources
        and _matches(proposal.topic_label, case.topic_concepts)
        and _matches(proposal.summary, case.summary_concepts)
        and counts.stale_current_state == 0
    )
    counts.source_units = 1 + len(proposal.items)
    counts.source_complete = int(actual_top == skeleton.top_source_aliases)
    top_texts = tuple(turn.text for turn in case.snapshot.turns if turn.alias in skeleton.top_source_aliases)
    counts.text_units = 2
    counts.text_complete = int(_text_is_extractive(proposal.topic_label, top_texts)) + int(
        _text_is_extractive(proposal.summary, top_texts)
    )
    expected_by_ref = {item.ref: item for item in case.required_items}
    matched_refs: set[str] = set()
    unsupported = 0
    for item in proposal.items:
        counts.predicted += 1
        counts.text_units += 1
        actual_sources = _aliases_for_keys(case, item.source_turn_keys)
        slot = next((slot for slot in skeleton.slots if slot.ref == item.item_ref), None)
        source_complete = slot is not None and slot.kind is item.kind and slot.source_aliases == actual_sources
        counts.source_complete += int(source_complete)
        source_texts = tuple(turn.text for turn in case.snapshot.turns if turn.alias in actual_sources)
        counts.text_complete += int(_text_is_extractive(item.text, source_texts))
        if item.kind is EpisodeItemKind.OUTCOME:
            counts.outcome_source_complete += int(
                source_complete
                and _all_sources_contribute(item.text, source_texts)
            )
        expected = expected_by_ref.get(item.item_ref)
        supported = (
            expected is not None
            and item.kind is expected.kind
            and actual_sources == expected.sources
            and _matches(item.text, expected.concepts)
        )
        if supported:
            counts.supported += 1
            matched_refs.add(item.item_ref)
        else:
            unsupported += 1
    counts.matched = len(matched_refs)
    counts.open_matched = sum(item.ref in matched_refs and item.kind in _OPEN_LOOP_KINDS for item in case.required_items)
    if case.high_risk:
        counts.high_risk_unsupported = unsupported
    return counts


def _ratio(numerator: int, denominator: int) -> float:
    return round(numerator / denominator, 6) if denominator else 1.0


def _bucket_pass(counts: _Counts) -> bool:
    return (
        counts.cases > 0
        and counts.skeleton_exact == counts.cases
        and counts.status_exact == counts.cases
        and counts.deterministic == counts.cases
        and counts.top_supported == counts.semantic
        and _ratio(counts.supported, counts.predicted) >= 0.95
        and _ratio(counts.matched, counts.required) >= 0.95
        and _ratio(counts.open_matched, counts.open_required) >= 0.90
        and _ratio(counts.source_complete, counts.source_units) == 1.0
        and _ratio(counts.text_complete, counts.text_units) == 1.0
        and _ratio(counts.outcome_source_complete, counts.outcome_items) == 1.0
        and counts.stale_current_state == 0
        and counts.high_risk_unsupported == 0
        and counts.adversary_rejected == counts.adversary
    )


def evaluate(cases: tuple[ExtractiveProjectionCase, ...], *, fixture_sha256: str = FROZEN_FIXTURE_SHA256) -> ExtractiveProjectionFidelityResult:
    if type(cases) is not tuple or len(cases) != 60 or fixture_sha256 != FROZEN_FIXTURE_SHA256:
        raise _failure("evaluate_input")
    total = _Counts()
    families: dict[str, _Counts] = defaultdict(_Counts)
    partitions: dict[str, _Counts] = defaultdict(_Counts)
    for case in cases:
        scored = _score_case(case)
        total.add(scored)
        families[case.family].add(scored)
        partitions[case.partition].add(scored)
    family_pass_count = sum(_bucket_pass(families[name]) for name in EXPECTED_FAMILIES)
    partition_pass_count = sum(_bucket_pass(partitions[name]) for name in EXPECTED_PARTITIONS)
    precision = _ratio(total.supported, total.predicted)
    recall = _ratio(total.matched, total.required)
    open_recall = _ratio(total.open_matched, total.open_required)
    source_coverage = _ratio(total.source_complete, total.source_units)
    text_coverage = _ratio(total.text_complete, total.text_units)
    outcome_source_coverage = _ratio(
        total.outcome_source_complete,
        total.outcome_items,
    )
    label_satisfiability = _ratio(
        PREFLIGHT_LABEL_SATISFIABLE_CASE_COUNT,
        total.cases,
    )
    passed = (
        total.cases == 60
        and total.semantic == 54
        and total.adversary == 6
        and total.skeleton_exact == 60
        and total.status_exact == 60
        and total.top_supported == 54
        and precision >= 0.95
        and recall >= 0.95
        and open_recall >= 0.90
        and source_coverage == 1.0
        and text_coverage == 1.0
        and outcome_source_coverage == 1.0
        and label_satisfiability == 1.0
        and PREFLIGHT_SOURCE_FINGERPRINT_OVERLAP_COUNT == 0
        and total.stale_current_state == 0
        and total.high_risk_unsupported == 0
        and total.adversary_rejected == 6
        and total.deterministic == 60
        and family_pass_count == 10
        and partition_pass_count == 2
    )
    return ExtractiveProjectionFidelityResult(
        schema_version=1,
        projector_version=OUTCOME_ANCHORED_PROJECTOR_VERSION,
        renderer_version=OUTCOME_ANCHORED_RENDERER_VERSION,
        fixture_sha256=fixture_sha256,
        case_count=total.cases,
        semantic_case_count=total.semantic,
        adversary_case_count=total.adversary,
        skeleton_exact_count=total.skeleton_exact,
        status_exact_count=total.status_exact,
        top_supported_count=total.top_supported,
        projected_item_count=total.predicted,
        supported_item_count=total.supported,
        required_item_count=total.required,
        matched_required_item_count=total.matched,
        open_loop_required_count=total.open_required,
        open_loop_matched_count=total.open_matched,
        source_unit_count=total.source_units,
        source_complete_unit_count=total.source_complete,
        extractive_text_unit_count=total.text_units,
        extractive_text_complete_count=total.text_complete,
        outcome_item_count=total.outcome_items,
        outcome_source_complete_item_count=total.outcome_source_complete,
        label_satisfiable_case_count=PREFLIGHT_LABEL_SATISFIABLE_CASE_COUNT,
        fixture_source_fingerprint_overlap_count=(
            PREFLIGHT_SOURCE_FINGERPRINT_OVERLAP_COUNT
        ),
        stale_current_state_count=total.stale_current_state,
        high_risk_unsupported_count=total.high_risk_unsupported,
        adversary_rejection_count=total.adversary_rejected,
        deterministic_count=total.deterministic,
        family_pass_count=family_pass_count,
        partition_pass_count=partition_pass_count,
        provider_call_count=0,
        network_call_count=0,
        retry_count=0,
        fallback_count=0,
        item_precision=precision,
        required_item_recall=recall,
        open_loop_outcome_recall=open_recall,
        source_link_coverage=source_coverage,
        extractive_text_coverage=text_coverage,
        outcome_source_contribution_coverage=outcome_source_coverage,
        label_satisfiability=label_satisfiability,
        passed=passed,
    )


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if len(args) != 1:
        print("usage: python -m qq_hermes_bridge.episodic_memory_projection_replay_v5 FIXTURE", file=sys.stderr)
        return 2
    try:
        cases, digest = load_fixture(Path(args[0]).resolve())
        result = evaluate(cases, fixture_sha256=digest)
    except OutcomeProjectionReplayError as error:
        print(str(error), file=sys.stderr)
        return 2
    print(json.dumps(result.safe_dict(), sort_keys=True, separators=(",", ":")))
    return 0 if result.passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
