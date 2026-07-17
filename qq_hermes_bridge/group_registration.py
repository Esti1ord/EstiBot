"""Safe, atomic registration of group-scoped bridge configuration."""
from __future__ import annotations

from dataclasses import dataclass
import os
from pathlib import Path
import re
import stat
import tempfile


MAX_GROUP_ID = 10**32
MAX_REGISTRY_BYTES = 1_000_000
_REGISTRY_LINE_RE = re.compile(r"^[0-9]+$")


class GroupRegistrationError(Exception):
    """Fixed, content-free registration failure."""


@dataclass(frozen=True)
class GroupRegistrationResult:
    persistent: bool
    created_file_count: int


def validate_group_id(value: object) -> int:
    if type(value) is not int or not 0 < value < MAX_GROUP_ID:
        raise ValueError("invalid group")
    return value


def _persona_text(group_id: int) -> str:
    return (
        f"# 群 {group_id} 提示词\n\n"
        "- 按当前群聊上下文自然接话。\n"
        "- 人设只作弱约束，优先理解最近消息、回复链和群友语气。\n"
    )


def _people_text(group_id: int) -> str:
    return (
        f"# 群 {group_id} 群友资料\n\n"
        "按需补充群友资料；这是弱提示，不是事实裁判。建议格式：\n\n"
        "## QQ号或主要昵称\n"
        "- 昵称：常用昵称、别名\n"
        "- 标签：关键词、梗、关系\n"
        "- 经历/背景：只写用户允许记录且对聊天理解有帮助的信息\n"
        "- 备注：可选\n"
    )


def _knowledge_text(group_id: int) -> str:
    return (
        f"# 群 {group_id} 知识库\n\n"
        "记录本群稳定知识、常用链接和可信来源。\n"
        "普通闲聊不会直接读取这里；涉及实时或不确定事实时不要把这里当成搜索结果。\n"
    )


def _path_parts(path: Path) -> tuple[Path, ...]:
    absolute = path.absolute()
    current = Path(absolute.anchor)
    parts: list[Path] = [current]
    for item in absolute.parts[1:]:
        current = current / item
        parts.append(current)
    return tuple(parts)


def _require_safe_existing_chain(path: Path, *, final_directory: bool) -> None:
    for index, candidate in enumerate(_path_parts(path)):
        try:
            metadata = candidate.lstat()
        except FileNotFoundError:
            continue
        if stat.S_ISLNK(metadata.st_mode):
            raise GroupRegistrationError("unsafe path")
        is_final = index == len(_path_parts(path)) - 1
        if (not is_final or final_directory) and not stat.S_ISDIR(metadata.st_mode):
            raise GroupRegistrationError("unsafe path")


def _require_safe_regular_file(path: Path, *, allow_missing: bool) -> os.stat_result | None:
    try:
        metadata = path.lstat()
    except FileNotFoundError:
        if allow_missing:
            return None
        raise GroupRegistrationError("missing file") from None
    if stat.S_ISLNK(metadata.st_mode) or not stat.S_ISREG(metadata.st_mode) or metadata.st_nlink != 1:
        raise GroupRegistrationError("unsafe file")
    return metadata


def _file_fingerprint(metadata: os.stat_result) -> tuple[int, int, int, int, int]:
    return (
        metadata.st_dev,
        metadata.st_ino,
        metadata.st_size,
        metadata.st_mtime_ns,
        metadata.st_ctime_ns,
    )


def _mkdir_checked(path: Path, created_directories: list[Path]) -> None:
    missing: list[Path] = []
    current = path.absolute()
    while not current.exists():
        missing.append(current)
        parent = current.parent
        if parent == current:
            break
        current = parent
    _require_safe_existing_chain(current, final_directory=True)
    for directory in reversed(missing):
        try:
            directory.mkdir(mode=0o700)
            created_directories.append(directory)
        except FileExistsError:
            pass
        _require_safe_existing_chain(directory, final_directory=True)


def _create_default(path: Path, text: str) -> bool:
    existing = _require_safe_regular_file(path, allow_missing=True)
    if existing is not None:
        return False
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    fd = os.open(path, flags, 0o600)
    created = os.fstat(fd)
    complete = False
    try:
        try:
            raw = text.encode("utf-8")
            view = memoryview(raw)
            while view:
                written = os.write(fd, view)
                if written <= 0:
                    raise OSError("short write")
                view = view[written:]
            os.fsync(fd)
        finally:
            os.close(fd)
        current = _require_safe_regular_file(path, allow_missing=False)
        if current is None or (current.st_dev, current.st_ino) != (created.st_dev, created.st_ino):
            raise GroupRegistrationError("default changed")
        complete = True
        return True
    finally:
        if not complete:
            try:
                current = path.lstat()
                if (current.st_dev, current.st_ino) == (created.st_dev, created.st_ino):
                    path.unlink()
            except OSError:
                pass


