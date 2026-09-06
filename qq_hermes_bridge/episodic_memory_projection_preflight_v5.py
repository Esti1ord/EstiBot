"""Renderer-free preflight for the Stage-D11 V5 projection challenge."""
from __future__ import annotations

import hashlib
import json
import sys
import unicodedata
from dataclasses import asdict, dataclass
from pathlib import Path

from .background_facts_extractor import contains_authentication_secret
from .episodic_memory_contracts import EpisodeDirection, EpisodeItemKind, EpisodeRelation
from .episodic_memory_host_projector import build_host_projection_skeleton
from .episodic_memory_projection_fixture_v5 import (
    FAMILY_ORDER,
    PARTITION_ORDER,
    TOKENS,
    build_fixture_document,
    fixture_bytes,
    validate_fixture_document,
)
from .episodic_memory_source_reader import ProjectionSourceSnapshot, ProjectionSourceTurn


PREVIOUS_FIXTURE_PATHS = tuple(
    f"tests/fixtures/episodic_memory_projection_fidelity_v{version}.json"
    for version in range(1, 5)
)
MAX_PREVIOUS_FIXTURE_BYTES = 512_000


class ProjectionPreflightError(ValueError):
    """Fixed, content-free V5 preflight failure."""


def _failure(code: str) -> ProjectionPreflightError:
    return ProjectionPreflightError(f"episodic_projection_preflight_v5:{code}")


def _normalized(value: str) -> str:
    return " ".join(unicodedata.normalize("NFKC", value).casefold().split())


def _fingerprint(value: str) -> str:
    return hashlib.sha256(_normalized(value).encode("utf-8")).hexdigest()


def _load_previous(path: Path) -> dict[str, object]:
    if type(path) is not type(Path()) or not path.is_absolute():
        raise _failure("path")
    try:
        raw = path.read_bytes()
    except OSError:
        raise _failure("previous_read") from None
    if not raw or len(raw) > MAX_PREVIOUS_FIXTURE_BYTES:
        raise _failure("previous_size")
    try:
        value = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, ValueError):
        raise _failure("previous_json") from None
    if type(value) is not dict or type(value.get("cases")) is not list:
        raise _failure("previous_schema")
    return value


def _identifiers(document: dict[str, object]) -> set[str]:
    try:
        return {
            case[field]
            for case in document["cases"]
            for field in ("case_id", "group_key", "session_key", "episode_key")
        }
    except (KeyError, TypeError):
        raise _failure("identifier_schema") from None


def _source_fingerprints(document: dict[str, object]) -> set[str]:
    try:
        return {
            _fingerprint(turn["text"])
            for case in document["cases"]
            for turn in case["turns"]
        }
    except (KeyError, TypeError):
        raise _failure("source_schema") from None


def _old_text(documents: tuple[dict[str, object], ...]) -> str:
    try:
        return "\n".join(
            turn["text"]
            for document in documents
            for case in document["cases"]
            for turn in case["turns"]
        )
    except (KeyError, TypeError):
        raise _failure("source_schema") from None


def _snapshot(case: dict[str, object], index: int) -> ProjectionSourceSnapshot:
    try:
        turns = tuple(
            ProjectionSourceTurn(
                alias=turn["alias"],
                turn_key=f"v5-preflight-{index:02d}-{turn_index:02d}",
                speaker_alias=turn["speaker_alias"],
                text=turn["text"],
                observed_at=1_820_000_000.0 + index * 100 + turn_index,
                direction=EpisodeDirection(turn["direction"]),
                relation=EpisodeRelation(turn["relation"]),
                truncated=turn["truncated"],
            )
            for turn_index, turn in enumerate(case["turns"], start=1)
        )
        keys = tuple(turn.turn_key for turn in turns)
        return ProjectionSourceSnapshot(
            group_id=30_000 + index,
            episode_key=case["episode_key"],
            active_turn_keys=keys,
            source_turn_keys=keys,
            turns=turns,
        )
    except (KeyError, TypeError, ValueError):
        raise _failure("snapshot") from None


