"""Receipt-first publisher for the frozen Phase-17F V4 fixture owner.

The fixed command remains disabled in this implementation version.  Focused
tests exercise the exact lifecycle only under a private invented temporary-root
authorization; the public CLI has no path or output override.
"""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
from typing import Sequence

from . import language_mechanics_v2_canonical as canonical
from . import language_mechanics_v3_git_index as git_index
from . import language_mechanics_v4_fixture as fixture


FIXTURE_SOURCE_FREEZE_COMMIT = "04c1ba05279816104f626438de072675e5c0d13a"
FIXTURE_SOURCE_FREEZE_GIT_BLOB = "66dfbb4ecb3dec5aebd6e856ffb8593577d358a6"

PUBLISHER_IMPLEMENTATION_COMMIT = "004edf11602c03b5ab6c44d117fc4235f7465ca1"
PUBLISHER_IMPLEMENTATION_OWNER_GIT_BLOB = "04c7bd41839056fd356a3c2627af8f44c9f133f1"
PUBLISHER_IMPLEMENTATION_TEST_GIT_BLOB = "d6e1ceadeeae8a6032ca930286fb197d0f4fb073"
PUBLISHER_IMPLEMENTATION_DOCUMENTATION_ANCHOR_COMMIT = "c245ef033c9faf94b5dbe61ac1ea94527007b03a"
FIXED_PUBLICATION_AUTHORIZED = False

RECEIPT_SCHEMA = "language-mechanics-v4-fixture-receipt-event-v1"
RESULT_SCHEMA = "language-mechanics-v4-fixture-result-v1"
FAILURE_SCHEMA = "language-mechanics-v4-fixture-failure-v1"
RECEIPT_DOMAIN = "language-mechanics-v4:fixture-receipt-event:v1"
RESULT_DOMAIN = "language-mechanics-v4:fixture-result:v1"
FAILURE_DOMAIN = "language-mechanics-v4:fixture-failure:v1"

EVENT_ORDER = (
    "attempt_started",
    "manifest_intent",
    "manifest_published",
    "development_intent",
    "development_published",
    "selection_intent",
    "selection_published",
    "final_intent",
    "final_published",
    "result_intent",
    "result_committed",
)
ERROR_CODE_ORDER = (
    "fixture_v4_publication:cli",
    "fixture_v4_publication:source",
    "fixture_v4_publication:index",
    "fixture_v4_publication:output",
    "fixture_v4_publication:receipt",
    "fixture_v4_publication:render",
    "fixture_v4_publication:write",
    "fixture_v4_publication:readback",
    "fixture_v4_publication:result",
    "fixture_v4_publication:failure",
)
_POST_RECEIPT_FAILURE_CODES = (
    "fixture_v4_publication:receipt",
    "fixture_v4_publication:render",
    "fixture_v4_publication:write",
    "fixture_v4_publication:readback",
    "fixture_v4_publication:result",
)

TARGET_RELATIVE_PATHS = {
    "manifest": "tests/fixtures/language_mechanics_v4_manifest.json",
    "development": "tests/fixtures/language_mechanics_v4_development.json",
    "selection": "tests/fixtures/language_mechanics_v4_selection.json",
    "final": "tests/fixtures/language_mechanics_v4_final.json",
    "receipt": "tests/fixtures/language_mechanics_v4_fixture_receipt.jsonl",
    "result": "tests/fixtures/language_mechanics_v4_fixture_result.json",
    "failure": "tests/fixtures/language_mechanics_v4_fixture_failure.json",
}
RELATED_SOURCE_PATHS = tuple(sorted((
    ".trellis/tasks/07-20-language-mechanics-v3/research/phase-17f-v4-fresh-language-mechanics-protocol.md",
    ".trellis/tasks/07-20-language-mechanics-v3/research/phase-17f1a-v4-authoring-schedule-protocol-correction.md",
    ".trellis/tasks/07-20-language-mechanics-v3/research/phase-17f4a-v4-source-freeze-placeholder-protocol-correction.md",
    ".trellis/tasks/07-20-language-mechanics-v3/research/phase-17f5-v4-fixture-source-freeze.md",
    ".trellis/tasks/07-20-language-mechanics-v3/research/phase-17f6-v4-fixture-publisher-implementation.md",
    ".trellis/tasks/07-20-language-mechanics-v3/research/phase-17f6a-v4-publisher-failure-injection-implementation-failure.md",
    ".trellis/tasks/07-20-language-mechanics-v3/research/phase-17f6b-v4-fixture-publisher-independent-check.md",
    ".trellis/tasks/07-20-language-mechanics-v3/research/phase-17f6b1-v4-publisher-source-freeze-verifier-check-failure.md",
    ".trellis/tasks/07-20-language-mechanics-v3/research/phase-17f6c-v4-fixture-publisher-implementation-anchor.md",
    ".trellis/tasks/07-20-language-mechanics-v3/research/phase-17f7-v4-fixture-publication-preflight.md",
    "qq_hermes_bridge/language_mechanics_v4_fixture.py",
    "qq_hermes_bridge/language_mechanics_v4_fixture_publication.py",
    "tests/test_language_mechanics_v4_fixture.py",
    "tests/test_language_mechanics_v4_fixture_publication.py",
)))

ZERO_COUNT_KEYS = (
    "predecessor_fixture_imports",
    "predecessor_fixture_paths",
    "predecessor_fixture_reads",
    "predecessor_selection_reads",
    "predecessor_final_reads",
    "model_calls",
    "runtime_calls",
    "search_calls",
    "ocr_calls",
    "onebot_qq_calls",
    "network_calls",
    "thread_calls",
    "private_input_reads",
)
FALSE_CLAIM_KEYS = (
    "language_mechanics_effect_claimed",
    "model_generation_claimed",
    "human_preference_claimed",
    "runtime_effect_claimed",
    "production_effect_claimed",
    "selection_authorized",
    "final_authorized",
)

