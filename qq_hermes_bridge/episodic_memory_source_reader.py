"""Read bounded, digest-verified episode sources from the private chat archive."""
from __future__ import annotations

import hashlib
import json
import math
import os
import re
import stat
import unicodedata
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Callable

from .chat_archive import ArchiveConfig, MAX_APPEND_BYTES, source_fingerprint
from .episodic_memory_contracts import (
    EpisodeDirection,
    EpisodeProjectionTurnSource,
    EpisodeProjectionWorkItem,
    EpisodeRelation,
)


SOURCE_CANDIDATE_VERSION = "episode-turn-v2"
SOURCE_SELECTION_VERSION = "episode-source-selection-v1"
MAX_SOURCE_TURNS = 24
MAX_SOURCE_CHARS = 8_000
MAX_EPISODE_TURNS = 512
MAX_ARCHIVE_SCAN_BYTES = 64 * 1024 * 1024
_ARCHIVE_KEYS = frozenset(
    {
        "ts",
        "direction",
        "group_id",
        "user_id",
        "message_id",
        "name",
        "text",
        "segment_types",
    }
)
_MARKERS = (
    "?",
    "？",
    "答应",
    "约好",
    "决定",
    "更正",
    "纠正",
    "改成",
    "解决了",
    "搞定了",
    "完成了",
    "有结果了",
)


class _DuplicateKey(ValueError):
    pass


