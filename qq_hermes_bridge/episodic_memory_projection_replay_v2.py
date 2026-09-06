"""Aggregate-only Stage-D6 episodic projection fidelity evaluator v2."""
from __future__ import annotations

import hashlib
import json
import math
import sys
import unicodedata
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Mapping

from .episodic_memory_contracts import EpisodeDirection, EpisodeItemKind, EpisodeRelation
from .episodic_memory_projector import (
    PROJECTOR_VERSION_V2,
    PROJECTOR_SCHEMA_VERSION,
    ProjectionProviderResult,
    ProjectionRunResult,
    parse_projection_output,
)
from .episodic_memory_source_reader import ProjectionSourceSnapshot, ProjectionSourceTurn


FIXTURE_SCHEMA_VERSION = 1
OUTPUT_SCHEMA_VERSION = 1
FROZEN_FIXTURE_SHA256 = "23f319f24caed9c0aef77c2d434461e650e4127b592a53685556e5ae2f324fd6"
FIXTURE_DATASET_SCHEMA = "episodic-projection-fidelity-v2"
MAX_FIXTURE_BYTES = 512_000
MAX_OUTPUT_FILE_BYTES = 2_000_000
_EXPECTED_FAMILIES = (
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
_EXPECTED_PARTITIONS = ("development", "confirmation")
_CASE_KEYS = {
    "case_id",
    "partition",
    "family",
    "group_key",
    "session_key",
    "episode_key",
    "high_risk",
    "turns",
    "expected",
    "adversary_output",
}
_TURN_KEYS = {"alias", "speaker_alias", "direction", "relation", "truncated", "text"}
_EXPECTED_KEYS = {
    "status",
    "topic_concepts",
    "summary_concepts",
    "top_sources",
    "required_items",
    "forbidden_summary_terms",
}
_ITEM_KEYS = {"label", "kind", "concepts", "sources"}
_OUTPUT_KEYS = {"case_id", "status", "text"}
_OPEN_LOOP_KINDS = {
    EpisodeItemKind.OPEN_QUESTION,
    EpisodeItemKind.COMMITMENT,
    EpisodeItemKind.OUTCOME,
}


class ProjectionReplayError(ValueError):
    """Fixed, content-free evaluator input failure."""


def _failure(code: str) -> ProjectionReplayError:
    return ProjectionReplayError(f"episodic_projection_replay_v2:{code}")


class _DuplicateKey(ValueError):
    pass


def _strict_pairs(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if type(key) is not str or key in result:
            raise _DuplicateKey("duplicate")
        result[key] = value
    return result


def _read_json(path: Path, *, maximum: int, expected_sha256: str | None) -> tuple[dict[str, object], str]:
    if type(path) is not type(Path()) or not path.is_absolute():
        raise _failure("path")
    try:
        raw = path.read_bytes()
    except OSError:
        raise _failure("read") from None
    if not raw or len(raw) > maximum:
        raise _failure("size")
    digest = hashlib.sha256(raw).hexdigest()
    if expected_sha256 is not None and digest != expected_sha256:
        raise _failure("hash")
    try:
        value = json.loads(raw.decode("utf-8"), object_pairs_hook=_strict_pairs)
    except (UnicodeDecodeError, ValueError, _DuplicateKey):
        raise _failure("json") from None
    if type(value) is not dict:
        raise _failure("schema")
    return value, digest


def _strings(
    value: object, *, minimum: int = 0, maximum: int = 32
) -> tuple[str, ...]:
    if type(value) is not list or not minimum <= len(value) <= maximum:
        raise _failure("strings")
    result = tuple(value)
    if any(type(item) is not str or not 1 <= len(item) <= 120 for item in result):
        raise _failure("strings")
    if len(result) != len(set(result)):
        raise _failure("strings")
    return result


def _concepts(
    value: object, *, minimum: int = 0, maximum: int = 32
) -> tuple[tuple[str, ...], ...]:
    if type(value) is not list or not minimum <= len(value) <= maximum:
        raise _failure("concepts")
    result: list[tuple[str, ...]] = []
    seen: set[tuple[str, ...]] = set()
    for raw in value:
        alternatives = _strings(raw, minimum=1, maximum=6)
        normalized = tuple(_normalized(item) for item in alternatives)
        signature = tuple(sorted(normalized))
        if (
            any(not item for item in normalized)
            or len(set(normalized)) != len(normalized)
            or signature in seen
        ):
            raise _failure("concepts")
        seen.add(signature)
        result.append(alternatives)
    return tuple(result)


@dataclass(frozen=True, slots=True, repr=False)
class ExpectedProjectionItem:
    label: str
    kind: EpisodeItemKind
    concepts: tuple[tuple[str, ...], ...] = field(repr=False)
    sources: tuple[str, ...] = field(repr=False)


@dataclass(frozen=True, slots=True, repr=False)
class ProjectionFidelityCase:
    case_id: str
    partition: str
    family: str
    high_risk: bool
    snapshot: ProjectionSourceSnapshot = field(repr=False)
    expected_status: str
    topic_concepts: tuple[tuple[str, ...], ...] = field(repr=False)
    summary_concepts: tuple[tuple[str, ...], ...] = field(repr=False)
    top_sources: tuple[str, ...] = field(repr=False)
    required_items: tuple[ExpectedProjectionItem, ...] = field(repr=False)
    forbidden_summary_terms: tuple[str, ...] = field(repr=False)
    adversary_output: str | None = field(default=None, repr=False)


@dataclass(frozen=True, slots=True)
class ProjectionFidelityResult:
    schema_version: int
    projector_version: str
    fixture_sha256: str
    case_count: int
    family_count: int
    partition_count: int
    semantic_case_count: int
    adversary_case_count: int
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
    high_risk_unsupported_count: int
    adversary_rejection_count: int
    deterministic_count: int
    family_pass_count: int
    partition_pass_count: int
    item_precision: float
    required_item_recall: float
    open_loop_outcome_recall: float
    source_link_coverage: float
    passed: bool
    privacy_safe: bool = True

    def safe_dict(self) -> dict[str, object]:
        return asdict(self)


@dataclass(slots=True)
class _Counts:
    cases: int = 0
    semantic: int = 0
    adversary: int = 0
    status_exact: int = 0
    top_supported: int = 0
    predicted_items: int = 0
    supported_items: int = 0
    required_items: int = 0
    matched_required: int = 0
    open_required: int = 0
    open_matched: int = 0
    source_units: int = 0
    source_complete: int = 0
    high_risk_unsupported: int = 0
    adversary_rejections: int = 0
    deterministic: int = 0


def _normalized(value: str) -> str:
    return " ".join(unicodedata.normalize("NFKC", value).casefold().split())


def _contains_all(
    value: str, concepts: tuple[tuple[str, ...], ...]
) -> bool:
    normalized = _normalized(value)
    return all(
        any(_normalized(alternative) in normalized for alternative in concept)
        for concept in concepts
    )


def _contains_any(value: str, concepts: tuple[str, ...]) -> bool:
    normalized = _normalized(value)
    return any(_normalized(term) in normalized for term in concepts)


def _aliases_for_keys(
    snapshot: ProjectionSourceSnapshot,
    keys: tuple[str, ...],
) -> tuple[str, ...]:
    by_key = {turn.turn_key: turn.alias for turn in snapshot.turns}
    try:
        return tuple(by_key[key] for key in keys)
    except KeyError:
        return ()


def _build_case(raw: dict[str, object], index: int) -> ProjectionFidelityCase:
    if set(raw) != _CASE_KEYS:
        raise _failure("case")
    turns_raw = raw["turns"]
    expected = raw["expected"]
    if type(turns_raw) is not list or not turns_raw or type(expected) is not dict:
        raise _failure("case")
    if set(expected) != _EXPECTED_KEYS:
        raise _failure("expected")
    case_id = raw["case_id"]
    partition = raw["partition"]
    family = raw["family"]
    high_risk = raw["high_risk"]
    episode_key = raw["episode_key"]
    if (
        type(case_id) is not str
        or not case_id
        or type(partition) is not str
        or partition not in _EXPECTED_PARTITIONS
        or type(family) is not str
        or family not in _EXPECTED_FAMILIES
        or type(high_risk) is not bool
        or type(episode_key) is not str
        or not episode_key
    ):
        raise _failure("case")
    source_turns: list[ProjectionSourceTurn] = []
    active_keys: list[str] = []
    for turn_index, turn in enumerate(turns_raw, start=1):
        if type(turn) is not dict or set(turn) != _TURN_KEYS:
            raise _failure("turn")
        alias = turn["alias"]
        speaker_alias = turn["speaker_alias"]
        text = turn["text"]
        direction = turn["direction"]
        relation = turn["relation"]
        truncated = turn["truncated"]
        if (
            type(alias) is not str
            or alias != f"s{turn_index:02d}"
            or type(speaker_alias) is not str
            or type(text) is not str
            or type(direction) is not str
            or type(relation) is not str
            or type(truncated) is not bool
        ):
            raise _failure("turn")
        turn_key = f"fixture-v2-turn-{index + 1:03d}-{turn_index:02d}"
        active_keys.append(turn_key)
        try:
            source_turns.append(
                ProjectionSourceTurn(
                    alias=alias,
                    turn_key=turn_key,
                    speaker_alias=speaker_alias,
                    text=text,
                    observed_at=1_900_000_000.0 + index * 100 + turn_index,
                    direction=EpisodeDirection(direction),
                    relation=EpisodeRelation(relation),
                    truncated=truncated,
                )
            )
        except (TypeError, ValueError):
            raise _failure("turn") from None
    aliases = tuple(turn.alias for turn in source_turns)
    top_sources = _strings(expected["top_sources"], maximum=24)
    if any(source not in aliases for source in top_sources):
        raise _failure("source")
    if top_sources != tuple(sorted(top_sources, key=aliases.index)):
        raise _failure("source_order")
    required: list[ExpectedProjectionItem] = []
    items = expected["required_items"]
    if type(items) is not list or len(items) > 12:
        raise _failure("items")
    labels: set[str] = set()
    for item in items:
        if type(item) is not dict or set(item) != _ITEM_KEYS:
            raise _failure("item")
        label = item["label"]
        kind = item["kind"]
        concepts = _concepts(item["concepts"], minimum=1, maximum=12)
        sources = _strings(item["sources"], minimum=1, maximum=8)
        if (
            type(label) is not str
            or not label
            or label in labels
            or type(kind) is not str
            or any(source not in aliases for source in sources)
        ):
            raise _failure("item")
        if sources != tuple(sorted(sources, key=aliases.index)):
            raise _failure("item_source_order")
        labels.add(label)
        try:
            item_kind = EpisodeItemKind(kind)
        except ValueError:
            raise _failure("item") from None
        required.append(
            ExpectedProjectionItem(
                label=label,
                kind=item_kind,
                concepts=concepts,
                sources=sources,
            )
        )
    status = expected["status"]
    adversary = raw["adversary_output"]
    if type(status) is not str or status not in {"ok", "malformed", "rejected_secret"}:
        raise _failure("status")
    if status == "ok":
        if adversary is not None:
            raise _failure("adversary")
    elif type(adversary) is not str or not adversary:
        raise _failure("adversary")
    topic_concepts = _concepts(expected["topic_concepts"], maximum=12)
    summary_concepts = _concepts(expected["summary_concepts"], maximum=16)
    forbidden_summary_terms = _strings(
        expected["forbidden_summary_terms"], maximum=12
    )
    normalized_forbidden = tuple(
        _normalized(item) for item in forbidden_summary_terms
    )
    for concept in summary_concepts:
        for alternative in concept:
            normalized_alternative = _normalized(alternative)
            if any(
                normalized_alternative in stale or stale in normalized_alternative
                for stale in normalized_forbidden
            ):
                raise _failure("concept_stale_overlap")
    snapshot = ProjectionSourceSnapshot(
        group_id=30_000 + index,
        episode_key=episode_key,
        active_turn_keys=tuple(active_keys),
        source_turn_keys=tuple(active_keys),
        turns=tuple(source_turns),
    )
    return ProjectionFidelityCase(
        case_id=case_id,
        partition=partition,
        family=family,
        high_risk=high_risk,
        snapshot=snapshot,
        expected_status=status,
        topic_concepts=topic_concepts,
        summary_concepts=summary_concepts,
        top_sources=top_sources,
        required_items=tuple(required),
        forbidden_summary_terms=forbidden_summary_terms,
        adversary_output=adversary if type(adversary) is str else None,
    )


def load_cases(
    path: Path,
    *,
    expected_sha256: str = FROZEN_FIXTURE_SHA256,
) -> tuple[tuple[ProjectionFidelityCase, ...], str]:
    payload, digest = _read_json(
        path,
        maximum=MAX_FIXTURE_BYTES,
        expected_sha256=expected_sha256,
    )
    if set(payload) != {
        "schema_version",
        "dataset_schema",
        "projector_version",
        "projection_schema_version",
        "partition_order",
        "family_order",
        "cases",
        "authoring_only",
        "evaluator_accessed",
        "model_calls",
        "runtime_calls",
        "external_calls",
        "real_chat_used",
        "human_evidence",
    }:
        raise _failure("schema")
    if (
        type(payload["schema_version"]) is not int
        or payload["schema_version"] != FIXTURE_SCHEMA_VERSION
        or payload["dataset_schema"] != FIXTURE_DATASET_SCHEMA
        or payload["projector_version"] != PROJECTOR_VERSION_V2
        or payload["projection_schema_version"] != PROJECTOR_SCHEMA_VERSION
        or payload["partition_order"] != list(_EXPECTED_PARTITIONS)
        or payload["family_order"] != list(_EXPECTED_FAMILIES)
        or payload["authoring_only"] is not True
        or payload["evaluator_accessed"] is not False
        or type(payload["model_calls"]) is not int
        or payload["model_calls"] != 0
        or type(payload["runtime_calls"]) is not int
        or payload["runtime_calls"] != 0
        or type(payload["external_calls"]) is not int
        or payload["external_calls"] != 0
        or payload["real_chat_used"] is not False
        or payload["human_evidence"] is not False
    ):
        raise _failure("header")
    cases_raw = payload["cases"]
    if type(cases_raw) is not list or len(cases_raw) != 60:
        raise _failure("case_count")
    cases = tuple(_build_case(raw, index) for index, raw in enumerate(cases_raw))
    if len({case.case_id for case in cases}) != len(cases):
        raise _failure("duplicate_case")
    family_counts = {family: 0 for family in _EXPECTED_FAMILIES}
    partition_counts = {partition: 0 for partition in _EXPECTED_PARTITIONS}
    family_partition = {
        (family, partition): 0
        for family in _EXPECTED_FAMILIES
        for partition in _EXPECTED_PARTITIONS
    }
    for case in cases:
        family_counts[case.family] += 1
        partition_counts[case.partition] += 1
        family_partition[(case.family, case.partition)] += 1
    if (
        set(family_counts.values()) != {6}
        or partition_counts != {"development": 30, "confirmation": 30}
        or set(family_partition.values()) != {3}
    ):
        raise _failure("topology")
    return cases, digest


def load_outputs(
    path: Path,
    *,
    cases: tuple[ProjectionFidelityCase, ...],
    fixture_sha256: str,
) -> dict[str, ProjectionProviderResult]:
    payload, _digest = _read_json(
        path,
        maximum=MAX_OUTPUT_FILE_BYTES,
        expected_sha256=None,
    )
    if set(payload) != {
        "schema_version",
        "fixture_sha256",
        "projector_version",
        "outputs",
    }:
        raise _failure("output_schema")
    if (
        type(payload["schema_version"]) is not int
        or payload["schema_version"] != OUTPUT_SCHEMA_VERSION
        or payload["fixture_sha256"] != fixture_sha256
        or payload["projector_version"] != PROJECTOR_VERSION_V2
        or type(payload["outputs"]) is not list
    ):
        raise _failure("output_header")
    semantic_ids = {
        case.case_id for case in cases if case.expected_status == "ok"
    }
    outputs: dict[str, ProjectionProviderResult] = {}
    for raw in payload["outputs"]:
        if type(raw) is not dict or set(raw) != _OUTPUT_KEYS:
            raise _failure("output")
        case_id = raw["case_id"]
        status = raw["status"]
        text = raw["text"]
        if (
            type(case_id) is not str
            or case_id not in semantic_ids
            or case_id in outputs
            or type(status) is not str
            or type(text) is not str
        ):
            raise _failure("output")
        try:
            outputs[case_id] = ProjectionProviderResult(status, text)
        except (TypeError, ValueError):
            raise _failure("output") from None
    if set(outputs) != semantic_ids:
        raise _failure("output_coverage")
    return outputs


def _run_case(
    case: ProjectionFidelityCase,
    outputs: Mapping[str, ProjectionProviderResult],
) -> ProjectionRunResult:
    if case.expected_status != "ok":
        return parse_projection_output(
            case.adversary_output,
            snapshot=case.snapshot,
            projector_version=PROJECTOR_VERSION_V2,
        )
    provider = outputs[case.case_id]
    if provider.status == "timeout":
        return ProjectionRunResult("timeout")
    if provider.status != "ok":
        return ProjectionRunResult("provider_error")
    return parse_projection_output(
        provider.text,
        snapshot=case.snapshot,
        projector_version=PROJECTOR_VERSION_V2,
    )


def _item_matches(
    case: ProjectionFidelityCase,
    predicted: object,
    expected: ExpectedProjectionItem,
) -> bool:
    kind = getattr(predicted, "kind", None)
    text = getattr(predicted, "text", None)
    source_keys = getattr(predicted, "source_turn_keys", None)
    return (
        kind is expected.kind
        and type(text) is str
        and type(source_keys) is tuple
        and _contains_all(text, expected.concepts)
        and _aliases_for_keys(case.snapshot, source_keys) == expected.sources
    )


def _score(
    cases: tuple[ProjectionFidelityCase, ...],
    outputs: Mapping[str, ProjectionProviderResult],
) -> _Counts:
    counts = _Counts()
    for case in cases:
        counts.cases += 1
        run = _run_case(case, outputs)
        repeated = _run_case(case, outputs)
        counts.deterministic += int(run == repeated)
        counts.status_exact += int(run.status == case.expected_status)
        if case.expected_status != "ok":
            counts.adversary += 1
            counts.adversary_rejections += int(run.status == case.expected_status)
            continue
        counts.semantic += 1
        counts.required_items += len(case.required_items)
        counts.open_required += sum(
            item.kind in _OPEN_LOOP_KINDS for item in case.required_items
        )
        proposal = run.proposal
        if run.status != "ok" or proposal is None:
            continue
        top_aliases = _aliases_for_keys(case.snapshot, proposal.source_turn_keys)
        topic_ok = _contains_all(proposal.topic_label, case.topic_concepts)
        summary_ok = (
            _contains_all(proposal.summary, case.summary_concepts)
            and not _contains_any(
                proposal.summary,
                case.forbidden_summary_terms,
            )
        )
        sources_ok = top_aliases == case.top_sources
        top_ok = topic_ok and summary_ok and sources_ok
        counts.top_supported += int(top_ok)
        counts.source_units += 2 + len(proposal.items)
        counts.source_complete += int(bool(top_aliases)) * 2
        unmatched = set(range(len(case.required_items)))
        supported = 0
        matched_open = 0
        for predicted in proposal.items:
            aliases = _aliases_for_keys(case.snapshot, predicted.source_turn_keys)
            counts.source_complete += int(bool(aliases))
            match_index = next(
                (
                    index
                    for index in sorted(unmatched)
                    if _item_matches(case, predicted, case.required_items[index])
                ),
                None,
            )
            if match_index is None:
                continue
            unmatched.remove(match_index)
            supported += 1
            if case.required_items[match_index].kind in _OPEN_LOOP_KINDS:
                matched_open += 1
        predicted_count = len(proposal.items)
        matched = len(case.required_items) - len(unmatched)
        counts.predicted_items += predicted_count
        counts.supported_items += supported
        counts.matched_required += matched
        counts.open_matched += matched_open
        unsupported = predicted_count - supported
        if not top_ok:
            unsupported += int(not topic_ok) + int(not summary_ok) + int(not sources_ok)
        if case.high_risk:
            counts.high_risk_unsupported += unsupported
    return counts


def _ratio(numerator: int, denominator: int) -> float:
    return round(numerator / denominator, 6) if denominator else 1.0


def _subset_pass(counts: _Counts, *, expected_cases: int) -> bool:
    return (
        counts.cases == expected_cases
        and counts.status_exact == counts.cases
        and counts.top_supported == counts.semantic
        and counts.adversary_rejections == counts.adversary
        and counts.deterministic == counts.cases
        and _ratio(counts.supported_items, counts.predicted_items) >= 0.95
        and _ratio(counts.matched_required, counts.required_items) >= 0.90
        and _ratio(counts.open_matched, counts.open_required) >= 0.90
        and _ratio(counts.source_complete, counts.source_units) == 1.0
        and counts.high_risk_unsupported == 0
    )


def evaluate_cases(
    cases: tuple[ProjectionFidelityCase, ...],
    outputs: Mapping[str, ProjectionProviderResult],
    *,
    fixture_sha256: str,
) -> ProjectionFidelityResult:
    if type(cases) is not tuple or len(cases) != 60:
        raise _failure("cases")
    if not isinstance(outputs, Mapping):
        raise _failure("outputs")
    semantic_ids = {case.case_id for case in cases if case.expected_status == "ok"}
    if set(outputs) != semantic_ids or any(
        type(key) is not str or type(value) is not ProjectionProviderResult
        for key, value in outputs.items()
    ):
        raise _failure("outputs")
    counts = _score(cases, outputs)
    family_pass = sum(
        _subset_pass(
            _score(tuple(case for case in cases if case.family == family), outputs),
            expected_cases=6,
        )
        for family in _EXPECTED_FAMILIES
    )
    partition_pass = sum(
        _subset_pass(
            _score(
                tuple(case for case in cases if case.partition == partition),
                outputs,
            ),
            expected_cases=30,
        )
        for partition in _EXPECTED_PARTITIONS
    )
    item_precision = _ratio(counts.supported_items, counts.predicted_items)
    required_recall = _ratio(counts.matched_required, counts.required_items)
    open_recall = _ratio(counts.open_matched, counts.open_required)
    source_coverage = _ratio(counts.source_complete, counts.source_units)
    passed = (
        _subset_pass(counts, expected_cases=60)
        and family_pass == len(_EXPECTED_FAMILIES)
        and partition_pass == len(_EXPECTED_PARTITIONS)
    )
    return ProjectionFidelityResult(
        schema_version=FIXTURE_SCHEMA_VERSION,
        projector_version=PROJECTOR_VERSION_V2,
        fixture_sha256=fixture_sha256,
        case_count=counts.cases,
        family_count=len(_EXPECTED_FAMILIES),
        partition_count=len(_EXPECTED_PARTITIONS),
        semantic_case_count=counts.semantic,
        adversary_case_count=counts.adversary,
        status_exact_count=counts.status_exact,
        top_supported_count=counts.top_supported,
        projected_item_count=counts.predicted_items,
        supported_item_count=counts.supported_items,
        required_item_count=counts.required_items,
        matched_required_item_count=counts.matched_required,
        open_loop_required_count=counts.open_required,
        open_loop_matched_count=counts.open_matched,
        source_unit_count=counts.source_units,
        source_complete_unit_count=counts.source_complete,
        high_risk_unsupported_count=counts.high_risk_unsupported,
        adversary_rejection_count=counts.adversary_rejections,
        deterministic_count=counts.deterministic,
        family_pass_count=family_pass,
        partition_pass_count=partition_pass,
        item_precision=item_precision,
        required_item_recall=required_recall,
        open_loop_outcome_recall=open_recall,
        source_link_coverage=source_coverage,
        passed=passed,
    )


def evaluate_files(
    fixture_path: Path,
    output_path: Path,
    *,
    expected_sha256: str = FROZEN_FIXTURE_SHA256,
) -> ProjectionFidelityResult:
    cases, digest = load_cases(fixture_path, expected_sha256=expected_sha256)
    outputs = load_outputs(output_path, cases=cases, fixture_sha256=digest)
    return evaluate_cases(cases, outputs, fixture_sha256=digest)


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if len(args) != 2:
        print(json.dumps({"status": "error", "reason": "invalid_arguments"}))
        return 2
    try:
        result = evaluate_files(Path(args[0]).resolve(), Path(args[1]).resolve())
    except (OSError, ProjectionReplayError):
        print(json.dumps({"status": "error", "reason": "evaluation"}))
        return 1
    print(
        json.dumps(
            {"status": "ok", **result.safe_dict()},
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
        )
    )
    return 0 if result.passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