_HEX40 = re.compile(r"[0-9a-f]{40}\Z")
_HEX64 = re.compile(r"[0-9a-f]{64}\Z")
_ARTIFACT_ROLES = ("manifest", "development", "selection", "final")
_EVENT_ROLES = {
    "attempt_started": None,
    "manifest_intent": "manifest",
    "manifest_published": "manifest",
    "development_intent": "development",
    "development_published": "development",
    "selection_intent": "selection",
    "selection_published": "selection",
    "final_intent": "final",
    "final_published": "final",
    "result_intent": "result",
    "result_committed": "result",
}
_NOFOLLOW = getattr(os, "O_NOFOLLOW", 0)
_INVENTED_TEST_AUTHORIZATION = object()
_FIXED_AUTHORIZATION = object()


class LanguageMechanicsV4FixturePublicationError(ValueError):
    """One content-free publisher error code."""

    __slots__ = ("code",)

    def __init__(self, code: str) -> None:
        if type(code) is not str or code not in ERROR_CODE_ORDER:
            code = "fixture_v4_publication:cli"
        self.code = code
        super().__init__(code)


def _fail(code: str) -> LanguageMechanicsV4FixturePublicationError:
    return LanguageMechanicsV4FixturePublicationError(code)


@dataclass(frozen=True, slots=True)
class _FaultPlan:
    stage: str
    role: str | None = None

    def __post_init__(self) -> None:
        if type(self.stage) is not str or self.stage not in {"render", "write", "readback", "result", "failure"}:
            raise _fail("fixture_v4_publication:cli")
        if self.role is not None and (type(self.role) is not str or self.role not in _ARTIFACT_ROLES):
            raise _fail("fixture_v4_publication:cli")


def _publisher_identity_state() -> str:
    values = (
        PUBLISHER_IMPLEMENTATION_COMMIT,
        PUBLISHER_IMPLEMENTATION_OWNER_GIT_BLOB,
        PUBLISHER_IMPLEMENTATION_TEST_GIT_BLOB,
        PUBLISHER_IMPLEMENTATION_DOCUMENTATION_ANCHOR_COMMIT,
    )
    if FIXED_PUBLICATION_AUTHORIZED is not False:
        raise _fail("fixture_v4_publication:source")
    if all(type(value) is str and value == "0" * 40 for value in values):
        return "publisher_implementation_pending"
    if all(type(value) is str and value != "0" * 40 and _HEX40.fullmatch(value) is not None for value in values):
        return "publisher_implementation_frozen"
    raise _fail("fixture_v4_publication:source")


def _source_commit(value: object) -> str:
    if type(value) is not str or _HEX40.fullmatch(value) is None:
        raise _fail("fixture_v4_publication:source")
    return value


def _require_frozen_fixture_owner() -> fixture.VerifiedUpstreamContract:
    try:
        upstream = fixture.verify_upstream_contract()
    except fixture.LanguageMechanicsV4FixtureError:
        raise _fail("fixture_v4_publication:source") from None
    expected = (
        "implementation_frozen",
        "82b09de1714e09f2658069889df4c052b79a8b9b",
        "7a71332b5a556e8c84c4659c14a88a37376d16c0",
        "ca05108b407846e258dacea583fad73c2452ef9d",
        "bf7c27a3d521172e65e5b1c39b37584040629249",
        False,
    )
    actual = (
        upstream.implementation_identity_state,
        upstream.fixture_implementation_commit,
        upstream.fixture_implementation_owner_blob,
        upstream.fixture_implementation_test_blob,
        upstream.fixture_implementation_anchor_commit,
        upstream.fixed_publication_authorized,
    )
    if actual != expected:
        raise _fail("fixture_v4_publication:source")
    if (
        FIXTURE_SOURCE_FREEZE_COMMIT != "04c1ba05279816104f626438de072675e5c0d13a"
        or FIXTURE_SOURCE_FREEZE_GIT_BLOB != "66dfbb4ecb3dec5aebd6e856ffb8593577d358a6"
    ):
        raise _fail("fixture_v4_publication:source")
    return upstream


def _git(root: Path, *arguments: str, text: bool = True) -> str | bytes:
    try:
        completed = subprocess.run(
            ("git", *arguments),
            cwd=root,
            check=True,
            capture_output=True,
            text=text,
            timeout=30,
        )
    except Exception:
        raise _fail("fixture_v4_publication:source") from None
    return completed.stdout


def _head_entries(root: Path, source_commit: str) -> tuple[git_index.ExpectedRelatedEntry, ...]:
    try:
        raw = _git(root, "ls-tree", "-z", source_commit, "--", *RELATED_SOURCE_PATHS, text=False)
    except LanguageMechanicsV4FixturePublicationError:
        raise _fail("fixture_v4_publication:index") from None
    if type(raw) is not bytes:
        raise _fail("fixture_v4_publication:index")
    records: dict[str, git_index.ExpectedRelatedEntry] = {}
    try:
        for item in raw.split(b"\0"):
            if not item:
                continue
            header, path_bytes = item.split(b"\t", 1)
            mode_bytes, object_type, object_id = header.split(b" ", 2)
            path = path_bytes.decode("utf-8", "strict")
            if object_type != b"blob" or path not in RELATED_SOURCE_PATHS:
                raise ValueError
            records[path] = git_index.ExpectedRelatedEntry(
                path=path,
                mode=int(mode_bytes, 8),
                object_id=object_id.decode("ascii", "strict"),
            )
    except (UnicodeError, ValueError, git_index.LanguageMechanicsV3GitIndexError):
        raise _fail("fixture_v4_publication:index") from None
    if set(records) != set(RELATED_SOURCE_PATHS):
        raise _fail("fixture_v4_publication:index")
    return tuple(records[path] for path in RELATED_SOURCE_PATHS)


