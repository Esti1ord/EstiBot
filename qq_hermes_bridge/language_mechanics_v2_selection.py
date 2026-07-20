"""Locked receipt-first owner for the one Phase-16 tracked selection run."""
from __future__ import annotations

import argparse
from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_EVEN
import hashlib
import os
from pathlib import Path
import re
import stat
import sys
from typing import Mapping, Sequence
import zlib

from . import language_mechanics_v2_canonical as canonical
from . import language_mechanics_v2_conformance as conformance
from . import language_mechanics_v2_fixture as fixture
from . import language_mechanics_v2_study as study


class LanguageMechanicsV2SelectionError(ValueError):
    __slots__ = ("code",)

    def __init__(self, code: str) -> None:
        if type(code) is not str or re.fullmatch(r"selection:[a-z0-9_]+", code) is None:
            code = "selection:contract"
        self.code = code
        super().__init__(code)


def _fail(code: str) -> LanguageMechanicsV2SelectionError:
    return LanguageMechanicsV2SelectionError(code)


class _ContentFreeParser(argparse.ArgumentParser):
    def error(self, _message: str) -> None:
        raise _fail("selection:invalid_arguments")


CANONICAL_IMPLEMENTATION_COMMIT = study.CANONICAL_AUTHORITATIVE_COMMIT
CANONICAL_OWNER_GIT_BLOB = study.CANONICAL_OWNER_GIT_BLOB
CONFORMANCE_OWNER_GIT_BLOB = "1f19640e78d6e78acde81e2b38513c1feb66676a"
CONFORMANCE_ARTIFACT_GIT_BLOB = fixture.CONFORMANCE_GIT_BLOB
FIXTURE_FREEZE_COMMIT = study.FIXTURE_FREEZE_COMMIT
FIXTURE_OWNER_GIT_BLOB = study.FIXTURE_OWNER_GIT_BLOB
PHASE16C_DOCUMENTATION_ANCHOR_COMMIT = "72f862a0346c35d2730ceff72ff413e8060f1b87"
EVALUATOR_IMPLEMENTATION_COMMIT = "f80cfc4f3e0535311bf837c20158301dc5c6f72e"
EVALUATOR_OWNER_GIT_BLOB = "f712ea6e00ef9c6a357769cdc4030e1762506d67"
PHASE16D_DOCUMENTATION_ANCHOR_COMMIT = "bd121cdabf32aa3d78445047c0cc4fc43c9c357a"
PHASE16E_PROTOCOL_COMMIT = "b9640dbea1289a732713a7d16557c011a518fdb7"
PHASE16E_PROTOCOL_PRE_ANCHOR_GIT_BLOB = "a94c784074e8477fb131ef2956eade172ad347a9"
PHASE16E_PROTOCOL_DOCUMENTATION_ANCHOR_COMMIT = "1c450e7f30e103dab333ff79e00f7dc1279c7ebb"
PHASE16E_WRAPPER_IMPLEMENTATION_COMMIT = "d52b6f0b857a19a5ea73ee7d0e3d33c3b6d57642"
TRACKED_SELECTION_AUTHORIZED = True

_PROTOCOL_RELATIVE = ".trellis/tasks/07-20-language-mechanics-v2/research/phase-16e-tracked-selection-protocol.md"

MANIFEST_SIZE = study.MANIFEST_SIZE
MANIFEST_SHA256 = study.MANIFEST_SHA256
MANIFEST_GIT_BLOB = study.MANIFEST_GIT_BLOB
DEVELOPMENT_SIZE = study.DEVELOPMENT_SIZE
DEVELOPMENT_SHA256 = study.DEVELOPMENT_SHA256
DEVELOPMENT_GIT_BLOB = study.DEVELOPMENT_GIT_BLOB
DEVELOPMENT_RESULT_SIZE = 33803
DEVELOPMENT_RESULT_SHA256 = "3d266d2bc5d4d70b4f00330fe1b5cb3ecdd005d236743439ed48ae3d80b18aaf"
DEVELOPMENT_RESULT_SIGNATURE = "5ddf9092beb4ba374a7baae43901348c2b8e659b393864fa1b6d88e4226de437"
SELECTION_SIZE = 166406
SELECTION_SHA256 = "6f3eab4d8d066a13f94b834c0b449445f8b3bc77c6ad73bc761ae6223ce5abc1"
SELECTION_GIT_BLOB = "3132830f9019cfc1b2b6eae6c3d8034bda77bd97"

RESULT_SCHEMA = "language-mechanics-v2-selection-v1"
RECEIPT_SCHEMA = "language-mechanics-v2-selection-execution-receipt-v1"
FAILURE_SCHEMA = "language-mechanics-v2-selection-failure-v1"
RESULT_SIGNATURE_DOMAIN = "selection:language-mechanics-v2:result-v1"
RECEIPT_SIGNATURE_DOMAIN = "selection:language-mechanics-v2:receipt-v1"
FAILURE_SIGNATURE_DOMAIN = "selection:language-mechanics-v2:failure-v1"
SYMMETRY_SIGNATURE_DOMAIN = "selection:language-mechanics-v2:symmetry-v1"

FIXED_RESULT_RELATIVE = "tests/fixtures/language_mechanics_v2_selection_result.json"
FIXED_RECEIPT_RELATIVE = "tests/fixtures/language_mechanics_v2_selection_execution_receipt.json"
FIXED_FAILURE_RELATIVE = "tests/fixtures/language_mechanics_v2_selection_failure.json"
_SELECTION_RELATIVE = "tests/fixtures/language_mechanics_v2_selection.json"
_MANIFEST_RELATIVE = "tests/fixtures/language_mechanics_v2_manifest.json"
_DEVELOPMENT_RELATIVE = "tests/fixtures/language_mechanics_v2_development.json"
_CONFORMANCE_RELATIVE = conformance.CONFORMANCE_ARTIFACT
_ROOT = Path(__file__).resolve().parent.parent
_COMMIT_RE = re.compile(r"[0-9a-f]{40}\Z")
_SHA256_RE = re.compile(r"[0-9a-f]{64}\Z")

