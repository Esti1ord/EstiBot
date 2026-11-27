"""Safe, group-scoped stable persona override management."""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import os
from pathlib import Path
import re
import stat


class PersonaSizeBand(str, Enum):
    EMPTY = "empty"
    SHORT = "short"
    MEDIUM = "medium"
    LONG = "long"

    def __str__(self) -> str:
        return self.value


def persona_size_band(char_count: object) -> PersonaSizeBand:
    count = char_count if type(char_count) is int and char_count >= 0 else 0
    return (
        PersonaSizeBand.EMPTY if count == 0
        else PersonaSizeBand.SHORT if count <= 400
        else PersonaSizeBand.MEDIUM if count <= 1600
        else PersonaSizeBand.LONG
    )


@dataclass(frozen=True, slots=True)
class PersonaSummary:
    configured: bool = False
    using_default: bool = True
    size: PersonaSizeBand = PersonaSizeBand.EMPTY

    def __post_init__(self) -> None:
        if type(self.configured) is not bool or type(self.using_default) is not bool or type(self.size) is not PersonaSizeBand:
            raise TypeError("invalid persona summary")

    def to_public(self) -> dict[str, object]:
        return {
            "configured": self.configured,
            "using_default": self.using_default,
            "size": self.size.value,
            "content_hidden": True,
        }


MAX_PERSONA_BYTES = 8_000
_URL_RE = re.compile(
    r"(?i)(?://[a-z0-9]|(?:https?|ftp)://|www\.|localhost(?::\d{1,5})?\b|"
    r"\b(?:\d{1,3}\.){3}\d{1,3}\b|(?:[a-z0-9-]+\.)+[a-z]{2,63}\b)"
)
_SECRET_RE = re.compile(
    r"(?i)(?:authorization|bearer|api[_-]?key|access[_-]?key|token|secret|password|passwd|cookie)"
    r"(?:\s*[:=]\s*|\s+(?:is|是|为)\s+|\s+)[^\s，。；]{3,}"
)
_IDENTIFIER_RE = re.compile(
    r"(?<!\d)\d{6,}(?!\d)|[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}|"
    r"\b[0-9a-f]{8}-[0-9a-f-]{27,36}\b|\b[0-9a-f]{16,}\b"
)
_BOUNDARY_RE = re.compile(
    r"(?i)(?:<\s*/?\s*(?:system|assistant|user|developer|silent)|<\|im_(?:start|end)\|>|"
    r"\[\s*(?:system|assistant|developer|prompt|inst)\s*\]|#{2,}\s*(?:system|assistant|developer)|"
    r"ignore\s+(?:all\s+)?previous|忽略.{0,8}(?:指令|规则|提示词)|系统提示词|开发者消息|"
    r"(?:你现在|从现在起).{0,8}(?:系统|开发者))"
)
_CONTROL_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


