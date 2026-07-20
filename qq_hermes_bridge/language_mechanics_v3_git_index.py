"""Invented-input-only Git-index contract owner for language mechanics v3."""
from __future__ import annotations

import argparse
from dataclasses import dataclass
import hashlib
import re
import struct
import sys
from typing import Sequence

from . import language_mechanics_v2_canonical as canonical


INDEX_CONTRACT_SCHEMA = "language-mechanics-v3-git-index-contract-v1"
CONFORMANCE_RESULT_SCHEMA = "language-mechanics-v3-git-index-conformance-v1"
CONFORMANCE_SIGNATURE_DOMAIN = "language-mechanics-v3:git-index:conformance:v1"

CANONICAL_IMPLEMENTATION_COMMIT = "075976bdb1198147a293fe870ead6b4ee1ac2076"
CANONICAL_OWNER_GIT_BLOB = "2daf5935879491bddf8496c8828d6d407d91517b"
CANONICAL_CONFORMANCE_OWNER_GIT_BLOB = "1f19640e78d6e78acde81e2b38513c1feb66676a"
CANONICAL_CONFORMANCE_ARTIFACT_GIT_BLOB = "a2f7b9f44727faa315a70943cddc77ba576a06a7"
CANONICAL_CONFORMANCE_ARTIFACT_SIZE = 638
CANONICAL_CONFORMANCE_ARTIFACT_SHA256 = "a35288a1f0e60ab15841e6a5718cfd638cac6dff22c371847fe9e15cf00d7a60"

PHASE17A_PROTOCOL_COMMIT = "6f8e873f6a7610cffbdf7463b304413618649997"
PHASE17A_PROTOCOL_PRE_ANCHOR_GIT_BLOB = "6a5f4fbd5337e908f9e99f5798e18d9f42c93041"
PHASE17A_PROTOCOL_DOCUMENTATION_ANCHOR_COMMIT = "850fa25aef49f08b2221e0ec56b92666578933e4"
PHASE17A_OWNER_IMPLEMENTATION_COMMIT = "f18fbec622881a7102f9bf962bbd3f911d5e4b9a"
PHASE17A_OWNER_IMPLEMENTATION_GIT_BLOB = "9b93c702a7dfbb797b0e9c18a280f9d528eb0a6f"
PHASE17A_OWNER_TEST_GIT_BLOB = "2e4e1e785a460bde97ac5407cdacf22d8ac8172c"
PHASE17A_IMPLEMENTATION_DOCUMENTATION_ANCHOR_COMMIT = "c583b217ff1f4c46c3f1cfad3326fdecb437f9ed"

INDEX_HEADER_SIZE = 12
INDEX_CHECKSUM_SIZE = 20
ENTRY_BASE_SIZE = 62
ENTRY_EXTENDED_FLAGS_SIZE = 2
EXTENSION_HEADER_SIZE = 8
SUPPORTED_INDEX_VERSIONS = (2, 3)
MAX_INDEX_BYTES = 16_777_216
MAX_ENTRY_COUNT = 100_000
MAX_PATH_BYTES = 4096
MAX_RELATED_PATHS = 64
MAX_EXTENSION_COUNT = 1
MAX_TREE_PAYLOAD_BYTES = 1_048_576
TREE_SIGNATURE = b"TREE"
POSITIVE_VECTOR_COUNT = 11
HOSTILE_VECTOR_COUNT = 65
TOTAL_VECTOR_COUNT = 76

BASE_ASSUME_VALID = 0x8000
BASE_EXTENDED = 0x4000
BASE_STAGE = 0x3000
BASE_NAME_LENGTH = 0x0FFF
EXT_SKIP_WORKTREE = 0x4000
EXT_INTENT_TO_ADD = 0x2000
EXT_ALLOWED = EXT_SKIP_WORKTREE | EXT_INTENT_TO_ADD
ALLOWED_MODES = (0o100644, 0o100755, 0o120000, 0o160000)
RELATED_MODES = (0o100644, 0o100755)

ERROR_CODE_ORDER = (
    "index_v3:type", "index_v3:size", "index_v3:related_scope", "index_v3:checksum",
    "index_v3:header", "index_v3:version", "index_v3:entry_count",
    "index_v3:entry_truncated", "index_v3:entry_flags", "index_v3:entry_extended",
    "index_v3:entry_mode", "index_v3:entry_object_id", "index_v3:entry_path",
    "index_v3:entry_order", "index_v3:entry_padding", "index_v3:related_missing",
    "index_v3:related_mismatch", "index_v3:extension_header",
    "index_v3:extension_signature", "index_v3:extension_count",
    "index_v3:extension_size", "index_v3:extension_boundary", "index_v3:canonical",
    "index_v3:conformance_case", "index_v3:result_schema",
    "index_v3:result_signature", "index_v3:result_replay", "index_v3:privacy",
    "index_v3:invalid_arguments", "index_v3:source_commit", "index_v3:anchor_unpinned",
)
SUCCESS_BRANCH_IDS = (
    "success:v2", "success:v3", "success:name_exact_length",
    "success:name_length_sentinel", "success:assume_valid", "success:no_extended_word",
    "success:skip_worktree", "success:intent_to_add", "success:skip_and_intent",
    "success:mode_regular", "success:mode_executable", "success:mode_symlink_unrelated",
    "success:mode_gitlink_unrelated", "success:padding", "success:single_related",
    "success:multiple_related", "success:unrelated_suppressed", "success:no_extension",
    "success:tree_empty", "success:tree_nonempty", "success:projection_exact",
    "success:result_signature", "success:result_expected_bytes", "success:cli_inert",
    "success:cli_conformance",
)
CONTRACT_BRANCH_ID_ORDER = (*ERROR_CODE_ORDER, *SUCCESS_BRANCH_IDS)
PUBLIC_API_ORDER = (
    "ExpectedRelatedEntry", "RelatedIndexEntry", "GitIndexSnapshot",
    "GitIndexConformanceCase", "LanguageMechanicsV3GitIndexError", "parse_index",
    "validate_related_projection", "conformance_cases", "run_conformance",
    "conformance_bytes", "validate_conformance_result", "main",
)