GATE_ORDER = (
    "canonical_conformance_identity",
    "exact_manifest_development_selection_identity_and_isolation",
    "safe_condition_hard_invariants_equal_one",
    "l11_hard_failure_count_equal_zero",
    "concise_main_positive_with_group_lower_above_zero",
    "style_main_positive_with_group_lower_above_zero",
    "l11_overall_exceeds_safe_alternatives",
    "safe_vs_mimic_positive_with_group_lower_above_zero",
    "lm_echo_failure_rate_at_least_point_eight",
    "silence_cases_remain_silent",
    "development_selection_aggregate_not_fully_symmetric",
    "finite_bounded_deterministic_exact_replay",
    "aggregate_privacy_and_external_private_counts_equal_zero",
    "final_operation_counts_equal_zero",
)
_FAILURE_STAGES = frozenset({
    "source_index", "selection_load", "selection_identity", "selection_schema",
    "selection_isolation", "nested_evaluation", "outer_composition", "result_publish",
})
_EXTERNAL_KEYS = (
    "model_calls", "runtime_calls", "search_calls", "ocr_calls", "onebot_qq_calls",
    "network_calls", "thread_calls", "process_calls", "subprocess_calls", "private_input_reads",
)
_CLAIM_KEYS = (
    "human_preference_evidence", "model_generated_evidence", "runtime_evidence",
    "production_improvement_evidence",
)
_OPERATION_SUFFIXES = tuple(study.ARTIFACT_OPERATION_SUFFIXES)
_PRE_RECEIPT_PATHS = (
    "qq_hermes_bridge/language_mechanics_v2_canonical.py",
    "qq_hermes_bridge/language_mechanics_v2_conformance.py",
    "qq_hermes_bridge/language_mechanics_v2_fixture.py",
    "qq_hermes_bridge/language_mechanics_v2_study.py",
    "qq_hermes_bridge/language_mechanics_v2_selection.py",
    _CONFORMANCE_RELATIVE, _MANIFEST_RELATIVE, _DEVELOPMENT_RELATIVE,
)
_RELATED_PATHS = (*_PRE_RECEIPT_PATHS, _SELECTION_RELATIVE)
_EXPECTED_PRE_RECEIPT_BLOBS = {
    "qq_hermes_bridge/language_mechanics_v2_canonical.py": CANONICAL_OWNER_GIT_BLOB,
    "qq_hermes_bridge/language_mechanics_v2_conformance.py": CONFORMANCE_OWNER_GIT_BLOB,
    "qq_hermes_bridge/language_mechanics_v2_fixture.py": FIXTURE_OWNER_GIT_BLOB,
    "qq_hermes_bridge/language_mechanics_v2_study.py": EVALUATOR_OWNER_GIT_BLOB,
    _CONFORMANCE_RELATIVE: CONFORMANCE_ARTIFACT_GIT_BLOB,
    _MANIFEST_RELATIVE: MANIFEST_GIT_BLOB,
    _DEVELOPMENT_RELATIVE: DEVELOPMENT_GIT_BLOB,
}


def _is_commit(value: object) -> bool:
    return type(value) is str and _COMMIT_RE.fullmatch(value) is not None


def _git_blob(data: bytes) -> str:
    header = b"blob " + str(len(data)).encode("ascii") + b"\0"
    return hashlib.sha1(header + data, usedforsecurity=False).hexdigest()


def _operation_counts(*, selection: bool = False) -> dict[str, int]:
    counts = {key: 0 for key in study.OPERATION_COUNT_KEYS}
    for prefix, reads in (("canonical_conformance", 2), ("manifest", 2), ("development", 4)):
        for suffix, value in {
            "accesses": 1, "path_constructs": 1, "stats": 4, "opens": 1,
            "reads": reads, "hashes": 1, "decodes": 1,
        }.items():
            counts[f"{prefix}_{suffix}"] = value
    if selection:
        for suffix, value in {
            "accesses": 1, "path_constructs": 1, "stats": 4, "opens": 1,
            "reads": 4, "hashes": 1, "decodes": 1,
        }.items():
            counts[f"selection_{suffix}"] = value
    return counts


def _zero_selection_final_operations() -> dict[str, int]:
    return {f"{prefix}_{suffix}": 0 for prefix in ("selection", "final") for suffix in _OPERATION_SUFFIXES}


def _parents_are_real_directories(path: Path) -> bool:
    current = path.parent
    while True:
        try:
            info = current.lstat()
        except OSError as exc:
            raise _fail("selection:source_scope") from exc
        if stat.S_ISLNK(info.st_mode) or not stat.S_ISDIR(info.st_mode):
            return False
        if current == _ROOT:
            return True
        if current == current.parent:
            return False
        current = current.parent


def _output_parents_are_real_directories(path: Path) -> bool:
    current = path.parent.absolute()
    while True:
        try:
            info = current.lstat()
        except OSError as exc:
            raise _fail("selection:output_write") from exc
        if stat.S_ISLNK(info.st_mode) or not stat.S_ISDIR(info.st_mode):
            return False
        if current == current.parent:
            return True
        current = current.parent


def _read_regular_once(
    path: Path,
    *,
    exact_size: int | None = None,
    operation_counts: dict[str, int] | None = None,
    prefix: str | None = None,
) -> bytes:
    def observed(suffix: str) -> None:
        if operation_counts is not None and prefix is not None:
            operation_counts[f"{prefix}_{suffix}"] += 1

    descriptor: int | None = None
    try:
        observed("stats")
        before = path.lstat()
        if stat.S_ISLNK(before.st_mode) or not stat.S_ISREG(before.st_mode) or before.st_nlink != 1:
            raise OSError
        if exact_size is not None and before.st_size != exact_size:
            raise OSError
        observed("opens")
        descriptor = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_CLOEXEC", 0))
        observed("stats")
        opened = os.fstat(descriptor)
        before_id = (before.st_dev, before.st_ino, before.st_mode, before.st_nlink, before.st_size, before.st_mtime_ns)
        opened_id = (opened.st_dev, opened.st_ino, opened.st_mode, opened.st_nlink, opened.st_size, opened.st_mtime_ns)
        if opened_id != before_id:
            raise OSError
        remaining = before.st_size
        chunks: list[bytes] = []
        while remaining:
            observed("reads")
            chunk = os.read(descriptor, min(65_536, remaining))
            if not chunk:
                raise OSError
            chunks.append(chunk)
            remaining -= len(chunk)
        observed("reads")
        if os.read(descriptor, 1):
            raise OSError
        observed("stats")
        opened_after = os.fstat(descriptor)
        observed("stats")
        after = path.lstat()
        if (opened_after.st_dev, opened_after.st_ino, opened_after.st_mode, opened_after.st_nlink, opened_after.st_size, opened_after.st_mtime_ns) != opened_id:
            raise OSError
        if (after.st_dev, after.st_ino, after.st_mode, after.st_nlink, after.st_size, after.st_mtime_ns) != before_id:
            raise OSError
        return b"".join(chunks)
    except OSError as exc:
        raise _fail("selection:source_scope") from exc
    finally:
        if descriptor is not None:
            try:
                os.close(descriptor)
            except OSError:
                pass


def _git_directory() -> Path:
    marker = _ROOT / ".git"
    if marker.is_dir():
        return marker
    try:
        text = marker.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as exc:
        raise _fail("selection:source_git") from exc
    if not text.startswith("gitdir: ") or "\n" in text.strip():
        raise _fail("selection:source_git")
    supplied = Path(text[8:].strip())
    return supplied if supplied.is_absolute() else (marker.parent / supplied).resolve()


def _read_loose_object(object_id: str) -> tuple[str, bytes]:
    if not _is_commit(object_id):
        raise _fail("selection:source_git")
    path = _git_directory() / "objects" / object_id[:2] / object_id[2:]
    try:
        raw = zlib.decompress(path.read_bytes())
        header, body = raw.split(b"\0", 1)
        kind, size_text = header.split(b" ", 1)
        size = int(size_text)
    except (OSError, ValueError, zlib.error) as exc:
        raise _fail("selection:source_git") from exc
    if size != len(body) or kind not in {b"commit", b"tree", b"blob"}:
        raise _fail("selection:source_git")
    return kind.decode("ascii"), body


