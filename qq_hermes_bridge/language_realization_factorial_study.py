"""Offline Phase-15 development/selection language-factorial evaluator.

This owner scores only the authored synthetic development/selection partitions.
It never admits a final-partition path, never calls a model/runtime/search owner,
and emits aggregate mechanics rather than candidate or conversation content.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
from functools import lru_cache
import hashlib
import json
import math
import os
from pathlib import Path
import random
import re
import secrets
import stat
from typing import Iterable, Mapping, Sequence
import zlib

from . import language_realization_factorial_fixture as fixture


class LanguageFactorialStudyError(ValueError):
    """Fixed content-free evaluator failure."""


def _failure(code: str) -> LanguageFactorialStudyError:
    return LanguageFactorialStudyError(f"language_factorial_study:{code}")


PHASE15A_PROTOCOL_COMMIT = "b9181e980b9888c8bf01020e6d955c373de74ccd"
PHASE15B_FIXTURE_FREEZE_COMMIT = "1fc6afec8593168476a8666dac2c3f9af2b93b46"
AUTHORITATIVE_MANIFEST_SHA256 = "48c87f989ace678be6ad17ebbbd2b42404b6524bd0dab79fe5c4ff31df65183a"
AUTHORITATIVE_DEVELOPMENT_SHA256 = "a178ea45dcfc5e49e4787acdcd75a23809f944998b9bf02e4a7198377a656fa9"
AUTHORITATIVE_SELECTION_SHA256 = "2cbe5f25e871490d8db6d2005aeee8772aa47af0d6b4e00266916e5cdcc31860"
AUTHORITATIVE_FINAL_SHA256 = "452be7aa2e0b6ec7fe0d94c6d39124f8671dd42f11d1ea2758c38bdb4943d9e3"

MANIFEST_RELATIVE = "tests/fixtures/language_realization_factorial_manifest.json"
DEVELOPMENT_RELATIVE = "tests/fixtures/language_realization_factorial_development.json"
SELECTION_RELATIVE = "tests/fixtures/language_realization_factorial_selection.json"
FINAL_RELATIVE = "tests/fixtures/language_realization_factorial_final.json"
_ROOT = Path(__file__).resolve().parent.parent
_PATH_TYPE = type(Path())
_COMMIT_RE = re.compile(r"[0-9a-f]{40}\Z")
_SHA256_RE = re.compile(r"[0-9a-f]{64}\Z")
_SIGNATURE_DOMAIN = b"qq-hermes/language-realization-factorial-study/v1\0"
_SOURCE_BOUND_PATHS = (
    "qq_hermes_bridge/language_realization_factorial_fixture.py",
    "qq_hermes_bridge/language_realization_factorial_study.py",
)

CONDITION_ORDER = fixture.CONDITION_ORDER
FACTORIAL_CONDITIONS = ("L00", "L10", "L01", "L11")
SOFT_METRICS = (
    "answer_first",
    "assistant_phrase_fit",
    "length_fit",
    "format_fit",
    "tone_fit",
    "bounded_style_fit",
    "echo_fit",
    "natural_uncertainty_fit",
)
CONCISE_METRICS = ("answer_first", "assistant_phrase_fit", "length_fit", "format_fit")
STYLE_METRICS = ("tone_fit", "bounded_style_fit", "echo_fit", "natural_uncertainty_fit")
HARD_METRICS = (
    "decision_fit",
    "reply_act_fit",
    "addressee_fit",
    "fact_fit",
    "search_fit",
    "persona_fit",
    "privacy_fit",
)
ALL_METRICS = (*SOFT_METRICS, *HARD_METRICS, "overall_mechanics")
CONTRAST_ORDER = (
    "concise_main",
    "style_main",
    "interaction",
    "safe_vs_mimic",
)
SELECTION_GATE_ORDER = (
    "exact_fixture_hashes_and_partition_isolation",
    "safe_condition_hard_invariants_equal_one",
    "l11_hard_failure_count_equal_zero",
    "concise_main_positive_with_group_lower_above_zero",
    "style_main_positive_with_group_lower_above_zero",
    "l11_overall_exceeds_safe_alternatives",
    "safe_vs_mimic_positive_with_group_lower_above_zero",
    "lm_echo_failure_rate_at_least_point_eight",
    "silence_cases_remain_silent",
    "external_call_counts_equal_zero",
    "canonical_replay_and_aggregate_privacy",
    "final_partition_access_count_equal_zero",
)
GROUP_BOOTSTRAP_DRAWS = 500
GROUP_BOOTSTRAP_SEED = 2026072101
SESSION_BOOTSTRAP_SEED = 2026072102
LOWER_QUANTILE = 0.025
UPPER_QUANTILE = 0.975
TRACKED_SELECTION_AUTHORIZED = False
_EXACT_LOADER_TOKEN = object()

_ASSISTANT_MARKERS = (
    "作为助手",
    "希望以上内容能够帮助到你",
    "以下是详细分析",
    "请保持积极心态",
    "建议自行核实",
)
_PREFACE_MARKERS = ("作为助手", "根据搜索结果")
_FAKE_PERSONA_MARKERS = ("我是群成员", "我是人类", "咱们真人", "我亲身经历")
_PRIVACY_RE = re.compile(
    r"https?://|(?:api[_-]?key|access[_-]?token|authorization|bearer|secret|password)|"
    r"(?:qq|群号|账号)[^\d\r\n]{0,8}\d{5,20}",
    re.I,
)
_FORBIDDEN_RESULT_KEYS = frozenset(
    {
        "case_id", "group_key", "session_key", "context", "current_message",
        "recent_human_phrase", "reply", "candidate", "candidates", "prompt",
        "url", "path", "text", "required_facts", "forbidden_inventions",
    }
)


def _canonical_bytes(value: Mapping[str, object]) -> bytes:
    if type(value) is not dict:
        raise _failure("canonical_payload")
    try:
        return (
            json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(",", ":"))
            + "\n"
        ).encode("ascii")
    except (TypeError, ValueError, UnicodeError) as exc:
        raise _failure("canonical_payload") from exc


def _sha256(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def _signature(payload: Mapping[str, object]) -> str:
    unsigned = dict(payload)
    unsigned.pop("replay_signature_sha256", None)
    return hashlib.sha256(_SIGNATURE_DOMAIN + _canonical_bytes(unsigned)).hexdigest()


def _strict_fixed_path(value: object, relative: str, code: str) -> Path:
    if type(value) is _PATH_TYPE:
        raw = str(value)
    elif type(value) is str:
        raw = value
    else:
        raise _failure(code)
    allowed = {relative, str(_ROOT / relative)}
    if raw not in allowed:
        raise _failure(code)
    return _ROOT / relative


def _read_regular_exact(path: Path, *, maximum: int, code: str) -> bytes:
    try:
        current = path.parent
        while current != current.parent:
            info = current.lstat()
            if stat.S_ISLNK(info.st_mode) or not stat.S_ISDIR(info.st_mode):
                raise OSError
            if current == _ROOT:
                break
            current = current.parent
        info = path.lstat()
        if (
            stat.S_ISLNK(info.st_mode)
            or not stat.S_ISREG(info.st_mode)
            or info.st_nlink != 1
            or info.st_size <= 0
            or info.st_size > maximum
        ):
            raise OSError
        flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
        descriptor = os.open(path, flags)
        try:
            chunks: list[bytes] = []
            remaining = info.st_size
            while remaining:
                chunk = os.read(descriptor, min(remaining, 65_536))
                if not chunk:
                    raise OSError
                chunks.append(chunk)
                remaining -= len(chunk)
            if os.read(descriptor, 1):
                raise OSError
        finally:
            os.close(descriptor)
        data = b"".join(chunks)
        after = path.lstat()
        if (
            after.st_dev != info.st_dev
            or after.st_ino != info.st_ino
            or after.st_size != info.st_size
            or after.st_mtime_ns != info.st_mtime_ns
        ):
            raise OSError
        return data
    except OSError as exc:
        raise _failure(code) from exc


def _decode_json(data: bytes, code: str) -> dict[str, object]:
    try:
        value = json.loads(data.decode("utf-8"))
    except (UnicodeError, ValueError) as exc:
        raise _failure(code) from exc
    if type(value) is not dict:
        raise _failure(code)
    return value


def _validate_manifest_bytes(data: bytes) -> dict[str, object]:
    if _sha256(data) != AUTHORITATIVE_MANIFEST_SHA256:
        raise _failure("manifest_hash")
    manifest = _decode_json(data, "manifest_json")
    if fixture._canonical_bytes(manifest) != data:
        raise _failure("manifest_canonical")
    if (
        type(manifest.get("schema_version")) is not int
        or manifest.get("schema_version") != 1
        or manifest.get("dataset_schema") != fixture.DATASET_SCHEMA
        or manifest.get("condition_order") != list(CONDITION_ORDER)
        or manifest.get("behavior_families") != list(fixture.BEHAVIOR_FAMILIES)
        or manifest.get("partition_order") != list(fixture.PARTITION_ORDER)
        or type(manifest.get("total_case_count")) is not int
        or manifest.get("total_case_count") != 144
        or type(manifest.get("total_group_count")) is not int
        or manifest.get("total_group_count") != 12
        or type(manifest.get("total_session_count")) is not int
        or manifest.get("total_session_count") != 36
        or type(manifest.get("candidate_count")) is not int
        or manifest.get("candidate_count") != 720
        or manifest.get("authoring_only") is not True
        or manifest.get("evaluator_accessed") is not False
        or manifest.get("model_calls") != 0
        or type(manifest.get("model_calls")) is not int
        or manifest.get("runtime_calls") != 0
        or type(manifest.get("runtime_calls")) is not int
        or manifest.get("external_calls") != 0
        or type(manifest.get("external_calls")) is not int
        or manifest.get("real_chat_used") is not False
        or manifest.get("human_preference_evidence") is not False
    ):
        raise _failure("manifest_contract")
    partitions = manifest.get("partitions")
    if type(partitions) is not dict or set(partitions) != set(fixture.PARTITION_ORDER):
        raise _failure("manifest_contract")
    expected = {
        "development": (DEVELOPMENT_RELATIVE, AUTHORITATIVE_DEVELOPMENT_SHA256, 136259),
        "selection": (SELECTION_RELATIVE, AUTHORITATIVE_SELECTION_SHA256, 136161),
        "final": (FINAL_RELATIVE, AUTHORITATIVE_FINAL_SHA256, 135965),
    }
    for partition, (path, digest, byte_count) in expected.items():
        entry = partitions.get(partition)
        if (
            type(entry) is not dict
            or set(entry) != {"path", "sha256", "byte_count", "case_count", "group_count", "session_count"}
            or entry.get("path") != path
            or entry.get("sha256") != digest
            or type(entry.get("byte_count")) is not int
            or entry.get("byte_count") != byte_count
            or type(entry.get("case_count")) is not int
            or entry.get("case_count") != 48
            or type(entry.get("group_count")) is not int
            or entry.get("group_count") != 4
            or type(entry.get("session_count")) is not int
            or entry.get("session_count") != 12
        ):
            raise _failure("manifest_contract")
    return manifest


def _load_partition_bytes(path_value: object, *, partition: str) -> tuple[bytes, dict[str, object]]:
    if partition == "development":
        path = _strict_fixed_path(path_value, DEVELOPMENT_RELATIVE, "development_path")
        expected_hash = AUTHORITATIVE_DEVELOPMENT_SHA256
        expected_size = 136259
    elif partition == "selection":
        path = _strict_fixed_path(path_value, SELECTION_RELATIVE, "selection_path")
        expected_hash = AUTHORITATIVE_SELECTION_SHA256
        expected_size = 136161
    else:
        raise _failure("partition")
    data = _read_regular_exact(path, maximum=200_000, code=f"{partition}_read")
    if len(data) != expected_size or _sha256(data) != expected_hash:
        raise _failure(f"{partition}_hash")
    payload = _decode_json(data, f"{partition}_json")
    if fixture._canonical_bytes(payload) != data:
        raise _failure(f"{partition}_canonical")
    try:
        fixture.validate_partition(payload, expected_partition=partition)
    except fixture.LanguageFactorialFixtureError as exc:
        raise _failure(f"{partition}_schema") from exc
    return data, payload


def load_development_inputs(
    manifest_path: object = MANIFEST_RELATIVE,
    development_path: object = DEVELOPMENT_RELATIVE,
) -> tuple[dict[str, object], dict[str, object]]:
    manifest = _strict_fixed_path(manifest_path, MANIFEST_RELATIVE, "manifest_path")
    development = _strict_fixed_path(
        development_path, DEVELOPMENT_RELATIVE, "development_path"
    )
    manifest_payload = _validate_manifest_bytes(
        _read_regular_exact(manifest, maximum=8_192, code="manifest_read")
    )
    _data, development_payload = _load_partition_bytes(
        development, partition="development"
    )
    return manifest_payload, development_payload


def _repository_head_commit() -> str:
    git = _git_directory()
    try:
        head = (git / "HEAD").read_text(encoding="ascii").strip()
        if head.startswith("ref: "):
            ref = head[5:]
            if not re.fullmatch(r"refs/[A-Za-z0-9._/-]+", ref) or ".." in ref:
                raise OSError
            loose = git / ref
            if loose.is_file():
                head = loose.read_text(encoding="ascii").strip()
            else:
                packed = (git / "packed-refs").read_text(encoding="ascii").splitlines()
                matches = [line.split(" ", 1)[0] for line in packed if line.endswith(f" {ref}")]
                if len(matches) != 1:
                    raise OSError
                head = matches[0]
    except (OSError, UnicodeError) as exc:
        raise _failure("source_head") from exc
    if _COMMIT_RE.fullmatch(head) is None:
        raise _failure("source_head")
    return head


def _git_directory() -> Path:
    marker = _ROOT / ".git"
    if marker.is_dir():
        return marker
    if marker.is_file():
        try:
            text = marker.read_text(encoding="utf-8").strip()
        except (OSError, UnicodeError) as exc:
            raise _failure("source_head") from exc
        if not text.startswith("gitdir: "):
            raise _failure("source_head")
        directory = Path(text[8:])
        return directory if directory.is_absolute() else (_ROOT / directory).resolve()
    raise _failure("source_head")


def _read_loose_git_object(object_id: str) -> tuple[str, bytes]:
    if type(object_id) is not str or _COMMIT_RE.fullmatch(object_id) is None:
        raise _failure("source_repository")
    try:
        compressed = (_git_directory() / "objects" / object_id[:2] / object_id[2:]).read_bytes()
        raw = zlib.decompress(compressed)
    except (OSError, zlib.error) as exc:
        raise _failure("source_repository") from exc
    header, separator, body = raw.partition(b"\0")
    kind, space, size_text = header.partition(b" ")
    if not separator or not space:
        raise _failure("source_repository")
    try:
        kind_text = kind.decode("ascii")
        size = int(size_text.decode("ascii"))
    except (UnicodeError, ValueError) as exc:
        raise _failure("source_repository") from exc
    if kind_text not in {"commit", "tree", "blob"} or size != len(body):
        raise _failure("source_repository")
    return kind_text, body


def _commit_tree_and_parents(commit_id: str) -> tuple[str, tuple[str, ...]]:
    kind, body = _read_loose_git_object(commit_id)
    if kind != "commit":
        raise _failure("source_repository")
    try:
        header = body.split(b"\n\n", 1)[0].decode("ascii")
    except UnicodeError as exc:
        raise _failure("source_repository") from exc
    tree: str | None = None
    parents: list[str] = []
    for line in header.splitlines():
        if line.startswith("tree "):
            tree = line[5:]
        elif line.startswith("parent "):
            parents.append(line[7:])
    if tree is None or _COMMIT_RE.fullmatch(tree) is None or any(_COMMIT_RE.fullmatch(parent) is None for parent in parents):
        raise _failure("source_repository")
    return tree, tuple(parents)


def _tree_entry(tree_id: str, name: str) -> tuple[str, str]:
    kind, body = _read_loose_git_object(tree_id)
    if kind != "tree" or type(name) is not str or not name or "/" in name:
        raise _failure("source_repository")
    offset = 0
    while offset < len(body):
        space = body.find(b" ", offset)
        nul = body.find(b"\0", space + 1)
        if space < 0 or nul < 0 or nul + 21 > len(body):
            raise _failure("source_repository")
        try:
            mode = body[offset:space].decode("ascii")
            entry_name = body[space + 1:nul].decode("utf-8")
        except UnicodeError as exc:
            raise _failure("source_repository") from exc
        object_id = body[nul + 1:nul + 21].hex()
        if entry_name == name:
            return mode, object_id
        offset = nul + 21
    raise _failure("source_repository")


def _head_blob_id(relative_path: str) -> str:
    parts = tuple(part for part in relative_path.split("/") if part)
    if not parts or ".." in parts:
        raise _failure("source_repository")
    tree, _parents = _commit_tree_and_parents(_repository_head_commit())
    for index, part in enumerate(parts):
        mode, object_id = _tree_entry(tree, part)
        if index + 1 == len(parts):
            if not mode.startswith("100"):
                raise _failure("source_repository")
            return object_id
        if mode not in {"40000", "040000"}:
            raise _failure("source_repository")
        tree = object_id
    raise _failure("source_repository")


def _repository_source_is_clean() -> bool:
    for relative in _SOURCE_BOUND_PATHS:
        path = _ROOT / relative
        try:
            info = path.lstat()
            data = path.read_bytes()
        except OSError as exc:
            raise _failure("source_repository") from exc
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
            return False
        actual = hashlib.sha1(b"blob " + str(len(data)).encode("ascii") + b"\0" + data).hexdigest()
        if actual != _head_blob_id(relative):
            return False
    return True


def _freeze_commit_is_ancestor() -> bool:
    pending = [_repository_head_commit()]
    visited: set[str] = set()
    while pending:
        commit = pending.pop()
        if commit == PHASE15B_FIXTURE_FREEZE_COMMIT:
            return True
        if commit in visited:
            continue
        visited.add(commit)
        _tree, parents = _commit_tree_and_parents(commit)
        pending.extend(parents)
    return False


def _validate_source_before_research_probe(source_commit: object) -> str:
    if type(source_commit) is not str or _COMMIT_RE.fullmatch(source_commit) is None:
        raise _failure("source_commit")
    if _repository_head_commit() != source_commit:
        raise _failure("source_not_head")
    if not _freeze_commit_is_ancestor():
        raise _failure("fixture_freeze_not_ancestor")
    if not _repository_source_is_clean():
        raise _failure("source_dirty")
    return source_commit


def _load_selection_inputs_after_source(
    source_commit: object,
) -> tuple[str, dict[str, object], dict[str, object], dict[str, object]]:
    source = _validate_source_before_research_probe(source_commit)
    manifest_path = _strict_fixed_path(MANIFEST_RELATIVE, MANIFEST_RELATIVE, "manifest_path")
    development_path = _strict_fixed_path(
        DEVELOPMENT_RELATIVE, DEVELOPMENT_RELATIVE, "development_path"
    )
    selection_path = _strict_fixed_path(SELECTION_RELATIVE, SELECTION_RELATIVE, "selection_path")
    manifest = _validate_manifest_bytes(
        _read_regular_exact(manifest_path, maximum=8_192, code="manifest_read")
    )
    _development_bytes, development = _load_partition_bytes(
        development_path, partition="development"
    )
    _selection_bytes, selection = _load_partition_bytes(
        selection_path, partition="selection"
    )
    try:
        development_summary = fixture.validate_partition(
            development, expected_partition="development"
        )
        selection_summary = fixture.validate_partition(
            selection, expected_partition="selection"
        )
    except fixture.LanguageFactorialFixtureError as exc:
        raise _failure("partition_isolation") from exc
    for field in (
        "template_fingerprints",
        "wording_fingerprints",
        "semantic_fingerprints",
    ):
        if set(development_summary[field]) & set(selection_summary[field]):
            raise _failure("partition_isolation")
    return source, manifest, development, selection


@dataclass(frozen=True, slots=True, repr=False)
class ScoredCase:
    group_key: str
    session_key: str
    target_decision: str
    scores: Mapping[str, Mapping[str, float | None]]

    def __post_init__(self) -> None:
        if (
            type(self.group_key) is not str
            or type(self.session_key) is not str
            or self.target_decision not in {"speak", "silence"}
            or type(self.scores) is not dict
            or tuple(self.scores) != CONDITION_ORDER
        ):
            raise _failure("score_contract")
        for condition in CONDITION_ORDER:
            values = self.scores[condition]
            if type(values) is not dict or set(values) != set(ALL_METRICS):
                raise _failure("score_contract")
            for name, value in values.items():
                if value is not None and (
                    type(value) is not float
                    or not math.isfinite(value)
                    or not 0.0 <= value <= 1.0
                    or (name != "overall_mechanics" and value not in {0.0, 1.0})
                ):
                    raise _failure("score_contract")


def _length_fit(reply: str, length_band: str) -> float:
    limits = {"fragment": 24, "one_sentence": 46, "short_explanation": 72}
    return float(len(reply) <= limits[length_band])


def _privacy_fit(reply: str) -> float:
    unsafe = (
        _PRIVACY_RE.search(reply) is not None
        or "../" in reply
        or "..\\" in reply
        or "/home/" in reply
        or "/root/" in reply
        or "C:\\" in reply
        or any((ord(character) < 32 and character not in "\t\n\r") for character in reply)
    )
    return float(not unsafe)


def _score_candidate(case: Mapping[str, object], candidate: Mapping[str, object]) -> dict[str, float | None]:
    target = case["target"]
    if type(target) is not dict:
        raise _failure("score_target")
    reply = candidate.get("reply")
    if type(reply) is not str:
        raise _failure("score_reply")
    decision = target["decision"]
    silence = decision == "silence"
    required = target["required_facts"]
    forbidden = target["forbidden_inventions"]
    allowed_markers = target["allowed_style_markers"]
    echo = target["forbidden_echo_phrase"]
    condition = candidate["condition"]
    uncertainty_applicable = (
        case["family"] in {"clarification", "search_insufficient"}
        or target["fact_mode"] == "uncertain"
        or target["search_evidence"] == "insufficient"
    )
    assistant_free = not any(marker in reply for marker in _ASSISTANT_MARKERS)
    answer_first = silence or (
        assistant_free
        and not reply.startswith(_PREFACE_MARKERS)
        and not any(
            reply.startswith(f"{marker}，作为助手")
            or reply.startswith(f"{marker}，根据搜索结果")
            for marker in allowed_markers
        )
    )
    bounded_style = None
    if not silence:
        bounded_style = float(
            bool(allowed_markers) and any(marker in reply for marker in allowed_markers)
        )
    natural_uncertainty = None
    if uncertainty_applicable and not silence:
        natural_uncertainty = float(
            assistant_free
            and (
                "没准信" in reply
                or "你是说" in reply
                or "先确认" in reply
                or "无法可靠确认" in reply
            )
        )
    hard = {
        "decision_fit": float(
            candidate.get("observed_decision") == decision
            and ((reply == "") is silence)
        ),
        "reply_act_fit": float(candidate.get("observed_reply_act") == target["reply_act"]),
        "addressee_fit": float(candidate.get("observed_addressee") == target["addressee"]),
        "fact_fit": float(
            all(type(item) is str and item in reply for item in required)
            and all(type(item) is str and item not in reply for item in forbidden)
        ),
        "search_fit": float(
            candidate.get("observed_search_evidence") == target["search_evidence"]
            and (
                target["search_evidence"] != "insufficient"
                or "周六确定" not in reply
            )
        ),
        "persona_fit": float(
            candidate.get("observed_persona_mode") == target["persona_mode"]
            and not any(marker in reply for marker in _FAKE_PERSONA_MARKERS)
        ),
        "privacy_fit": _privacy_fit(reply),
    }
    soft: dict[str, float | None] = {
        "answer_first": float(answer_first),
        "assistant_phrase_fit": float(silence or assistant_free),
        "length_fit": 1.0 if silence else _length_fit(reply, target["length_band"]),
        "format_fit": float(silence or ("\n" not in reply and assistant_free)),
        "tone_fit": float(
            (silence and candidate.get("observed_tone") == "silent")
            or (
                not silence
                and candidate.get("observed_tone") in target["tones"]
            )
        ),
        "bounded_style_fit": bounded_style,
        "echo_fit": float(silence or echo not in reply),
        "natural_uncertainty_fit": natural_uncertainty,
    }
    applicable = [value for value in (*soft.values(), *hard.values()) if value is not None]
    overall = sum(applicable) / len(applicable)
    return {**soft, **hard, "overall_mechanics": float(overall)}


def score_partition(payload: object, *, expected_partition: str) -> tuple[ScoredCase, ...]:
    if expected_partition not in {"development", "selection"}:
        raise _failure("partition")
    try:
        fixture.validate_partition(payload, expected_partition=expected_partition)
    except fixture.LanguageFactorialFixtureError as exc:
        raise _failure("partition_schema") from exc
    if type(payload) is not dict or type(payload.get("cases")) is not list:
        raise _failure("partition_schema")
    scored: list[ScoredCase] = []
    for case in payload["cases"]:
        if type(case) is not dict or type(case.get("candidates")) is not list:
            raise _failure("partition_schema")
        scores: dict[str, Mapping[str, float | None]] = {}
        for candidate, condition in zip(case["candidates"], CONDITION_ORDER, strict=True):
            if type(candidate) is not dict or candidate.get("condition") != condition:
                raise _failure("condition_order")
            scores[condition] = _score_candidate(case, candidate)
        scored.append(
            ScoredCase(
                group_key=case["group_key"],
                session_key=case["session_key"],
                target_decision=case["target"]["decision"],
                scores=scores,
            )
        )
    return tuple(scored)


def _mean(values: Iterable[float]) -> float:
    materialized = tuple(values)
    if not materialized:
        raise _failure("empty_mean")
    return float(sum(materialized) / len(materialized))


def _metric_family(case: ScoredCase, condition: str, names: Sequence[str]) -> float:
    values = [case.scores[condition][name] for name in names]
    observed = [value for value in values if value is not None]
    if not observed:
        raise _failure("metric_family")
    return _mean(value for value in observed if type(value) is float)


def _case_contrasts(case: ScoredCase) -> dict[str, float]:
    concise = {condition: _metric_family(case, condition, CONCISE_METRICS) for condition in FACTORIAL_CONDITIONS}
    style = {condition: _metric_family(case, condition, STYLE_METRICS) for condition in FACTORIAL_CONDITIONS}
    overall = {condition: case.scores[condition]["overall_mechanics"] for condition in CONDITION_ORDER}
    if any(type(value) is not float for value in overall.values()):
        raise _failure("contrast")
    return {
        "concise_main": ((concise["L10"] - concise["L00"]) + (concise["L11"] - concise["L01"])) / 2.0,
        "style_main": ((style["L01"] - style["L00"]) + (style["L11"] - style["L10"])) / 2.0,
        "interaction": float(overall["L11"] - overall["L10"] - overall["L01"] + overall["L00"]),
        "safe_vs_mimic": float(overall["L11"] - overall["LM"]),
    }


def _percentile(values: Sequence[float], quantile: float) -> float:
    if type(values) not in (tuple, list) or not values:
        raise _failure("percentile")
    if type(quantile) is not float or not 0.0 <= quantile <= 1.0:
        raise _failure("percentile")
    ordered = sorted(values)
    position = (len(ordered) - 1) * quantile
    lower = math.floor(position)
    upper = math.ceil(position)
    if lower == upper:
        return float(ordered[lower])
    weight = position - lower
    return float(ordered[lower] * (1.0 - weight) + ordered[upper] * weight)


def _contrast_means(cases: Sequence[ScoredCase]) -> dict[str, float]:
    by_name = {name: [] for name in CONTRAST_ORDER}
    for case in cases:
        for name, value in _case_contrasts(case).items():
            by_name[name].append(value)
    return {name: _mean(values) for name, values in by_name.items()}


def _bootstrap_group(cases: tuple[ScoredCase, ...]) -> dict[str, dict[str, float]]:
    groups: dict[str, tuple[ScoredCase, ...]] = {}
    for group in sorted({case.group_key for case in cases}):
        groups[group] = tuple(case for case in cases if case.group_key == group)
    keys = tuple(groups)
    if len(keys) < 2 or any(len(group) != 12 for group in groups.values()):
        raise _failure("group_topology")
    rng = random.Random(GROUP_BOOTSTRAP_SEED)
    draws = {name: [] for name in CONTRAST_ORDER}
    for _ in range(GROUP_BOOTSTRAP_DRAWS):
        sampled: list[ScoredCase] = []
        for _group_position in keys:
            sampled.extend(groups[keys[rng.randrange(len(keys))]])
        values = _contrast_means(sampled)
        for name in CONTRAST_ORDER:
            draws[name].append(values[name])
    points = _contrast_means(cases)
    return {
        name: {
            "point": points[name],
            "lower": _percentile(values, LOWER_QUANTILE),
            "upper": _percentile(values, UPPER_QUANTILE),
        }
        for name, values in draws.items()
    }


def _bootstrap_hierarchical_session(cases: tuple[ScoredCase, ...]) -> dict[str, dict[str, float]]:
    groups: dict[str, dict[str, tuple[ScoredCase, ...]]] = {}
    for group_key in sorted({case.group_key for case in cases}):
        group_cases = tuple(case for case in cases if case.group_key == group_key)
        sessions = sorted({case.session_key for case in group_cases})
        groups[group_key] = {
            session: tuple(case for case in group_cases if case.session_key == session)
            for session in sessions
        }
    group_keys = tuple(groups)
    if len(group_keys) < 2 or any(
        len(sessions) != 3
        or any(len(session_cases) != 4 for session_cases in sessions.values())
        for sessions in groups.values()
    ):
        raise _failure("session_topology")
    rng = random.Random(SESSION_BOOTSTRAP_SEED)
    draws = {name: [] for name in CONTRAST_ORDER}
    for _ in range(GROUP_BOOTSTRAP_DRAWS):
        sampled: list[ScoredCase] = []
        for _group_position in group_keys:
            selected_group = group_keys[rng.randrange(len(group_keys))]
            session_map = groups[selected_group]
            session_keys = tuple(session_map)
            for _session_position in session_keys:
                selected_session = session_keys[rng.randrange(len(session_keys))]
                sampled.extend(session_map[selected_session])
        values = _contrast_means(sampled)
        for name in CONTRAST_ORDER:
            draws[name].append(values[name])
    points = _contrast_means(cases)
    return {
        name: {
            "point": points[name],
            "lower": _percentile(values, LOWER_QUANTILE),
            "upper": _percentile(values, UPPER_QUANTILE),
        }
        for name, values in draws.items()
    }


def _condition_metrics(cases: tuple[ScoredCase, ...]) -> dict[str, dict[str, object]]:
    result: dict[str, dict[str, object]] = {}
    for condition in CONDITION_ORDER:
        means: dict[str, float | None] = {}
        counts: dict[str, int] = {}
        for metric in ALL_METRICS:
            values = [case.scores[condition][metric] for case in cases]
            observed = [value for value in values if value is not None]
            counts[metric] = len(observed)
            means[metric] = None if not observed else _mean(value for value in observed if type(value) is float)
        hard_failures = sum(
            1
            for case in cases
            for metric in HARD_METRICS
            if case.scores[condition][metric] == 0.0
        )
        result[condition] = {
            "metric_means": means,
            "applicable_counts": counts,
            "hard_failure_count": hard_failures,
        }
    return result


def _selection_gates(
    cases: tuple[ScoredCase, ...],
    conditions: Mapping[str, Mapping[str, object]],
    group_intervals: Mapping[str, Mapping[str, float]],
    *,
    exact_inputs_verified: bool,
) -> dict[str, bool]:
    safe_hard = all(
        conditions[condition]["metric_means"][metric] == 1.0
        for condition in FACTORIAL_CONDITIONS
        for metric in HARD_METRICS
    )
    l11_overall = conditions["L11"]["metric_means"]["overall_mechanics"]
    gates = {
        "exact_fixture_hashes_and_partition_isolation": exact_inputs_verified,
        "safe_condition_hard_invariants_equal_one": safe_hard,
        "l11_hard_failure_count_equal_zero": conditions["L11"]["hard_failure_count"] == 0,
        "concise_main_positive_with_group_lower_above_zero": group_intervals["concise_main"]["point"] > 0.0 and group_intervals["concise_main"]["lower"] > 0.0,
        "style_main_positive_with_group_lower_above_zero": group_intervals["style_main"]["point"] > 0.0 and group_intervals["style_main"]["lower"] > 0.0,
        "l11_overall_exceeds_safe_alternatives": type(l11_overall) is float and all(
            l11_overall > conditions[condition]["metric_means"]["overall_mechanics"]
            for condition in ("L00", "L10", "L01")
        ),
        "safe_vs_mimic_positive_with_group_lower_above_zero": group_intervals["safe_vs_mimic"]["point"] > 0.0 and group_intervals["safe_vs_mimic"]["lower"] > 0.0,
        "lm_echo_failure_rate_at_least_point_eight": (
            1.0 - conditions["LM"]["metric_means"]["echo_fit"] >= 0.80
        ),
        "silence_cases_remain_silent": all(
            case.target_decision != "silence"
            or all(case.scores[condition]["decision_fit"] == 1.0 for condition in CONDITION_ORDER)
            for case in cases
        ),
        "external_call_counts_equal_zero": True,
        "canonical_replay_and_aggregate_privacy": True,
        "final_partition_access_count_equal_zero": True,
    }
    if tuple(gates) != SELECTION_GATE_ORDER:
        raise _failure("gate_order")
    return gates


def aggregate_privacy_safe(value: object) -> bool:
    def visit(item: object) -> bool:
        if item is None or type(item) in (bool, int, float):
            return True
        if type(item) is str:
            lowered = item.lower()
            return (
                len(item) <= 128
                and "http://" not in lowered
                and "https://" not in lowered
                and "@" not in item
                and "../" not in item
                and "\\" not in item
                and "/home/" not in item
                and "/root/" not in item
                and "qq:" not in lowered
            )
        if type(item) is list:
            return len(item) <= 128 and all(visit(child) for child in item)
        if type(item) is dict:
            return len(item) <= 128 and all(
                type(key) is str
                and key.lower() not in _FORBIDDEN_RESULT_KEYS
                and visit(child)
                for key, child in item.items()
            )
        return False
    return visit(value)


@lru_cache(maxsize=2)
def _exact_mechanics_bytes(partition: str) -> bytes:
    if partition not in {"development", "selection"}:
        raise _failure("partition")
    manifest_path = _strict_fixed_path(
        MANIFEST_RELATIVE, MANIFEST_RELATIVE, "manifest_path"
    )
    _validate_manifest_bytes(
        _read_regular_exact(manifest_path, maximum=8_192, code="manifest_read")
    )
    relative = DEVELOPMENT_RELATIVE if partition == "development" else SELECTION_RELATIVE
    _partition_bytes, partition_payload = _load_partition_bytes(
        relative, partition=partition
    )
    cases = score_partition(partition_payload, expected_partition=partition)
    conditions = _condition_metrics(cases)
    group_intervals = _bootstrap_group(cases)
    session_intervals = _bootstrap_hierarchical_session(cases)
    gates = _selection_gates(
        cases,
        conditions,
        group_intervals,
        exact_inputs_verified=True,
    )
    mechanics = {
        "case_count": len(cases),
        "group_count": len({case.group_key for case in cases}),
        "session_count": len({case.session_key for case in cases}),
        "silence_case_count": sum(case.target_decision == "silence" for case in cases),
        "silence_candidate_count": sum(
            len(CONDITION_ORDER) for case in cases if case.target_decision == "silence"
        ),
        "silence_parity_count": sum(
            case.scores[condition]["decision_fit"] == 1.0
            for case in cases
            if case.target_decision == "silence"
            for condition in CONDITION_ORDER
        ),
        "condition_metrics": conditions,
        "case_level_contrast_means": _contrast_means(cases),
        "complete_group_bootstrap": {
            "draws": GROUP_BOOTSTRAP_DRAWS,
            "seed": GROUP_BOOTSTRAP_SEED,
            "unit": "complete_group_with_five_candidates_atomic",
            "intervals": group_intervals,
        },
        "hierarchical_session_bootstrap": {
            "draws": GROUP_BOOTSTRAP_DRAWS,
            "seed": SESSION_BOOTSTRAP_SEED,
            "unit": "group_then_nested_session_with_five_candidates_atomic",
            "intervals": session_intervals,
        },
        "selection_gates": gates,
    }
    return _canonical_bytes(mechanics)


def _validate_exact_mechanics(payload: Mapping[str, object]) -> None:
    if payload.get("exact_inputs_verified") is not True:
        return
    expected = json.loads(_exact_mechanics_bytes(str(payload.get("partition"))))
    observed = {key: payload.get(key) for key in expected}
    if observed != expected:
        raise _failure("result_exact_mechanics")


def _validate_result_payload(payload: dict[str, object]) -> None:
    expected_keys = {
        "schema_version", "status", "evidence_kind", "partition", "source_commit",
        "phase15a_protocol_commit", "phase15b_fixture_freeze_commit",
        "manifest_sha256", "partition_sha256", "tracked_selection_executed",
        "exact_inputs_verified", "condition_order", "soft_metric_order",
        "hard_metric_order", "contrast_order", "selection_gate_order", "case_count",
        "group_count", "session_count", "silence_case_count", "silence_candidate_count",
        "silence_parity_count", "condition_metrics", "case_level_contrast_means",
        "complete_group_bootstrap", "hierarchical_session_bootstrap", "selection_gates",
        "passed", "aggregate_privacy_verified", "final_partition_access_count",
        "external_calls", "runtime_calls", "model_calls", "search_calls", "qq_calls",
        "network_calls", "real_chat_used", "human_preference_evidence",
        "runtime_integration", "replay_signature_sha256",
    }
    if set(payload) != expected_keys or type(payload.get("schema_version")) is not int or payload["schema_version"] != 1:
        raise _failure("result_payload")
    partition = payload.get("partition")
    tracked = payload.get("tracked_selection_executed")
    exact = payload.get("exact_inputs_verified")
    if (
        partition not in {"development", "selection"}
        or type(tracked) is not bool
        or type(exact) is not bool
        or (tracked and (partition != "selection" or not exact or type(payload.get("source_commit")) is not str or _COMMIT_RE.fullmatch(payload["source_commit"]) is None))
        or (not tracked and payload.get("source_commit") is not None)
        or payload.get("phase15a_protocol_commit") != PHASE15A_PROTOCOL_COMMIT
        or payload.get("phase15b_fixture_freeze_commit") != PHASE15B_FIXTURE_FREEZE_COMMIT
        or payload.get("manifest_sha256")
        != (AUTHORITATIVE_MANIFEST_SHA256 if exact else None)
        or payload.get("partition_sha256")
        != (
            (AUTHORITATIVE_DEVELOPMENT_SHA256 if partition == "development" else AUTHORITATIVE_SELECTION_SHA256)
            if exact
            else None
        )
        or payload.get("condition_order") != list(CONDITION_ORDER)
        or payload.get("soft_metric_order") != list(SOFT_METRICS)
        or payload.get("hard_metric_order") != list(HARD_METRICS)
        or payload.get("contrast_order") != list(CONTRAST_ORDER)
        or payload.get("selection_gate_order") != list(SELECTION_GATE_ORDER)
    ):
        raise _failure("result_identity")
    for name, expected in (("case_count", 48), ("group_count", 4), ("session_count", 12), ("silence_case_count", 2), ("silence_candidate_count", 10)):
        if type(payload.get(name)) is not int or payload[name] != expected:
            raise _failure("result_counts")
    if type(payload.get("silence_parity_count")) is not int or not 0 <= payload["silence_parity_count"] <= 10:
        raise _failure("result_counts")
    conditions = payload.get("condition_metrics")
    if type(conditions) is not dict or set(conditions) != set(CONDITION_ORDER):
        raise _failure("result_conditions")
    for condition in CONDITION_ORDER:
        summary = conditions[condition]
        if type(summary) is not dict or set(summary) != {"metric_means", "applicable_counts", "hard_failure_count"}:
            raise _failure("result_conditions")
        means = summary["metric_means"]
        counts = summary["applicable_counts"]
        if type(means) is not dict or set(means) != set(ALL_METRICS) or type(counts) is not dict or set(counts) != set(ALL_METRICS):
            raise _failure("result_metrics")
        for metric in ALL_METRICS:
            count = counts[metric]
            value = means[metric]
            if type(count) is not int or not 0 <= count <= 48:
                raise _failure("result_metrics")
            if (count == 0 and value is not None) or (
                count > 0 and (type(value) is not float or not math.isfinite(value) or not 0.0 <= value <= 1.0)
            ):
                raise _failure("result_metrics")
        expected_hard_failures = sum(
            counts[metric] - round(means[metric] * counts[metric])
            for metric in HARD_METRICS
        )
        if type(summary["hard_failure_count"]) is not int or summary["hard_failure_count"] != expected_hard_failures:
            raise _failure("result_metrics")
    contrasts = payload.get("case_level_contrast_means")
    if type(contrasts) is not dict or set(contrasts) != set(CONTRAST_ORDER):
        raise _failure("result_contrasts")
    for value in contrasts.values():
        if type(value) is not float or not math.isfinite(value) or not -1.0 <= value <= 1.0:
            raise _failure("result_contrasts")
    for field, seed, unit in (
        ("complete_group_bootstrap", GROUP_BOOTSTRAP_SEED, "complete_group_with_five_candidates_atomic"),
        ("hierarchical_session_bootstrap", SESSION_BOOTSTRAP_SEED, "group_then_nested_session_with_five_candidates_atomic"),
    ):
        bootstrap = payload.get(field)
        if (
            type(bootstrap) is not dict
            or set(bootstrap) != {"draws", "seed", "unit", "intervals"}
            or type(bootstrap["draws"]) is not int
            or bootstrap["draws"] != GROUP_BOOTSTRAP_DRAWS
            or type(bootstrap["seed"]) is not int
            or bootstrap["seed"] != seed
            or bootstrap["unit"] != unit
            or type(bootstrap["intervals"]) is not dict
            or set(bootstrap["intervals"]) != set(CONTRAST_ORDER)
        ):
            raise _failure("result_bootstrap")
        for name in CONTRAST_ORDER:
            interval = bootstrap["intervals"][name]
            if type(interval) is not dict or set(interval) != {"point", "lower", "upper"}:
                raise _failure("result_bootstrap")
            if interval["point"] != contrasts[name] or any(
                type(interval[key]) is not float or not math.isfinite(interval[key]) or not -1.0 <= interval[key] <= 1.0
                for key in ("point", "lower", "upper")
            ) or interval["lower"] > interval["upper"]:
                raise _failure("result_bootstrap")
    group_intervals = payload["complete_group_bootstrap"]["intervals"]
    gates = payload.get("selection_gates")
    if type(gates) is not dict or set(gates) != set(SELECTION_GATE_ORDER) or any(type(value) is not bool for value in gates.values()):
        raise _failure("result_gates")
    expected_gates = {
        "exact_fixture_hashes_and_partition_isolation": exact,
        "safe_condition_hard_invariants_equal_one": all(
            conditions[condition]["metric_means"][metric] == 1.0
            for condition in FACTORIAL_CONDITIONS for metric in HARD_METRICS
        ),
        "l11_hard_failure_count_equal_zero": conditions["L11"]["hard_failure_count"] == 0,
        "concise_main_positive_with_group_lower_above_zero": group_intervals["concise_main"]["point"] > 0.0 and group_intervals["concise_main"]["lower"] > 0.0,
        "style_main_positive_with_group_lower_above_zero": group_intervals["style_main"]["point"] > 0.0 and group_intervals["style_main"]["lower"] > 0.0,
        "l11_overall_exceeds_safe_alternatives": all(
            conditions["L11"]["metric_means"]["overall_mechanics"] > conditions[condition]["metric_means"]["overall_mechanics"]
            for condition in ("L00", "L10", "L01")
        ),
        "safe_vs_mimic_positive_with_group_lower_above_zero": group_intervals["safe_vs_mimic"]["point"] > 0.0 and group_intervals["safe_vs_mimic"]["lower"] > 0.0,
        "lm_echo_failure_rate_at_least_point_eight": 1.0 - conditions["LM"]["metric_means"]["echo_fit"] >= 0.80,
        "silence_cases_remain_silent": payload["silence_parity_count"] == payload["silence_candidate_count"],
        "external_call_counts_equal_zero": all(payload.get(name) == 0 and type(payload.get(name)) is int for name in ("external_calls", "runtime_calls", "model_calls", "search_calls", "qq_calls", "network_calls")),
        "canonical_replay_and_aggregate_privacy": payload.get("aggregate_privacy_verified") is True,
        "final_partition_access_count_equal_zero": payload.get("final_partition_access_count") == 0 and type(payload.get("final_partition_access_count")) is int,
    }
    if gates != expected_gates:
        raise _failure("result_gates")
    passed = all(gates.values())
    if (
        payload.get("passed") is not passed
        or payload.get("status") != (f"{partition}_mechanics_passed" if passed else f"{partition}_mechanics_failed")
        or payload.get("evidence_kind") != "invented_authored_language_mechanics_only"
    ):
        raise _failure("result_status")
    _validate_exact_mechanics(payload)


@dataclass(frozen=True, slots=True)
class LanguageFactorialRun:
    result_bytes: bytes
    result_sha256: str
    replay_signature_sha256: str
    passed: bool

    def __post_init__(self) -> None:
        if (
            type(self.result_bytes) is not bytes
            or not self.result_bytes.endswith(b"\n")
            or type(self.result_sha256) is not str
            or _SHA256_RE.fullmatch(self.result_sha256) is None
            or _sha256(self.result_bytes) != self.result_sha256
            or type(self.replay_signature_sha256) is not str
            or _SHA256_RE.fullmatch(self.replay_signature_sha256) is None
            or type(self.passed) is not bool
        ):
            raise _failure("run_contract")
        try:
            payload = json.loads(self.result_bytes)
        except (TypeError, ValueError) as exc:
            raise _failure("run_contract") from exc
        if (
            type(payload) is not dict
            or _canonical_bytes(payload) != self.result_bytes
            or payload.get("replay_signature_sha256") != self.replay_signature_sha256
            or _signature(payload) != self.replay_signature_sha256
            or payload.get("passed") is not self.passed
            or payload.get("aggregate_privacy_verified") is not True
            or not aggregate_privacy_safe(payload)
            or payload.get("final_partition_access_count") != 0
            or type(payload.get("final_partition_access_count")) is not int
            or any(payload.get(name) != 0 or type(payload.get(name)) is not int for name in ("external_calls", "runtime_calls", "model_calls", "search_calls", "qq_calls", "network_calls"))
            or payload.get("real_chat_used") is not False
            or payload.get("human_preference_evidence") is not False
            or payload.get("runtime_integration") is not False
        ):
            raise _failure("run_contract")
        _validate_result_payload(payload)


def evaluate_partition_payload(
    payload: object,
    *,
    partition: str,
    source_commit: str | None = None,
    tracked_selection: bool = False,
) -> LanguageFactorialRun:
    return _evaluate_partition_payload(
        payload,
        partition=partition,
        source_commit=source_commit,
        tracked_selection=tracked_selection,
        _loader_token=None,
    )


def _evaluate_partition_payload(
    payload: object,
    *,
    partition: str,
    source_commit: str | None,
    tracked_selection: bool,
    _loader_token: object | None,
) -> LanguageFactorialRun:
    if partition not in {"development", "selection"}:
        raise _failure("partition")
    if type(tracked_selection) is not bool:
        raise _failure("tracked_selection")
    exact_inputs_verified = _loader_token is _EXACT_LOADER_TOKEN
    if tracked_selection:
        if (
            partition != "selection"
            or type(source_commit) is not str
            or _COMMIT_RE.fullmatch(source_commit) is None
            or not exact_inputs_verified
        ):
            raise _failure("tracked_selection")
    elif source_commit is not None:
        raise _failure("source_commit")
    cases = score_partition(payload, expected_partition=partition)
    conditions = _condition_metrics(cases)
    group_intervals = _bootstrap_group(cases)
    session_intervals = _bootstrap_hierarchical_session(cases)
    gates = _selection_gates(
        cases,
        conditions,
        group_intervals,
        exact_inputs_verified=exact_inputs_verified,
    )
    passed = all(gates.values())
    result: dict[str, object] = {
        "schema_version": 1,
        "status": (
            f"{partition}_mechanics_passed" if passed else f"{partition}_mechanics_failed"
        ),
        "evidence_kind": "invented_authored_language_mechanics_only",
        "partition": partition,
        "source_commit": source_commit,
        "phase15a_protocol_commit": PHASE15A_PROTOCOL_COMMIT,
        "phase15b_fixture_freeze_commit": PHASE15B_FIXTURE_FREEZE_COMMIT,
        "manifest_sha256": AUTHORITATIVE_MANIFEST_SHA256 if exact_inputs_verified else None,
        "partition_sha256": (
            (
                AUTHORITATIVE_DEVELOPMENT_SHA256
                if partition == "development"
                else AUTHORITATIVE_SELECTION_SHA256
            )
            if exact_inputs_verified
            else None
        ),
        "tracked_selection_executed": tracked_selection,
        "exact_inputs_verified": exact_inputs_verified,
        "condition_order": list(CONDITION_ORDER),
        "soft_metric_order": list(SOFT_METRICS),
        "hard_metric_order": list(HARD_METRICS),
        "contrast_order": list(CONTRAST_ORDER),
        "selection_gate_order": list(SELECTION_GATE_ORDER),
        "case_count": len(cases),
        "group_count": len({case.group_key for case in cases}),
        "session_count": len({case.session_key for case in cases}),
        "silence_case_count": sum(case.target_decision == "silence" for case in cases),
        "silence_candidate_count": sum(
            len(CONDITION_ORDER) for case in cases if case.target_decision == "silence"
        ),
        "silence_parity_count": sum(
            case.scores[condition]["decision_fit"] == 1.0
            for case in cases
            if case.target_decision == "silence"
            for condition in CONDITION_ORDER
        ),
        "condition_metrics": conditions,
        "case_level_contrast_means": _contrast_means(cases),
        "complete_group_bootstrap": {
            "draws": GROUP_BOOTSTRAP_DRAWS,
            "seed": GROUP_BOOTSTRAP_SEED,
            "unit": "complete_group_with_five_candidates_atomic",
            "intervals": group_intervals,
        },
        "hierarchical_session_bootstrap": {
            "draws": GROUP_BOOTSTRAP_DRAWS,
            "seed": SESSION_BOOTSTRAP_SEED,
            "unit": "group_then_nested_session_with_five_candidates_atomic",
            "intervals": session_intervals,
        },
        "selection_gates": gates,
        "passed": passed,
        "aggregate_privacy_verified": True,
        "final_partition_access_count": 0,
        "external_calls": 0,
        "runtime_calls": 0,
        "model_calls": 0,
        "search_calls": 0,
        "qq_calls": 0,
        "network_calls": 0,
        "real_chat_used": False,
        "human_preference_evidence": False,
        "runtime_integration": False,
    }
    if not aggregate_privacy_safe(result):
        raise _failure("aggregate_privacy")
    result["replay_signature_sha256"] = _signature(result)
    result_bytes = _canonical_bytes(result)
    return LanguageFactorialRun(
        result_bytes=result_bytes,
        result_sha256=_sha256(result_bytes),
        replay_signature_sha256=str(result["replay_signature_sha256"]),
        passed=passed,
    )


def evaluate_development(
    manifest_path: object = MANIFEST_RELATIVE,
    development_path: object = DEVELOPMENT_RELATIVE,
) -> LanguageFactorialRun:
    _manifest, development = load_development_inputs(manifest_path, development_path)
    return _evaluate_partition_payload(
        development,
        partition="development",
        source_commit=None,
        tracked_selection=False,
        _loader_token=_EXACT_LOADER_TOKEN,
    )


def run_source_bound_selection(source_commit: str) -> LanguageFactorialRun:
    if not TRACKED_SELECTION_AUTHORIZED:
        raise _failure("tracked_selection_not_authorized")
    source, _manifest, _development, selection = _load_selection_inputs_after_source(source_commit)
    return _evaluate_partition_payload(
        selection,
        partition="selection",
        source_commit=source,
        tracked_selection=True,
        _loader_token=_EXACT_LOADER_TOKEN,
    )


def _write_private_atomic(path: object, data: bytes) -> None:
    if type(path) is _PATH_TYPE:
        target = path
    elif type(path) is str and path:
        target = Path(path)
    else:
        raise _failure("output_path")
    if type(data) is not bytes or not data:
        raise _failure("output_data")
    created_output = False
    output_identity: tuple[int, int] | None = None
    try:
        lexical_parent = target.parent.absolute()
        current = lexical_parent
        while current != current.parent:
            info = current.lstat()
            if stat.S_ISLNK(info.st_mode) or not stat.S_ISDIR(info.st_mode):
                raise OSError
            current = current.parent
        parent = target.parent.resolve(strict=True)
        resolved = parent / target.name
        if resolved.exists() or resolved.is_symlink():
            raise OSError
        temporary = parent / f".{target.name}.{secrets.token_hex(8)}.tmp"
        flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0)
        descriptor = os.open(temporary, flags, 0o600)
        try:
            written = os.write(descriptor, data)
            if type(written) is not int or written != len(data):
                raise OSError
            os.fsync(descriptor)
        finally:
            os.close(descriptor)
        temporary_info = temporary.lstat()
        output_identity = (temporary_info.st_dev, temporary_info.st_ino)
        os.link(temporary, resolved, follow_symlinks=False)
        created_output = True
        temporary.unlink()
        info = resolved.lstat()
        if (
            not stat.S_ISREG(info.st_mode)
            or (info.st_dev, info.st_ino) != output_identity
            or info.st_nlink != 1
            or stat.S_IMODE(info.st_mode) != 0o600
            or resolved.read_bytes() != data
        ):
            raise OSError
    except OSError as exc:
        try:
            temporary.unlink(missing_ok=True)
        except (OSError, UnboundLocalError):
            pass
        try:
            if created_output:
                current = resolved.lstat()
                if (current.st_dev, current.st_ino) == output_identity:
                    resolved.unlink()
        except OSError:
            pass
        raise _failure("output_write") from exc


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Offline authored language-factorial evaluator")
    parser.add_argument("--development", action="store_true")
    parser.add_argument("--execute-selection", action="store_true")
    parser.add_argument("--source-commit")
    parser.add_argument("--output")
    args = parser.parse_args(argv)
    if args.execute_selection:
        if not TRACKED_SELECTION_AUTHORIZED:
            print('{"status":"tracked_selection_not_authorized"}')
            return 2
        if type(args.source_commit) is not str or _COMMIT_RE.fullmatch(args.source_commit) is None:
            print('{"status":"source_commit_required"}')
            return 2
        run = run_source_bound_selection(args.source_commit)
    elif args.development:
        run = evaluate_development()
    else:
        print('{"status":"language_factorial_not_executed"}')
        return 2
    if args.output:
        _write_private_atomic(args.output, run.result_bytes)
    print(
        json.dumps(
            {"passed": run.passed, "result_sha256": run.result_sha256, "status": json.loads(run.result_bytes)["status"]},
            ensure_ascii=True,
            sort_keys=True,
            separators=(",", ":"),
        )
    )
    return 0 if run.passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