def _reject_duplicate_keys(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if type(key) is not str or key in result:
            raise _DuplicateKey("duplicate key")
        result[key] = value
    return result


def _canonical_part(value: object) -> str:
    if type(value) is not str:
        return ""
    return " ".join(unicodedata.normalize("NFKC", value).casefold().split())


def source_digest_v2(
    *,
    speaker_key: str,
    text: str,
    observed_at: float,
    direction: str,
    segment_types: tuple[str, ...],
) -> str:
    """Return the archive-reconstructible digest stored by v2 turn candidates."""

    if (
        type(speaker_key) is not str
        or not speaker_key
        or type(text) is not str
        or not text
        or type(observed_at) not in {int, float}
        or type(direction) is not str
        or direction not in {"inbound", "outbound"}
        or type(segment_types) is not tuple
        or any(type(item) is not str for item in segment_types)
    ):
        return ""
    try:
        timestamp = float(observed_at)
    except (TypeError, ValueError, OverflowError):
        return ""
    if not math.isfinite(timestamp) or timestamp < 0:
        return ""
    normalized_types = tuple(sorted(set(segment_types)))[:16]
    parts = (
        SOURCE_CANDIDATE_VERSION,
        speaker_key,
        text,
        str(int(timestamp)),
        direction,
        *normalized_types,
    )
    payload = "\x1f".join(_canonical_part(part) for part in parts).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


@dataclass(frozen=True, slots=True, repr=False)
class ProjectionSourceTurn:
    alias: str
    turn_key: str
    speaker_alias: str
    text: str = field(repr=False)
    observed_at: float
    direction: EpisodeDirection
    relation: EpisodeRelation
    truncated: bool = False

    def __post_init__(self) -> None:
        if type(self.alias) is not str or re.fullmatch(r"s[0-9]{2}", self.alias) is None:
            raise ValueError("invalid source alias")
        if (
            type(self.speaker_alias) is not str
            or re.fullmatch(r"p[0-9]{2}", self.speaker_alias) is None
        ):
            raise ValueError("invalid speaker alias")
        if type(self.turn_key) is not str or not 1 <= len(self.turn_key) <= 160:
            raise ValueError("invalid source turn key")
        if type(self.text) is not str or not 1 <= len(self.text) <= MAX_SOURCE_CHARS:
            raise ValueError("invalid source text")
        if (
            type(self.observed_at) not in {int, float}
            or type(self.observed_at) is bool
            or not math.isfinite(float(self.observed_at))
            or float(self.observed_at) < 0
        ):
            raise ValueError("invalid source time")
        if type(self.direction) is not EpisodeDirection:
            raise TypeError("invalid source direction")
        if type(self.relation) is not EpisodeRelation:
            raise TypeError("invalid source relation")
        if type(self.truncated) is not bool:
            raise TypeError("invalid source truncation")


@dataclass(frozen=True, slots=True, repr=False)
class ProjectionSourceSnapshot:
    group_id: int
    episode_key: str
    active_turn_keys: tuple[str, ...]
    source_turn_keys: tuple[str, ...]
    turns: tuple[ProjectionSourceTurn, ...]
    selection_version: str = SOURCE_SELECTION_VERSION

    def __post_init__(self) -> None:
        if type(self.group_id) is not int or self.group_id <= 0:
            raise ValueError("invalid source group")
        if type(self.episode_key) is not str or not 1 <= len(self.episode_key) <= 160:
            raise ValueError("invalid source episode")
        if (
            type(self.active_turn_keys) is not tuple
            or not 1 <= len(self.active_turn_keys) <= MAX_EPISODE_TURNS
            or any(type(item) is not str or not 1 <= len(item) <= 160 for item in self.active_turn_keys)
            or len(self.active_turn_keys) != len(set(self.active_turn_keys))
        ):
            raise ValueError("invalid active sources")
        if (
            type(self.source_turn_keys) is not tuple
            or not 1 <= len(self.source_turn_keys) <= MAX_SOURCE_TURNS
            or any(type(item) is not str or not 1 <= len(item) <= 160 for item in self.source_turn_keys)
            or len(self.source_turn_keys) != len(set(self.source_turn_keys))
            or not set(self.source_turn_keys) <= set(self.active_turn_keys)
        ):
            raise ValueError("invalid selected sources")
        if (
            type(self.turns) is not tuple
            or not 1 <= len(self.turns) <= MAX_SOURCE_TURNS
            or any(type(item) is not ProjectionSourceTurn for item in self.turns)
            or tuple(item.turn_key for item in self.turns) != self.source_turn_keys
            or tuple(item.alias for item in self.turns)
            != tuple(f"s{index:02d}" for index in range(1, len(self.turns) + 1))
        ):
            raise ValueError("invalid source turns")
        if (
            type(self.selection_version) is not str
            or not 1 <= len(self.selection_version) <= 80
        ):
            raise ValueError("invalid source selection version")


@dataclass(frozen=True, slots=True)
class SourceReadResult:
    status: str
    snapshot: ProjectionSourceSnapshot | None = field(default=None, repr=False)
    source_count: int = 0
    truncated_count: int = 0

    def __post_init__(self) -> None:
        if type(self.status) is not str or self.status not in {
            "ok", "invalid", "unavailable", "capacity", "unsupported", "unsafe",
            "missing", "malformed", "duplicate", "mismatch", "empty",
        }:
            raise ValueError("invalid source status")
        if self.snapshot is not None and type(self.snapshot) is not ProjectionSourceSnapshot:
            raise TypeError("invalid source snapshot")
        if self.status == "ok" and self.snapshot is None:
            raise ValueError("missing source snapshot")
        if self.status != "ok" and self.snapshot is not None:
            raise ValueError("unexpected source snapshot")
        for value in (self.source_count, self.truncated_count):
            if type(value) is not int or not 0 <= value <= MAX_SOURCE_TURNS:
                raise ValueError("invalid source count")


class EpisodicMemorySourceReader:
    """Reconstruct one structural episode without copying raw text into SQLite."""

    def __init__(
        self,
        config: ArchiveConfig,
        *,
        keyer: Callable[[int, str, object], str],
        max_source_turns: int = MAX_SOURCE_TURNS,
        max_source_chars: int = MAX_SOURCE_CHARS,
        max_scan_bytes: int = MAX_ARCHIVE_SCAN_BYTES,
    ) -> None:
        if not callable(keyer):
            raise TypeError("invalid source keyer")
        if (
            type(max_source_turns) is not int
            or not 1 <= max_source_turns <= MAX_SOURCE_TURNS
            or type(max_source_chars) is not int
            or not 256 <= max_source_chars <= MAX_SOURCE_CHARS
            or type(max_scan_bytes) is not int
            or not MAX_APPEND_BYTES <= max_scan_bytes <= MAX_ARCHIVE_SCAN_BYTES
        ):
            raise ValueError("invalid source reader bounds")
        self._config = config if type(config) is ArchiveConfig else ArchiveConfig()
        self._keyer = keyer
        self._max_source_turns = max_source_turns
        self._max_source_chars = max_source_chars
        self._max_scan_bytes = max_scan_bytes

    @staticmethod
    def _safe_directory(path: Path) -> bool:
        try:
            metadata = path.lstat()
        except OSError:
            return False
        return bool(
            not path.is_symlink()
            and stat.S_ISDIR(metadata.st_mode)
            and metadata.st_uid == os.geteuid()
            and not metadata.st_mode & 0o022
        )

    @staticmethod
    def _days(work: EpisodeProjectionWorkItem) -> tuple[tuple[str, str], ...]:
        result: list[tuple[str, str]] = []
        for turn in work.turns:
            try:
                stamp = datetime.fromtimestamp(turn.observed_at).astimezone()
            except (OSError, OverflowError, ValueError):
                return ()
            item = (stamp.strftime("%Y-%m"), stamp.strftime("%Y-%m-%d"))
            if item not in result:
                result.append(item)
        return tuple(result)

    def _read_jsonl(
        self,
        path: Path,
        *,
        group_id: int,
        expected: dict[str, EpisodeProjectionTurnSource],
        found: dict[str, dict[str, object]],
        scanned: int,
    ) -> tuple[str, int]:
        try:
            metadata = path.lstat()
            if (
                path.is_symlink()
                or not stat.S_ISREG(metadata.st_mode)
                or metadata.st_nlink != 1
                or metadata.st_uid != os.geteuid()
                or metadata.st_mode & 0o022
                or metadata.st_size > self._max_scan_bytes
            ):
                return "unsafe", scanned
            flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
            descriptor = os.open(path, flags)
            with os.fdopen(descriptor, "rb") as handle:
                opened = os.fstat(handle.fileno())
                if (
                    not stat.S_ISREG(opened.st_mode)
                    or opened.st_dev != metadata.st_dev
                    or opened.st_ino != metadata.st_ino
                    or opened.st_nlink != 1
                ):
                    return "unsafe", scanned
                for raw_line in handle:
                    scanned += len(raw_line)
                    if (
                        scanned > self._max_scan_bytes
                        or len(raw_line) > MAX_APPEND_BYTES
                    ):
                        return "capacity", scanned
                    try:
                        value = json.loads(
                            raw_line.decode("utf-8"),
                            object_pairs_hook=_reject_duplicate_keys,
                        )
                    except (UnicodeDecodeError, ValueError, _DuplicateKey):
                        return "malformed", scanned
                    if type(value) is not dict or set(value) != _ARCHIVE_KEYS:
                        return "malformed", scanned
                    if (
                        type(value.get("group_id")) is not int
                        or value["group_id"] != group_id
                        or value.get("direction") != "inbound"
                        or type(value.get("user_id")) is not int
                        or type(value.get("message_id")) is not str
                        or not value["message_id"]
                        or type(value.get("text")) is not str
                        or not value["text"]
                        or type(value.get("segment_types")) is not list
                        or any(
                            type(item) is not str
                            for item in value["segment_types"]
                        )
                    ):
                        continue
                    turn_key = self._keyer(group_id, "turn", value["message_id"])
                    source = expected.get(turn_key)
                    if source is None:
                        continue
                    if turn_key in found:
                        return "duplicate", scanned
                    speaker_key = self._keyer(group_id, "speaker", value["user_id"])
                    try:
                        observed_at = datetime.fromisoformat(value["ts"]).timestamp()
                    except (TypeError, ValueError, OverflowError):
                        return "malformed", scanned
                    digest = source_digest_v2(
                        speaker_key=speaker_key,
                        text=value["text"],
                        observed_at=observed_at,
                        direction=value["direction"],
                        segment_types=tuple(value["segment_types"]),
                    )
                    if (
                        source.candidate_version != SOURCE_CANDIDATE_VERSION
                        or speaker_key != source.speaker_key
                        or digest != source.content_digest
                    ):
                        return "mismatch", scanned
                    found[turn_key] = {
                        "text": value["text"],
                        "observed_at": observed_at,
                        "display_name": str(value.get("name") or "")[:80],
                        "message_id": value["message_id"],
                        "archive_fingerprint": source_fingerprint(value),
                    }
            return "ok", scanned
        except OSError:
            return "unsafe", scanned

    @staticmethod
    def _priority(
        work: EpisodeProjectionWorkItem,
        text_by_key: dict[str, dict[str, object]],
    ) -> tuple[int, ...]:
        indices: list[int] = []

        def add(index: int) -> None:
            if 0 <= index < len(work.turns) and index not in indices:
                indices.append(index)

        for index in range(min(4, len(work.turns))):
            add(index)
        for index, turn in enumerate(work.turns):
            if (
                turn.reply_target_turn_key is not None
                or turn.relation
                in {
                    EpisodeRelation.CALLBACK,
                    EpisodeRelation.CORRECTION,
                    EpisodeRelation.RESOLUTION,
                    EpisodeRelation.SUPERSESSION,
                }
            ):
                add(index)
        for index, turn in enumerate(work.turns):
            text = str(text_by_key[turn.turn_key]["text"])
            if any(marker in text for marker in _MARKERS):
                add(index)
        for index in range(max(0, len(work.turns) - 12), len(work.turns)):
            add(index)
        for index in range(len(work.turns)):
            add(index)
        return tuple(indices)

    def read(self, work: EpisodeProjectionWorkItem) -> SourceReadResult:
        if type(work) is not EpisodeProjectionWorkItem:
            return SourceReadResult("invalid")
        config = self._config
        root = config.root
        if (
            not config.enabled
            or "jsonl" not in config.formats
            or type(root) is not type(Path())
            or not root.is_absolute()
        ):
            return SourceReadResult("unavailable")
        if len(work.turns) > MAX_EPISODE_TURNS:
            return SourceReadResult("capacity")
        if any(
            turn.candidate_version != SOURCE_CANDIDATE_VERSION
            for turn in work.turns
        ):
            return SourceReadResult("unsupported")
        group_directory = root / str(work.group_id)
        if not self._safe_directory(root) or not self._safe_directory(group_directory):
            return SourceReadResult("unsafe")
        expected = {turn.turn_key: turn for turn in work.turns}
        found: dict[str, dict[str, object]] = {}
        scanned = 0
        days = self._days(work)
        if not days:
            return SourceReadResult("invalid")
        for month, day in days:
            month_directory = group_directory / month
            if not self._safe_directory(month_directory):
                return SourceReadResult("missing")
            status, scanned = self._read_jsonl(
                month_directory / f"{day}.jsonl",
                group_id=work.group_id,
                expected=expected,
                found=found,
                scanned=scanned,
            )
            if status != "ok":
                return SourceReadResult(status)
        if set(found) != set(expected):
            return SourceReadResult("missing")

        chosen: list[tuple[int, str, bool]] = []
        remaining = self._max_source_chars
        for index in self._priority(work, found):
            if len(chosen) >= self._max_source_turns or remaining <= 0:
                break
            source = work.turns[index]
            text = str(found[source.turn_key]["text"])
            clipped = text[:remaining]
            if not clipped:
                continue
            chosen.append((index, clipped, len(clipped) < len(text)))
            remaining -= len(clipped)
        chosen.sort(key=lambda item: item[0])
        if not chosen:
            return SourceReadResult("empty")

        speaker_aliases: dict[str, str] = {}
        turns: list[ProjectionSourceTurn] = []
        source_keys: list[str] = []
        truncated_count = 0
        for source_index, (index, text, truncated) in enumerate(chosen, start=1):
            source = work.turns[index]
            if source.speaker_key not in speaker_aliases:
                speaker_aliases[source.speaker_key] = (
                    f"p{len(speaker_aliases) + 1:02d}"
                )
            source_keys.append(source.turn_key)
            truncated_count += int(truncated)
            turns.append(
                ProjectionSourceTurn(
                    alias=f"s{source_index:02d}",
                    turn_key=source.turn_key,
                    speaker_alias=speaker_aliases[source.speaker_key],
                    text=text,
                    observed_at=source.observed_at,
                    direction=source.direction,
                    relation=source.relation,
                    truncated=truncated,
                )
            )
        return SourceReadResult(
            "ok",
            ProjectionSourceSnapshot(
                group_id=work.group_id,
                episode_key=work.episode_key,
                active_turn_keys=tuple(turn.turn_key for turn in work.turns),
                source_turn_keys=tuple(source_keys),
                turns=tuple(turns),
            ),
            source_count=len(turns),
            truncated_count=truncated_count,
        )