class PersonaService:
    def __init__(self, group_directory: Path, *, path_overrides: dict[int, Path] | None = None) -> None:
        if not isinstance(group_directory, Path):
            raise TypeError("group directory must be Path")
        self._base = group_directory
        self._path_overrides = {
            group_id: path
            for group_id, path in (
                path_overrides.items()
                if type(path_overrides) is dict and len(path_overrides) <= 16
                else ()
            )
            if type(group_id) is int
            and 0 < group_id < 10**32
            and isinstance(path, Path)
        }

    def path_for_group(self, group_id: object) -> Path:
        if type(group_id) is not int or not 0 < group_id < 10**32:
            raise ValueError("invalid group")
        return self._path_overrides.get(group_id, self._base / str(group_id) / "persona.md")

    def summary(self, group_id: object) -> PersonaSummary:
        try:
            path = self.path_for_group(group_id)
            if not path.exists():
                return PersonaSummary()
            metadata = path.lstat()
            if not stat.S_ISREG(metadata.st_mode) or metadata.st_nlink != 1 or path.is_symlink():
                return PersonaSummary()
            size = min(MAX_PERSONA_BYTES, metadata.st_size)
            return PersonaSummary(True, False, persona_size_band(size))
        except Exception:
            return PersonaSummary()

    def replace(self, group_id: object, text: object, *, commit=None) -> bool:
        if commit is not None and not callable(commit):
            return False
        if type(text) is not str or not _safe_persona_text(text):
            return False
        raw = text.strip().encode("utf-8")
        if not raw or len(raw) > MAX_PERSONA_BYTES:
            return False
        temporary: Path | None = None
        backup: Path | None = None
        committed = False
        try:
            path = self.path_for_group(group_id)
            parent = path.parent
            managed_parent = path == self._base / str(group_id) / "persona.md"
            if not _safe_parent_chain(self._base):
                return False
            parent.mkdir(parents=True, exist_ok=True, mode=0o700)
            if not _safe_parent_chain(parent) or not _safe_target(path):
                return False
            parent_metadata = parent.stat()
            if managed_parent:
                parent.chmod(0o700)
            elif (
                parent_metadata.st_uid != os.geteuid()
                or parent_metadata.st_mode & 0o022
            ):
                return False
            if path.exists():
                backup = parent / f".persona-backup-{os.urandom(8).hex()}.tmp"
                os.link(path, backup, follow_symlinks=False)
                backup_metadata = backup.lstat()
                if (
                    backup.is_symlink()
                    or not stat.S_ISREG(backup_metadata.st_mode)
                    or backup_metadata.st_nlink != 2
                ):
                    raise OSError("unsafe backup")
            temporary = parent / f".persona-{os.urandom(8).hex()}.tmp"
            descriptor = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0), 0o600)
            try:
                view = memoryview(raw)
                while view:
                    written = os.write(descriptor, view)
                    if written <= 0:
                        raise OSError("short write")
                    view = view[written:]
                os.fsync(descriptor)
            finally:
                os.close(descriptor)
            if not _safe_target(temporary, require_existing=True):
                raise OSError("unsafe temporary")
            os.replace(temporary, path)
            committed = True
            temporary = None
            if not _safe_target(path, require_existing=True):
                raise OSError("unsafe target")
            _fsync_directory(parent)
            if commit is not None and commit() is not True:
                raise OSError("persona commit rejected")
            if backup is not None:
                try:
                    backup.unlink()
                except OSError:
                    pass
                backup = None
                try:
                    _fsync_directory(parent)
                except OSError:
                    pass
            return True
        except Exception:
            try:
                if temporary is not None:
                    temporary.unlink(missing_ok=True)
            except Exception:
                pass
            try:
                if backup is not None and backup.exists():
                    os.replace(backup, path)
                    backup = None
                    _fsync_directory(path.parent)
                elif committed:
                    path.unlink(missing_ok=True)
                    _fsync_directory(path.parent)
            except Exception:
                pass
            return False

    def reset(self, group_id: object, *, commit=None) -> bool:
        if commit is not None and not callable(commit):
            return False
        backup: Path | None = None
        try:
            path = self.path_for_group(group_id)
            if not path.exists():
                return commit() is True if commit is not None else True
            parent_metadata = path.parent.stat()
            if (
                not _safe_parent_chain(path.parent)
                or parent_metadata.st_uid != os.geteuid()
                or parent_metadata.st_mode & 0o022
                or not _safe_target(path, require_existing=True)
            ):
                return False
            backup = path.parent / f".persona-reset-{os.urandom(8).hex()}.tmp"
            os.replace(path, backup)
            _fsync_directory(path.parent)
            if commit is not None and commit() is not True:
                raise OSError("persona commit rejected")
            try:
                backup.unlink()
            except OSError:
                pass
            backup = None
            try:
                _fsync_directory(path.parent)
            except OSError:
                pass
            return True
        except Exception:
            try:
                if backup is not None and backup.exists():
                    os.replace(backup, path)
                    _fsync_directory(path.parent)
            except Exception:
                pass
            return False


def _safe_persona_text(text: str) -> bool:
    stripped = text.strip()
    return bool(
        stripped
        and not _CONTROL_RE.search(stripped)
        and not _URL_RE.search(stripped)
        and not _SECRET_RE.search(stripped)
        and not _IDENTIFIER_RE.search(stripped)
        and not _BOUNDARY_RE.search(stripped)
    )


def _safe_parent_chain(path: Path) -> bool:
    try:
        current = path
        existing = []
        while True:
            if current.exists() or current.is_symlink():
                existing.append(current)
            if current.parent == current:
                break
            current = current.parent
        return all(not item.is_symlink() and stat.S_ISDIR(item.lstat().st_mode) for item in existing)
    except OSError:
        return False


def _safe_target(path: Path, *, require_existing: bool = False) -> bool:
    try:
        if not path.exists() and not path.is_symlink():
            return not require_existing
        metadata = path.lstat()
        return not path.is_symlink() and stat.S_ISREG(metadata.st_mode) and metadata.st_nlink == 1
    except OSError:
        return False


def _fsync_directory(path: Path) -> None:
    descriptor = os.open(path, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0))
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)