def _verify_repository_source(root: Path, source_commit: str) -> None:
    if type(root) is not type(Path()) or not root.is_absolute():
        raise _fail("fixture_v4_publication:source")
    top = _git(root, "rev-parse", "--show-toplevel")
    head = _git(root, "rev-parse", "HEAD")
    if type(top) is not str or type(head) is not str:
        raise _fail("fixture_v4_publication:source")
    try:
        top_path = Path(top.strip()).resolve(strict=True)
    except OSError:
        raise _fail("fixture_v4_publication:source") from None
    if top_path != root or head.strip() != source_commit:
        raise _fail("fixture_v4_publication:source")
    try:
        subprocess.run(
            ("git", "merge-base", "--is-ancestor", FIXTURE_SOURCE_FREEZE_COMMIT, source_commit),
            cwd=root,
            check=True,
            capture_output=True,
            timeout=30,
        )
    except Exception:
        raise _fail("fixture_v4_publication:source") from None
    for ancestor in (PUBLISHER_IMPLEMENTATION_COMMIT, PUBLISHER_IMPLEMENTATION_DOCUMENTATION_ANCHOR_COMMIT):
        try:
            subprocess.run(
                ("git", "merge-base", "--is-ancestor", ancestor, source_commit),
                cwd=root,
                check=True,
                capture_output=True,
                timeout=30,
            )
        except Exception:
            raise _fail("fixture_v4_publication:source") from None
    preflight_last_change = _git(
        root,
        "log",
        "-1",
        "--format=%H",
        source_commit,
        "--",
        ".trellis/tasks/07-20-language-mechanics-v3/research/phase-17f7-v4-fixture-publication-preflight.md",
    )
    if type(preflight_last_change) is not str or preflight_last_change.strip() != source_commit:
        raise _fail("fixture_v4_publication:source")
    owner_entry = _git(root, "ls-tree", source_commit, "--", "qq_hermes_bridge/language_mechanics_v4_fixture.py")
    if type(owner_entry) is not str:
        raise _fail("fixture_v4_publication:source")
    fields = owner_entry.strip().split()
    if len(fields) < 3 or fields[1] != "blob" or fields[2] != FIXTURE_SOURCE_FREEZE_GIT_BLOB:
        raise _fail("fixture_v4_publication:source")
    historical_entries = (
        (
            "qq_hermes_bridge/language_mechanics_v4_fixture_publication.py",
            PUBLISHER_IMPLEMENTATION_OWNER_GIT_BLOB,
        ),
        (
            "tests/test_language_mechanics_v4_fixture_publication.py",
            PUBLISHER_IMPLEMENTATION_TEST_GIT_BLOB,
        ),
    )
    for path, expected_blob in historical_entries:
        entry = _git(root, "ls-tree", PUBLISHER_IMPLEMENTATION_COMMIT, "--", path)
        if type(entry) is not str:
            raise _fail("fixture_v4_publication:source")
        entry_fields = entry.strip().split()
        if len(entry_fields) < 3 or entry_fields[1] != "blob" or entry_fields[2] != expected_blob:
            raise _fail("fixture_v4_publication:source")
    current_test_entry = _git(root, "ls-tree", source_commit, "--", "tests/test_language_mechanics_v4_fixture_publication.py")
    if type(current_test_entry) is not str:
        raise _fail("fixture_v4_publication:source")
    current_test_fields = current_test_entry.strip().split()
    if (
        len(current_test_fields) < 3
        or current_test_fields[1] != "blob"
        or current_test_fields[2] != PUBLISHER_IMPLEMENTATION_TEST_GIT_BLOB
    ):
        raise _fail("fixture_v4_publication:source")
    try:
        implementation_source = _git(
            root,
            "cat-file",
            "blob",
            f"{PUBLISHER_IMPLEMENTATION_COMMIT}:qq_hermes_bridge/language_mechanics_v4_fixture_publication.py",
            text=False,
        )
        frozen_source = _git(
            root,
            "cat-file",
            "blob",
            f"{source_commit}:qq_hermes_bridge/language_mechanics_v4_fixture_publication.py",
            text=False,
        )
    except LanguageMechanicsV4FixturePublicationError:
        raise _fail("fixture_v4_publication:source") from None
    if type(implementation_source) is not bytes or type(frozen_source) is not bytes:
        raise _fail("fixture_v4_publication:source")
    expected_source = implementation_source
    frozen_values = {
        "PUBLISHER_IMPLEMENTATION_COMMIT": PUBLISHER_IMPLEMENTATION_COMMIT,
        "PUBLISHER_IMPLEMENTATION_OWNER_GIT_BLOB": PUBLISHER_IMPLEMENTATION_OWNER_GIT_BLOB,
        "PUBLISHER_IMPLEMENTATION_TEST_GIT_BLOB": PUBLISHER_IMPLEMENTATION_TEST_GIT_BLOB,
        "PUBLISHER_IMPLEMENTATION_DOCUMENTATION_ANCHOR_COMMIT": PUBLISHER_IMPLEMENTATION_DOCUMENTATION_ANCHOR_COMMIT,
    }
    for name, value in frozen_values.items():
        placeholder = name.encode("ascii") + b" = " + b'"0"' + b" * 40"
        replacement = name.encode("ascii") + b' = "' + value.encode("ascii") + b'"'
        if expected_source.count(placeholder) != 1:
            raise _fail("fixture_v4_publication:source")
        expected_source = expected_source.replace(placeholder, replacement, 1)
    if frozen_source != expected_source:
        raise _fail("fixture_v4_publication:source")
    git_dir_value = _git(root, "rev-parse", "--git-dir")
    if type(git_dir_value) is not str:
        raise _fail("fixture_v4_publication:index")
    git_dir = Path(git_dir_value.strip())
    if not git_dir.is_absolute():
        git_dir = root / git_dir
    try:
        subprocess.run(
            ("git", "diff", "--quiet", "--", *RELATED_SOURCE_PATHS),
            cwd=root,
            check=True,
            capture_output=True,
            timeout=30,
        )
        index_path = git_dir / "index"
        index_parent = index_path.parent.resolve(strict=True)
        parent_fd = os.open(index_parent, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | _NOFOLLOW)
        try:
            index_bytes = _read_regular_at(
                parent_fd,
                index_path.name,
                "fixture_v4_publication:index",
                maximum=16_000_000,
                required_mode=None,
            )
        finally:
            _close_fd(parent_fd, "fixture_v4_publication:index")
        snapshot = git_index.parse_index(index_bytes, related_paths=RELATED_SOURCE_PATHS)
        git_index.validate_related_projection(snapshot, _head_entries(root, source_commit))
    except Exception:
        raise _fail("fixture_v4_publication:index") from None