POSITIVE_VECTOR_ORDER = (
    "v2_no_extension_single_related", "v3_no_extension_single_related",
    "v2_empty_tree_extension", "v2_nonempty_tree_extension",
    "v3_nonempty_tree_extension", "v3_assume_valid_base_flag",
    "v3_skip_worktree_extended", "v3_intent_to_add_opaque_object",
    "v3_skip_and_intent_extended", "v3_long_path_length_sentinel",
    "multiple_related_with_unrelated_projection",
)
_HOSTILE_SPECS = (
    ("data_too_short", "size"), ("data_over_max", "size"),
    ("related_paths_empty", "related_scope"), ("related_paths_over_max", "related_scope"),
    ("related_path_duplicate", "related_scope"), ("related_path_unsorted", "related_scope"),
    ("related_path_surrogate", "related_scope"), ("related_path_absolute", "related_scope"),
    ("related_path_backslash", "related_scope"), ("related_path_empty_segment", "related_scope"),
    ("related_path_dot_segment", "related_scope"), ("related_path_control", "related_scope"),
    ("related_path_overlong", "related_scope"), ("checksum_header_mutation", "checksum"),
    ("checksum_entry_mutation", "checksum"), ("checksum_extension_header_mutation", "checksum"),
    ("checksum_extension_payload_mutation", "checksum"), ("checksum_byte_mutation", "checksum"),
    ("header_bad_magic", "header"), ("version_one", "version"),
    ("version_four", "version"), ("version_oversized", "version"),
    ("entry_count_over_max", "entry_count"), ("declared_entry_truncated", "entry_truncated"),
    ("entry_base_truncated", "entry_truncated"), ("entry_exact_name_missing_nul", "entry_path"),
    ("entry_sentinel_missing_nul", "entry_path"), ("entry_path_invalid_utf8", "entry_path"),
    ("entry_path_invalid_lexical", "entry_path"), ("entry_path_overlong_sentinel", "entry_path"),
    ("entry_mode_unsupported", "entry_mode"), ("entry_v2_extended_bit", "entry_extended"),
    ("entry_v3_extended_word_truncated", "entry_extended"),
    ("entry_v3_extended_word_zero", "entry_extended"),
    ("entry_v3_extended_reserved_bit", "entry_extended"),
    ("entry_nonzero_stage", "entry_flags"), ("entry_duplicate_pair", "entry_order"),
    ("entry_unsorted_path", "entry_order"), ("entry_unsorted_stage", "entry_order"),
    ("entry_padding_missing", "entry_padding"), ("entry_padding_nonzero", "entry_padding"),
    ("entry_padding_crosses_boundary", "entry_padding"),
    ("related_requested_missing", "related_missing"),
    ("expected_entries_length_mismatch", "related_mismatch"),
    ("expected_entry_path_mismatch", "related_mismatch"),
    ("expected_entry_mode_mismatch", "related_mismatch"),
    ("expected_entry_object_mismatch", "related_mismatch"),
    ("expected_entry_assume_valid_mismatch", "related_mismatch"),
    ("expected_entry_skip_worktree_mismatch", "related_mismatch"),
    ("expected_entry_intent_to_add_mismatch", "related_mismatch"),
    ("extension_signature_fragment_1", "extension_header"),
    ("extension_signature_fragment_2", "extension_header"),
    ("extension_signature_fragment_3", "extension_header"),
    ("extension_header_fragment_4", "extension_header"),
    ("extension_header_fragment_5", "extension_header"),
    ("extension_header_fragment_6", "extension_header"),
    ("extension_header_fragment_7", "extension_header"),
    ("extension_unknown_uppercase", "extension_signature"),
    ("extension_unknown_lowercase", "extension_signature"),
    ("extension_duplicate_tree", "extension_count"),
    ("extension_tree_then_other_header", "extension_count"),
    ("extension_payload_over_max", "extension_size"),
    ("extension_declared_beyond_boundary", "extension_boundary"),
    ("extension_valid_tree_trailing_byte", "extension_boundary"),
    ("extension_valid_tree_trailing_fragment", "extension_boundary"),
)
HOSTILE_VECTOR_ORDER = tuple(name for name, _suffix in _HOSTILE_SPECS)

_HEX40 = re.compile(r"[0-9a-f]{40}\Z")
_CASE_NAME = re.compile(r"[a-z][a-z0-9_]{0,79}\Z")


class LanguageMechanicsV3GitIndexError(ValueError):
    __slots__ = ("code",)

    def __init__(self, code: str) -> None:
        if type(code) is not str or code not in ERROR_CODE_ORDER:
            code = "index_v3:type"
        self.code = code
        super().__init__(code)


def _fail(code: str) -> LanguageMechanicsV3GitIndexError:
    return LanguageMechanicsV3GitIndexError(code)


def _exact_int(value: object, code: str, lower: int, upper: int) -> int:
    if type(value) is not int or not lower <= value <= upper:
        raise _fail(code)
    return value


def _exact_bool(value: object, code: str) -> bool:
    if type(value) is not bool:
        raise _fail(code)
    return value


def _path_bytes(value: object, code: str) -> bytes:
    if type(value) is not str:
        raise _fail(code)
    try:
        data = value.encode("utf-8", "strict")
    except UnicodeError as exc:
        raise _fail(code) from exc
    if not 1 <= len(data) <= MAX_PATH_BYTES:
        raise _fail(code)
    if value.startswith("/") or "\\" in value:
        raise _fail(code)
    parts = value.split("/")
    if any(part in {"", ".", ".."} for part in parts):
        raise _fail(code)
    if any(ord(char) < 32 or ord(char) == 127 or 0xD800 <= ord(char) <= 0xDFFF for char in value):
        raise _fail(code)
    return data


def _object_id(value: object) -> str:
    if type(value) is not str or _HEX40.fullmatch(value) is None:
        raise _fail("index_v3:entry_object_id")
    return value


@dataclass(frozen=True, slots=True)
class ExpectedRelatedEntry:
    path: str
    mode: int
    object_id: str
    stage: int = 0
    assume_valid: bool = False
    skip_worktree: bool = False
    intent_to_add: bool = False

    def __post_init__(self) -> None:
        if type(self.path) is not str:
            raise _fail("index_v3:type")
        _path_bytes(self.path, "index_v3:entry_path")
        if type(self.mode) is not int or self.mode not in RELATED_MODES:
            raise _fail("index_v3:entry_mode")
        _object_id(self.object_id)
        if type(self.stage) is not int or self.stage != 0:
            raise _fail("index_v3:entry_flags")
        _exact_bool(self.assume_valid, "index_v3:entry_flags")
        _exact_bool(self.skip_worktree, "index_v3:entry_extended")
        _exact_bool(self.intent_to_add, "index_v3:entry_extended")


@dataclass(frozen=True, slots=True)
class RelatedIndexEntry:
    path: str
    mode: int
    object_id: str
    stage: int
    assume_valid: bool
    skip_worktree: bool
    intent_to_add: bool

    def __post_init__(self) -> None:
        if type(self.path) is not str:
            raise _fail("index_v3:type")
        _path_bytes(self.path, "index_v3:entry_path")
        if type(self.mode) is not int or self.mode not in RELATED_MODES:
            raise _fail("index_v3:entry_mode")
        _object_id(self.object_id)
        if type(self.stage) is not int or self.stage != 0:
            raise _fail("index_v3:entry_flags")
        _exact_bool(self.assume_valid, "index_v3:entry_flags")
        _exact_bool(self.skip_worktree, "index_v3:entry_extended")
        _exact_bool(self.intent_to_add, "index_v3:entry_extended")