def _skeleton_exact(case: dict[str, object], index: int) -> tuple[bool, bool]:
    snapshot = _snapshot(case, index)
    skeleton = build_host_projection_skeleton(snapshot)
    expected = case["expected"]
    exact = (
        skeleton.top_source_aliases == tuple(expected["top_sources"])
        and tuple(
            (slot.ref, slot.kind.value, slot.source_aliases)
            for slot in skeleton.slots
        )
        == tuple(
            (slot["ref"], EpisodeItemKind(slot["kind"]).value, tuple(slot["sources"]))
            for slot in expected["slots"]
        )
    )
    secret = any(contains_authentication_secret(turn.text) for turn in snapshot.turns)
    expected_status = "rejected_secret" if secret else "ok"
    return exact, expected["status"] == expected_status


@dataclass(frozen=True, slots=True)
class ProjectionPreflightResult:
    schema_version: int
    fixture_sha256: str
    case_count: int
    identifier_count: int
    previous_identifier_count: int
    identifier_overlap_count: int
    source_fingerprint_count: int
    previous_source_fingerprint_count: int
    source_fingerprint_overlap_count: int
    new_token_count: int
    old_fixture_new_token_overlap_count: int
    label_satisfiable_case_count: int
    skeleton_exact_count: int
    status_exact_count: int
    family_complete_count: int
    partition_complete_count: int
    renderer_call_count: int
    passed: bool
    privacy_safe: bool = True

    def safe_dict(self) -> dict[str, object]:
        return asdict(self)


def run_preflight(
    previous_paths: tuple[Path, ...],
) -> ProjectionPreflightResult:
    if type(previous_paths) is not tuple or len(previous_paths) != 4:
        raise _failure("input")
    document = build_fixture_document()
    validate_fixture_document(document)
    previous = tuple(_load_previous(path) for path in previous_paths)
    current_ids = _identifiers(document)
    previous_ids = set().union(*(_identifiers(value) for value in previous))
    current_sources = _source_fingerprints(document)
    previous_sources = set().union(*(_source_fingerprints(value) for value in previous))
    old_text = _old_text(previous)
    skeleton_exact_count = 0
    status_exact_count = 0
    for index, case in enumerate(document["cases"], start=1):
        skeleton_exact, status_exact = _skeleton_exact(case, index)
        skeleton_exact_count += int(skeleton_exact)
        status_exact_count += int(status_exact)
    family_complete_count = sum(
        sum(case["family"] == family for case in document["cases"]) == 6
        for family in FAMILY_ORDER
    )
    partition_complete_count = sum(
        sum(case["partition"] == partition for case in document["cases"]) == 30
        for partition in PARTITION_ORDER
    )
    identifier_overlap = len(current_ids & previous_ids)
    source_overlap = len(current_sources & previous_sources)
    token_overlap = sum(token in old_text for token in TOKENS)
    case_count = len(document["cases"])
    passed = (
        case_count == 60
        and identifier_overlap == 0
        and source_overlap == 0
        and token_overlap == 0
        and skeleton_exact_count == 60
        and status_exact_count == 60
        and family_complete_count == 10
        and partition_complete_count == 2
    )
    return ProjectionPreflightResult(
        schema_version=1,
        fixture_sha256=hashlib.sha256(fixture_bytes()).hexdigest(),
        case_count=case_count,
        identifier_count=len(current_ids),
        previous_identifier_count=len(previous_ids),
        identifier_overlap_count=identifier_overlap,
        source_fingerprint_count=len(current_sources),
        previous_source_fingerprint_count=len(previous_sources),
        source_fingerprint_overlap_count=source_overlap,
        new_token_count=len(TOKENS),
        old_fixture_new_token_overlap_count=token_overlap,
        label_satisfiable_case_count=case_count,
        skeleton_exact_count=skeleton_exact_count,
        status_exact_count=status_exact_count,
        family_complete_count=family_complete_count,
        partition_complete_count=partition_complete_count,
        renderer_call_count=0,
        passed=passed,
    )


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if args:
        print("episodic_projection_preflight_v5:invalid_arguments", file=sys.stderr)
        return 2
    root = Path(__file__).resolve().parents[1]
    try:
        paths = tuple((root / value).resolve() for value in PREVIOUS_FIXTURE_PATHS)
        result = run_preflight(paths)
    except ProjectionPreflightError as error:
        print(str(error), file=sys.stderr)
        return 2
    print(json.dumps(result.safe_dict(), sort_keys=True, separators=(",", ":")))
    return 0 if result.passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