def _target_names() -> dict[str, str]:
    parents: set[tuple[str, ...]] = set()
    names: dict[str, str] = {}
    for role, relative in TARGET_RELATIVE_PATHS.items():
        path = Path(relative)
        if path.is_absolute() or not path.parts or any(part in {"", ".", ".."} for part in path.parts):
            raise _fail("fixture_v4_publication:output")
        parents.add(path.parts[:-1])
        names[role] = path.name
    if len(parents) != 1 or len(set(names.values())) != len(names):
        raise _fail("fixture_v4_publication:output")
    return names


def _open_target_directory(root: Path) -> int:
    if type(root) is not type(Path()) or not root.is_absolute():
        raise _fail("fixture_v4_publication:output")
    parent_parts = next(iter({Path(relative).parts[:-1] for relative in TARGET_RELATIVE_PATHS.values()}), ())
    if not parent_parts:
        raise _fail("fixture_v4_publication:output")
    flags = os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | _NOFOLLOW
    current_fd = -1
    try:
        current_fd = os.open(root, flags)
        for part in parent_parts:
            next_fd = os.open(part, flags, dir_fd=current_fd)
            _close_fd(current_fd, "fixture_v4_publication:output")
            current_fd = next_fd
        metadata = os.fstat(current_fd)
        if not stat.S_ISDIR(metadata.st_mode):
            raise OSError
        return current_fd
    except OSError:
        if current_fd >= 0:
            try:
                os.close(current_fd)
            except OSError:
                pass
        raise _fail("fixture_v4_publication:output") from None


def _target_absent(parent_fd: int, name: str, code: str) -> bool:
    try:
        os.stat(name, dir_fd=parent_fd, follow_symlinks=False)
    except FileNotFoundError:
        return True
    except OSError:
        raise _fail(code) from None
    return False


def _preflight_outputs(parent_fd: int, names: dict[str, str]) -> None:
    for name in names.values():
        if not _target_absent(parent_fd, name, "fixture_v4_publication:output"):
            raise _fail("fixture_v4_publication:output")


def _identity(data: bytes) -> dict[str, object]:
    if type(data) is not bytes:
        raise _fail("fixture_v4_publication:render")
    return {
        "bytes": len(data),
        "sha256": hashlib.sha256(data).hexdigest(),
        "git_blob": hashlib.sha1(
            b"blob " + str(len(data)).encode("ascii") + b"\0" + data,
            usedforsecurity=False,
        ).hexdigest(),
    }


def _write_all(fd: int, data: bytes, code: str) -> None:
    offset = 0
    try:
        while offset < len(data):
            written = os.write(fd, data[offset:])
            if written <= 0:
                raise OSError
            offset += written
    except OSError:
        raise _fail(code) from None


def _close_fd(fd: int, code: str) -> None:
    try:
        os.close(fd)
    except OSError:
        raise _fail(code) from None


def _check_fd(fd: int, code: str) -> None:
    try:
        metadata = os.fstat(fd)
    except OSError:
        raise _fail(code) from None
    if not stat.S_ISREG(metadata.st_mode) or metadata.st_nlink != 1 or stat.S_IMODE(metadata.st_mode) != 0o644:
        raise _fail(code)


def _fsync_parent(parent_fd: int, code: str) -> None:
    try:
        metadata = os.fstat(parent_fd)
        if not stat.S_ISDIR(metadata.st_mode):
            raise OSError
        os.fsync(parent_fd)
    except OSError:
        raise _fail(code) from None


def _read_regular_at(
    parent_fd: int,
    name: str,
    code: str,
    *,
    maximum: int = 32_000_000,
    expected_inode: tuple[int, int] | None = None,
    required_mode: int | None = 0o644,
) -> bytes:
    try:
        fd = os.open(name, os.O_RDONLY | _NOFOLLOW, dir_fd=parent_fd)
        try:
            metadata = os.fstat(fd)
            if (
                not stat.S_ISREG(metadata.st_mode)
                or metadata.st_nlink != 1
                or (required_mode is not None and stat.S_IMODE(metadata.st_mode) != required_mode)
                or metadata.st_size < 1
                or metadata.st_size > maximum
            ):
                raise _fail(code)
            if expected_inode is not None and (metadata.st_dev, metadata.st_ino) != expected_inode:
                raise _fail(code)
            chunks: list[bytes] = []
            remaining = metadata.st_size
            while remaining:
                chunk = os.read(fd, min(131072, remaining))
                if not chunk:
                    raise _fail(code)
                chunks.append(chunk)
                remaining -= len(chunk)
            if os.read(fd, 1):
                raise _fail(code)
        finally:
            _close_fd(fd, code)
    except (OSError, LanguageMechanicsV4FixturePublicationError):
        raise _fail(code) from None
    return b"".join(chunks)


def _create_bytes_at(
    parent_fd: int,
    name: str,
    data: bytes,
    *,
    write_code: str,
    readback_code: str,
) -> None:
    if type(data) is not bytes or not data:
        raise _fail(write_code)
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | _NOFOLLOW
    try:
        fd = os.open(name, flags, 0o644, dir_fd=parent_fd)
    except OSError:
        raise _fail(write_code) from None
    inode: tuple[int, int] | None = None
    try:
        try:
            os.fchmod(fd, 0o644)
            _check_fd(fd, write_code)
            _write_all(fd, data, write_code)
            os.fsync(fd)
            _check_fd(fd, write_code)
            metadata = os.fstat(fd)
            if metadata.st_size != len(data):
                raise OSError
            inode = (metadata.st_dev, metadata.st_ino)
        except (OSError, LanguageMechanicsV4FixturePublicationError):
            raise _fail(write_code) from None
    finally:
        _close_fd(fd, write_code)
    _fsync_parent(parent_fd, write_code)
    if inode is None or _read_regular_at(parent_fd, name, readback_code, expected_inode=inode) != data:
        raise _fail(readback_code)