def _read_registry(path: Path) -> tuple[str, set[int], os.stat_result | None]:
    metadata = _require_safe_regular_file(path, allow_missing=True)
    if metadata is None:
        return "", set(), None
    if metadata.st_size > MAX_REGISTRY_BYTES:
        raise GroupRegistrationError("invalid registry")
    flags = os.O_RDONLY
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    try:
        fd = os.open(path, flags)
        try:
            opened = os.fstat(fd)
            if (
                not stat.S_ISREG(opened.st_mode)
                or opened.st_nlink != 1
                or _file_fingerprint(opened) != _file_fingerprint(metadata)
                or opened.st_size > MAX_REGISTRY_BYTES
            ):
                raise GroupRegistrationError("invalid registry")
            chunks: list[bytes] = []
            remaining = MAX_REGISTRY_BYTES + 1
            while remaining > 0:
                chunk = os.read(fd, min(65_536, remaining))
                if not chunk:
                    break
                chunks.append(chunk)
                remaining -= len(chunk)
            raw = b"".join(chunks)
            if len(raw) > MAX_REGISTRY_BYTES:
                raise GroupRegistrationError("invalid registry")
            text = raw.decode("utf-8")
            finished = os.fstat(fd)
            if _file_fingerprint(finished) != _file_fingerprint(opened):
                raise GroupRegistrationError("invalid registry")
            metadata = opened
        finally:
            os.close(fd)
    except GroupRegistrationError:
        raise
    except (OSError, UnicodeError) as exc:
        raise GroupRegistrationError("invalid registry") from exc
    ids: set[int] = set()
    for raw_line in text.splitlines():
        value = raw_line.split("#", 1)[0].strip()
        if not value:
            continue
        if not _REGISTRY_LINE_RE.fullmatch(value):
            raise GroupRegistrationError("invalid registry")
        try:
            ids.add(validate_group_id(int(value)))
        except (ValueError, OverflowError) as exc:
            raise GroupRegistrationError("invalid registry") from exc
    return text, ids, metadata


def _persist_registry(path: Path, group_id: int) -> bool:
    _require_safe_existing_chain(path.parent, final_directory=True)
    text, ids, metadata = _read_registry(path)
    if group_id in ids:
        current = _require_safe_regular_file(path, allow_missing=False)
        if current is None or metadata is None or _file_fingerprint(current) != _file_fingerprint(metadata):
            raise GroupRegistrationError("registry changed")
        return True
    separator = "" if not text or text.endswith(("\n", "\r")) else "\n"
    updated = f"{text}{separator}{group_id}\n"
    temporary: Path | None = None
    try:
        fd, raw_name = tempfile.mkstemp(prefix=".groups.", suffix=".tmp", dir=path.parent)
        temporary = Path(raw_name)
        if metadata is not None:
            os.fchmod(fd, stat.S_IMODE(metadata.st_mode))
        try:
            raw = updated.encode("utf-8")
            view = memoryview(raw)
            while view:
                written = os.write(fd, view)
                if written <= 0:
                    raise OSError("short write")
                view = view[written:]
            os.fsync(fd)
        finally:
            os.close(fd)
        _require_safe_regular_file(temporary, allow_missing=False)
        current = _require_safe_regular_file(path, allow_missing=True)
        if metadata is None:
            if current is not None:
                raise GroupRegistrationError("registry changed")
        elif current is None or _file_fingerprint(current) != _file_fingerprint(metadata):
            raise GroupRegistrationError("registry changed")
        os.replace(temporary, path)
        temporary = None
        _require_safe_regular_file(path, allow_missing=False)
        try:
            directory_fd = os.open(path.parent, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
            try:
                os.fsync(directory_fd)
            finally:
                os.close(directory_fd)
        except OSError:
            pass
        return True
    except GroupRegistrationError:
        raise
    except OSError as exc:
        raise GroupRegistrationError("storage failure") from exc
    finally:
        if temporary is not None:
            try:
                temporary.unlink()
            except OSError:
                pass


def register_group(group_id: object, *, group_config_dir: Path, group_list_file: Path) -> GroupRegistrationResult:
    """Create a group's safe defaults and persist it without overwriting data."""
    try:
        gid = validate_group_id(group_id)
        if not isinstance(group_config_dir, Path) or not isinstance(group_list_file, Path):
            raise GroupRegistrationError("invalid path")
        created_files: list[Path] = []
        created_directories: list[Path] = []
        committed = False
        try:
            _mkdir_checked(group_config_dir, created_directories)
            _mkdir_checked(group_list_file.parent, created_directories)
            _require_safe_existing_chain(group_config_dir, final_directory=True)
            _require_safe_existing_chain(group_list_file.parent, final_directory=True)
            group_directory = group_config_dir / str(gid)
            _mkdir_checked(group_directory, created_directories)
            for name, content in (
                ("persona.md", _persona_text(gid)),
                ("people.md", _people_text(gid)),
                ("knowledge.md", _knowledge_text(gid)),
            ):
                path = group_directory / name
                if _create_default(path, content):
                    created_files.append(path)
            _persist_registry(group_list_file, gid)
            committed = True
            return GroupRegistrationResult(persistent=True, created_file_count=len(created_files))
        finally:
            if not committed:
                for path in reversed(created_files):
                    try:
                        path.unlink()
                    except OSError:
                        pass
                for path in reversed(created_directories):
                    try:
                        path.rmdir()
                    except OSError:
                        pass
    except GroupRegistrationError:
        raise
    except (OSError, ValueError, OverflowError) as exc:
        raise GroupRegistrationError("registration failed") from exc