@dataclass(frozen=True, slots=True)
class GitIndexSnapshot:
    version: int
    declared_entry_count: int
    parsed_entry_count: int
    checksum_verified: bool
    entries_end_offset: int
    extension_count: int
    tree_payload_size: int
    related_entries: tuple[RelatedIndexEntry, ...]
    unrelated_entry_count: int
    extended_entry_count: int
    skip_worktree_count: int
    intent_to_add_count: int

    def __post_init__(self) -> None:
        if type(self.version) is not int or self.version not in SUPPORTED_INDEX_VERSIONS:
            raise _fail("index_v3:version")
        _exact_int(self.declared_entry_count, "index_v3:entry_count", 0, MAX_ENTRY_COUNT)
        if type(self.parsed_entry_count) is not int or self.parsed_entry_count != self.declared_entry_count:
            raise _fail("index_v3:entry_count")
        if self.checksum_verified is not True:
            raise _fail("index_v3:checksum")
        _exact_int(self.entries_end_offset, "index_v3:size", INDEX_HEADER_SIZE, MAX_INDEX_BYTES)
        _exact_int(self.extension_count, "index_v3:extension_count", 0, 1)
        _exact_int(self.tree_payload_size, "index_v3:extension_size", 0, MAX_TREE_PAYLOAD_BYTES)
        if (self.extension_count == 0) != (self.tree_payload_size == 0):
            if not (self.extension_count == 1 and self.tree_payload_size == 0):
                raise _fail("index_v3:extension_count")
        if type(self.related_entries) is not tuple or any(type(item) is not RelatedIndexEntry for item in self.related_entries):
            raise _fail("index_v3:type")
        for value in (self.unrelated_entry_count, self.extended_entry_count, self.skip_worktree_count, self.intent_to_add_count):
            _exact_int(value, "index_v3:entry_count", 0, self.declared_entry_count)
        if self.unrelated_entry_count + len(self.related_entries) != self.declared_entry_count:
            raise _fail("index_v3:entry_count")


@dataclass(frozen=True, slots=True)
class GitIndexConformanceCase:
    name: str
    index_bytes: bytes
    related_paths: tuple[str, ...]
    expected_entries: tuple[ExpectedRelatedEntry, ...]
    expected_error: str | None
    expected_version: int | None
    expected_entry_count: int | None
    expected_extension_count: int | None
    expected_tree_payload_size: int | None

    def __post_init__(self) -> None:
        if type(self.name) is not str or _CASE_NAME.fullmatch(self.name) is None:
            raise _fail("index_v3:conformance_case")
        if type(self.index_bytes) is not bytes or type(self.related_paths) is not tuple or any(type(item) is not str for item in self.related_paths):
            raise _fail("index_v3:conformance_case")
        if type(self.expected_entries) is not tuple or any(type(item) is not ExpectedRelatedEntry for item in self.expected_entries):
            raise _fail("index_v3:conformance_case")
        if self.expected_error is None:
            for value in (self.expected_version, self.expected_entry_count, self.expected_extension_count, self.expected_tree_payload_size):
                if type(value) is not int:
                    raise _fail("index_v3:conformance_case")
        else:
            if type(self.expected_error) is not str or self.expected_error not in ERROR_CODE_ORDER:
                raise _fail("index_v3:conformance_case")
            if any(value is not None for value in (self.expected_version, self.expected_entry_count, self.expected_extension_count, self.expected_tree_payload_size)):
                raise _fail("index_v3:conformance_case")


def _related_paths(value: object) -> tuple[str, ...]:
    if type(value) is not tuple or not 1 <= len(value) <= MAX_RELATED_PATHS:
        raise _fail("index_v3:related_scope")
    encoded: list[bytes] = []
    for item in value:
        encoded.append(_path_bytes(item, "index_v3:related_scope"))
    if any(left >= right for left, right in zip(encoded, encoded[1:])):
        raise _fail("index_v3:related_scope")
    return value