def _receipt_event(
    *,
    sequence: int,
    event: str,
    source_commit: str,
    previous_line_sha256: str,
    role: str | None,
    artifact_identity: dict[str, object] | None,
) -> dict[str, object]:
    payload = {
        "schema": RECEIPT_SCHEMA,
        "schema_version": 1,
        "sequence": sequence,
        "event": event,
        "source_commit": source_commit,
        "fixture_source_freeze_commit": FIXTURE_SOURCE_FREEZE_COMMIT,
        "fixture_source_freeze_git_blob": FIXTURE_SOURCE_FREEZE_GIT_BLOB,
        "publisher_implementation_state": _publisher_identity_state(),
        "previous_line_sha256": previous_line_sha256,
        "role": role,
        "artifact_identity": artifact_identity,
        "zero_counts": {key: 0 for key in ZERO_COUNT_KEYS},
        "false_claims": {key: False for key in FALSE_CLAIM_KEYS},
    }
    try:
        return canonical.signed_payload(RECEIPT_DOMAIN, payload)
    except canonical.CanonicalError:
        raise _fail("fixture_v4_publication:receipt") from None


def _validate_identity(value: object) -> dict[str, object]:
    if type(value) is not dict or set(value) != {"bytes", "sha256", "git_blob"}:
        raise _fail("fixture_v4_publication:receipt")
    if type(value["bytes"]) is not int or value["bytes"] < 1:
        raise _fail("fixture_v4_publication:receipt")
    if type(value["sha256"]) is not str or _HEX64.fullmatch(value["sha256"]) is None:
        raise _fail("fixture_v4_publication:receipt")
    if type(value["git_blob"]) is not str or _HEX40.fullmatch(value["git_blob"]) is None:
        raise _fail("fixture_v4_publication:receipt")
    return value


def validate_receipt_bytes(data: object, *, expected_source_commit: object) -> tuple[dict[str, object], ...]:
    source_commit = _source_commit(expected_source_commit)
    if type(data) is not bytes or not data or not data.endswith(b"\n"):
        raise _fail("fixture_v4_publication:receipt")
    lines = data.splitlines(keepends=True)
    if not 1 <= len(lines) <= len(EVENT_ORDER) or b"" in lines:
        raise _fail("fixture_v4_publication:receipt")
    events: list[dict[str, object]] = []
    intent_identities: dict[str, dict[str, object]] = {}
    previous_digest = "0" * 64
    for sequence, line in enumerate(lines):
        try:
            value = canonical.validate_canonical_bytes(line)
        except canonical.CanonicalError:
            raise _fail("fixture_v4_publication:receipt") from None
        if type(value) is not dict or not canonical.verify_domain_signature(RECEIPT_DOMAIN, value):
            raise _fail("fixture_v4_publication:receipt")
        if set(value) != {
            "schema",
            "schema_version",
            "sequence",
            "event",
            "source_commit",
            "fixture_source_freeze_commit",
            "fixture_source_freeze_git_blob",
            "publisher_implementation_state",
            "previous_line_sha256",
            "role",
            "artifact_identity",
            "zero_counts",
            "false_claims",
            canonical.SIGNATURE_FIELD,
        }:
            raise _fail("fixture_v4_publication:receipt")
        if value.get("schema") != RECEIPT_SCHEMA or value.get("schema_version") != 1:
            raise _fail("fixture_v4_publication:receipt")
        event = EVENT_ORDER[sequence]
        if (
            value.get("sequence") != sequence
            or value.get("event") != event
            or value.get("source_commit") != source_commit
            or value.get("previous_line_sha256") != previous_digest
            or value.get("role") != _EVENT_ROLES[event]
            or value.get("fixture_source_freeze_commit") != FIXTURE_SOURCE_FREEZE_COMMIT
            or value.get("fixture_source_freeze_git_blob") != FIXTURE_SOURCE_FREEZE_GIT_BLOB
            or value.get("publisher_implementation_state") != _publisher_identity_state()
        ):
            raise _fail("fixture_v4_publication:receipt")
        identity = value.get("artifact_identity")
        if event in {
            "manifest_intent",
            "manifest_published",
            "development_intent",
            "development_published",
            "selection_intent",
            "selection_published",
            "final_intent",
            "final_published",
            "result_committed",
        }:
            validated_identity = _validate_identity(identity)
            if event.endswith("_intent"):
                if type(value["role"]) is str:
                    intent_identities[value["role"]] = dict(validated_identity)
            elif event.endswith("_published"):
                if type(value["role"]) is not str or intent_identities.get(value["role"]) != validated_identity:
                    raise _fail("fixture_v4_publication:receipt")
        elif identity is not None:
            raise _fail("fixture_v4_publication:receipt")
        if value.get("zero_counts") != {key: 0 for key in ZERO_COUNT_KEYS}:
            raise _fail("fixture_v4_publication:receipt")
        if value.get("false_claims") != {key: False for key in FALSE_CLAIM_KEYS}:
            raise _fail("fixture_v4_publication:receipt")
        events.append(value)
        previous_digest = hashlib.sha256(line).hexdigest()
    return tuple(events)


class _ReceiptWriter:
    __slots__ = ("_fd", "_parent_fd", "_name", "_source_commit", "_bytes", "_closed", "_inode")

    def __init__(self, parent_fd: int, name: str, source_commit: str) -> None:
        fd: int | None = None
        try:
            fd = os.open(name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | _NOFOLLOW, 0o644, dir_fd=parent_fd)
            os.fchmod(fd, 0o644)
            _check_fd(fd, "fixture_v4_publication:receipt")
            metadata = os.fstat(fd)
        except (OSError, LanguageMechanicsV4FixturePublicationError):
            if fd is not None:
                try:
                    os.close(fd)
                except OSError:
                    pass
            raise _fail("fixture_v4_publication:receipt") from None
        self._fd = fd
        self._parent_fd = parent_fd
        self._name = name
        self._source_commit = source_commit
        self._bytes = b""
        self._closed = False
        self._inode = (metadata.st_dev, metadata.st_ino)

    @property
    def data(self) -> bytes:
        return self._bytes

    def append(self, event: str, role: str | None, artifact_identity: dict[str, object] | None) -> None:
        if self._closed or event != EVENT_ORDER[len(self._bytes.splitlines())]:
            raise _fail("fixture_v4_publication:receipt")
        previous = hashlib.sha256(self._bytes.splitlines(keepends=True)[-1]).hexdigest() if self._bytes else "0" * 64
        record = _receipt_event(
            sequence=len(self._bytes.splitlines()),
            event=event,
            source_commit=self._source_commit,
            previous_line_sha256=previous,
            role=role,
            artifact_identity=artifact_identity,
        )
        try:
            line = canonical.canonical_bytes(record)
        except canonical.CanonicalError:
            raise _fail("fixture_v4_publication:receipt") from None
        _write_all(self._fd, line, "fixture_v4_publication:receipt")
        try:
            os.fsync(self._fd)
        except OSError:
            raise _fail("fixture_v4_publication:receipt") from None
        self._bytes += line
        if len(self._bytes.splitlines()) == 1:
            _fsync_parent(self._parent_fd, "fixture_v4_publication:receipt")
        if _read_regular_at(
            self._parent_fd,
            self._name,
            "fixture_v4_publication:receipt",
            maximum=2_000_000,
            expected_inode=self._inode,
        ) != self._bytes:
            raise _fail("fixture_v4_publication:receipt")
        validate_receipt_bytes(self._bytes, expected_source_commit=self._source_commit)

    def close(self) -> None:
        if not self._closed:
            try:
                _close_fd(self._fd, "fixture_v4_publication:receipt")
            finally:
                self._closed = True
            _fsync_parent(self._parent_fd, "fixture_v4_publication:receipt")