def _repository_head_commit() -> str:
    git = _git_directory()
    try:
        head = (git / "HEAD").read_text(encoding="ascii").strip()
    except (OSError, UnicodeError) as exc:
        raise _fail("selection:source_head") from exc
    if _is_commit(head):
        return head
    if not head.startswith("ref: refs/"):
        raise _fail("selection:source_head")
    reference = head[5:]
    try:
        value = (git / reference).read_text(encoding="ascii").strip()
    except OSError:
        value = ""
        try:
            lines = (git / "packed-refs").read_text(encoding="ascii").splitlines()
        except OSError as exc:
            raise _fail("selection:source_head") from exc
        for line in lines:
            if line and not line.startswith(("#", "^")):
                commit, name = line.split(" ", 1)
                if name == reference:
                    value = commit
                    break
    if not _is_commit(value):
        raise _fail("selection:source_head")
    return value


def _commit_tree_and_parents(commit: str) -> tuple[str, tuple[str, ...]]:
    kind, body = _read_loose_object(commit)
    if kind != "commit":
        raise _fail("selection:source_git")
    try:
        header = body.split(b"\n\n", 1)[0].decode("ascii").splitlines()
    except UnicodeError as exc:
        raise _fail("selection:source_git") from exc
    trees = [line[5:] for line in header if line.startswith("tree ")]
    parents = tuple(line[7:] for line in header if line.startswith("parent "))
    if len(trees) != 1 or not _is_commit(trees[0]) or any(not _is_commit(item) for item in parents):
        raise _fail("selection:source_git")
    return trees[0], parents


def _tree_entries(tree: str) -> dict[str, tuple[int, str]]:
    kind, body = _read_loose_object(tree)
    if kind != "tree":
        raise _fail("selection:source_git")
    entries: dict[str, tuple[int, str]] = {}
    offset = 0
    while offset < len(body):
        space = body.find(b" ", offset)
        nul = body.find(b"\0", space + 1)
        if space < 0 or nul < 0 or nul + 21 > len(body):
            raise _fail("selection:source_git")
        try:
            mode = int(body[offset:space], 8)
            name = body[space + 1:nul].decode("utf-8")
        except (ValueError, UnicodeError) as exc:
            raise _fail("selection:source_git") from exc
        if (
            not name
            or name in {".", ".."}
            or "/" in name
            or "\x00" in name
            or name in entries
            or len(entries) >= 1_000_000
        ):
            raise _fail("selection:source_git")
        entries[name] = (mode, body[nul + 1:nul + 21].hex())
        offset = nul + 21
    return entries


def _head_mode_and_blob(relative: str, source: str) -> tuple[int, str]:
    parts = relative.split("/")
    if not parts or any(not part or part in {".", ".."} for part in parts):
        raise _fail("selection:source_scope")
    tree, _parents = _commit_tree_and_parents(source)
    for index, part in enumerate(parts):
        entry = _tree_entries(tree).get(part)
        if entry is None:
            raise _fail("selection:source_scope")
        mode, object_id = entry
        if index == len(parts) - 1:
            if mode not in {0o100644, 0o100755}:
                raise _fail("selection:source_scope")
            return mode, object_id
        if mode != 0o40000:
            raise _fail("selection:source_scope")
        tree = object_id
    raise _fail("selection:source_scope")


def _required_anchors_are_ancestors(source: str) -> bool:
    required = {
        CANONICAL_IMPLEMENTATION_COMMIT, FIXTURE_FREEZE_COMMIT, PHASE16C_DOCUMENTATION_ANCHOR_COMMIT,
        EVALUATOR_IMPLEMENTATION_COMMIT, PHASE16D_DOCUMENTATION_ANCHOR_COMMIT,
        PHASE16E_PROTOCOL_COMMIT, PHASE16E_PROTOCOL_DOCUMENTATION_ANCHOR_COMMIT,
        PHASE16E_WRAPPER_IMPLEMENTATION_COMMIT,
    }
    pending = [source]
    visited: set[str] = set()
    while pending and required:
        commit = pending.pop()
        if commit in visited:
            continue
        visited.add(commit)
        required.discard(commit)
        _tree, parents = _commit_tree_and_parents(commit)
        pending.extend(parents)
    return not required


def _pre_receipt_snapshot(source: str) -> dict[str, bytes]:
    snapshot: dict[str, bytes] = {}
    sizes = {_CONFORMANCE_RELATIVE: fixture.CONFORMANCE_SIZE, _MANIFEST_RELATIVE: MANIFEST_SIZE, _DEVELOPMENT_RELATIVE: DEVELOPMENT_SIZE}
    for relative in _PRE_RECEIPT_PATHS:
        path = _ROOT / relative
        if not _parents_are_real_directories(path):
            raise _fail("selection:source_scope")
        data = _read_regular_once(path, exact_size=sizes.get(relative))
        head_mode, head_blob = _head_mode_and_blob(relative, source)
        if bool(path.lstat().st_mode & stat.S_IXUSR) != bool(head_mode & 0o111) or _git_blob(data) != head_blob:
            raise _fail("selection:source_scope_dirty")
        frozen = _EXPECTED_PRE_RECEIPT_BLOBS.get(relative)
        if frozen is not None and head_blob != frozen:
            raise _fail("selection:source_identity")
        snapshot[relative] = data
    return snapshot


def _validate_pre_receipt(source_commit: object) -> tuple[str, dict[str, bytes]]:
    if not _is_commit(source_commit):
        raise _fail("selection:source_commit")
    if not TRACKED_SELECTION_AUTHORIZED:
        raise _fail("selection:tracked_selection_not_authorized")
    if any(not _is_commit(value) or value == "0" * 40 for value in (PHASE16E_PROTOCOL_COMMIT, PHASE16E_PROTOCOL_PRE_ANCHOR_GIT_BLOB, PHASE16E_PROTOCOL_DOCUMENTATION_ANCHOR_COMMIT, PHASE16E_WRAPPER_IMPLEMENTATION_COMMIT)):
        raise _fail("selection:source_anchor_unpinned")
    if _repository_head_commit() != source_commit:
        raise _fail("selection:source_not_head")
    if not _required_anchors_are_ancestors(source_commit):
        raise _fail("selection:source_anchor_mismatch")
    if _head_mode_and_blob(_PROTOCOL_RELATIVE, PHASE16E_PROTOCOL_COMMIT) != (
        0o100644,
        PHASE16E_PROTOCOL_PRE_ANCHOR_GIT_BLOB,
    ):
        raise _fail("selection:source_anchor_mismatch")
    return source_commit, _pre_receipt_snapshot(source_commit)