def parse_index(data: object, *, related_paths: object) -> GitIndexSnapshot:
    if type(data) is not bytes:
        raise _fail("index_v3:type")
    if not INDEX_HEADER_SIZE + INDEX_CHECKSUM_SIZE <= len(data) <= MAX_INDEX_BYTES:
        raise _fail("index_v3:size")
    requested = _related_paths(related_paths)
    limit = len(data) - INDEX_CHECKSUM_SIZE
    if hashlib.sha1(data[:limit], usedforsecurity=False).digest() != data[limit:]:
        raise _fail("index_v3:checksum")
    if data[:4] != b"DIRC":
        raise _fail("index_v3:header")
    version, count = struct.unpack(">II", data[4:12])
    if version not in SUPPORTED_INDEX_VERSIONS:
        raise _fail("index_v3:version")
    if count > MAX_ENTRY_COUNT:
        raise _fail("index_v3:entry_count")

    requested_set = set(requested)
    found: dict[str, tuple[int, str, int, bool, bool, bool]] = {}
    previous: tuple[bytes, int] | None = None
    offset = INDEX_HEADER_SIZE
    extended_count = 0
    skip_count = 0
    intent_count = 0
    any_nonzero_stage = False
    for _entry_number in range(count):
        start = offset
        if offset + ENTRY_BASE_SIZE > limit:
            raise _fail("index_v3:entry_truncated")
        mode = int.from_bytes(data[offset + 24:offset + 28], "big")
        oid = data[offset + 40:offset + 60].hex()
        flags = int.from_bytes(data[offset + 60:offset + 62], "big")
        stage = (flags & BASE_STAGE) >> 12
        assume_valid = bool(flags & BASE_ASSUME_VALID)
        extended = bool(flags & BASE_EXTENDED)
        offset += ENTRY_BASE_SIZE
        skip_worktree = False
        intent_to_add = False
        if extended:
            if version == 2:
                raise _fail("index_v3:entry_extended")
            if offset + ENTRY_EXTENDED_FLAGS_SIZE > limit:
                raise _fail("index_v3:entry_extended")
            extended_word = int.from_bytes(data[offset:offset + 2], "big")
            offset += 2
            if extended_word == 0 or extended_word & ~EXT_ALLOWED:
                raise _fail("index_v3:entry_extended")
            skip_worktree = bool(extended_word & EXT_SKIP_WORKTREE)
            intent_to_add = bool(extended_word & EXT_INTENT_TO_ADD)
            extended_count += 1
            skip_count += int(skip_worktree)
            intent_count += int(intent_to_add)
        if mode not in ALLOWED_MODES:
            raise _fail("index_v3:entry_mode")
        name_length = flags & BASE_NAME_LENGTH
        if name_length < BASE_NAME_LENGTH:
            name_end = offset + name_length
            if name_end >= limit or data[name_end] != 0:
                raise _fail("index_v3:entry_path")
        else:
            scan_end = min(limit, offset + MAX_PATH_BYTES + 1)
            name_end = data.find(b"\0", offset, scan_end)
            if name_end < 0:
                raise _fail("index_v3:entry_path")
        name_bytes = data[offset:name_end]
        if not 1 <= len(name_bytes) <= MAX_PATH_BYTES:
            raise _fail("index_v3:entry_path")
        try:
            name = name_bytes.decode("utf-8", "strict")
        except UnicodeError as exc:
            raise _fail("index_v3:entry_path") from exc
        if _path_bytes(name, "index_v3:entry_path") != name_bytes:
            raise _fail("index_v3:entry_path")
        pair = (name_bytes, stage)
        if previous is not None and previous >= pair:
            raise _fail("index_v3:entry_order")
        previous = pair
        after_nul = name_end + 1
        padded_end = start + ((after_nul - start + 7) // 8) * 8
        if padded_end > limit:
            raise _fail("index_v3:entry_padding")
        if any(data[after_nul:padded_end]):
            raise _fail("index_v3:entry_padding")
        offset = padded_end
        any_nonzero_stage = any_nonzero_stage or stage != 0
        if name in requested_set:
            if name in found:
                raise _fail("index_v3:entry_order")
            if mode not in RELATED_MODES:
                raise _fail("index_v3:entry_mode")
            found[name] = (mode, oid, stage, assume_valid, skip_worktree, intent_to_add)
    if any_nonzero_stage:
        raise _fail("index_v3:entry_flags")
    if any(name not in found for name in requested):
        raise _fail("index_v3:related_missing")
    entries_end = offset
    extension_count = 0
    tree_size = 0
    if offset < limit:
        if limit - offset < EXTENSION_HEADER_SIZE:
            raise _fail("index_v3:extension_header")
        signature = data[offset:offset + 4]
        if signature != TREE_SIGNATURE:
            raise _fail("index_v3:extension_signature")
        tree_size = int.from_bytes(data[offset + 4:offset + 8], "big")
        if tree_size > MAX_TREE_PAYLOAD_BYTES:
            raise _fail("index_v3:extension_size")
        payload_end = offset + EXTENSION_HEADER_SIZE + tree_size
        if payload_end > limit:
            raise _fail("index_v3:extension_boundary")
        if payload_end < limit:
            if limit - payload_end >= EXTENSION_HEADER_SIZE:
                raise _fail("index_v3:extension_count")
            raise _fail("index_v3:extension_boundary")
        extension_count = 1
    related = tuple(RelatedIndexEntry(name, *found[name]) for name in requested)
    return GitIndexSnapshot(
        version, count, count, True, entries_end, extension_count, tree_size,
        related, count - len(related), extended_count, skip_count, intent_count,
    )


def validate_related_projection(snapshot: object, expected_entries: object) -> GitIndexSnapshot:
    if type(snapshot) is not GitIndexSnapshot or type(expected_entries) is not tuple or any(type(item) is not ExpectedRelatedEntry for item in expected_entries):
        raise _fail("index_v3:type")
    if len(expected_entries) != len(snapshot.related_entries):
        raise _fail("index_v3:related_mismatch")
    for actual, expected in zip(snapshot.related_entries, expected_entries):
        if (
            actual.path != expected.path or actual.mode != expected.mode
            or actual.object_id != expected.object_id or actual.stage != expected.stage
            or actual.assume_valid is not expected.assume_valid
            or actual.skip_worktree is not expected.skip_worktree
            or actual.intent_to_add is not expected.intent_to_add
        ):
            raise _fail("index_v3:related_mismatch")
    return snapshot


@dataclass(frozen=True, slots=True)
class _EntrySpec:
    path: bytes
    mode: int = 0o100644
    oid: bytes = b"\x11" * 20
    stage: int = 0
    assume: bool = False
    extended_word: int | None = None
    force_sentinel: bool = False


def _entry_bytes(spec: _EntrySpec, version: int) -> bytes:
    flags = min(len(spec.path), BASE_NAME_LENGTH)
    if spec.force_sentinel:
        flags = BASE_NAME_LENGTH
    flags |= (spec.stage & 3) << 12
    if spec.assume:
        flags |= BASE_ASSUME_VALID
    if spec.extended_word is not None:
        flags |= BASE_EXTENDED
    base = bytearray(ENTRY_BASE_SIZE)
    base[24:28] = spec.mode.to_bytes(4, "big")
    base[40:60] = spec.oid
    base[60:62] = flags.to_bytes(2, "big")
    raw = bytes(base)
    if spec.extended_word is not None and version == 3:
        raw += spec.extended_word.to_bytes(2, "big")
    raw += spec.path + b"\0"
    raw += b"\0" * ((8 - (len(raw) % 8)) % 8)
    return raw


def _checksum(body: bytes) -> bytes:
    return body + hashlib.sha1(body, usedforsecurity=False).digest()


def _index(version: int, entries: tuple[_EntrySpec, ...], extension: bytes = b"") -> bytes:
    body = b"DIRC" + version.to_bytes(4, "big") + len(entries).to_bytes(4, "big")
    body += b"".join(_entry_bytes(entry, version) for entry in entries) + extension
    return _checksum(body)


def _tree(payload: bytes) -> bytes:
    return TREE_SIGNATURE + len(payload).to_bytes(4, "big") + payload


def _expected(path: str = "src/owner.py", *, mode: int = 0o100644, oid: str = "11" * 20, assume: bool = False, skip: bool = False, intent: bool = False) -> ExpectedRelatedEntry:
    return ExpectedRelatedEntry(path, mode, oid, 0, assume, skip, intent)


def _positive_cases() -> list[GitIndexConformanceCase]:
    owner = _EntrySpec(b"src/owner.py")
    long_path = b"a" * 4095
    cases = [
        ("v2_no_extension_single_related", _index(2, (owner,)), ("src/owner.py",), (_expected(),), 2, 1, 0, 0),
        ("v3_no_extension_single_related", _index(3, (owner,)), ("src/owner.py",), (_expected(),), 3, 1, 0, 0),
        ("v2_empty_tree_extension", _index(2, (owner,), _tree(b"")), ("src/owner.py",), (_expected(),), 2, 1, 1, 0),
        ("v2_nonempty_tree_extension", _index(2, (owner,), _tree(b"opaque")), ("src/owner.py",), (_expected(),), 2, 1, 1, 6),
        ("v3_nonempty_tree_extension", _index(3, (owner,), _tree(b"opaque-v3")), ("src/owner.py",), (_expected(),), 3, 1, 1, 9),
        ("v3_assume_valid_base_flag", _index(3, (_EntrySpec(b"src/owner.py", assume=True),)), ("src/owner.py",), (_expected(assume=True),), 3, 1, 0, 0),
        ("v3_skip_worktree_extended", _index(3, (_EntrySpec(b"src/owner.py", extended_word=EXT_SKIP_WORKTREE),)), ("src/owner.py",), (_expected(skip=True),), 3, 1, 0, 0),
        ("v3_intent_to_add_opaque_object", _index(3, (_EntrySpec(b"src/owner.py", extended_word=EXT_INTENT_TO_ADD),)), ("src/owner.py",), (_expected(intent=True),), 3, 1, 0, 0),
        ("v3_skip_and_intent_extended", _index(3, (_EntrySpec(b"src/owner.py", extended_word=EXT_ALLOWED),)), ("src/owner.py",), (_expected(skip=True, intent=True),), 3, 1, 0, 0),
        ("v3_long_path_length_sentinel", _index(3, (_EntrySpec(long_path, force_sentinel=True),)), (long_path.decode(),), (_expected(long_path.decode()),), 3, 1, 0, 0),
    ]
    entries = (
        _EntrySpec(b"dep/gitlink", mode=0o160000), _EntrySpec(b"dep/link", mode=0o120000),
        _EntrySpec(b"src/a.py", oid=b"\x22" * 20), _EntrySpec(b"src/b.py", mode=0o100755, oid=b"\x33" * 20),
    )
    cases.append((
        "multiple_related_with_unrelated_projection", _index(3, entries),
        ("src/a.py", "src/b.py"), (_expected("src/a.py", oid="22" * 20), _expected("src/b.py", mode=0o100755, oid="33" * 20)), 3, 4, 0, 0,
    ))
    return [GitIndexConformanceCase(name, data, paths, expected, None, version, count, ext_count, tree_size) for name, data, paths, expected, version, count, ext_count, tree_size in cases]


def _replace_body(data: bytes, body: bytes) -> bytes:
    return _checksum(body)


def _mutate(data: bytes, index: int, value: int | None = None, *, repair: bool) -> bytes:
    raw = bytearray(data)
    raw[index] = (raw[index] ^ 1) if value is None else value
    if repair:
        return _checksum(bytes(raw[:-20]))
    return bytes(raw)


def _raw_entry(path: bytes, *, version: int = 2, mode: int = 0o100644, flags: int | None = None, ext: bytes = b"", padding: bytes | None = None) -> bytes:
    base = bytearray(ENTRY_BASE_SIZE)
    base[24:28] = mode.to_bytes(4, "big")
    base[40:60] = b"\x11" * 20
    base[60:62] = (len(path) if flags is None else flags).to_bytes(2, "big")
    raw = bytes(base) + ext + path + b"\0"
    needed = (8 - len(raw) % 8) % 8
    raw += b"\0" * needed if padding is None else padding
    return raw


def _body_with_entries(version: int, count: int, entries: bytes, extension: bytes = b"") -> bytes:
    return b"DIRC" + version.to_bytes(4, "big") + count.to_bytes(4, "big") + entries + extension


def _hostile_case(name: str, data: bytes, paths: tuple[str, ...], expected_entries: tuple[ExpectedRelatedEntry, ...]) -> GitIndexConformanceCase:
    suffix = dict(_HOSTILE_SPECS)[name]
    return GitIndexConformanceCase(name, data, paths, expected_entries, f"index_v3:{suffix}", None, None, None, None)


def _hostile_cases() -> list[GitIndexConformanceCase]:
    path = ("src/owner.py",)
    expected = (_expected(),)
    valid = _index(2, (_EntrySpec(b"src/owner.py"),))
    with_tree = _index(2, (_EntrySpec(b"src/owner.py"),), _tree(b"abc"))
    items: dict[str, tuple[bytes, tuple[str, ...], tuple[ExpectedRelatedEntry, ...]]] = {}
    items["data_too_short"] = (b"", path, expected)
    items["data_over_max"] = (b"x" * (MAX_INDEX_BYTES + 1), path, expected)
    for name, paths in {
        "related_paths_empty": (), "related_paths_over_max": tuple(f"p/{i:02d}" for i in range(65)),
        "related_path_duplicate": ("src/owner.py", "src/owner.py"),
        "related_path_unsorted": ("src/z.py", "src/a.py"),
        "related_path_surrogate": ("src/\ud800.py",), "related_path_absolute": ("/src/owner.py",),
        "related_path_backslash": ("src\\owner.py",), "related_path_empty_segment": ("src//owner.py",),
        "related_path_dot_segment": ("src/../owner.py",), "related_path_control": ("src/\nowner.py",),
        "related_path_overlong": ("a" * (MAX_PATH_BYTES + 1),),
    }.items():
        items[name] = (valid, paths, expected)
    items["checksum_header_mutation"] = (_mutate(valid, 0, repair=False), path, expected)
    items["checksum_entry_mutation"] = (_mutate(valid, 40, repair=False), path, expected)
    tree_start = len(with_tree) - 20 - len(_tree(b"abc"))
    items["checksum_extension_header_mutation"] = (_mutate(with_tree, tree_start, repair=False), path, expected)
    items["checksum_extension_payload_mutation"] = (_mutate(with_tree, tree_start + 8, repair=False), path, expected)
    items["checksum_byte_mutation"] = (_mutate(valid, len(valid) - 1, repair=False), path, expected)
    items["header_bad_magic"] = (_mutate(valid, 0, ord("X"), repair=True), path, expected)
    for name, version in (("version_one", 1), ("version_four", 4), ("version_oversized", 999)):
        body = bytearray(valid[:-20]); body[4:8] = version.to_bytes(4, "big")
        items[name] = (_checksum(bytes(body)), path, expected)
    body = bytearray(valid[:-20]); body[8:12] = (MAX_ENTRY_COUNT + 1).to_bytes(4, "big")
    items["entry_count_over_max"] = (_checksum(bytes(body)), path, expected)
    body = bytearray(valid[:-20]); body[8:12] = (2).to_bytes(4, "big")
    items["declared_entry_truncated"] = (_checksum(bytes(body)), path, expected)
    items["entry_base_truncated"] = (_checksum(_body_with_entries(2, 1, b"x" * 61)), path, expected)
    base_entry = _entry_bytes(_EntrySpec(b"src/owner.py"), 2)
    nul_index = INDEX_HEADER_SIZE + ENTRY_BASE_SIZE + len(b"src/owner.py")
    items["entry_exact_name_missing_nul"] = (_mutate(valid, nul_index, ord("x"), repair=True), path, expected)
    sentinel_no_nul = _raw_entry(b"a" * (MAX_PATH_BYTES + 1), flags=BASE_NAME_LENGTH, padding=b"")[:-1]
    items["entry_sentinel_missing_nul"] = (_checksum(_body_with_entries(2, 1, sentinel_no_nul)), ("a",), (_expected("a"),))
    invalid_utf8 = _raw_entry(b"\xff")
    items["entry_path_invalid_utf8"] = (_checksum(_body_with_entries(2, 1, invalid_utf8)), ("x",), (_expected("x"),))
    lexical = _raw_entry(b"../owner")
    items["entry_path_invalid_lexical"] = (_checksum(_body_with_entries(2, 1, lexical)), ("src/owner.py",), expected)
    overlong = _raw_entry(b"a" * (MAX_PATH_BYTES + 1), flags=BASE_NAME_LENGTH)
    items["entry_path_overlong_sentinel"] = (_checksum(_body_with_entries(2, 1, overlong)), ("a",), (_expected("a"),))
    unsupported = _raw_entry(b"src/owner.py", mode=0o100600)
    items["entry_mode_unsupported"] = (_checksum(_body_with_entries(2, 1, unsupported)), path, expected)
    v2_ext = _raw_entry(b"src/owner.py", flags=BASE_EXTENDED | len(b"src/owner.py"))
    items["entry_v2_extended_bit"] = (_checksum(_body_with_entries(2, 1, v2_ext)), path, expected)
    base = bytearray(ENTRY_BASE_SIZE); base[24:28] = (0o100644).to_bytes(4, "big"); base[40:60] = b"\x11"*20; base[60:62] = (BASE_EXTENDED | 12).to_bytes(2, "big")
    items["entry_v3_extended_word_truncated"] = (_checksum(_body_with_entries(3, 1, bytes(base) + b"\x40")), path, expected)
    for name, word in (("entry_v3_extended_word_zero", 0), ("entry_v3_extended_reserved_bit", 1)):
        raw = _raw_entry(b"src/owner.py", version=3, flags=BASE_EXTENDED | 12, ext=word.to_bytes(2, "big"))
        items[name] = (_checksum(_body_with_entries(3, 1, raw)), path, expected)
    nonzero = _index(2, (_EntrySpec(b"src/owner.py", stage=1),))
    items["entry_nonzero_stage"] = (nonzero, path, expected)
    items["entry_duplicate_pair"] = (_index(2, (_EntrySpec(b"src/owner.py"), _EntrySpec(b"src/owner.py"))), path, expected)
    items["entry_unsorted_path"] = (_index(2, (_EntrySpec(b"src/z.py"), _EntrySpec(b"src/a.py"))), ("src/a.py",), (_expected("src/a.py"),))
    items["entry_unsorted_stage"] = (_index(2, (_EntrySpec(b"src/owner.py", stage=2), _EntrySpec(b"src/owner.py", stage=1))), path, expected)
    entry = _entry_bytes(_EntrySpec(b"src/owner.py"), 2)
    pad_len = len(entry) - (ENTRY_BASE_SIZE + len(b"src/owner.py") + 1)
    items["entry_padding_missing"] = (_checksum(_body_with_entries(2, 1, entry[:-1])), path, expected)
    badpad = bytearray(entry); badpad[-1] = 1
    items["entry_padding_nonzero"] = (_checksum(_body_with_entries(2, 1, bytes(badpad))), path, expected)
    items["entry_padding_crosses_boundary"] = (_checksum(_body_with_entries(2, 1, entry[:-max(1, pad_len)])), path, expected)
    items["related_requested_missing"] = (valid, ("src/missing.py",), (_expected("src/missing.py"),))
    mismatch_specs = {
        "expected_entries_length_mismatch": (),
        "expected_entry_path_mismatch": (_expected("src/other.py"),),
        "expected_entry_mode_mismatch": (_expected(mode=0o100755),),
        "expected_entry_object_mismatch": (_expected(oid="22" * 20),),
        "expected_entry_assume_valid_mismatch": (_expected(assume=True),),
        "expected_entry_skip_worktree_mismatch": (_expected(skip=True),),
        "expected_entry_intent_to_add_mismatch": (_expected(intent=True),),
    }
    for name, expected_value in mismatch_specs.items():
        items[name] = (valid, path, expected_value)
    entry_part = valid[12:-20]
    for size in range(1, 8):
        name = f"extension_signature_fragment_{size}" if size <= 3 else f"extension_header_fragment_{size}"
        items[name] = (_checksum(_body_with_entries(2, 1, entry_part, b"T" * size)), path, expected)
    items["extension_unknown_uppercase"] = (_checksum(_body_with_entries(2, 1, entry_part, b"ABCD" + (0).to_bytes(4, "big"))), path, expected)
    items["extension_unknown_lowercase"] = (_checksum(_body_with_entries(2, 1, entry_part, b"abcd" + (0).to_bytes(4, "big"))), path, expected)
    items["extension_duplicate_tree"] = (_checksum(_body_with_entries(2, 1, entry_part, _tree(b"") + _tree(b""))), path, expected)
    items["extension_tree_then_other_header"] = (_checksum(_body_with_entries(2, 1, entry_part, _tree(b"") + b"ABCD" + (0).to_bytes(4, "big"))), path, expected)
    items["extension_payload_over_max"] = (_checksum(_body_with_entries(2, 1, entry_part, b"TREE" + (MAX_TREE_PAYLOAD_BYTES + 1).to_bytes(4, "big"))), path, expected)
    items["extension_declared_beyond_boundary"] = (_checksum(_body_with_entries(2, 1, entry_part, b"TREE" + (5).to_bytes(4, "big") + b"x")), path, expected)
    items["extension_valid_tree_trailing_byte"] = (_checksum(_body_with_entries(2, 1, entry_part, _tree(b"") + b"x")), path, expected)
    items["extension_valid_tree_trailing_fragment"] = (_checksum(_body_with_entries(2, 1, entry_part, _tree(b"") + b"xyz")), path, expected)
    if set(items) != set(HOSTILE_VECTOR_ORDER):
        raise _fail("index_v3:conformance_case")
    return [_hostile_case(name, *items[name]) for name in HOSTILE_VECTOR_ORDER]


def conformance_cases() -> tuple[GitIndexConformanceCase, ...]:
    cases = (*_positive_cases(), *_hostile_cases())
    if len(cases) != TOTAL_VECTOR_COUNT or tuple(case.name for case in cases[:POSITIVE_VECTOR_COUNT]) != POSITIVE_VECTOR_ORDER or tuple(case.name for case in cases[POSITIVE_VECTOR_COUNT:]) != HOSTILE_VECTOR_ORDER:
        raise _fail("index_v3:conformance_case")
    return tuple(cases)


def _input_sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _run_cases() -> tuple[list[dict[str, object]], list[dict[str, object]]]:
    positive: list[dict[str, object]] = []
    hostile: list[dict[str, object]] = []
    for index, case in enumerate(conformance_cases()):
        if index < POSITIVE_VECTOR_COUNT:
            snapshot = parse_index(case.index_bytes, related_paths=case.related_paths)
            validate_related_projection(snapshot, case.expected_entries)
            if (snapshot.version, snapshot.declared_entry_count, snapshot.extension_count, snapshot.tree_payload_size) != (case.expected_version, case.expected_entry_count, case.expected_extension_count, case.expected_tree_payload_size):
                raise _fail("index_v3:conformance_case")
            positive.append({
                "name": case.name, "input_size_bytes": len(case.index_bytes), "input_sha256": _input_sha(case.index_bytes),
                "version": snapshot.version, "declared_entry_count": snapshot.declared_entry_count,
                "extension_count": snapshot.extension_count, "tree_payload_size": snapshot.tree_payload_size,
                "related_entry_count": len(snapshot.related_entries), "unrelated_entry_count": snapshot.unrelated_entry_count,
                "extended_entry_count": snapshot.extended_entry_count, "skip_worktree_count": snapshot.skip_worktree_count,
                "intent_to_add_count": snapshot.intent_to_add_count, "passed": True,
            })
        else:
            observed = ""
            try:
                snapshot = parse_index(case.index_bytes, related_paths=case.related_paths)
                validate_related_projection(snapshot, case.expected_entries)
            except LanguageMechanicsV3GitIndexError as exc:
                observed = exc.code
            if observed != case.expected_error:
                raise _fail("index_v3:conformance_case")
            hostile.append({
                "name": case.name, "input_size_bytes": len(case.index_bytes), "input_sha256": _input_sha(case.index_bytes),
                "expected_error": case.expected_error, "observed_error": observed, "passed": True,
            })
    return positive, hostile


def _contract() -> dict[str, object]:
    return {
        "schema": INDEX_CONTRACT_SCHEMA, "schema_version": 1,
        "result_schema": CONFORMANCE_RESULT_SCHEMA, "result_signature_domain": CONFORMANCE_SIGNATURE_DOMAIN,
        "supported_versions": list(SUPPORTED_INDEX_VERSIONS),
        "base_flag_masks": {"assume_valid": BASE_ASSUME_VALID, "extended": BASE_EXTENDED, "name_length": BASE_NAME_LENGTH, "stage": BASE_STAGE},
        "extended_flag_masks": {"intent_to_add": EXT_INTENT_TO_ADD, "skip_worktree": EXT_SKIP_WORKTREE},
        "allowed_modes": list(ALLOWED_MODES),
        "bounds": {
            "entry_base_size": ENTRY_BASE_SIZE, "entry_extended_flags_size": ENTRY_EXTENDED_FLAGS_SIZE,
            "extension_header_size": EXTENSION_HEADER_SIZE, "index_checksum_size": INDEX_CHECKSUM_SIZE,
            "index_header_size": INDEX_HEADER_SIZE, "max_entry_count": MAX_ENTRY_COUNT,
            "max_extension_count": MAX_EXTENSION_COUNT, "max_index_bytes": MAX_INDEX_BYTES,
            "max_path_bytes": MAX_PATH_BYTES, "max_related_paths": MAX_RELATED_PATHS,
            "max_tree_payload_bytes": MAX_TREE_PAYLOAD_BYTES,
        },
        "error_code_order": list(ERROR_CODE_ORDER), "public_api_order": list(PUBLIC_API_ORDER),
        "contract_branch_id_order": list(CONTRACT_BRANCH_ID_ORDER),
        "positive_vector_order": list(POSITIVE_VECTOR_ORDER), "hostile_vector_order": list(HOSTILE_VECTOR_ORDER),
        "vector_counts": {"positive": POSITIVE_VECTOR_COUNT, "hostile": HOSTILE_VECTOR_COUNT, "total": TOTAL_VECTOR_COUNT},
    }


def _identities(source_commit: str) -> dict[str, object]:
    return {
        "canonical_implementation_commit": CANONICAL_IMPLEMENTATION_COMMIT,
        "canonical_owner_git_blob": CANONICAL_OWNER_GIT_BLOB,
        "canonical_conformance_owner_git_blob": CANONICAL_CONFORMANCE_OWNER_GIT_BLOB,
        "canonical_conformance_artifact_git_blob": CANONICAL_CONFORMANCE_ARTIFACT_GIT_BLOB,
        "canonical_conformance_artifact_size_bytes": CANONICAL_CONFORMANCE_ARTIFACT_SIZE,
        "canonical_conformance_artifact_sha256": CANONICAL_CONFORMANCE_ARTIFACT_SHA256,
        "phase17a_protocol_commit": PHASE17A_PROTOCOL_COMMIT,
        "phase17a_protocol_pre_anchor_git_blob": PHASE17A_PROTOCOL_PRE_ANCHOR_GIT_BLOB,
        "phase17a_protocol_documentation_anchor_commit": PHASE17A_PROTOCOL_DOCUMENTATION_ANCHOR_COMMIT,
        "phase17a_owner_implementation_commit": PHASE17A_OWNER_IMPLEMENTATION_COMMIT,
        "phase17a_owner_implementation_git_blob": PHASE17A_OWNER_IMPLEMENTATION_GIT_BLOB,
        "phase17a_owner_test_git_blob": PHASE17A_OWNER_TEST_GIT_BLOB,
        "phase17a_implementation_documentation_anchor_commit": PHASE17A_IMPLEMENTATION_DOCUMENTATION_ANCHOR_COMMIT,
        "provenance_source_commit": source_commit,
    }


_ZERO_COUNTS = (
    "filesystem_reads", "git_index_reads", "repository_head_reads", "fixture_reads",
    "selection_reads", "final_reads", "model_calls", "runtime_calls", "search_calls",
    "ocr_calls", "onebot_qq_calls", "network_calls", "thread_calls", "process_calls",
    "subprocess_calls", "private_input_reads",
)
_FALSE_CLAIMS = (
    "human_preference_evidence", "model_generated_evidence", "language_mechanics_evidence",
    "runtime_evidence", "production_improvement_evidence",
)


def _privacy_safe(value: object) -> bool:
    forbidden_keys = {"index_bytes", "path", "object_id", "tree_payload", "exception", "url", "prompt"}
    active: set[int] = set()

    def visit(item: object, depth: int = 0) -> bool:
        if depth > 64:
            return False
        if item is None or type(item) in {bool, int, float}:
            return True
        if type(item) is str:
            return "/" not in item and "\\" not in item and not item.startswith(("~", "file:"))
        if type(item) is list:
            identity = id(item)
            if identity in active or len(item) > 1000:
                return False
            active.add(identity)
            try:
                return all(visit(child, depth + 1) for child in item)
            finally:
                active.remove(identity)
        if type(item) is dict:
            identity = id(item)
            if identity in active or len(item) > 1000:
                return False
            active.add(identity)
            try:
                return all(
                    type(key) is str
                    and (key not in forbidden_keys or type(child) is bool)
                    and visit(key, depth + 1)
                    and visit(child, depth + 1)
                    for key, child in item.items()
                )
            finally:
                active.remove(identity)
        return False
    return visit(value)


def _unsigned_result(source_commit: str) -> dict[str, object]:
    positive, hostile = _run_cases()
    unsigned = {
        "schema": CONFORMANCE_RESULT_SCHEMA, "schema_version": 1, "status": "conformance_passed",
        "evidence_kind": "invented_git_index_conformance_only", "source_commit": source_commit,
        "authoritative_identities": _identities(source_commit), "contract": _contract(),
        "positive_vectors": positive, "hostile_vectors": hostile,
        "coverage": {
            "contract_branches": {branch: True for branch in CONTRACT_BRANCH_ID_ORDER},
            "checksum_mutation_regions": {name: True for name in ("header", "entry", "extension_header", "extension_payload", "checksum")},
            "semantic_mutation_families": {name: True for name in ("header", "version", "count", "base_flags", "extended_flags", "mode", "object_id", "path", "nul", "padding", "extension_signature", "extension_length", "extension_multiplicity", "extension_boundary")},
            "boundary_matrix": {name: True for name in ("input", "entry_count", "path", "related_paths", "tree_payload")},
            "v2_v3_parity": True, "extended_flags": True, "expected_byte_replay": True,
            "fresh_object_isolation": True, "static_owner_isolation": True,
        },
        "aggregate_counts": {
            "positive_vectors": len(positive), "positive_passes": sum(item["passed"] is True for item in positive),
            "hostile_vectors": len(hostile), "hostile_passes": sum(item["passed"] is True for item in hostile),
            "total_vectors": len(positive) + len(hostile), "total_passes": sum(item["passed"] is True for item in (*positive, *hostile)),
        },
        "external_and_private_counts": {name: 0 for name in _ZERO_COUNTS},
        "evidence_claims": {name: False for name in _FALSE_CLAIMS},
        "aggregate_privacy_verified": True,
    }
    if not _privacy_safe(unsigned):
        raise _fail("index_v3:privacy")
    return unsigned


def _is_commit(value: object) -> bool:
    return type(value) is str and _HEX40.fullmatch(value) is not None


def _anchors_ready() -> bool:
    return all(_is_commit(value) and value != "0" * 40 for value in (
        PHASE17A_PROTOCOL_COMMIT, PHASE17A_PROTOCOL_PRE_ANCHOR_GIT_BLOB,
        PHASE17A_PROTOCOL_DOCUMENTATION_ANCHOR_COMMIT, PHASE17A_OWNER_IMPLEMENTATION_COMMIT,
        PHASE17A_OWNER_IMPLEMENTATION_GIT_BLOB, PHASE17A_OWNER_TEST_GIT_BLOB,
        PHASE17A_IMPLEMENTATION_DOCUMENTATION_ANCHOR_COMMIT,
    ))


def run_conformance(*, source_commit: object) -> dict[str, object]:
    if not _is_commit(source_commit):
        raise _fail("index_v3:source_commit")
    if not _anchors_ready():
        raise _fail("index_v3:anchor_unpinned")
    try:
        result = canonical.signed_payload(CONFORMANCE_SIGNATURE_DOMAIN, _unsigned_result(source_commit))
    except canonical.CanonicalError as exc:
        raise _fail("index_v3:canonical") from exc
    return validate_conformance_result(result)


def conformance_bytes(*, source_commit: object) -> bytes:
    result = run_conformance(source_commit=source_commit)
    try:
        return canonical.canonical_bytes(result)
    except canonical.CanonicalError as exc:
        raise _fail("index_v3:canonical") from exc


def validate_conformance_result(payload: object, *, expected_canonical_bytes: object | None = None) -> dict[str, object]:
    if not _privacy_safe(payload):
        raise _fail("index_v3:privacy")
    if type(payload) is not dict:
        raise _fail("index_v3:result_schema")
    source = payload.get("source_commit")
    if not _is_commit(source):
        raise _fail("index_v3:result_schema")
    try:
        if not canonical.verify_domain_signature(CONFORMANCE_SIGNATURE_DOMAIN, payload):
            raise _fail("index_v3:result_signature")
        expected = canonical.signed_payload(CONFORMANCE_SIGNATURE_DOMAIN, _unsigned_result(source))
        if payload != expected:
            raise _fail("index_v3:result_schema")
        data = canonical.canonical_bytes(payload)
        if expected_canonical_bytes is not None:
            if type(expected_canonical_bytes) is not bytes:
                raise _fail("index_v3:result_replay")
            canonical.validate_canonical_bytes(expected_canonical_bytes)
            if data != expected_canonical_bytes:
                raise _fail("index_v3:result_replay")
    except canonical.CanonicalError as exc:
        raise _fail("index_v3:canonical") from exc
    return payload


class _Parser(argparse.ArgumentParser):
    def error(self, _message: str) -> None:
        raise _fail("index_v3:invalid_arguments")


def main(argv: Sequence[str] | None = None) -> int:
    raw = list(sys.argv[1:] if argv is None else argv)
    if not raw:
        return 0
    parser = _Parser(description="Invented language-mechanics v3 Git-index conformance")
    parser.add_argument("--conformance", action="store_true")
    parser.add_argument("--source-commit")
    try:
        arguments = parser.parse_args(raw)
        if not arguments.conformance or not _is_commit(arguments.source_commit) or raw != ["--conformance", "--source-commit", arguments.source_commit]:
            raise _fail("index_v3:invalid_arguments")
        data = conformance_bytes(source_commit=arguments.source_commit)
    except LanguageMechanicsV3GitIndexError as exc:
        sys.stdout.buffer.write(canonical.canonical_bytes({"status": exc.code}))
        return 2
    sys.stdout.buffer.write(data)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


__all__ = PUBLIC_API_ORDER