def _result_bytes(
    *,
    source_commit: str,
    artifact_identities: dict[str, dict[str, object]],
    receipt_prefix: bytes,
) -> bytes:
    payload = {
        "schema": RESULT_SCHEMA,
        "schema_version": 1,
        "status": "fixture_publication_passed",
        "source_commit": source_commit,
        "fixture_source_freeze_commit": FIXTURE_SOURCE_FREEZE_COMMIT,
        "fixture_source_freeze_git_blob": FIXTURE_SOURCE_FREEZE_GIT_BLOB,
        "publisher_implementation_commit": PUBLISHER_IMPLEMENTATION_COMMIT,
        "publisher_implementation_owner_blob": PUBLISHER_IMPLEMENTATION_OWNER_GIT_BLOB,
        "publisher_implementation_test_blob": PUBLISHER_IMPLEMENTATION_TEST_GIT_BLOB,
        "publisher_implementation_anchor_commit": PUBLISHER_IMPLEMENTATION_DOCUMENTATION_ANCHOR_COMMIT,
        "artifact_order": list(_ARTIFACT_ROLES),
        "artifact_identities": artifact_identities,
        "receipt_prefix": {
            "events": len(receipt_prefix.splitlines()),
            "bytes": len(receipt_prefix),
            "sha256": hashlib.sha256(receipt_prefix).hexdigest(),
        },
        "zero_counts": {key: 0 for key in ZERO_COUNT_KEYS},
        "false_claims": {key: False for key in FALSE_CLAIM_KEYS},
    }
    try:
        return canonical.canonical_bytes(canonical.signed_payload(RESULT_DOMAIN, payload))
    except canonical.CanonicalError:
        raise _fail("fixture_v4_publication:result") from None


def validate_result_bytes(
    data: object,
    *,
    expected_source_commit: object,
    receipt_bytes: object,
    artifact_bytes: object,
) -> dict[str, object]:
    source_commit = _source_commit(expected_source_commit)
    if type(data) is not bytes:
        raise _fail("fixture_v4_publication:result")
    if type(receipt_bytes) is not bytes:
        raise _fail("fixture_v4_publication:result")
    try:
        receipt_events = validate_receipt_bytes(receipt_bytes, expected_source_commit=source_commit)
    except LanguageMechanicsV4FixturePublicationError:
        raise _fail("fixture_v4_publication:result") from None
    if len(receipt_events) not in {10, 11} or receipt_events[9]["event"] != "result_intent":
        raise _fail("fixture_v4_publication:result")
    receipt_prefix = b"".join(receipt_bytes.splitlines(keepends=True)[:10])
    if type(artifact_bytes) is not dict or set(artifact_bytes) != set(_ARTIFACT_ROLES):
        raise _fail("fixture_v4_publication:result")
    expected_identities: dict[str, dict[str, object]] = {}
    for role in _ARTIFACT_ROLES:
        if type(artifact_bytes[role]) is not bytes:
            raise _fail("fixture_v4_publication:result")
        expected_identities[role] = _identity(artifact_bytes[role])
    try:
        value = canonical.validate_canonical_bytes(data)
    except canonical.CanonicalError:
        raise _fail("fixture_v4_publication:result") from None
    if type(value) is not dict or not canonical.verify_domain_signature(RESULT_DOMAIN, value):
        raise _fail("fixture_v4_publication:result")
    if set(value) != {
        "schema",
        "schema_version",
        "status",
        "source_commit",
        "fixture_source_freeze_commit",
        "fixture_source_freeze_git_blob",
        "publisher_implementation_commit",
        "publisher_implementation_owner_blob",
        "publisher_implementation_test_blob",
        "publisher_implementation_anchor_commit",
        "artifact_order",
        "artifact_identities",
        "receipt_prefix",
        "zero_counts",
        "false_claims",
        canonical.SIGNATURE_FIELD,
    }:
        raise _fail("fixture_v4_publication:result")
    if (
        value.get("schema") != RESULT_SCHEMA
        or value.get("schema_version") != 1
        or value.get("status") != "fixture_publication_passed"
        or value.get("source_commit") != source_commit
        or value.get("fixture_source_freeze_commit") != FIXTURE_SOURCE_FREEZE_COMMIT
        or value.get("fixture_source_freeze_git_blob") != FIXTURE_SOURCE_FREEZE_GIT_BLOB
        or value.get("publisher_implementation_commit") != PUBLISHER_IMPLEMENTATION_COMMIT
        or value.get("publisher_implementation_owner_blob") != PUBLISHER_IMPLEMENTATION_OWNER_GIT_BLOB
        or value.get("publisher_implementation_test_blob") != PUBLISHER_IMPLEMENTATION_TEST_GIT_BLOB
        or value.get("publisher_implementation_anchor_commit") != PUBLISHER_IMPLEMENTATION_DOCUMENTATION_ANCHOR_COMMIT
        or value.get("artifact_order") != list(_ARTIFACT_ROLES)
    ):
        raise _fail("fixture_v4_publication:result")
    identities = value.get("artifact_identities")
    if type(identities) is not dict or set(identities) != set(_ARTIFACT_ROLES):
        raise _fail("fixture_v4_publication:result")
    try:
        for role in _ARTIFACT_ROLES:
            _validate_identity(identities[role])
    except LanguageMechanicsV4FixturePublicationError:
        raise _fail("fixture_v4_publication:result") from None
    if identities != expected_identities:
        raise _fail("fixture_v4_publication:result")
    for role_index, role in enumerate(_ARTIFACT_ROLES):
        intent_index = 1 + (role_index * 2)
        if receipt_events[intent_index]["artifact_identity"] != expected_identities[role]:
            raise _fail("fixture_v4_publication:result")
    prefix = value.get("receipt_prefix")
    if type(prefix) is not dict or set(prefix) != {"events", "bytes", "sha256"}:
        raise _fail("fixture_v4_publication:result")
    if prefix != {
        "events": 10,
        "bytes": len(receipt_prefix),
        "sha256": hashlib.sha256(receipt_prefix).hexdigest(),
    }:
        raise _fail("fixture_v4_publication:result")
    if len(receipt_events) == 11 and receipt_events[10]["artifact_identity"] != _identity(data):
        raise _fail("fixture_v4_publication:result")
    if value.get("zero_counts") != {key: 0 for key in ZERO_COUNT_KEYS}:
        raise _fail("fixture_v4_publication:result")
    if value.get("false_claims") != {key: False for key in FALSE_CLAIM_KEYS}:
        raise _fail("fixture_v4_publication:result")
    return value