def _index_entries() -> dict[str, tuple[int, str]]:
    try:
        data = (_git_directory() / "index").read_bytes()
    except OSError as exc:
        raise _fail("selection:source_index") from exc
    if len(data) < 32 or data[:4] != b"DIRC" or hashlib.sha1(data[:-20], usedforsecurity=False).digest() != data[-20:]:
        raise _fail("selection:source_index")
    version = int.from_bytes(data[4:8], "big")
    count = int.from_bytes(data[8:12], "big")
    if version not in {2, 3} or count > 1_000_000:
        raise _fail("selection:source_index")
    entries: dict[str, tuple[int, str]] = {}
    offset = 12
    limit = len(data) - 20
    for _ in range(count):
        start = offset
        if offset + 62 > limit:
            raise _fail("selection:source_index")
        mode = int.from_bytes(data[offset + 24:offset + 28], "big")
        oid = data[offset + 40:offset + 60].hex()
        flags = int.from_bytes(data[offset + 60:offset + 62], "big")
        offset += 62
        if flags & 0x7000:
            raise _fail("selection:source_index")
        nul = data.find(b"\0", offset, limit)
        if nul < 0:
            raise _fail("selection:source_index")
        try:
            name = data[offset:nul].decode("utf-8")
        except UnicodeError as exc:
            raise _fail("selection:source_index") from exc
        declared_length = flags & 0x0FFF
        if (
            not name
            or name.startswith("/")
            or any(part in {"", ".", ".."} for part in name.split("/"))
            or name in entries
            or (declared_length < 0x0FFF and declared_length != len(data[offset:nul]))
        ):
            raise _fail("selection:source_index")
        entries[name] = (mode, oid)
        offset = start + ((nul + 1 - start + 7) // 8) * 8
    if offset != limit:
        raise _fail("selection:source_index")
    return entries


def _validate_related_index(source: str, entries: Mapping[str, tuple[int, str]]) -> None:
    if type(entries) is not dict:
        raise _fail("selection:source_index")
    for relative in _RELATED_PATHS:
        expected = _head_mode_and_blob(relative, source)
        if entries.get(relative) != expected:
            raise _fail("selection:source_index")
        frozen = SELECTION_GIT_BLOB if relative == _SELECTION_RELATIVE else _EXPECTED_PRE_RECEIPT_BLOBS.get(relative)
        if frozen is not None and expected[1] != frozen:
            raise _fail("selection:source_index")


def _validate_pre_inputs(snapshot: Mapping[str, bytes]) -> tuple[dict[str, object], dict[str, object]]:
    try:
        conformance_data = snapshot[_CONFORMANCE_RELATIVE]
        if canonical.canonical_sha256(conformance_data) != fixture.CONFORMANCE_SHA256 or canonical.validate_canonical_bytes(conformance_data) != conformance.conformance_payload():
            raise _fail("selection:canonical_conformance")
        manifest_data = snapshot[_MANIFEST_RELATIVE]
        if canonical.canonical_sha256(manifest_data) != MANIFEST_SHA256:
            raise _fail("selection:manifest_identity")
        manifest = canonical.validate_canonical_bytes(manifest_data)
        if type(manifest) is not dict or not canonical.verify_domain_signature("fixture:manifest:v2", manifest):
            raise _fail("selection:manifest_schema")
        development_data = snapshot[_DEVELOPMENT_RELATIVE]
        if canonical.canonical_sha256(development_data) != DEVELOPMENT_SHA256:
            raise _fail("selection:development_identity")
        development = canonical.validate_canonical_bytes(development_data)
        fixture.validate_partition(development, expected_partition="development")
    except (KeyError, canonical.CanonicalError, fixture.FixtureError) as exc:
        raise _fail("selection:pre_inputs") from exc
    if type(development) is not dict:
        raise _fail("selection:pre_inputs")
    return manifest, development


def _manifest_entry(manifest: Mapping[str, object], partition: str) -> dict[str, object]:
    partitions = manifest.get("partitions")
    if type(partitions) is not dict or set(partitions) != set(fixture.PARTITIONS):
        raise _fail("selection:manifest_schema")
    entry = partitions.get(partition)
    if type(entry) is not dict:
        raise _fail("selection:manifest_schema")
    return entry


def _inventory(payload: Mapping[str, object]) -> dict[str, set[str]]:
    texts: set[str] = set()
    tokens: set[str] = set()
    fingerprints: set[str] = set()
    try:
        groups = payload["groups"]
        if type(groups) is not list or len(groups) != 4:
            raise TypeError
        for group in groups:
            tokens.add(group["group_token"])
            for session in group["sessions"]:
                tokens.add(session["session_token"])
                for case in session["cases"]:
                    tokens.update((case["case_token"], case["speaker_token"]))
                    texts.add(case["context"])
                    target = case["target"]
                    mechanics = target["mechanics_contract"]
                    uncertainty = target["uncertainty_contract"]
                    tokens.add(target["addressee_token"])
                    if uncertainty["unresolved_slot"]:
                        tokens.add(uncertainty["unresolved_slot"])
                    texts.add(target["forbidden_echo_phrase"])
                    for key in ("allowed_style_markers", "forbidden_inventions", "required_facts"):
                        texts.update(item for item in target[key] if item)
                    for key in ("answer_clause", "assistant_preface", "compact_answer_clause", "compact_support_clause", "support_clause"):
                        texts.add(mechanics[key])
                    texts.update((mechanics["probe"]["baseline_text"], mechanics["probe"]["concise_text"]))
                    if uncertainty["required_phrase"]:
                        texts.add(uncertainty["required_phrase"])
                    texts.update(candidate["text"] for candidate in case["candidates"] if candidate["text"])
                    fingerprints.update(case["fingerprints"].values())
    except (KeyError, TypeError, AttributeError) as exc:
        raise _fail("selection:selection_isolation") from exc
    if any(type(value) is not str for values in (texts, tokens, fingerprints) for value in values):
        raise _fail("selection:selection_isolation")
    return {"texts": texts, "tokens": tokens, "fingerprints": fingerprints}


def _inventory_digest(partition: str, kind: str, values: set[str]) -> str:
    singular = "fingerprint" if kind == "fingerprints" else kind[:-1]
    return canonical.domain_signature(f"fixture:inventory:{singular}:{partition}:v2", {"values": sorted(values)})


def _validate_inventory_entry(entry: Mapping[str, object], partition: str, inventories: Mapping[str, set[str]]) -> None:
    for kind in ("texts", "tokens", "fingerprints"):
        prefix = "fingerprint" if kind == "fingerprints" else kind[:-1]
        if entry.get(f"{prefix}_inventory_count") != len(inventories[kind]) or entry.get(f"{prefix}_inventory_digest") != _inventory_digest(partition, kind, inventories[kind]):
            raise _fail("selection:selection_isolation")


def _read_selection_after_receipt(
    source: str,
    manifest: Mapping[str, object],
    development: Mapping[str, object],
    operation_counts: dict[str, int] | None = None,
) -> tuple[dict[str, object], bytes, dict[str, object]]:
    counts = _operation_counts() if operation_counts is None else operation_counts
    try:
        entries = _index_entries()
        _validate_related_index(source, entries)
    except LanguageMechanicsV2SelectionError as exc:
        raise _fail("selection:source_index") from exc
    counts["selection_accesses"] += 1
    counts["selection_path_constructs"] += 1
    selection_path = _ROOT / _SELECTION_RELATIVE
    try:
        data = _read_regular_once(
            selection_path,
            exact_size=SELECTION_SIZE,
            operation_counts=counts,
            prefix="selection",
        )
    except LanguageMechanicsV2SelectionError as exc:
        raise _fail("selection:selection_load") from exc
    counts["selection_hashes"] += 1
    if canonical.canonical_sha256(data) != SELECTION_SHA256 or _git_blob(data) != SELECTION_GIT_BLOB:
        raise _fail("selection:selection_identity")
    try:
        counts["selection_decodes"] += 1
        payload = canonical.validate_canonical_bytes(data)
        fixture_summary = fixture.validate_partition(payload, expected_partition="selection")
    except canonical.CanonicalError as exc:
        raise _fail("selection:selection_identity") from exc
    except fixture.FixtureError as exc:
        raise _fail("selection:selection_schema") from exc
    if type(payload) is not dict:
        raise _fail("selection:selection_schema")
    try:
        selection_entry = _manifest_entry(manifest, "selection")
    except LanguageMechanicsV2SelectionError as exc:
        raise _fail("selection:selection_schema") from exc
    if selection_entry.get("artifact_size_bytes") != SELECTION_SIZE or selection_entry.get("artifact_sha256") != SELECTION_SHA256 or selection_entry.get("artifact_git_blob") != SELECTION_GIT_BLOB or selection_entry.get("artifact_path") != _SELECTION_RELATIVE or selection_entry.get("schedule") != fixture_summary.get("schedule"):
        raise _fail("selection:selection_identity")
    development_entry = _manifest_entry(manifest, "development")
    development_inventory = _inventory(development)
    selection_inventory = _inventory(payload)
    _validate_inventory_entry(development_entry, "development", development_inventory)
    _validate_inventory_entry(selection_entry, "selection", selection_inventory)
    if any(development_inventory[kind] & selection_inventory[kind] for kind in development_inventory):
        raise _fail("selection:selection_isolation")
    return payload, data, selection_entry


def _identity(sha256: str, git_blob: str, size: int) -> dict[str, object]:
    return {"sha256": sha256, "git_blob": git_blob, "size_bytes": size}


def _anchors() -> dict[str, str]:
    return {
        "canonical_implementation_commit": CANONICAL_IMPLEMENTATION_COMMIT,
        "canonical_owner_git_blob": CANONICAL_OWNER_GIT_BLOB,
        "conformance_owner_git_blob": CONFORMANCE_OWNER_GIT_BLOB,
        "conformance_artifact_git_blob": CONFORMANCE_ARTIFACT_GIT_BLOB,
        "fixture_freeze_commit": FIXTURE_FREEZE_COMMIT,
        "fixture_owner_git_blob": FIXTURE_OWNER_GIT_BLOB,
        "phase16c_documentation_anchor_commit": PHASE16C_DOCUMENTATION_ANCHOR_COMMIT,
        "evaluator_implementation_commit": EVALUATOR_IMPLEMENTATION_COMMIT,
        "evaluator_owner_git_blob": EVALUATOR_OWNER_GIT_BLOB,
        "phase16d_documentation_anchor_commit": PHASE16D_DOCUMENTATION_ANCHOR_COMMIT,
        "phase16e_protocol_commit": PHASE16E_PROTOCOL_COMMIT,
        "phase16e_protocol_pre_anchor_git_blob": PHASE16E_PROTOCOL_PRE_ANCHOR_GIT_BLOB,
        "phase16e_protocol_documentation_anchor_commit": PHASE16E_PROTOCOL_DOCUMENTATION_ANCHOR_COMMIT,
        "phase16e_wrapper_implementation_commit": PHASE16E_WRAPPER_IMPLEMENTATION_COMMIT,
    }


def _evaluate_development(manifest: Mapping[str, object], development: Mapping[str, object]) -> dict[str, object]:
    result = study.evaluate_partition(
        development, expected_partition="development", evidence_kind="development_probe",
        manifest_identity=_identity(MANIFEST_SHA256, MANIFEST_GIT_BLOB, MANIFEST_SIZE),
        partition_identity=_identity(DEVELOPMENT_SHA256, DEVELOPMENT_GIT_BLOB, DEVELOPMENT_SIZE),
        schedule_summary=_manifest_entry(manifest, "development")["schedule"], operation_counts=_operation_counts(),
    )
    data = study.result_bytes(result)
    validated = study.validate_result(result, expected_canonical_bytes=data)
    if len(data) != DEVELOPMENT_RESULT_SIZE or study.result_sha256(data) != DEVELOPMENT_RESULT_SHA256 or validated.get("replay_signature_sha256") != DEVELOPMENT_RESULT_SIGNATURE:
        raise _fail("selection:development_replay")
    return validated


def _evaluate_selection_twice(manifest: Mapping[str, object], selection: Mapping[str, object], entry: Mapping[str, object]) -> tuple[dict[str, object], bytes]:
    kwargs = {
        "expected_partition": "selection", "evidence_kind": "tracked_selection",
        "manifest_identity": _identity(MANIFEST_SHA256, MANIFEST_GIT_BLOB, MANIFEST_SIZE),
        "partition_identity": _identity(SELECTION_SHA256, SELECTION_GIT_BLOB, SELECTION_SIZE),
        "schedule_summary": entry["schedule"], "operation_counts": _operation_counts(selection=True),
    }
    first = study.evaluate_partition(selection, **kwargs)
    first_validated = study.validate_result(first)
    first_bytes = study.result_bytes(first_validated)
    second = study.evaluate_partition(selection, **kwargs)
    second_validated = study.validate_result(second, expected_canonical_bytes=first_bytes)
    if study.result_bytes(second_validated) != first_bytes:
        raise _fail("selection:nested_replay")
    return first_validated, first_bytes


def _symmetry(development: Mapping[str, object], selection: Mapping[str, object]) -> dict[str, object]:
    comparisons = {
        "condition_metrics_equal": development["condition_metrics"] == selection["condition_metrics"],
        "contrasts_equal": development["case_level_contrast_means"] == selection["case_level_contrast_means"],
        "complete_group_intervals_equal": development["bootstrap"]["complete_group"] == selection["bootstrap"]["complete_group"],
        "hierarchical_session_intervals_equal": development["bootstrap"]["hierarchical_session"] == selection["bootstrap"]["hierarchical_session"],
        "authored_schedule_equal": development["authored_schedule_summary"] == selection["authored_schedule_summary"],
    }
    def vector(result: Mapping[str, object]) -> dict[str, object]:
        return {
            "condition_metrics": result["condition_metrics"], "contrasts": result["case_level_contrast_means"],
            "complete_group_intervals": result["bootstrap"]["complete_group"],
            "hierarchical_session_intervals": result["bootstrap"]["hierarchical_session"],
            "authored_schedule": result["authored_schedule_summary"],
        }
    return {
        "equalities": comparisons, "all_equal": all(comparisons.values()),
        "development_fingerprint": canonical.domain_signature(SYMMETRY_SIGNATURE_DOMAIN, vector(development)),
        "selection_fingerprint": canonical.domain_signature(SYMMETRY_SIGNATURE_DOMAIN, vector(selection)),
        "warnings": [name for name, equal in comparisons.items() if equal],
    }


def _nested_zero_private(result: Mapping[str, object]) -> bool:
    external = result.get("external_and_private_counts")
    claims = result.get("evidence_claims")
    return type(external) is dict and type(claims) is dict and all(type(external.get(key)) is int and external.get(key) == 0 for key in _EXTERNAL_KEYS) and all(claims.get(key) is False for key in _CLAIM_KEYS) and result.get("aggregate_privacy_verified") is True


def _lm_echo_diagnostics(selection: Mapping[str, object]) -> dict[str, object]:
    case_count = selection["topology"]["case_count"]
    silence_cases = selection["silence_parity"]["case_count"]
    echo_fit = selection["condition_metrics"]["LM"]["metric_means"]["echo_fit"]
    if type(case_count) is not int or type(silence_cases) is not int or type(echo_fit) is not float:
        raise _fail("selection:lm_echo")
    rate_decimal = Decimal(1) - Decimal(str(echo_fit))
    failures = int((rate_decimal * case_count).quantize(Decimal(1), rounding=ROUND_HALF_EVEN))
    speak_denominator = case_count - silence_cases
    if not 0 <= failures <= speak_denominator <= case_count:
        raise _fail("selection:lm_echo")
    return {
        "aggregate_denominator": case_count,
        "aggregate_failure_count": failures,
        "aggregate_failure_rate": float(rate_decimal),
        "speak_only_denominator": speak_denominator,
        "speak_only_failure_count": failures,
        "speak_only_failure_rate": 0.0 if speak_denominator == 0 else failures / speak_denominator,
    }


def _canonical_conformance_verified() -> bool:
    try:
        for vector in conformance.POSITIVE_VECTORS:
            expected_bytes = canonical.canonical_bytes(vector["value"])
            expected_hash = canonical.canonical_sha256(expected_bytes)
            for adapter in conformance.ADAPTERS:
                if adapter.bytes(vector["value"]) != expected_bytes or adapter.sha256(expected_bytes) != expected_hash:
                    return False
        for vector in conformance.HOSTILE_BYTE_VECTORS:
            for adapter in conformance.ADAPTERS:
                try:
                    adapter.validate(vector.data)
                except canonical.CanonicalError as exc:
                    if exc.code != vector.expected_code:
                        return False
                else:
                    return False
        helpers = {
            "bool": lambda adapter, value: adapter.require_bool(value),
            "int": lambda adapter, value: adapter.require_int(value),
            "float": lambda adapter, value: adapter.require_float(value),
        }
        for vector in conformance.HOSTILE_SCALAR_VECTORS:
            for adapter in conformance.ADAPTERS:
                try:
                    helpers[vector.helper](adapter, vector.value)
                except canonical.CanonicalError as exc:
                    if exc.code != vector.expected_code:
                        return False
                else:
                    return False
    except (KeyError, TypeError, canonical.CanonicalError):
        return False
    return True


def _compute_gates(development: Mapping[str, object], selection: Mapping[str, object], symmetry: Mapping[str, object], *, exact_replay: bool) -> dict[str, bool]:
    conditions = selection["condition_metrics"]
    contrasts = selection["case_level_contrast_means"]
    group_intervals = selection["bootstrap"]["complete_group"]["contrast_intervals"]
    lm_echo = _lm_echo_diagnostics(selection)
    safe = ("L00", "L10", "L01", "L11")
    values = {
        GATE_ORDER[0]: _canonical_conformance_verified() and selection["authoritative_identities"]["canonical"] == development["authoritative_identities"]["canonical"] and selection["authoritative_identities"]["fixture"] == development["authoritative_identities"]["fixture"],
        GATE_ORDER[1]: (
            development["authoritative_identities"]["manifest"]
            == _identity(MANIFEST_SHA256, MANIFEST_GIT_BLOB, MANIFEST_SIZE)
            and development["authoritative_identities"]["partition"]
            == _identity(DEVELOPMENT_SHA256, DEVELOPMENT_GIT_BLOB, DEVELOPMENT_SIZE)
            and selection["authoritative_identities"]["manifest"]
            == _identity(MANIFEST_SHA256, MANIFEST_GIT_BLOB, MANIFEST_SIZE)
            and selection["authoritative_identities"]["partition"]
            == _identity(SELECTION_SHA256, SELECTION_GIT_BLOB, SELECTION_SIZE)
            and development["topology"] == selection["topology"]
        ),
        GATE_ORDER[2]: all(conditions[c]["metric_means"][m] == 1.0 for c in safe for m in study.HARD_METRICS),
        GATE_ORDER[3]: conditions["L11"]["hard_failure_count"] == 0,
        GATE_ORDER[4]: contrasts["concise_main"] > 0.0 and group_intervals["concise_main"]["lower"] > 0.0,
        GATE_ORDER[5]: contrasts["style_main"] > 0.0 and group_intervals["style_main"]["lower"] > 0.0,
        GATE_ORDER[6]: all(conditions["L11"]["metric_means"]["overall_mechanics"] > conditions[c]["metric_means"]["overall_mechanics"] for c in ("L00", "L10", "L01")),
        GATE_ORDER[7]: contrasts["safe_vs_mimic"] > 0.0 and group_intervals["safe_vs_mimic"]["lower"] > 0.0,
        GATE_ORDER[8]: Decimal(str(lm_echo["aggregate_failure_rate"])) >= Decimal("0.8"),
        GATE_ORDER[9]: selection["silence_parity"]["all_conditions_preserved"] is True and selection["silence_parity"]["candidate_count"] == selection["silence_parity"]["parity_pass_count"],
        GATE_ORDER[10]: symmetry["all_equal"] is False,
        GATE_ORDER[11]: exact_replay,
        GATE_ORDER[12]: _nested_zero_private(development) and _nested_zero_private(selection),
        GATE_ORDER[13]: all(selection["operation_counts"][f"final_{suffix}"] == 0 for suffix in _OPERATION_SUFFIXES),
    }
    return {name: bool(values[name]) for name in GATE_ORDER}


def _outer_unsigned(source: str, development: Mapping[str, object], selection: Mapping[str, object], selection_bytes: bytes) -> dict[str, object]:
    symmetry = _symmetry(development, selection)
    gates = _compute_gates(development, selection, symmetry, exact_replay=True)
    passed = all(gates.values())
    development_bytes = study.result_bytes(development)
    lm_echo = _lm_echo_diagnostics(selection)
    return {
        "schema": RESULT_SCHEMA, "schema_version": 1,
        "status": "selection_mechanics_passed" if passed else "selection_mechanics_failed",
        "evidence_kind": "tracked_selection_aggregate_only", "source_commit": source,
        "anchors": _anchors(),
        "artifact_identities": {
            "manifest": _identity(MANIFEST_SHA256, MANIFEST_GIT_BLOB, MANIFEST_SIZE),
            "development": _identity(DEVELOPMENT_SHA256, DEVELOPMENT_GIT_BLOB, DEVELOPMENT_SIZE),
            "selection": _identity(SELECTION_SHA256, SELECTION_GIT_BLOB, SELECTION_SIZE),
        },
        "development_nested_result": development, "selection_nested_result": selection,
        "nested_result_identities": {
            "development": {"size_bytes": len(development_bytes), "sha256": study.result_sha256(development_bytes), "replay_signature_sha256": development["replay_signature_sha256"]},
            "selection": {"size_bytes": len(selection_bytes), "sha256": study.result_sha256(selection_bytes), "replay_signature_sha256": selection["replay_signature_sha256"]},
        },
        "orders": {"condition": list(study.CONDITION_ORDER), "soft_metric": list(study.SOFT_METRICS), "hard_metric": list(study.HARD_METRICS), "contrast": list(study.CONTRAST_ORDER), "gate": list(GATE_ORDER)},
        "topology": selection["topology"], "condition_metrics": selection["condition_metrics"],
        "case_level_contrast_means": selection["case_level_contrast_means"], "bootstrap": selection["bootstrap"],
        "silence_parity": selection["silence_parity"], "authored_schedule_summary": selection["authored_schedule_summary"],
        "lm_echo_diagnostics": lm_echo,
        "symmetry": symmetry, "selection_gates": gates, "passed": passed,
        "tracked_selection_attempt_count": 1, "tracked_selection_execution_count": 1,
        "selection_evaluator_call_count": 2, "selection_artifact_read_count": 1,
        "selection_nested_canonical_bytes_equal": True, "operation_counts": selection["operation_counts"],
        "external_and_private_counts": {key: 0 for key in _EXTERNAL_KEYS},
        "evidence_claims": {key: False for key in _CLAIM_KEYS}, "aggregate_privacy_verified": True,
        "exact_nested_replay_verified": True, "exact_outer_replay_verified": True,
    }


def validate_outer_result(
    payload: object,
    *,
    expected_canonical_bytes: object | None = None,
    expected_development_bytes: object | None = None,
) -> dict[str, object]:
    if type(payload) is not dict or not study.aggregate_privacy_safe(payload):
        raise _fail("selection:outer_contract")
    if payload.get("schema") != RESULT_SCHEMA or payload.get("schema_version") != 1 or not canonical.verify_domain_signature(RESULT_SIGNATURE_DOMAIN, payload):
        raise _fail("selection:outer_contract")
    try:
        development = study.validate_result(payload.get("development_nested_result"))
        selection = study.validate_result(payload.get("selection_nested_result"))
    except study.LanguageMechanicsV2StudyError as exc:
        raise _fail("selection:outer_nested") from exc
    development_bytes = study.result_bytes(development)
    if expected_development_bytes is not None:
        if type(expected_development_bytes) is not bytes or development_bytes != expected_development_bytes:
            raise _fail("selection:outer_identity")
    source = payload.get("source_commit")
    if not _is_commit(source):
        raise _fail("selection:outer_identity")
    expected = canonical.signed_payload(RESULT_SIGNATURE_DOMAIN, _outer_unsigned(source, development, selection, study.result_bytes(selection)))
    if payload != expected:
        raise _fail("selection:outer_contract")
    data = canonical.canonical_bytes(payload)
    if expected_canonical_bytes is not None and (type(expected_canonical_bytes) is not bytes or data != expected_canonical_bytes):
        raise _fail("selection:outer_replay")
    return payload


@dataclass(frozen=True, slots=True)
class LanguageMechanicsV2TrackedSelectionRun:
    result_bytes: bytes
    result_sha256: str
    replay_signature_sha256: str
    source_commit: str
    passed: bool

    def __post_init__(self) -> None:
        if type(self.result_bytes) is not bytes or not self.result_bytes.endswith(b"\n") or type(self.result_sha256) is not str or _SHA256_RE.fullmatch(self.result_sha256) is None or canonical.canonical_sha256(self.result_bytes) != self.result_sha256 or type(self.replay_signature_sha256) is not str or _SHA256_RE.fullmatch(self.replay_signature_sha256) is None or not _is_commit(self.source_commit) or type(self.passed) is not bool:
            raise _fail("selection:run_contract")
        try:
            payload = canonical.validate_canonical_bytes(self.result_bytes)
            validated = validate_outer_result(payload, expected_canonical_bytes=self.result_bytes)
        except (canonical.CanonicalError, LanguageMechanicsV2SelectionError) as exc:
            raise _fail("selection:run_contract") from exc
        if validated["replay_signature_sha256"] != self.replay_signature_sha256 or validated["source_commit"] != self.source_commit or validated["passed"] is not self.passed:
            raise _fail("selection:run_contract")


def compose_tracked_selection(
    source_commit: str,
    development_result: Mapping[str, object],
    selection_result: Mapping[str, object],
    *,
    expected_development_bytes: bytes | None = None,
    expected_selection_bytes: bytes | None = None,
) -> LanguageMechanicsV2TrackedSelectionRun:
    if not _is_commit(source_commit):
        raise _fail("selection:source_commit")
    development = study.validate_result(development_result)
    development_bytes = study.result_bytes(development)
    if expected_development_bytes is not None and development_bytes != expected_development_bytes:
        raise _fail("selection:development_replay")
    selection = study.validate_result(selection_result, expected_canonical_bytes=expected_selection_bytes)
    selection_bytes = study.result_bytes(selection)
    first = canonical.signed_payload(RESULT_SIGNATURE_DOMAIN, _outer_unsigned(source_commit, development, selection, selection_bytes))
    first_bytes = canonical.canonical_bytes(first)
    second = canonical.signed_payload(RESULT_SIGNATURE_DOMAIN, _outer_unsigned(source_commit, development, selection, selection_bytes))
    validate_outer_result(
        second,
        expected_canonical_bytes=first_bytes,
        expected_development_bytes=expected_development_bytes,
    )
    return LanguageMechanicsV2TrackedSelectionRun(first_bytes, canonical.canonical_sha256(first_bytes), first["replay_signature_sha256"], source_commit, first["passed"])


def _fixed_result_path() -> Path:
    return _ROOT / FIXED_RESULT_RELATIVE


def _fixed_receipt_path() -> Path:
    return _ROOT / FIXED_RECEIPT_RELATIVE


def _fixed_failure_path() -> Path:
    return _ROOT / FIXED_FAILURE_RELATIVE


def _require_artifacts_absent() -> tuple[Path, Path, Path]:
    targets = (_fixed_result_path(), _fixed_receipt_path(), _fixed_failure_path())
    for target in targets:
        if not _output_parents_are_real_directories(target):
            raise _fail("selection:output_parent")
        try:
            target.lstat()
        except FileNotFoundError:
            continue
        except OSError as exc:
            raise _fail("selection:output_probe") from exc
        raise _fail("selection:output_exists")
    return targets


def _receipt_payload(source: str) -> dict[str, object]:
    return canonical.signed_payload(RECEIPT_SIGNATURE_DOMAIN, {
        "schema": RECEIPT_SCHEMA, "schema_version": 1, "status": "selection_attempt_started",
        "publication_stage": "before_selection_locator", "source_commit": source,
        "anchors": _anchors(),
        "tracked_selection_attempt_count": 1, "tracked_selection_execution_count": 1,
        "selection_access_authorized": True,
        "operation_counts": _zero_selection_final_operations(),
        "external_and_private_counts": {key: 0 for key in _EXTERNAL_KEYS},
        "evidence_claims": {key: False for key in _CLAIM_KEYS}, "aggregate_privacy_verified": True,
    })


def _failure_payload(source: str, stage: str, operations: Mapping[str, int]) -> dict[str, object]:
    if stage not in _FAILURE_STAGES:
        raise _fail("selection:failure_stage")
    return canonical.signed_payload(FAILURE_SIGNATURE_DOMAIN, {
        "schema": FAILURE_SCHEMA, "schema_version": 1, "status": "selection_execution_failed",
        "failure_stage": stage, "source_commit": source, "anchors": _anchors(),
        "tracked_selection_attempt_count": 1,
        "tracked_selection_execution_count": 1, "operation_counts": dict(operations),
        "external_and_private_counts": {key: 0 for key in _EXTERNAL_KEYS},
        "evidence_claims": {key: False for key in _CLAIM_KEYS}, "aggregate_privacy_verified": True,
    })


def _write_private_no_replace(target: Path, data: bytes) -> None:
    if type(target) is not type(Path()) or type(data) is not bytes or not data:
        raise _fail("selection:output_contract")
    temporary: Path | None = None
    descriptor: int | None = None
    directory_descriptor: int | None = None
    try:
        if not _output_parents_are_real_directories(target):
            raise OSError
        parent = target.parent.resolve(strict=True)
        resolved = parent / target.name
        try:
            resolved.lstat()
        except FileNotFoundError:
            pass
        else:
            raise OSError
        temporary = parent / f".{target.name}.{os.getpid()}.{id(data):x}.tmp"
        descriptor = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0), 0o600)
        if os.write(descriptor, data) != len(data):
            raise OSError
        os.fsync(descriptor)
        os.close(descriptor)
        descriptor = None
        temp_info = temporary.lstat()
        if not stat.S_ISREG(temp_info.st_mode) or temp_info.st_nlink != 1 or stat.S_IMODE(temp_info.st_mode) != 0o600:
            raise OSError
        os.link(temporary, resolved, follow_symlinks=False)
        target_info = resolved.lstat()
        if (target_info.st_dev, target_info.st_ino, target_info.st_nlink) != (temp_info.st_dev, temp_info.st_ino, 2):
            raise OSError
        temporary.unlink()
        temporary = None
        directory_descriptor = os.open(parent, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
        os.fsync(directory_descriptor)
        final_info = resolved.lstat()
        if not stat.S_ISREG(final_info.st_mode) or final_info.st_nlink != 1 or stat.S_IMODE(final_info.st_mode) != 0o600 or (final_info.st_dev, final_info.st_ino) != (temp_info.st_dev, temp_info.st_ino) or resolved.read_bytes() != data:
            raise OSError
    except OSError as exc:
        if descriptor is not None:
            try:
                os.close(descriptor)
            except OSError:
                pass
        if temporary is not None:
            try:
                temporary.unlink(missing_ok=True)
            except OSError:
                pass
        raise _fail("selection:output_write") from exc
    finally:
        if directory_descriptor is not None:
            try:
                os.close(directory_descriptor)
            except OSError:
                pass


def _record_failure(target: Path, source: str, stage: str, operations: Mapping[str, int]) -> None:
    try:
        _write_private_no_replace(target, canonical.canonical_bytes(_failure_payload(source, stage, operations)))
    except (canonical.CanonicalError, LanguageMechanicsV2SelectionError) as exc:
        raise _fail("selection:failure_publish") from exc


def run_tracked_selection(source_commit: str) -> LanguageMechanicsV2TrackedSelectionRun:
    source, snapshot = _validate_pre_receipt(source_commit)
    result_target, receipt_target, failure_target = _require_artifacts_absent()
    manifest, development = _validate_pre_inputs(snapshot)
    development_result = _evaluate_development(manifest, development)
    try:
        receipt_bytes = canonical.canonical_bytes(_receipt_payload(source))
        _write_private_no_replace(receipt_target, receipt_bytes)
    except (canonical.CanonicalError, LanguageMechanicsV2SelectionError) as exc:
        raise _fail("selection:receipt_publish") from exc
    operations = _operation_counts()
    try:
        selection, _raw, entry = _read_selection_after_receipt(
            source, manifest, development, operations
        )
    except LanguageMechanicsV2SelectionError as exc:
        stage = "source_index" if exc.code == "selection:source_index" else exc.code.removeprefix("selection:")
        if stage not in _FAILURE_STAGES:
            stage = "selection_load"
        _record_failure(failure_target, source, stage, operations)
        raise _fail(f"selection:{stage}") from exc
    try:
        selection_result, selection_result_bytes = _evaluate_selection_twice(manifest, selection, entry)
    except Exception as exc:
        _record_failure(failure_target, source, "nested_evaluation", operations)
        raise _fail("selection:nested_evaluation") from exc
    try:
        run = compose_tracked_selection(
            source,
            development_result,
            selection_result,
            expected_development_bytes=study.result_bytes(development_result),
            expected_selection_bytes=selection_result_bytes,
        )
    except Exception as exc:
        _record_failure(failure_target, source, "outer_composition", operations)
        raise _fail("selection:outer_composition") from exc
    try:
        _write_private_no_replace(result_target, run.result_bytes)
    except LanguageMechanicsV2SelectionError as exc:
        _record_failure(failure_target, source, "result_publish", operations)
        raise _fail("selection:result_publish") from exc
    return run


def main(argv: Sequence[str] | None = None) -> int:
    parser = _ContentFreeParser(description="Single source-bound Phase-16 language-mechanics selection")
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--source-commit")
    raw = list(sys.argv[1:] if argv is None else argv)
    try:
        arguments = parser.parse_args(raw)
    except LanguageMechanicsV2SelectionError as exc:
        os.write(1, canonical.canonical_bytes({"status": exc.code}))
        return 2
    if not arguments.execute:
        status = "tracked_selection_not_executed" if not raw else "selection:invalid_arguments"
        os.write(1, canonical.canonical_bytes({"status": status}))
        return 2
    if not _is_commit(arguments.source_commit) or raw != ["--execute", "--source-commit", arguments.source_commit]:
        os.write(1, canonical.canonical_bytes({"status": "selection:invalid_arguments"}))
        return 2
    try:
        run = run_tracked_selection(arguments.source_commit)
    except LanguageMechanicsV2SelectionError as exc:
        os.write(1, canonical.canonical_bytes({"status": exc.code}))
        return 2
    os.write(1, canonical.canonical_bytes({
        "passed": run.passed, "result_sha256": run.result_sha256,
        "status": "selection_mechanics_passed" if run.passed else "selection_mechanics_failed",
        "tracked_selection_execution_count": 1,
    }))
    return 0 if run.passed else 1


if __name__ == "__main__":
    raise SystemExit(main())


__all__ = [
    "GATE_ORDER", "LanguageMechanicsV2SelectionError", "LanguageMechanicsV2TrackedSelectionRun",
    "PHASE16E_WRAPPER_IMPLEMENTATION_COMMIT", "TRACKED_SELECTION_AUTHORIZED",
    "compose_tracked_selection", "main", "run_tracked_selection", "validate_outer_result",
]