def _failure_bytes(*, source_commit: str, stage: str, receipt_data: bytes) -> bytes:
    if stage not in _POST_RECEIPT_FAILURE_CODES:
        raise _fail("fixture_v4_publication:failure")
    payload = {
        "schema": FAILURE_SCHEMA,
        "schema_version": 1,
        "status": "fixture_publication_failed",
        "source_commit": source_commit,
        "stage": stage,
        "receipt_prefix": {
            "events": len(receipt_data.splitlines()),
            "bytes": len(receipt_data),
            "sha256": hashlib.sha256(receipt_data).hexdigest(),
        },
        "zero_counts": {key: 0 for key in ZERO_COUNT_KEYS},
        "false_claims": {key: False for key in FALSE_CLAIM_KEYS},
    }
    try:
        return canonical.canonical_bytes(canonical.signed_payload(FAILURE_DOMAIN, payload))
    except canonical.CanonicalError:
        raise _fail("fixture_v4_publication:failure") from None


def validate_failure_bytes(
    data: object,
    *,
    expected_source_commit: object,
    receipt_bytes: object,
) -> dict[str, object]:
    source_commit = _source_commit(expected_source_commit)
    if type(data) is not bytes:
        raise _fail("fixture_v4_publication:failure")
    if type(receipt_bytes) is not bytes:
        raise _fail("fixture_v4_publication:failure")
    try:
        receipt_events = validate_receipt_bytes(receipt_bytes, expected_source_commit=source_commit)
    except LanguageMechanicsV4FixturePublicationError:
        raise _fail("fixture_v4_publication:failure") from None
    if not 1 <= len(receipt_events) <= 10:
        raise _fail("fixture_v4_publication:failure")
    try:
        value = canonical.validate_canonical_bytes(data)
    except canonical.CanonicalError:
        raise _fail("fixture_v4_publication:failure") from None
    if type(value) is not dict or not canonical.verify_domain_signature(FAILURE_DOMAIN, value):
        raise _fail("fixture_v4_publication:failure")
    if set(value) != {
        "schema",
        "schema_version",
        "status",
        "source_commit",
        "stage",
        "receipt_prefix",
        "zero_counts",
        "false_claims",
        canonical.SIGNATURE_FIELD,
    }:
        raise _fail("fixture_v4_publication:failure")
    if (
        value.get("schema") != FAILURE_SCHEMA
        or value.get("schema_version") != 1
        or value.get("status") != "fixture_publication_failed"
        or value.get("source_commit") != source_commit
        or value.get("stage") not in _POST_RECEIPT_FAILURE_CODES
    ):
        raise _fail("fixture_v4_publication:failure")
    prefix = value.get("receipt_prefix")
    if type(prefix) is not dict or set(prefix) != {"events", "bytes", "sha256"}:
        raise _fail("fixture_v4_publication:failure")
    if prefix != {
        "events": len(receipt_events),
        "bytes": len(receipt_bytes),
        "sha256": hashlib.sha256(receipt_bytes).hexdigest(),
    }:
        raise _fail("fixture_v4_publication:failure")
    if value.get("zero_counts") != {key: 0 for key in ZERO_COUNT_KEYS}:
        raise _fail("fixture_v4_publication:failure")
    if value.get("false_claims") != {key: False for key in FALSE_CLAIM_KEYS}:
        raise _fail("fixture_v4_publication:failure")
    return value


def _record_failure(
    parent_fd: int,
    names: dict[str, str],
    source_commit: str,
    receipt_data: bytes,
    stage: str,
    fault: _FaultPlan | None,
) -> None:
    if (
        not _target_absent(parent_fd, names["result"], "fixture_v4_publication:failure")
        or not _target_absent(parent_fd, names["failure"], "fixture_v4_publication:failure")
    ):
        raise _fail("fixture_v4_publication:failure")
    if fault is not None and fault.stage == "failure":
        raise _fail("fixture_v4_publication:failure")
    data = _failure_bytes(source_commit=source_commit, stage=stage, receipt_data=receipt_data)
    _create_bytes_at(
        parent_fd,
        names["failure"],
        data,
        write_code="fixture_v4_publication:failure",
        readback_code="fixture_v4_publication:failure",
    )
    validate_failure_bytes(data, expected_source_commit=source_commit, receipt_bytes=receipt_data)


def _publish_to_root(
    root: Path,
    source_commit: object,
    *,
    authorization: object,
    fault: _FaultPlan | None = None,
) -> dict[str, object]:
    source = _source_commit(source_commit)
    _require_frozen_fixture_owner()
    state = _publisher_identity_state()
    if authorization is _FIXED_AUTHORIZATION:
        if state != "publisher_implementation_frozen":
            raise _fail("fixture_v4_publication:source")
        _verify_repository_source(root, source)
    elif authorization is _INVENTED_TEST_AUTHORIZATION:
        if state not in {"publisher_implementation_pending", "publisher_implementation_frozen"} or source != "1" * 40:
            raise _fail("fixture_v4_publication:source")
    else:
        raise _fail("fixture_v4_publication:source")
    names = _target_names()
    parent_fd = _open_target_directory(root)
    receipt: _ReceiptWriter | None = None
    stage = "fixture_v4_publication:receipt"
    try:
        _preflight_outputs(parent_fd, names)
        receipt = _ReceiptWriter(parent_fd, names["receipt"], source)
        receipt.append("attempt_started", None, None)
        stage = "fixture_v4_publication:render"
        if fault is not None and fault.stage in {"render", "failure"}:
            raise _fail("fixture_v4_publication:render")
        try:
            artifacts = fixture.render_artifacts(upstream=fixture.verify_upstream_contract())
            fixture.validate_artifact_bundle(artifacts)
        except Exception:
            raise _fail("fixture_v4_publication:render") from None
        if type(artifacts) is not dict or set(artifacts) != set(_ARTIFACT_ROLES):
            raise _fail("fixture_v4_publication:render")
        identities = {role: _identity(artifacts[role]) for role in _ARTIFACT_ROLES}

        for role in _ARTIFACT_ROLES:
            receipt.append(f"{role}_intent", role, identities[role])
            stage = "fixture_v4_publication:write"
            if fault is not None and fault.stage == "write" and fault.role == role:
                raise _fail("fixture_v4_publication:write")
            _create_bytes_at(
                parent_fd,
                names[role],
                artifacts[role],
                write_code="fixture_v4_publication:write",
                readback_code="fixture_v4_publication:readback",
            )
            if fault is not None and fault.stage == "readback" and fault.role == role:
                raise _fail("fixture_v4_publication:readback")
            stage = "fixture_v4_publication:receipt"
            receipt.append(f"{role}_published", role, identities[role])

        receipt.append("result_intent", "result", None)
        stage = "fixture_v4_publication:result"
        if fault is not None and fault.stage == "result":
            raise _fail("fixture_v4_publication:result")
        result_data = _result_bytes(
            source_commit=source,
            artifact_identities=identities,
            receipt_prefix=receipt.data,
        )
        _create_bytes_at(
            parent_fd,
            names["result"],
            result_data,
            write_code="fixture_v4_publication:result",
            readback_code="fixture_v4_publication:result",
        )
        validate_result_bytes(
            result_data,
            expected_source_commit=source,
            receipt_bytes=receipt.data,
            artifact_bytes=artifacts,
        )
        stage = "fixture_v4_publication:receipt"
        receipt.append("result_committed", "result", _identity(result_data))
        final_receipt = receipt.data
        validate_receipt_bytes(final_receipt, expected_source_commit=source)
        validate_result_bytes(
            result_data,
            expected_source_commit=source,
            receipt_bytes=final_receipt,
            artifact_bytes=artifacts,
        )
        return {
            "status": "fixture_publication_passed",
            "source_commit": source,
            "artifact_identities": identities,
            "result_identity": _identity(result_data),
            "receipt_identity": _identity(final_receipt),
            "receipt_events": list(EVENT_ORDER),
            "zero_counts": {key: 0 for key in ZERO_COUNT_KEYS},
            "false_claims": {key: False for key in FALSE_CLAIM_KEYS},
        }
    except LanguageMechanicsV4FixturePublicationError as exc:
        if receipt is not None and receipt.data:
            if _target_absent(parent_fd, names["result"], "fixture_v4_publication:failure"):
                _record_failure(parent_fd, names, source, receipt.data, exc.code, fault)
        raise
    except Exception:
        failure = _fail(stage)
        if receipt is not None and receipt.data:
            if _target_absent(parent_fd, names["result"], "fixture_v4_publication:failure"):
                _record_failure(parent_fd, names, source, receipt.data, failure.code, fault)
        raise failure from None
    finally:
        try:
            if receipt is not None:
                receipt.close()
        finally:
            _close_fd(parent_fd, "fixture_v4_publication:receipt")


def _publish_invented(root: Path, *, fault: _FaultPlan | None = None) -> dict[str, object]:
    """Exercise one temporary invented transaction; never used by the CLI."""

    return _publish_to_root(
        root,
        "1" * 40,
        authorization=_INVENTED_TEST_AUTHORIZATION,
        fault=fault,
    )


def _run_fixed_publication(source_commit: str) -> dict[str, object]:
    root = Path(__file__).resolve().parents[1]
    return _publish_to_root(root, source_commit, authorization=_FIXED_AUTHORIZATION)


def _emit_status(code: str) -> None:
    try:
        sys.stdout.buffer.write(canonical.canonical_bytes({"status": code}))
    except canonical.CanonicalError:
        return


def main(argv: Sequence[str] | None = None) -> int:
    raw = list(sys.argv[1:] if argv is None else argv)
    if any(type(item) is not str for item in raw):
        _emit_status("fixture_v4_publication:cli")
        return 2
    if not raw:
        return 0
    if raw in (["-h"], ["--help"]):
        sys.stdout.write("usage: language_mechanics_v4_fixture_publication --publish --source-commit <commit>\n")
        return 0
    if (
        len(raw) != 3
        or raw[0] != "--publish"
        or raw[1] != "--source-commit"
        or _HEX40.fullmatch(raw[2]) is None
    ):
        _emit_status("fixture_v4_publication:cli")
        return 2
    try:
        result = _run_fixed_publication(raw[2])
    except LanguageMechanicsV4FixturePublicationError as exc:
        _emit_status(exc.code)
        return 2
    _emit_status(str(result["status"]))
    return 0


__all__ = (
    "LanguageMechanicsV4FixturePublicationError",
    "validate_receipt_bytes",
    "validate_result_bytes",
    "validate_failure_bytes",
    "main",
)


if __name__ == "__main__":
    raise SystemExit(main())
