"""Private transactional SQLite owner for one group's episodic memory."""
from __future__ import annotations

from . import source_lifetime

import hashlib
import json
import os
import sqlite3
import stat
import threading
import time
import unicodedata
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Callable
from urllib.parse import quote

from .episodic_memory_contracts import (
    AssignmentQuality,
    EpisodeAssignment,
    EpisodeFreshness,
    EpisodeItemKind,
    EpisodeItemLifecycle,
    EpisodeLifecycle,
    EpisodeProjectionProposal,
    EpisodeProjectionTurnSource,
    EpisodeProjectionWorkItem,
    EpisodeProjectionState,
    EpisodeQuery,
    EpisodeRelation,
    EpisodeTurnCandidate,
    EpisodeDirection,
    EvidenceBundleStatus,
    EpisodicEvidence,
    EpisodicEvidenceBundle,
    EpisodicItemEvidence,
    strict_text,
    strict_timestamp,
)
from .episodic_memory_lexical import lexical_tokens
from .episodic_memory_segmenter import EpisodeSnapshot, SegmentationContext



SCHEMA_VERSION = 1
DATABASE_FILENAME = "episodic_memory.sqlite3"
MAX_EPISODE_ROWS = 50_000
MAX_TURN_ROWS = 500_000
MAX_ITEM_ROWS = 250_000
MAX_TOKEN_ROWS = 2_000_000
PROJECTION_RECOVERY_VERSION = "episode-projection-recovery-v1"
PROJECTION_RETRY_REASONS = frozenset({
    "provider_error", "timeout", "source_error", "source_missing",
    "source_unavailable", "store_error", "cancelled",
})
PROJECTION_FAILURE_REASONS = PROJECTION_RETRY_REASONS | frozenset({
    "malformed", "invalid", "abstained", "rejected_secret", "source_unsafe",
    "source_mismatch", "source_unsupported", "source_malformed",
    "source_duplicate", "source_empty", "source_capacity", "source_invalid",
    "stale_revision", "tombstoned", "invalid_sources", "capacity",
    "legacy_unknown", "retry_exhausted", "running", "complete",
})
AMBIGUITY_SCORE_MARGIN = 1
_OPEN_ITEM_KINDS = {
    EpisodeItemKind.OPEN_QUESTION.value,
    EpisodeItemKind.COMMITMENT.value,
}
_RETRIEVABLE_LIFECYCLES = {
    EpisodeLifecycle.DORMANT.value,
    EpisodeLifecycle.CLOSED.value,
}
_TABLE_COLUMNS = {
    "schema_meta": ("key", "value"),
    "episodes": (
        "episode_key", "lifecycle", "opened_at", "last_turn_at", "dormant_at",
        "closed_at", "assignment_quality", "projection_state",
        "active_revision_key", "source_turn_count", "participant_count",
        "relation_parent_count", "segmenter_version", "projector_version",
        "superseded_by", "created_at", "updated_at",
    ),
    "episode_turns": (
        "turn_key", "episode_key", "speaker_key", "observed_at", "ordinal",
        "direction", "is_bot", "relation", "assignment_quality",
        "reply_target_turn_key", "content_digest", "candidate_version", "status",
    ),
    "episode_items": (
        "item_key", "episode_key", "revision_key", "kind", "lifecycle",
        "item_text", "created_at", "resolved_at", "superseded_by",
        "projector_version",
    ),
    "episode_item_sources": ("item_key", "turn_key"),
    "episode_links": (
        "source_episode_key", "target_episode_key", "relation",
        "source_turn_key", "created_at",
    ),
    "episode_tokens": ("episode_key", "token", "source_category"),
    "episode_tombstones": (
        "tombstone_key", "target_kind", "target_key", "created_at", "reason",
    ),
    "index_state": (
        "source", "checkpoint", "segmenter_version", "projector_version",
        "rebuild_state", "updated_at",
    ),
}


@dataclass(frozen=True, slots=True)
class EpisodeStoreResult:
    status: str
    episode_key: str = ""
    relation: str = ""
    lifecycle: str = ""


@dataclass(frozen=True, slots=True)
class ProjectionStoreResult:
    status: str
    episode_key: str = ""
    revision_key: str = ""
    item_count: int = 0


@dataclass(frozen=True, slots=True, repr=False)
class ProjectionAttempt:
    status: str
    token: str = ""
    fingerprint: str = ""
    attempts: int = 0
    recovered: bool = False
    allow_legacy_duplicate: bool = False


@dataclass(frozen=True, slots=True, repr=False)
class ProjectionCandidatePage:
    work_items: tuple[EpisodeProjectionWorkItem, ...]
    last_episode_key: str
    more_available: bool


def projection_source_fingerprint(turns: tuple[EpisodeProjectionTurnSource, ...]) -> str:
    payload = json.dumps([
        (
            turn.turn_key, turn.content_digest, turn.candidate_version,
            turn.speaker_key, str(turn.observed_at), str(turn.ordinal),
            turn.direction.value, turn.relation.value, turn.reply_target_turn_key or "",
        ) for turn in turns
    ], ensure_ascii=True, separators=(",", ":"))
    return hashlib.sha256(("projection-input-v1:" + payload).encode("utf-8")).hexdigest()


@dataclass(frozen=True, slots=True)
class ArchiveCandidateReconcileResult:
    status: str
    episode_key: str = ""
    projection_reset: bool = False


@dataclass(frozen=True, slots=True, repr=False)
class EpisodicIndexState:
    source: str
    checkpoint: str
    segmenter_version: str
    projector_version: str
    rebuild_state: str
    updated_at: float


@dataclass(frozen=True, slots=True)
class EpisodicRepositoryDiagnostics:
    status: str
    schema_version: int
    episode_count: int
    turn_count: int
    item_count: int
    open_count: int
    dormant_count: int
    closed_count: int
    disabled_count: int
    deleted_count: int
    tombstone_count: int


def _canonical_text(value: str) -> str:
    return " ".join(unicodedata.normalize("NFKC", value).casefold().split())


def _stable_key(*parts: str) -> str:
    payload = "\x1f".join(_canonical_text(part) for part in parts).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def _content_digest(candidate: EpisodeTurnCandidate) -> str:
    if candidate.source_digest is not None:
        return candidate.source_digest
    return _stable_key(
        candidate.speaker_key,
        candidate.text,
        str(candidate.observed_at),
        candidate.direction.value,
        str(int(candidate.is_bot)),
        candidate.reply_target_turn_key or "",
        *candidate.segment_types,
    )


def _tombstone_key(target_kind: str, target_key: str) -> str:
    return _stable_key("episode-tombstone", target_kind, target_key)


def _item_signature(episode_key: str, kind: str, text: str) -> str:
    return _stable_key("episode-item", episode_key, kind, text)




def freshness_for(last_turn_at: float, now: float) -> EpisodeFreshness:
    age = max(0.0, now - last_turn_at)
    if age <= 20 * 60:
        return EpisodeFreshness.ACTIVE
    if age <= 30 * 86400:
        return EpisodeFreshness.RECENT
    if age <= 180 * 86400:
        return EpisodeFreshness.AGING
    return EpisodeFreshness.ARCHIVAL


class EpisodicMemoryRepository:
    """Exact-schema, short-connection repository scoped to one numeric group."""

    def __init__(self, group_directory: Path, *, group_id: int) -> None:
        if not isinstance(group_directory, Path):
            raise TypeError("group_directory must be Path")
        if type(group_id) is not int or group_id <= 0:
            raise ValueError("invalid group")
        self._directory = group_directory
        self._path = group_directory / DATABASE_FILENAME
        self._group_id = group_id
        self._write_lock = threading.Lock()

    @property
    def database_path(self) -> Path:
        return self._path

    @property
    def group_id(self) -> int:
        return self._group_id

    def _validate_directory(self, *, create: bool) -> None:
        if create:
            self._directory.mkdir(mode=0o700, parents=True, exist_ok=True)
        metadata = os.lstat(self._directory)
        if (
            not stat.S_ISDIR(metadata.st_mode)
            or stat.S_ISLNK(metadata.st_mode)
            or stat.S_IMODE(metadata.st_mode) & 0o077
        ):
            raise sqlite3.OperationalError("unsafe storage")
        if hasattr(os, "getuid") and metadata.st_uid != os.getuid():
            raise sqlite3.OperationalError("unsafe storage")

    def _validate_database(self, *, allow_missing: bool) -> None:
        try:
            metadata = os.lstat(self._path)
        except FileNotFoundError:
            if allow_missing:
                return
            raise sqlite3.OperationalError("missing storage")
        if (
            not stat.S_ISREG(metadata.st_mode)
            or stat.S_ISLNK(metadata.st_mode)
            or metadata.st_nlink != 1
            or stat.S_IMODE(metadata.st_mode) & 0o077
        ):
            raise sqlite3.OperationalError("unsafe storage")
        if hasattr(os, "getuid") and metadata.st_uid != os.getuid():
            raise sqlite3.OperationalError("unsafe storage")

    def _enforce_family_modes(self) -> None:
        for candidate in (
            self._path,
            Path(str(self._path) + "-wal"),
            Path(str(self._path) + "-shm"),
        ):
            try:
                metadata = os.lstat(candidate)
            except FileNotFoundError:
                continue
            if stat.S_ISREG(metadata.st_mode) and metadata.st_nlink == 1:
                os.chmod(candidate, 0o600)

    def _open_write(self) -> sqlite3.Connection:
        self._validate_directory(create=True)
        if not self._path.exists():
            descriptor = os.open(
                self._path,
                os.O_RDWR | os.O_CREAT | os.O_EXCL,
                0o600,
            )
            os.close(descriptor)
        self._validate_database(allow_missing=False)
        connection = sqlite3.connect(self._path, timeout=3.0, isolation_level=None)
        try:
            connection.row_factory = sqlite3.Row
            connection.execute("PRAGMA busy_timeout=3000")
            connection.execute("PRAGMA foreign_keys=ON")
            connection.execute("PRAGMA trusted_schema=OFF")
            connection.execute("PRAGMA journal_mode=WAL")
            connection.execute("PRAGMA synchronous=FULL")
            self._ensure_schema(connection)
            self._enforce_family_modes()
            self._validate_database(allow_missing=False)
            return connection
        except Exception:
            connection.close()
            raise

    def _open_read_only(self) -> sqlite3.Connection:
        self._validate_directory(create=False)
        self._validate_database(allow_missing=False)
        uri = f"file:{quote(self._path.resolve().as_posix(), safe='/')}?mode=ro"
        connection = sqlite3.connect(uri, uri=True, timeout=3.0, isolation_level=None)
        try:
            connection.row_factory = sqlite3.Row
            connection.execute("PRAGMA query_only=ON")
            connection.execute("PRAGMA busy_timeout=3000")
            connection.execute("PRAGMA foreign_keys=ON")
            connection.execute("PRAGMA trusted_schema=OFF")
            self._require_schema(connection)
            return connection
        except Exception:
            connection.close()
            raise

    @staticmethod
    def _table_names(connection: sqlite3.Connection) -> set[str]:
        return {
            str(row[0])
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            )
            if not str(row[0]).startswith("sqlite_")
        }

    @classmethod
    def _require_schema(cls, connection: sqlite3.Connection) -> None:
        version = int(connection.execute("PRAGMA user_version").fetchone()[0])
        if version != SCHEMA_VERSION:
            raise sqlite3.DatabaseError("invalid schema")
        meta = connection.execute("SELECT key, value FROM schema_meta").fetchall()
        if [(str(row[0]), str(row[1])) for row in meta] != [
            ("schema_version", str(SCHEMA_VERSION))
        ]:
            raise sqlite3.DatabaseError("invalid schema")
        if cls._table_names(connection) != set(_TABLE_COLUMNS):
            raise sqlite3.DatabaseError("invalid schema")
        extra_objects = connection.execute(
            "SELECT 1 FROM sqlite_master WHERE type IN ('view','trigger') LIMIT 1"
        ).fetchone()
        if extra_objects is not None:
            raise sqlite3.DatabaseError("invalid schema")
        for table, expected in _TABLE_COLUMNS.items():
            columns = tuple(
                str(row[1])
                for row in connection.execute(f"PRAGMA table_info({table})")
            )
            if columns != expected:
                raise sqlite3.DatabaseError("invalid schema")

    @classmethod
    def _ensure_schema(cls, connection: sqlite3.Connection) -> None:
        version = int(connection.execute("PRAGMA user_version").fetchone()[0])
        tables = cls._table_names(connection)
        if version == 0 and not tables:
            connection.executescript(
                """
                BEGIN IMMEDIATE;
                CREATE TABLE schema_meta (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                ) WITHOUT ROWID;
                INSERT INTO schema_meta(key, value)
                VALUES ('schema_version', '1');
                CREATE TABLE episodes (
                    episode_key TEXT PRIMARY KEY,
                    lifecycle TEXT NOT NULL,
                    opened_at REAL NOT NULL,
                    last_turn_at REAL NOT NULL,
                    dormant_at REAL,
                    closed_at REAL,
                    assignment_quality TEXT NOT NULL,
                    projection_state TEXT NOT NULL,
                    active_revision_key TEXT,
                    source_turn_count INTEGER NOT NULL,
                    participant_count INTEGER NOT NULL,
                    relation_parent_count INTEGER NOT NULL,
                    segmenter_version TEXT NOT NULL,
                    projector_version TEXT,
                    superseded_by TEXT,
                    created_at REAL NOT NULL,
                    updated_at REAL NOT NULL
                ) WITHOUT ROWID;
                CREATE TABLE episode_turns (
                    turn_key TEXT PRIMARY KEY,
                    episode_key TEXT NOT NULL,
                    speaker_key TEXT NOT NULL,
                    observed_at REAL NOT NULL,
                    ordinal INTEGER NOT NULL,
                    direction TEXT NOT NULL,
                    is_bot INTEGER NOT NULL,
                    relation TEXT NOT NULL,
                    assignment_quality TEXT NOT NULL,
                    reply_target_turn_key TEXT,
                    content_digest TEXT NOT NULL,
                    candidate_version TEXT NOT NULL,
                    status TEXT NOT NULL,
                    FOREIGN KEY(episode_key) REFERENCES episodes(episode_key)
                        ON DELETE CASCADE
                ) WITHOUT ROWID;
                CREATE TABLE episode_items (
                    item_key TEXT PRIMARY KEY,
                    episode_key TEXT NOT NULL,
                    revision_key TEXT NOT NULL,
                    kind TEXT NOT NULL,
                    lifecycle TEXT NOT NULL,
                    item_text TEXT NOT NULL,
                    created_at REAL NOT NULL,
                    resolved_at REAL,
                    superseded_by TEXT,
                    projector_version TEXT NOT NULL,
                    FOREIGN KEY(episode_key) REFERENCES episodes(episode_key)
                        ON DELETE CASCADE
                ) WITHOUT ROWID;
                CREATE TABLE episode_item_sources (
                    item_key TEXT NOT NULL,
                    turn_key TEXT NOT NULL,
                    PRIMARY KEY(item_key, turn_key),
                    FOREIGN KEY(item_key) REFERENCES episode_items(item_key)
                        ON DELETE CASCADE,
                    FOREIGN KEY(turn_key) REFERENCES episode_turns(turn_key)
                        ON DELETE CASCADE
                ) WITHOUT ROWID;
                CREATE TABLE episode_links (
                    source_episode_key TEXT NOT NULL,
                    target_episode_key TEXT NOT NULL,
                    relation TEXT NOT NULL,
                    source_turn_key TEXT NOT NULL,
                    created_at REAL NOT NULL,
                    PRIMARY KEY(
                        source_episode_key,
                        target_episode_key,
                        relation,
                        source_turn_key
                    ),
                    FOREIGN KEY(source_episode_key) REFERENCES episodes(episode_key)
                        ON DELETE CASCADE,
                    FOREIGN KEY(target_episode_key) REFERENCES episodes(episode_key)
                        ON DELETE CASCADE,
                    FOREIGN KEY(source_turn_key) REFERENCES episode_turns(turn_key)
                        ON DELETE CASCADE
                ) WITHOUT ROWID;
                CREATE TABLE episode_tokens (
                    episode_key TEXT NOT NULL,
                    token TEXT NOT NULL,
                    source_category TEXT NOT NULL,
                    PRIMARY KEY(episode_key, token, source_category),
                    FOREIGN KEY(episode_key) REFERENCES episodes(episode_key)
                        ON DELETE CASCADE
                ) WITHOUT ROWID;
                CREATE TABLE episode_tombstones (
                    tombstone_key TEXT PRIMARY KEY,
                    target_kind TEXT NOT NULL,
                    target_key TEXT NOT NULL,
                    created_at REAL NOT NULL,
                    reason TEXT NOT NULL
                ) WITHOUT ROWID;
                CREATE TABLE index_state (
                    source TEXT PRIMARY KEY,
                    checkpoint TEXT NOT NULL,
                    segmenter_version TEXT NOT NULL,
                    projector_version TEXT NOT NULL,
                    rebuild_state TEXT NOT NULL,
                    updated_at REAL NOT NULL
                ) WITHOUT ROWID;
                CREATE INDEX episodes_retrieval_idx
                    ON episodes(lifecycle, projection_state, last_turn_at);
                CREATE INDEX turns_episode_idx
                    ON episode_turns(episode_key, observed_at, ordinal);
                CREATE INDEX turns_speaker_idx
                    ON episode_turns(speaker_key, status);
                CREATE INDEX items_episode_revision_idx
                    ON episode_items(episode_key, revision_key, lifecycle);
                CREATE INDEX item_sources_turn_idx
                    ON episode_item_sources(turn_key, item_key);
                CREATE INDEX links_target_idx
                    ON episode_links(target_episode_key, relation);
                CREATE INDEX tokens_lookup_idx
                    ON episode_tokens(token, episode_key);
                CREATE INDEX tombstones_target_idx
                    ON episode_tombstones(target_kind, target_key);
                PRAGMA user_version=1;
                COMMIT;
                """
            )
        cls._require_schema(connection)

    @staticmethod
    def _count(connection: sqlite3.Connection, table: str) -> int:
        if table == "episodes":
            statement = "SELECT COUNT(*) FROM episodes"
        elif table == "episode_turns":
            statement = "SELECT COUNT(*) FROM episode_turns"
        elif table == "episode_items":
            statement = "SELECT COUNT(*) FROM episode_items"
        elif table == "episode_tokens":
            statement = "SELECT COUNT(*) FROM episode_tokens"
        else:
            raise ValueError("invalid table")
        return int(connection.execute(statement).fetchone()[0])

    @staticmethod
    def _has_tombstone(
        connection: sqlite3.Connection,
        target_kind: str,
        target_key: str,
    ) -> bool:
        row = connection.execute(
            "SELECT 1 FROM episode_tombstones "
            "WHERE target_kind=? AND target_key=? LIMIT 1",
            (target_kind, target_key),
        ).fetchone()
        return row is not None

    @staticmethod
    def _insert_tombstone(
        connection: sqlite3.Connection,
        target_kind: str,
        target_key: str,
        created_at: float,
        reason: str,
    ) -> None:
        connection.execute(
            "INSERT OR IGNORE INTO episode_tombstones VALUES (?,?,?,?,?)",
            (
                _tombstone_key(target_kind, target_key),
                target_kind,
                target_key,
                created_at,
                strict_text(reason, name="reason", maximum=80),
            ),
        )

    @staticmethod
    def _refresh_episode_counts(
        connection: sqlite3.Connection,
        episode_key: str,
        updated_at: float,
    ) -> None:
        source_count = int(
            connection.execute(
                "SELECT COUNT(*) FROM episode_turns "
                "WHERE episode_key=? AND status='active'",
                (episode_key,),
            ).fetchone()[0]
        )
        participant_count = int(
            connection.execute(
                "SELECT COUNT(DISTINCT speaker_key) FROM episode_turns "
                "WHERE episode_key=? AND status='active'",
                (episode_key,),
            ).fetchone()[0]
        )
        parent_count = int(
            connection.execute(
                "SELECT COUNT(*) FROM episode_links WHERE source_episode_key=?",
                (episode_key,),
            ).fetchone()[0]
        )
        connection.execute(
            "UPDATE episodes SET source_turn_count=?, participant_count=?, "
            "relation_parent_count=?, updated_at=? WHERE episode_key=?",
            (
                source_count,
                participant_count,
                parent_count,
                updated_at,
                episode_key,
            ),
        )

    def record_assignment(
        self,
        candidate: EpisodeTurnCandidate,
        assignment: EpisodeAssignment,
        *,
        segmenter_version: str = "deterministic-segmenter-v1",
        commit_allowed: Callable[[], bool] | None = None,
    ) -> EpisodeStoreResult:
        if type(candidate) is not EpisodeTurnCandidate:
            return EpisodeStoreResult("invalid_candidate")
        if type(assignment) is not EpisodeAssignment:
            return EpisodeStoreResult("invalid_assignment")
        if candidate.group_id != self._group_id:
            return EpisodeStoreResult("group_mismatch")
        if assignment.quality in {
            AssignmentQuality.AMBIGUOUS,
            AssignmentQuality.INVALID,
        }:
            return EpisodeStoreResult("abstained")
        version = strict_text(
            segmenter_version,
            name="segmenter_version",
            maximum=80,
        )
        may_commit = commit_allowed or (lambda: True)
        digest = _content_digest(candidate)
        with self._write_lock:
            connection = self._open_write()
            try:
                connection.execute("BEGIN IMMEDIATE")
                if self._has_tombstone(connection, "turn", candidate.turn_key):
                    connection.execute("ROLLBACK")
                    return EpisodeStoreResult("tombstoned")
                if self._has_tombstone(connection, "episode", assignment.episode_key):
                    connection.execute("ROLLBACK")
                    return EpisodeStoreResult("tombstoned")
                existing_turn = connection.execute(
                    "SELECT episode_key, content_digest, relation, status "
                    "FROM episode_turns WHERE turn_key=?",
                    (candidate.turn_key,),
                ).fetchone()
                if existing_turn is not None:
                    identical = (
                        str(existing_turn["episode_key"]) == assignment.episode_key
                        and str(existing_turn["content_digest"]) == digest
                        and str(existing_turn["relation"]) == assignment.relation.value
                        and str(existing_turn["status"]) == "active"
                    )
                    connection.execute("ROLLBACK")
                    return EpisodeStoreResult(
                        "duplicate" if identical else "conflict",
                        episode_key=assignment.episode_key if identical else "",
                        relation=assignment.relation.value if identical else "",
                    )
                if not may_commit():
                    connection.execute("ROLLBACK")
                    return EpisodeStoreResult("cancelled")
                episode = connection.execute(
                    "SELECT * FROM episodes WHERE episode_key=?",
                    (assignment.episode_key,),
                ).fetchone()
                related = None
                if assignment.related_episode_key is not None:
                    related = connection.execute(
                        "SELECT * FROM episodes WHERE episode_key=?",
                        (assignment.related_episode_key,),
                    ).fetchone()
                    if related is None:
                        connection.execute("ROLLBACK")
                        return EpisodeStoreResult("related_not_found")
                    if str(related["lifecycle"]) in {
                        EpisodeLifecycle.DISABLED.value,
                        EpisodeLifecycle.DELETED.value,
                        EpisodeLifecycle.SUPERSEDED.value,
                    }:
                        connection.execute("ROLLBACK")
                        return EpisodeStoreResult("related_ineligible")
                    if candidate.observed_at < float(related["last_turn_at"]):
                        connection.execute("ROLLBACK")
                        return EpisodeStoreResult("reordered")
                if (
                    assignment.relation
                    in {EpisodeRelation.CALLBACK, EpisodeRelation.SUPERSESSION}
                    and assignment.related_episode_key == assignment.episode_key
                ):
                    connection.execute("ROLLBACK")
                    return EpisodeStoreResult("invalid_relation")
                if (
                    assignment.relation is EpisodeRelation.CALLBACK
                    and related is not None
                    and str(related["lifecycle"]) not in _RETRIEVABLE_LIFECYCLES
                ):
                    connection.execute("ROLLBACK")
                    return EpisodeStoreResult("related_not_dormant")
                creates_episode = episode is None
                if assignment.relation is EpisodeRelation.SEED:
                    if not creates_episode:
                        connection.execute("ROLLBACK")
                        return EpisodeStoreResult("episode_exists")
                elif assignment.relation is EpisodeRelation.CONTINUATION:
                    if creates_episode:
                        connection.execute("ROLLBACK")
                        return EpisodeStoreResult("episode_not_found")
                elif (
                    assignment.related_episode_key != assignment.episode_key
                    and not creates_episode
                ):
                    connection.execute("ROLLBACK")
                    return EpisodeStoreResult("historical_episode_exists")
                if episode is not None and str(episode["lifecycle"]) != EpisodeLifecycle.OPEN.value:
                    connection.execute("ROLLBACK")
                    return EpisodeStoreResult("episode_not_open")
                if (
                    episode is not None
                    and candidate.observed_at < float(episode["last_turn_at"])
                ):
                    connection.execute("ROLLBACK")
                    return EpisodeStoreResult("reordered")
                if self._count(connection, "episode_turns") >= MAX_TURN_ROWS:
                    connection.execute("ROLLBACK")
                    return EpisodeStoreResult("capacity")
                if creates_episode:
                    if self._count(connection, "episodes") >= MAX_EPISODE_ROWS:
                        connection.execute("ROLLBACK")
                        return EpisodeStoreResult("capacity")
                    connection.execute(
                        "INSERT INTO episodes VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                        (
                            assignment.episode_key,
                            EpisodeLifecycle.OPEN.value,
                            candidate.observed_at,
                            candidate.observed_at,
                            None,
                            None,
                            assignment.quality.value,
                            EpisodeProjectionState.ABSENT.value,
                            None,
                            0,
                            0,
                            0,
                            version,
                            None,
                            None,
                            candidate.observed_at,
                            candidate.observed_at,
                        ),
                    )
                ordinal = int(
                    connection.execute(
                        "SELECT COUNT(*) FROM episode_turns WHERE episode_key=?",
                        (assignment.episode_key,),
                    ).fetchone()[0]
                )
                connection.execute(
                    "INSERT INTO episode_turns VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    (
                        candidate.turn_key,
                        assignment.episode_key,
                        candidate.speaker_key,
                        candidate.observed_at,
                        ordinal,
                        candidate.direction.value,
                        int(candidate.is_bot),
                        assignment.relation.value,
                        assignment.quality.value,
                        candidate.reply_target_turn_key,
                        digest,
                        candidate.candidate_version,
                        "active",
                    ),
                )
                tokens = lexical_tokens(candidate.text)[:64]
                available = max(
                    0,
                    MAX_TOKEN_ROWS - self._count(connection, "episode_tokens"),
                )
                connection.executemany(
                    "INSERT OR IGNORE INTO episode_tokens VALUES (?,?,?)",
                    (
                        (assignment.episode_key, token, f"turn:{candidate.turn_key}")
                        for token in tokens[:available]
                    ),
                )
                if (
                    assignment.related_episode_key is not None
                    and assignment.related_episode_key != assignment.episode_key
                ):
                    connection.execute(
                        "INSERT INTO episode_links VALUES (?,?,?,?,?)",
                        (
                            assignment.episode_key,
                            assignment.related_episode_key,
                            assignment.relation.value,
                            candidate.turn_key,
                            candidate.observed_at,
                        ),
                    )
                    if assignment.relation is EpisodeRelation.SUPERSESSION:
                        connection.execute(
                            "UPDATE episodes SET lifecycle=?, superseded_by=?, "
                            "updated_at=? WHERE episode_key=?",
                            (
                                EpisodeLifecycle.SUPERSEDED.value,
                                assignment.episode_key,
                                candidate.observed_at,
                                assignment.related_episode_key,
                            ),
                        )
                        connection.execute(
                            "DELETE FROM episode_tokens WHERE episode_key=?",
                            (assignment.related_episode_key,),
                        )
                connection.execute(
                    "UPDATE episodes SET last_turn_at=?, assignment_quality=?, "
                    "segmenter_version=?, updated_at=? WHERE episode_key=?",
                    (
                        candidate.observed_at,
                        assignment.quality.value,
                        version,
                        candidate.observed_at,
                        assignment.episode_key,
                    ),
                )
                self._refresh_episode_counts(
                    connection,
                    assignment.episode_key,
                    candidate.observed_at,
                )
                connection.execute("COMMIT")
                return EpisodeStoreResult(
                    "stored",
                    episode_key=assignment.episode_key,
                    relation=assignment.relation.value,
                    lifecycle=EpisodeLifecycle.OPEN.value,
                )
            except Exception:
                if connection.in_transaction:
                    connection.execute("ROLLBACK")
                raise
            finally:
                connection.close()
                self._enforce_family_modes()

    def reconcile_archive_candidate(
        self,
        candidate: EpisodeTurnCandidate,
        *,
        commit_allowed: Callable[[], bool] | None = None,
    ) -> ArchiveCandidateReconcileResult:
        """Upgrade one exact active legacy source to the archive-backed v2 form."""

        if (
            type(candidate) is not EpisodeTurnCandidate
            or candidate.group_id != self._group_id
            or candidate.direction is not EpisodeDirection.INBOUND
            or candidate.is_bot
            or candidate.candidate_version != "episode-turn-v2"
            or candidate.source_digest is None
        ):
            return ArchiveCandidateReconcileResult("invalid")
        may_commit = commit_allowed or (lambda: True)
        digest = _content_digest(candidate)
        with self._write_lock:
            connection = self._open_write()
            try:
                connection.execute("BEGIN IMMEDIATE")
                row = connection.execute(
                    "SELECT t.episode_key,t.speaker_key,t.observed_at,t.direction,"
                    "t.is_bot,t.content_digest,t.candidate_version,t.status,"
                    "e.lifecycle,e.projection_state,e.active_revision_key,"
                    "e.projector_version FROM episode_turns AS t "
                    "JOIN episodes AS e ON e.episode_key=t.episode_key "
                    "WHERE t.turn_key=?",
                    (candidate.turn_key,),
                ).fetchone()
                if row is None:
                    connection.execute("ROLLBACK")
                    return ArchiveCandidateReconcileResult("not_found")
                episode_key = str(row["episode_key"])
                if (
                    self._has_tombstone(connection, "turn", candidate.turn_key)
                    or self._has_tombstone(connection, "episode", episode_key)
                ):
                    connection.execute("ROLLBACK")
                    return ArchiveCandidateReconcileResult("tombstoned")
                if (
                    str(row["status"]) != "active"
                    or str(row["lifecycle"])
                    in {
                        EpisodeLifecycle.DISABLED.value,
                        EpisodeLifecycle.SUPERSEDED.value,
                        EpisodeLifecycle.DELETED.value,
                    }
                ):
                    connection.execute("ROLLBACK")
                    return ArchiveCandidateReconcileResult("ineligible")
                if (
                    str(row["speaker_key"]) != candidate.speaker_key
                    or float(row["observed_at"]) != candidate.observed_at
                    or str(row["direction"]) != candidate.direction.value
                    or int(row["is_bot"]) != int(candidate.is_bot)
                ):
                    connection.execute("ROLLBACK")
                    return ArchiveCandidateReconcileResult("conflict")
                previous_version = str(row["candidate_version"])
                if previous_version == candidate.candidate_version:
                    identical = str(row["content_digest"]) == digest
                    connection.execute("ROLLBACK")
                    return ArchiveCandidateReconcileResult(
                        "duplicate" if identical else "conflict",
                        episode_key=episode_key if identical else "",
                    )
                if previous_version != "episode-turn-v1":
                    connection.execute("ROLLBACK")
                    return ArchiveCandidateReconcileResult("unsupported")
                if not may_commit():
                    connection.execute("ROLLBACK")
                    return ArchiveCandidateReconcileResult("cancelled")

                connection.execute(
                    "UPDATE episode_turns SET content_digest=?,candidate_version=? "
                    "WHERE turn_key=?",
                    (digest, candidate.candidate_version, candidate.turn_key),
                )
                projection_reset = False
                if (
                    str(row["lifecycle"]) in _RETRIEVABLE_LIFECYCLES
                    and str(row["projection_state"])
                    == EpisodeProjectionState.REJECTED.value
                    and row["active_revision_key"] is None
                    and row["projector_version"] is None
                ):
                    legacy_count = int(
                        connection.execute(
                            "SELECT COUNT(*) FROM episode_turns "
                            "WHERE episode_key=? AND status='active' "
                            "AND candidate_version!='episode-turn-v2'",
                            (episode_key,),
                        ).fetchone()[0]
                    )
                    if legacy_count == 0:
                        connection.execute(
                            "UPDATE episodes SET projection_state=?,updated_at=? "
                            "WHERE episode_key=?",
                            (
                                EpisodeProjectionState.ABSENT.value,
                                time.time(),
                                episode_key,
                            ),
                        )
                        projection_reset = True
                connection.execute("COMMIT")
                return ArchiveCandidateReconcileResult(
                    "upgraded",
                    episode_key=episode_key,
                    projection_reset=projection_reset,
                )
            except Exception:
                if connection.in_transaction:
                    connection.execute("ROLLBACK")
                raise
            finally:
                connection.close()
                self._enforce_family_modes()

    def transition_episode(
        self,
        episode_key: str,
        lifecycle: EpisodeLifecycle,
        *,
        at: float | None = None,
        superseded_by: str | None = None,
        commit_allowed: Callable[[], bool] | None = None,
    ) -> str:
        if type(episode_key) is not str or not episode_key:
            return "invalid"
        if type(lifecycle) is not EpisodeLifecycle:
            return "invalid"
        current = strict_timestamp(time.time() if at is None else at, name="at")
        may_commit = commit_allowed or (lambda: True)
        if superseded_by is not None:
            superseded_by = strict_text(
                superseded_by,
                name="superseded_by",
                maximum=160,
            )
        allowed = {
            EpisodeLifecycle.OPEN: {
                EpisodeLifecycle.DORMANT,
                EpisodeLifecycle.CLOSED,
                EpisodeLifecycle.DISABLED,
                EpisodeLifecycle.SUPERSEDED,
            },
            EpisodeLifecycle.DORMANT: {
                EpisodeLifecycle.CLOSED,
                EpisodeLifecycle.DISABLED,
                EpisodeLifecycle.SUPERSEDED,
            },
            EpisodeLifecycle.CLOSED: {
                EpisodeLifecycle.DISABLED,
                EpisodeLifecycle.SUPERSEDED,
            },
            EpisodeLifecycle.DISABLED: {
                EpisodeLifecycle.DORMANT,
                EpisodeLifecycle.CLOSED,
            },
            EpisodeLifecycle.SUPERSEDED: set(),
            EpisodeLifecycle.DELETED: set(),
        }
        with self._write_lock:
            connection = self._open_write()
            try:
                connection.execute("BEGIN IMMEDIATE")
                row = connection.execute(
                    "SELECT lifecycle, closed_at, last_turn_at FROM episodes "
                    "WHERE episode_key=?",
                    (episode_key,),
                ).fetchone()
                if row is None:
                    connection.execute("ROLLBACK")
                    return "not_found"
                if not may_commit():
                    connection.execute("ROLLBACK")
                    return "cancelled"
                previous = EpisodeLifecycle(str(row["lifecycle"]))
                if lifecycle is previous:
                    connection.execute("ROLLBACK")
                    return "unchanged"
                if lifecycle not in allowed[previous]:
                    connection.execute("ROLLBACK")
                    return "invalid_transition"
                if current < float(row["last_turn_at"]):
                    connection.execute("ROLLBACK")
                    return "reordered"
                if lifecycle is EpisodeLifecycle.SUPERSEDED and not superseded_by:
                    connection.execute("ROLLBACK")
                    return "invalid"
                dormant_at = current if lifecycle is EpisodeLifecycle.DORMANT else None
                closed_at = (
                    current
                    if lifecycle in {
                        EpisodeLifecycle.CLOSED,
                        EpisodeLifecycle.SUPERSEDED,
                    }
                    else row["closed_at"]
                )
                connection.execute(
                    "UPDATE episodes SET lifecycle=?, dormant_at=COALESCE(?,dormant_at), "
                    "closed_at=COALESCE(?,closed_at), superseded_by=?, updated_at=? "
                    "WHERE episode_key=?",
                    (
                        lifecycle.value,
                        dormant_at,
                        closed_at,
                        superseded_by,
                        current,
                        episode_key,
                    ),
                )
                if lifecycle in {
                    EpisodeLifecycle.DISABLED,
                    EpisodeLifecycle.SUPERSEDED,
                    EpisodeLifecycle.DELETED,
                }:
                    connection.execute(
                        "DELETE FROM episode_tokens WHERE episode_key=?",
                        (episode_key,),
                    )
                connection.execute("COMMIT")
                return lifecycle.value
            except Exception:
                if connection.in_transaction:
                    connection.execute("ROLLBACK")
                raise
            finally:
                connection.close()


    @staticmethod
    def _projection_sources(
        connection: sqlite3.Connection, episode_key: str,
    ) -> tuple[EpisodeProjectionTurnSource, ...]:
        rows = connection.execute(
            "SELECT turn_key,speaker_key,observed_at,ordinal,direction,relation,"
            "reply_target_turn_key,content_digest,candidate_version FROM episode_turns "
            "WHERE episode_key=? AND status='active' ORDER BY ordinal LIMIT 513",
            (episode_key,),
        ).fetchall()
        return tuple(
            EpisodeProjectionTurnSource(
                turn_key=str(row["turn_key"]), speaker_key=str(row["speaker_key"]),
                observed_at=float(row["observed_at"]), ordinal=int(row["ordinal"]),
                direction=EpisodeDirection(str(row["direction"])),
                relation=EpisodeRelation(str(row["relation"])),
                reply_target_turn_key=row["reply_target_turn_key"],
                content_digest=str(row["content_digest"]),
                candidate_version=str(row["candidate_version"]),
            ) for row in rows
        )

    @staticmethod
    def _projection_retry(
        connection: sqlite3.Connection, episode_key: str,
    ) -> tuple[sqlite3.Row | None, str, int, str]:
        row = connection.execute(
            "SELECT * FROM index_state WHERE source=? AND segmenter_version=?",
            (f"projection:{episode_key}", PROJECTION_RECOVERY_VERSION),
        ).fetchone()
        if row is None:
            return None, "legacy_unknown", 0, ""
        try:
            reason, count, token = str(row["rebuild_state"]).split(":")
            attempts = int(count)
            if reason not in PROJECTION_FAILURE_REASONS or not 0 <= attempts <= 16:
                raise ValueError
        except (ValueError, TypeError):
            return row, "legacy_unknown", 0, ""
        return row, reason, attempts, token

    @staticmethod
    def _write_projection_retry(
        connection: sqlite3.Connection, episode_key: str, fingerprint: str,
        version: str, reason: str, attempts: int, token: str, at: float,
    ) -> None:
        connection.execute(
            "INSERT INTO index_state VALUES (?,?,?,?,?,?) "
            "ON CONFLICT(source) DO UPDATE SET checkpoint=excluded.checkpoint, "
            "segmenter_version=excluded.segmenter_version, "
            "projector_version=excluded.projector_version, "
            "rebuild_state=excluded.rebuild_state, updated_at=excluded.updated_at",
            (f"projection:{episode_key}", fingerprint, PROJECTION_RECOVERY_VERSION,
             version, f"{reason}:{attempts}:{token}", at),
        )

    def claim_projection_attempt(
        self, work: EpisodeProjectionWorkItem, *, projector_version: str,
        at: float, max_attempts: int, retry_delay_seconds: float,
        pending_timeout_seconds: float, commit_allowed: Callable[[], bool],
    ) -> ProjectionAttempt:
        """Atomically lease one exact source revision, using compatible index state."""
        if type(work) is not EpisodeProjectionWorkItem or work.group_id != self.group_id:
            return ProjectionAttempt("invalid")
        at = strict_timestamp(at, name="at")
        fingerprint = projection_source_fingerprint(work.turns)
        with self._write_lock:
            connection = self._open_write()
            try:
                connection.execute("BEGIN IMMEDIATE")
                episode = connection.execute(
                    "SELECT lifecycle,projection_state,updated_at FROM episodes WHERE episode_key=?",
                    (work.episode_key,),
                ).fetchone()
                if (not commit_allowed() or episode is None
                    or episode["lifecycle"] not in _RETRIEVABLE_LIFECYCLES
                    or self._has_tombstone(connection, "episode", work.episode_key)):
                    return ProjectionAttempt("ineligible")
                if fingerprint != projection_source_fingerprint(
                    self._projection_sources(connection, work.episode_key)
                ):
                    return ProjectionAttempt("stale_revision")
                row, reason, attempts, _token = self._projection_retry(connection, work.episode_key)
                state = EpisodeProjectionState(str(episode["projection_state"]))
                if reason in {"rejected_secret", "tombstoned"}:
                    return ProjectionAttempt("protected")
                if row is None and state in {EpisodeProjectionState.REJECTED, EpisodeProjectionState.ERROR}:
                    self._write_projection_retry(
                        connection, work.episode_key, fingerprint, projector_version,
                        "legacy_unknown", 0, "", at,
                    )
                    connection.execute("COMMIT")
                    return ProjectionAttempt("legacy_unknown")
                if state is EpisodeProjectionState.PENDING:
                    started = float(row["updated_at"] if row else episode["updated_at"])
                    if at < started + pending_timeout_seconds:
                        return ProjectionAttempt("deferred")
                elif row is not None and reason == "running":
                    if at < float(row["updated_at"]) + pending_timeout_seconds:
                        return ProjectionAttempt("deferred")
                changed = row is not None and (
                    row["checkpoint"] != fingerprint or row["projector_version"] != projector_version
                )
                if changed or reason == "complete":
                    attempts = 0
                elif row is not None and reason != "running":
                    if reason not in PROJECTION_RETRY_REASONS:
                        return ProjectionAttempt("rejected")
                    due = float(row["updated_at"]) + retry_delay_seconds * 2 ** max(0, attempts - 1)
                    if at < due:
                        return ProjectionAttempt("deferred")
                if attempts >= max_attempts:
                    if state is not EpisodeProjectionState.PENDING:
                        return ProjectionAttempt("rejected")
                    connection.execute(
                        "UPDATE episodes SET projection_state='error' WHERE episode_key=?",
                        (work.episode_key,),
                    )
                    self._write_projection_retry(
                        connection, work.episode_key, fingerprint, projector_version,
                        "retry_exhausted", attempts, "", at,
                    )
                    connection.execute("COMMIT")
                    return ProjectionAttempt("exhausted")
                token = uuid.uuid4().hex
                attempts += 1
                self._write_projection_retry(
                    connection, work.episode_key, fingerprint, projector_version,
                    "running", attempts, token, at,
                )
                if state is not EpisodeProjectionState.VALIDATED:
                    connection.execute(
                        "UPDATE episodes SET projection_state='pending',updated_at=? WHERE episode_key=?",
                        (at, work.episode_key),
                    )
                if not commit_allowed():
                    return ProjectionAttempt("ineligible")
                connection.execute("COMMIT")
                return ProjectionAttempt(
                    "claimed", token, fingerprint, attempts,
                    state in {EpisodeProjectionState.ERROR, EpisodeProjectionState.REJECTED,
                              EpisodeProjectionState.PENDING}
                    or (row is not None and reason != "complete"),
                    state is EpisodeProjectionState.VALIDATED and not changed,
                )
            finally:
                if connection.in_transaction:
                    connection.execute("ROLLBACK")
                connection.close()

    def finish_projection_attempt(
        self, episode_key: str, attempt: ProjectionAttempt, *, reason: str, at: float,
    ) -> bool:
        if reason not in PROJECTION_FAILURE_REASONS or reason == "running":
            raise ValueError("invalid projection reason")
        with self._write_lock:
            connection = self._open_write()
            try:
                connection.execute("BEGIN IMMEDIATE")
                row, _reason, _count, token = self._projection_retry(connection, episode_key)
                if (row is None or _reason != "running" or not attempt.token
                    or token != attempt.token):
                    return False
                episode = connection.execute(
                    "SELECT lifecycle FROM episodes WHERE episode_key=?", (episode_key,),
                ).fetchone()
                if episode is None or episode["lifecycle"] not in _RETRIEVABLE_LIFECYCLES:
                    return False
                self._write_projection_retry(
                    connection, episode_key, attempt.fingerprint, row["projector_version"],
                    reason, 0 if reason == "complete" else attempt.attempts, token, at,
                )
                if reason != "complete":
                    state = (
                        "absent" if reason == "source_unsupported" else
                        "error" if reason in PROJECTION_RETRY_REASONS else "rejected"
                    )
                    connection.execute(
                        "UPDATE episodes SET projection_state=?,updated_at=? "
                        "WHERE episode_key=? AND projection_state='pending'",
                        (state, at, episode_key),
                    )
                connection.execute("COMMIT")
                return True
            finally:
                if connection.in_transaction:
                    connection.execute("ROLLBACK")
                connection.close()

    def projection_retry_after(
        self, *, at: float, max_attempts: int, retry_delay_seconds: float,
        pending_timeout_seconds: float,
    ) -> float | None:
        if not self._path.is_file():
            return None
        connection = self._open_read_only()
        try:
            # Compute the next deadline in SQLite; do not materialize all failures.
            row = connection.execute(
                "SELECT MIN(COALESCE(r.updated_at,e.updated_at) + CASE "
                "WHEN e.projection_state='pending' OR r.rebuild_state LIKE 'running:%' "
                "THEN ? ELSE ? * (1 << MAX(0,CAST(substr(r.rebuild_state,"
                "instr(r.rebuild_state,':')+1) AS INTEGER)-1)) END) "
                "FROM episodes e LEFT JOIN index_state r ON r.source='projection:'||e.episode_key "
                "AND r.segmenter_version=? WHERE e.lifecycle IN ('dormant','closed') "
                "AND (e.projection_state='pending' OR r.rebuild_state LIKE 'running:%' OR ("
                + " OR ".join("r.rebuild_state LIKE ?" for _ in PROJECTION_RETRY_REASONS)
                + ") AND CAST(substr(r.rebuild_state,instr(r.rebuild_state,':')+1) AS INTEGER)<?)",
                (pending_timeout_seconds, retry_delay_seconds, PROJECTION_RECOVERY_VERSION,
                 *(f"{reason}:%" for reason in PROJECTION_RETRY_REASONS), max_attempts),
            ).fetchone()
            return max(0.01, float(row[0]) - at) if row[0] is not None else None
        finally:
            connection.close()

    def projection_candidates(
        self, *, limit: int = 16,
    ) -> tuple[EpisodeProjectionWorkItem, ...]:
        return self._projection_candidate_page(limit=limit).work_items

    def projection_recovery_candidates(
        self, *, limit: int = 16, after_episode_key: str = "",
    ) -> ProjectionCandidatePage:
        return self._projection_candidate_page(
            limit=limit, recovery=True, after_episode_key=after_episode_key,
        )

    def _projection_candidate_page(
        self,
        *,
        limit: int = 16,
        recovery: bool = False,
        after_episode_key: str = "",
    ) -> ProjectionCandidatePage:
        """Return bounded private work items for absent or changed projections."""

        bounded = max(1, min(64, limit if type(limit) is int else 16))
        if not self._path.is_file():
            return ProjectionCandidatePage((), after_episode_key, False)
        connection = self._open_read_only()
        try:
            selection = (
                "AND episode_key>? ORDER BY episode_key LIMIT ?" if recovery else
                "AND projection_state IN ('absent','validated') ORDER BY last_turn_at,episode_key LIMIT ?"
            )
            episode_rows = connection.execute(
                "SELECT episode_key,lifecycle,projection_state,"
                "active_revision_key,opened_at,last_turn_at FROM episodes "
                "WHERE lifecycle IN (?,?) " + selection,
                (
                    EpisodeLifecycle.DORMANT.value,
                    EpisodeLifecycle.CLOSED.value,
                    *((after_episode_key,) if recovery else ()),
                    bounded + int(recovery),
                ),
            ).fetchall()
            more = recovery and len(episode_rows) > bounded
            episode_rows = episode_rows[:bounded]
            last_key = str(episode_rows[-1]["episode_key"]) if episode_rows else after_episode_key
            result: list[EpisodeProjectionWorkItem] = []
            for episode in episode_rows:
                turns = self._projection_sources(connection, str(episode["episode_key"]))
                if not 1 <= len(turns) <= 512:
                    continue
                result.append(
                    EpisodeProjectionWorkItem(
                        group_id=self._group_id,
                        episode_key=str(episode["episode_key"]),
                        lifecycle=EpisodeLifecycle(str(episode["lifecycle"])),
                        projection_state=EpisodeProjectionState(
                            str(episode["projection_state"])
                        ),
                        active_revision_key=(
                            None
                            if episode["active_revision_key"] is None
                            else str(episode["active_revision_key"])
                        ),
                        opened_at=float(episode["opened_at"]),
                        last_turn_at=float(episode["last_turn_at"]),
                        turns=turns,
                    )
                )
            return ProjectionCandidatePage(tuple(result), last_key, more)
        finally:
            connection.close()

    def set_projection_state(
        self,
        episode_key: str,
        state: EpisodeProjectionState,
        *,
        projector_version: str | None = None,
        at: float | None = None,
    ) -> str:
        if type(episode_key) is not str or not episode_key:
            return "invalid"
        if type(state) is not EpisodeProjectionState:
            return "invalid"
        if state is EpisodeProjectionState.VALIDATED:
            return "projection_required"
        version = (
            None
            if projector_version is None
            else strict_text(
                projector_version,
                name="projector_version",
                maximum=80,
            )
        )
        current = strict_timestamp(time.time() if at is None else at, name="at")
        allowed = {
            EpisodeProjectionState.ABSENT: {EpisodeProjectionState.PENDING},
            EpisodeProjectionState.PENDING: {
                EpisodeProjectionState.REJECTED,
                EpisodeProjectionState.ERROR,
            },
            EpisodeProjectionState.REJECTED: {EpisodeProjectionState.PENDING},
            EpisodeProjectionState.ERROR: {EpisodeProjectionState.PENDING},
            EpisodeProjectionState.VALIDATED: set(),
        }
        with self._write_lock:
            connection = self._open_write()
            try:
                connection.execute("BEGIN IMMEDIATE")
                row = connection.execute(
                    "SELECT lifecycle, projection_state FROM episodes "
                    "WHERE episode_key=?",
                    (episode_key,),
                ).fetchone()
                if row is None:
                    connection.execute("ROLLBACK")
                    return "not_found"
                if str(row["lifecycle"]) in {
                    EpisodeLifecycle.SUPERSEDED.value,
                    EpisodeLifecycle.DELETED.value,
                }:
                    connection.execute("ROLLBACK")
                    return "episode_ineligible"
                previous = EpisodeProjectionState(str(row["projection_state"]))
                if state is previous:
                    connection.execute("ROLLBACK")
                    return "unchanged"
                if state not in allowed[previous]:
                    connection.execute("ROLLBACK")
                    return "invalid_transition"
                connection.execute(
                    "UPDATE episodes SET projection_state=?, projector_version=?, "
                    "updated_at=? WHERE episode_key=?",
                    (state.value, version, current, episode_key),
                )
                if state is EpisodeProjectionState.PENDING:
                    # This public transition is an explicit reset. Automatic
                    # claims retain their persisted budget and use the lease owner.
                    connection.execute(
                        "DELETE FROM index_state WHERE source=?",
                        (f"projection:{episode_key}",),
                    )
                connection.execute("COMMIT")
                return state.value
            except Exception:
                if connection.in_transaction:
                    connection.execute("ROLLBACK")
                raise
            finally:
                connection.close()

    @source_lifetime.invalidates
    def transition_item(
        self,
        item_key: str,
        lifecycle: EpisodeItemLifecycle,
        *,
        at: float | None = None,
        superseded_by: str | None = None,
    ) -> str:
        if type(item_key) is not str or not item_key:
            return "invalid"
        if type(lifecycle) is not EpisodeItemLifecycle:
            return "invalid"
        if superseded_by is not None:
            superseded_by = strict_text(
                superseded_by,
                name="superseded_by",
                maximum=160,
            )
        current = strict_timestamp(time.time() if at is None else at, name="at")
        allowed = {
            EpisodeItemLifecycle.ACTIVE: {
                EpisodeItemLifecycle.RESOLVED,
                EpisodeItemLifecycle.SUPERSEDED,
                EpisodeItemLifecycle.DISABLED,
            },
            EpisodeItemLifecycle.RESOLVED: {EpisodeItemLifecycle.ACTIVE},
            EpisodeItemLifecycle.DISABLED: {EpisodeItemLifecycle.ACTIVE},
            EpisodeItemLifecycle.SUPERSEDED: set(),
            EpisodeItemLifecycle.DELETED: set(),
        }
        with self._write_lock:
            connection = self._open_write()
            try:
                connection.execute("BEGIN IMMEDIATE")
                row = connection.execute(
                    "SELECT episode_key, lifecycle FROM episode_items "
                    "WHERE item_key=?",
                    (item_key,),
                ).fetchone()
                if row is None:
                    connection.execute("ROLLBACK")
                    return "not_found"
                previous = EpisodeItemLifecycle(str(row["lifecycle"]))
                if lifecycle is previous:
                    connection.execute("ROLLBACK")
                    return "unchanged"
                if lifecycle not in allowed[previous]:
                    connection.execute("ROLLBACK")
                    return "invalid_transition"
                if (
                    lifecycle is EpisodeItemLifecycle.SUPERSEDED
                    and not superseded_by
                ):
                    connection.execute("ROLLBACK")
                    return "invalid"
                resolved_at = (
                    current
                    if lifecycle
                    in {
                        EpisodeItemLifecycle.RESOLVED,
                        EpisodeItemLifecycle.SUPERSEDED,
                    }
                    else None
                )
                connection.execute(
                    "UPDATE episode_items SET lifecycle=?, resolved_at=?, "
                    "superseded_by=? WHERE item_key=?",
                    (
                        lifecycle.value,
                        resolved_at,
                        superseded_by,
                        item_key,
                    ),
                )
                self._replace_tokens(connection, str(row["episode_key"]))
                connection.execute("COMMIT")
                return lifecycle.value
            except Exception:
                if connection.in_transaction:
                    connection.execute("ROLLBACK")
                raise
            finally:
                connection.close()


    def store_projection(
        self,
        proposal: EpisodeProjectionProposal,
        *,
        revision_key: str,
        expected_active_turn_keys: tuple[str, ...] | None = None,
        created_at: float | None = None,
        projection_attempt: ProjectionAttempt | None = None,
        commit_allowed: Callable[[], bool] | None = None,
    ) -> ProjectionStoreResult:
        if type(proposal) is not EpisodeProjectionProposal:
            return ProjectionStoreResult("invalid")
        if projection_attempt is not None and type(projection_attempt) is not ProjectionAttempt:
            return ProjectionStoreResult("invalid")
        may_commit = commit_allowed or (lambda: True)
        revision = strict_text(
            revision_key,
            name="revision_key",
            maximum=160,
        )
        current = strict_timestamp(
            time.time() if created_at is None else created_at,
            name="created_at",
        )

        expected_turns: tuple[str, ...] | None = None
        if expected_active_turn_keys is not None:
            if (
                type(expected_active_turn_keys) is not tuple
                or not expected_active_turn_keys
                or len(expected_active_turn_keys) > 512
            ):
                return ProjectionStoreResult("invalid")
            try:
                expected_turns = tuple(
                    strict_text(
                        key,
                        name="expected_active_turn_key",
                        maximum=160,
                    )
                    for key in expected_active_turn_keys
                )
            except (TypeError, ValueError):
                return ProjectionStoreResult("invalid")
            if len(expected_turns) != len(set(expected_turns)):
                return ProjectionStoreResult("invalid")
        with self._write_lock:
            connection = self._open_write()
            try:
                connection.execute("BEGIN IMMEDIATE")
                if not may_commit():
                    connection.execute("ROLLBACK")
                    return ProjectionStoreResult("cancelled")
                if projection_attempt is not None:
                    row, reason, _count, token = self._projection_retry(connection, proposal.episode_key)
                    if (row is None or reason != "running" or token != projection_attempt.token
                        or projection_attempt.fingerprint != projection_source_fingerprint(
                            self._projection_sources(connection, proposal.episode_key)
                        )):
                        connection.execute("ROLLBACK")
                        return ProjectionStoreResult("stale_revision")
                episode = connection.execute(
                    "SELECT lifecycle, active_revision_key FROM episodes "
                    "WHERE episode_key=?",
                    (proposal.episode_key,),
                ).fetchone()
                if episode is None:
                    connection.execute("ROLLBACK")
                    return ProjectionStoreResult("not_found")

                if expected_turns is not None:
                    current_turns = tuple(
                        str(row[0])
                        for row in connection.execute(
                            "SELECT turn_key FROM episode_turns "
                            "WHERE episode_key=? AND status=? ORDER BY ordinal",
                            (proposal.episode_key, "active"),
                        )
                    )
                    if current_turns != expected_turns:
                        connection.execute("ROLLBACK")
                        return ProjectionStoreResult("stale_revision")
                if str(episode["lifecycle"]) not in _RETRIEVABLE_LIFECYCLES:
                    connection.execute("ROLLBACK")
                    return ProjectionStoreResult("episode_not_projectable")
                if str(episode["active_revision_key"] or "") == revision:
                    connection.execute("ROLLBACK")
                    return ProjectionStoreResult(
                        "duplicate",
                        episode_key=proposal.episode_key,
                        revision_key=revision,
                    )
                if self._has_tombstone(connection, "episode", proposal.episode_key):
                    connection.execute("ROLLBACK")
                    return ProjectionStoreResult("tombstoned")
                source_keys = proposal.source_turn_keys
                source_set = set(source_keys)
                if any(
                    not set(item.source_turn_keys) <= source_set
                    for item in proposal.items
                ):
                    connection.execute("ROLLBACK")
                    return ProjectionStoreResult("invalid_sources")
                placeholders = ",".join("?" for _ in source_keys)
                source_rows = connection.execute(
                    f"SELECT turn_key FROM episode_turns "
                    f"WHERE episode_key=? AND status='active' "
                    f"AND turn_key IN ({placeholders})",
                    (proposal.episode_key, *source_keys),
                ).fetchall()
                if {str(row[0]) for row in source_rows} != set(source_keys):
                    connection.execute("ROLLBACK")
                    return ProjectionStoreResult("invalid_sources")
                rows = [
                    (
                        "__topic__",
                        EpisodeItemKind.TOPIC,
                        proposal.topic_label,
                        source_keys,
                    ),
                    (
                        "__summary__",
                        EpisodeItemKind.SUMMARY,
                        proposal.summary,
                        source_keys,
                    ),
                    *[
                        (item.item_ref, item.kind, item.text, item.source_turn_keys)
                        for item in proposal.items
                    ],
                ]
                if self._count(connection, "episode_items") + len(rows) > MAX_ITEM_ROWS:
                    connection.execute("ROLLBACK")
                    return ProjectionStoreResult("capacity")
                for _ref, kind, text, _sources in rows:
                    signature = _item_signature(
                        proposal.episode_key,
                        kind.value,
                        text,
                    )
                    if self._has_tombstone(connection, "item", signature):
                        connection.execute("ROLLBACK")
                        return ProjectionStoreResult("tombstoned")
                connection.execute(
                    "UPDATE episode_items SET lifecycle=? "
                    "WHERE episode_key=? AND lifecycle=?",
                    (
                        EpisodeItemLifecycle.SUPERSEDED.value,
                        proposal.episode_key,
                        EpisodeItemLifecycle.ACTIVE.value,
                    ),
                )
                stored = 0
                for item_ref, kind, text, sources in rows:
                    item_key = _stable_key(
                        "episode-item-row",
                        proposal.episode_key,
                        revision,
                        item_ref,
                    )
                    connection.execute(
                        "INSERT INTO episode_items VALUES (?,?,?,?,?,?,?,?,?,?)",
                        (
                            item_key,
                            proposal.episode_key,
                            revision,
                            kind.value,
                            EpisodeItemLifecycle.ACTIVE.value,
                            text,
                            current,
                            None,
                            None,
                            proposal.projector_version,
                        ),
                    )
                    connection.executemany(
                        "INSERT INTO episode_item_sources VALUES (?,?)",
                        ((item_key, source) for source in sources),
                    )
                    stored += 1
                connection.execute(
                    "DELETE FROM episode_tokens WHERE episode_key=?",
                    (proposal.episode_key,),
                )
                token_rows = [
                    (proposal.episode_key, token, "projection")
                    for token in lexical_tokens(
                        proposal.topic_label,
                        proposal.summary,
                        *(item.text for item in proposal.items),
                    )
                ]
                if self._count(connection, "episode_tokens") + len(token_rows) > MAX_TOKEN_ROWS:
                    connection.execute("ROLLBACK")
                    return ProjectionStoreResult("capacity")
                connection.executemany(
                    "INSERT INTO episode_tokens VALUES (?,?,?)",
                    token_rows,
                )
                connection.execute(
                    "UPDATE episodes SET projection_state=?, active_revision_key=?, "
                    "projector_version=?, updated_at=? WHERE episode_key=?",
                    (
                        EpisodeProjectionState.VALIDATED.value,
                        revision,
                        proposal.projector_version,
                        current,
                        proposal.episode_key,
                    ),
                )
                if projection_attempt is not None:
                    self._write_projection_retry(
                        connection, proposal.episode_key, projection_attempt.fingerprint,
                        row["projector_version"], "complete", 0, projection_attempt.token, current,
                    )
                if not may_commit():
                    connection.execute("ROLLBACK")
                    return ProjectionStoreResult("cancelled")
                connection.execute("COMMIT")
                return ProjectionStoreResult(
                    "stored",
                    episode_key=proposal.episode_key,
                    revision_key=revision,
                    item_count=stored,
                )
            except Exception:
                if connection.in_transaction:
                    connection.execute("ROLLBACK")
                raise
            finally:
                connection.close()
                self._enforce_family_modes()

    @staticmethod
    def _active_items(
        connection: sqlite3.Connection,
        episode_key: str,
        revision_key: str,
    ) -> list[sqlite3.Row]:
        return connection.execute(
            "SELECT i.*, COUNT(s.turn_key) AS source_count "
            "FROM episode_items i "
            "JOIN episode_item_sources s ON s.item_key=i.item_key "
            "JOIN episode_turns t ON t.turn_key=s.turn_key AND t.status='active' "
            "WHERE i.episode_key=? AND i.revision_key=? AND i.lifecycle=? "
            "GROUP BY i.item_key "
            "HAVING COUNT(s.turn_key)=(SELECT COUNT(*) FROM episode_item_sources x "
            "WHERE x.item_key=i.item_key) "
            "ORDER BY CASE i.kind "
            "WHEN 'outcome' THEN 0 WHEN 'decision' THEN 1 "
            "WHEN 'correction' THEN 2 WHEN 'open_question' THEN 3 "
            "WHEN 'commitment' THEN 4 WHEN 'summary' THEN 5 ELSE 6 END, "
            "i.created_at, i.item_key",
            (
                episode_key,
                revision_key,
                EpisodeItemLifecycle.ACTIVE.value,
            ),
        ).fetchall()

    def retrieve(self, query: EpisodeQuery) -> EpisodicEvidenceBundle:
        if type(query) is not EpisodeQuery:
            return EpisodicEvidenceBundle.empty(
                EvidenceBundleStatus.INVALID,
                "query",
            )
        if query.group_id != self._group_id:
            return EpisodicEvidenceBundle.empty(
                EvidenceBundleStatus.INVALID,
                "group",
            )
        query_tokens = set(lexical_tokens(query.text, *query.topic_terms))
        participants = set(query.participant_keys)
        try:
            connection = self._open_read_only()
        except FileNotFoundError:
            return EpisodicEvidenceBundle.empty(EvidenceBundleStatus.MISSING)
        except sqlite3.OperationalError as exc:
            status = (
                EvidenceBundleStatus.MISSING
                if str(exc) == "missing storage"
                else EvidenceBundleStatus.ERROR
            )
            return EpisodicEvidenceBundle.empty(status, "store")
        try:
            rows = connection.execute(
                "SELECT * FROM episodes WHERE lifecycle IN (?,?) "
                "AND projection_state=? ORDER BY last_turn_at DESC LIMIT 512",
                (
                    EpisodeLifecycle.DORMANT.value,
                    EpisodeLifecycle.CLOSED.value,
                    EpisodeProjectionState.VALIDATED.value,
                ),
            ).fetchall()
            exact_episode = None
            if query.reply_target_turn_key is not None:
                exact_row = connection.execute(
                    "SELECT episode_key FROM episode_turns "
                    "WHERE turn_key=? AND status='active'",
                    (query.reply_target_turn_key,),
                ).fetchone()
                if exact_row is not None:
                    exact_episode = str(exact_row[0])
            scored: list[
                tuple[int, int, int, int, int, float, str, sqlite3.Row, list[sqlite3.Row]]
            ] = []
            for row in rows:
                episode_key = str(row["episode_key"])
                if self._has_tombstone(connection, "episode", episode_key):
                    continue
                revision = str(row["active_revision_key"] or "")
                if not revision:
                    continue
                items = self._active_items(connection, episode_key, revision)
                if not items:
                    continue
                episode_tokens = {
                    str(token_row[0])
                    for token_row in connection.execute(
                        "SELECT token FROM episode_tokens WHERE episode_key=?",
                        (episode_key,),
                    )
                }
                overlap = len(query_tokens & episode_tokens)
                if participants:
                    participant_placeholders = ",".join("?" for _ in participants)
                    participant_count = int(
                        connection.execute(
                            "SELECT COUNT(DISTINCT speaker_key) FROM episode_turns "
                            "WHERE episode_key=? AND status='active' "
                            f"AND speaker_key IN ({participant_placeholders})",
                            (episode_key, *participants),
                        ).fetchone()[0]
                    )
                else:
                    participant_count = 0
                open_match = int(
                    any(
                        str(item["kind"]) in _OPEN_ITEM_KINDS
                        and query_tokens
                        and query_tokens
                        & set(lexical_tokens(str(item["item_text"])))
                        for item in items
                    )
                )
                anchor = int(exact_episode == episode_key)
                if not anchor and overlap < 2 and not (overlap >= 1 and participant_count):
                    continue
                freshness = freshness_for(float(row["last_turn_at"]), query.query_time)
                freshness_rank = {
                    EpisodeFreshness.ACTIVE: 3,
                    EpisodeFreshness.RECENT: 2,
                    EpisodeFreshness.AGING: 1,
                    EpisodeFreshness.ARCHIVAL: 0,
                }[freshness]
                relevance = overlap * 4 + min(2, participant_count) * 2 + open_match * 3
                scored.append(
                    (
                        anchor,
                        relevance,
                        overlap,
                        min(2, participant_count),
                        freshness_rank,
                        float(row["last_turn_at"]),
                        episode_key,
                        row,
                        items,
                    )
                )
            scored.sort(
                key=lambda item: (
                    -item[0],
                    -item[1],
                    -item[2],
                    -item[3],
                    -item[4],
                    -item[5],
                    item[6],
                )
            )
            if (
                len(scored) >= 2
                and scored[0][0] == 0
                and scored[1][0] == 0
                and abs(scored[0][1] - scored[1][1]) <= AMBIGUITY_SCORE_MARGIN
            ):
                return EpisodicEvidenceBundle(
                    status=EvidenceBundleStatus.AMBIGUOUS,
                    candidate_count=len(scored),
                    ambiguous=True,
                    reason="competing_threads",
                )
            evidence: list[EpisodicEvidence] = []
            rendered_chars = 0
            item_count = 0
            for (
                anchor,
                _relevance,
                _overlap,
                _participant_count,
                _freshness_rank,
                last_turn_at,
                episode_key,
                row,
                items,
            ) in scored:
                selected_items: list[EpisodicItemEvidence] = []
                source_coverage: set[str] = set()
                for item in items:
                    if item_count >= query.max_items:
                        break
                    text = str(item["item_text"])
                    cost = len(text) + (1 if rendered_chars else 0)
                    if rendered_chars + cost > query.max_chars:
                        continue
                    source_rows = connection.execute(
                        "SELECT turn_key FROM episode_item_sources "
                        "WHERE item_key=? ORDER BY turn_key",
                        (str(item["item_key"]),),
                    ).fetchall()
                    source_coverage.update(str(source[0]) for source in source_rows)
                    selected_items.append(
                        EpisodicItemEvidence(
                            item_key=str(item["item_key"]),
                            kind=EpisodeItemKind(str(item["kind"])),
                            lifecycle=EpisodeItemLifecycle(str(item["lifecycle"])),
                            text=text,
                            source_count=int(item["source_count"]),
                        )
                    )
                    rendered_chars += cost
                    item_count += 1
                if not selected_items:
                    continue
                evidence.append(
                    EpisodicEvidence(
                        episode_key=episode_key,
                        relation=EpisodeRelation.CALLBACK,
                        lifecycle=EpisodeLifecycle(str(row["lifecycle"])),
                        freshness=freshness_for(last_turn_at, query.query_time),
                        assignment_quality=AssignmentQuality(
                            str(row["assignment_quality"])
                        ),
                        projection_state=EpisodeProjectionState(
                            str(row["projection_state"])
                        ),
                        items=tuple(selected_items),
                        source_coverage_count=len(source_coverage),
                        latest_relevant_at=last_turn_at,
                        deletion_key=episode_key,
                    )
                )
                if len(evidence) >= query.max_episodes:
                    break
            if not evidence:
                return EpisodicEvidenceBundle(
                    status=EvidenceBundleStatus.EMPTY,
                    candidate_count=len(scored),
                )
            return EpisodicEvidenceBundle(
                status=EvidenceBundleStatus.SELECTED,
                evidence=tuple(evidence),
                candidate_count=len(scored),
                selected_episode_count=len(evidence),
                selected_item_count=item_count,
                rendered_chars=rendered_chars,
            )
        except (sqlite3.DatabaseError, ValueError, TypeError):
            return EpisodicEvidenceBundle.empty(
                EvidenceBundleStatus.ERROR,
                "store",
            )
        finally:
            connection.close()

    def segmentation_context(
        self,
        *,
        now: float | None = None,
    ) -> SegmentationContext:
        """Load one bounded typed snapshot without exposing private rows."""

        strict_timestamp(time.time() if now is None else now, name="now")
        if not self._path.is_file():
            return SegmentationContext(group_id=self._group_id)
        connection = self._open_read_only()
        try:
            episode_rows = connection.execute(
                "SELECT episode_key,lifecycle,opened_at,last_turn_at,"
                "assignment_quality FROM episodes "
                "ORDER BY last_turn_at DESC,episode_key LIMIT 512"
            ).fetchall()
            keys = tuple(str(row["episode_key"]) for row in episode_rows)
            if not keys:
                return SegmentationContext(group_id=self._group_id)
            placeholders = ",".join("?" for _ in keys)
            participants: dict[str, list[str]] = {key: [] for key in keys}
            turns: dict[str, list[str]] = {key: [] for key in keys}
            for row in connection.execute(
                f"SELECT episode_key,turn_key,speaker_key FROM episode_turns "
                f"WHERE status='active' AND episode_key IN ({placeholders}) "
                "ORDER BY episode_key,observed_at DESC,ordinal DESC",
                keys,
            ):
                episode_key = str(row["episode_key"])
                turn_key = str(row["turn_key"])
                speaker_key = str(row["speaker_key"])
                if len(turns[episode_key]) < 256:
                    turns[episode_key].append(turn_key)
                if (
                    len(participants[episode_key]) < 32
                    and speaker_key not in participants[episode_key]
                ):
                    participants[episode_key].append(speaker_key)
            topics: dict[str, list[str]] = {key: [] for key in keys}
            for row in connection.execute(
                f"SELECT episode_key,token FROM episode_tokens "
                f"WHERE episode_key IN ({placeholders}) "
                "ORDER BY episode_key,token",
                keys,
            ):
                episode_key = str(row["episode_key"])
                token = str(row["token"])
                if len(topics[episode_key]) < 64 and token not in topics[episode_key]:
                    topics[episode_key].append(token)
            unresolved: dict[str, list[str]] = {key: [] for key in keys}
            for row in connection.execute(
                f"SELECT episode_key,item_text FROM episode_items "
                f"WHERE episode_key IN ({placeholders}) AND lifecycle=? "
                "AND kind IN (?,?) ORDER BY episode_key,created_at,item_key",
                (
                    *keys,
                    EpisodeItemLifecycle.ACTIVE.value,
                    EpisodeItemKind.OPEN_QUESTION.value,
                    EpisodeItemKind.COMMITMENT.value,
                ),
            ):
                episode_key = str(row["episode_key"])
                # Snapshots accept bounded lexical terms, not entire projected
                # commitments (which can legitimately contain up to 800 chars).
                for token in lexical_tokens(str(row["item_text"])):
                    if len(unresolved[episode_key]) >= 32:
                        break
                    if token not in unresolved[episode_key]:
                        unresolved[episode_key].append(token)
            return SegmentationContext(
                group_id=self._group_id,
                episodes=tuple(
                    EpisodeSnapshot(
                        group_id=self._group_id,
                        episode_key=str(row["episode_key"]),
                        lifecycle=EpisodeLifecycle(str(row["lifecycle"])),
                        opened_at=float(row["opened_at"]),
                        last_turn_at=float(row["last_turn_at"]),
                        assignment_quality=AssignmentQuality(
                            str(row["assignment_quality"])
                        ),
                        participant_keys=tuple(participants[str(row["episode_key"])]),
                        topic_terms=tuple(topics[str(row["episode_key"])]),
                        turn_keys=tuple(turns[str(row["episode_key"])]),
                        unresolved_terms=tuple(unresolved[str(row["episode_key"])]),
                    )
                    for row in episode_rows
                ),
            )
        finally:
            connection.close()

    def history_excluded_turn_keys(self) -> frozenset[str]:
        """Apply existing forget/disable semantics to the full archive reader.

        Unknown archive messages remain readable. Known deleted/disabled turns,
        episodes and items cannot reappear through a second retrieval path.
        No cache: every history call rereads this overlay.
        """
        if not self._path.is_file():
            return frozenset()
        connection = self._open_read_only()
        try:
            rows = connection.execute(
                "SELECT t.turn_key FROM episode_turns t JOIN episodes e ON e.episode_key=t.episode_key "
                "WHERE t.status!='active' OR e.lifecycle NOT IN ('open','dormant','closed') "
                "OR EXISTS (SELECT 1 FROM episode_items i WHERE i.episode_key=e.episode_key "
                "AND i.lifecycle IN ('deleted','disabled')) "
                "UNION SELECT target_key FROM episode_tombstones WHERE target_kind='turn'"
            ).fetchall()
            return frozenset(str(row[0]) for row in rows)
        finally:
            connection.close()

    def history_sources(self, *, since: float = 0, until: float = 4102444800, limit: int = 10000, episode_key: str = "") -> tuple[EpisodeProjectionTurnSource, ...]:
        """Eligible original turns, never resurrect disabled/deleted memory.

        Item deletion suppresses raw fallback for its episode because an item
        can paraphrase multiple turns. Existing summary retrieval stays granular.
        """
        if not self._path.is_file():
            return ()
        if type(episode_key) is not str:
            return ()
        connection = self._open_read_only()
        try:
            episode_filter = "AND e.episode_key=? " if episode_key else ""
            ordering = "t.observed_at,t.ordinal,t.turn_key" if episode_key else "t.observed_at DESC"
            rows = connection.execute(
                "SELECT t.* FROM episode_turns t JOIN episodes e "
                "ON e.episode_key=t.episode_key "
                "WHERE t.status='active' AND t.candidate_version='episode-turn-v2' "
                "AND t.observed_at>=? AND t.observed_at<=? AND e.lifecycle IN ('open','dormant','closed') "
                "AND NOT EXISTS (SELECT 1 FROM episode_items i WHERE "
                "i.episode_key=e.episode_key AND i.lifecycle IN ('deleted','disabled')) "
                + episode_filter + "ORDER BY " + ordering + " LIMIT ?",
                (since, until, *((episode_key,) if episode_key else ()), max(1, min(50000, limit))),
            ).fetchall()
            return tuple(EpisodeProjectionTurnSource(
                turn_key=row['turn_key'], speaker_key=row['speaker_key'],
                observed_at=float(row['observed_at']), ordinal=int(row['ordinal']),
                direction=EpisodeDirection(row['direction']),
                relation=EpisodeRelation(row['relation']),
                reply_target_turn_key=row['reply_target_turn_key'],
                content_digest=row['content_digest'], candidate_version=row['candidate_version'],
            ) for row in rows)
        finally:
            connection.close()

    def list_private(self, *, limit: int = 100) -> list[dict[str, object]]:
        bounded = max(1, min(500, limit if type(limit) is int else 100))
        connection = self._open_read_only()
        try:
            return [
                dict(row)
                for row in connection.execute(
                    "SELECT * FROM episodes ORDER BY last_turn_at DESC LIMIT ?",
                    (bounded,),
                )
            ]
        finally:
            connection.close()

    def get_episode_private(self, episode_key: str) -> dict[str, object] | None:
        if type(episode_key) is not str or not episode_key:
            return None
        connection = self._open_read_only()
        try:
            episode = connection.execute(
                "SELECT * FROM episodes WHERE episode_key=?",
                (episode_key,),
            ).fetchone()
            if episode is None:
                return None
            return {
                "episode": dict(episode),
                "turns": [
                    dict(row)
                    for row in connection.execute(
                        "SELECT * FROM episode_turns WHERE episode_key=? "
                        "ORDER BY observed_at, ordinal",
                        (episode_key,),
                    )
                ],
                "items": [
                    dict(row)
                    for row in connection.execute(
                        "SELECT * FROM episode_items WHERE episode_key=? "
                        "ORDER BY created_at, item_key",
                        (episode_key,),
                    )
                ],
                "links": [
                    dict(row)
                    for row in connection.execute(
                        "SELECT * FROM episode_links "
                        "WHERE source_episode_key=? OR target_episode_key=? "
                        "ORDER BY created_at",
                        (episode_key, episode_key),
                    )
                ],
            }
        finally:
            connection.close()

    @source_lifetime.invalidates
    def set_enabled(self, episode_key: str, enabled: bool) -> str:
        if type(episode_key) is not str or not episode_key or type(enabled) is not bool:
            return "invalid"
        with self._write_lock:
            connection = self._open_write()
            try:
                connection.execute("BEGIN IMMEDIATE")
                row = connection.execute(
                    "SELECT lifecycle, closed_at FROM episodes WHERE episode_key=?",
                    (episode_key,),
                ).fetchone()
                if row is None:
                    connection.execute("ROLLBACK")
                    return "not_found"
                previous = EpisodeLifecycle(str(row["lifecycle"]))
                if previous is EpisodeLifecycle.DELETED:
                    connection.execute("ROLLBACK")
                    return "deleted"
                if previous is EpisodeLifecycle.SUPERSEDED:
                    connection.execute("ROLLBACK")
                    return "superseded"
                target = (
                    EpisodeLifecycle.CLOSED
                    if enabled and row["closed_at"] is not None
                    else EpisodeLifecycle.DORMANT
                    if enabled
                    else EpisodeLifecycle.DISABLED
                )
                connection.execute(
                    "UPDATE episodes SET lifecycle=?, updated_at=? WHERE episode_key=?",
                    (target.value, time.time(), episode_key),
                )
                if not enabled:
                    connection.execute(
                        "DELETE FROM episode_tokens WHERE episode_key=?",
                        (episode_key,),
                    )
                else:
                    self._replace_tokens(connection, episode_key)
                connection.execute("COMMIT")
                return "enabled" if enabled else "disabled"
            except Exception:
                if connection.in_transaction:
                    connection.execute("ROLLBACK")
                raise
            finally:
                connection.close()

    @source_lifetime.invalidates
    def delete_item(
        self,
        item_key: str,
        *,
        reason: str = "admin",
        at: float | None = None,
    ) -> str:
        if type(item_key) is not str or not item_key:
            return "invalid"
        current = strict_timestamp(time.time() if at is None else at, name="at")
        with self._write_lock:
            connection = self._open_write()
            try:
                connection.execute("BEGIN IMMEDIATE")
                row = connection.execute(
                    "SELECT episode_key, kind, item_text, lifecycle "
                    "FROM episode_items WHERE item_key=?",
                    (item_key,),
                ).fetchone()
                if row is None:
                    connection.execute("ROLLBACK")
                    return "not_found"
                if str(row["lifecycle"]) == EpisodeItemLifecycle.DELETED.value:
                    connection.execute("ROLLBACK")
                    return "deleted"
                signature = _item_signature(
                    str(row["episode_key"]),
                    str(row["kind"]),
                    str(row["item_text"]),
                )
                self._insert_tombstone(
                    connection,
                    "item",
                    signature,
                    current,
                    reason,
                )
                connection.execute(
                    "UPDATE episode_items SET lifecycle=?, resolved_at=? "
                    "WHERE item_key=?",
                    (EpisodeItemLifecycle.DELETED.value, current, item_key),
                )
                self._replace_tokens(connection, str(row["episode_key"]))
                connection.execute("COMMIT")
                return "deleted"
            except Exception:
                if connection.in_transaction:
                    connection.execute("ROLLBACK")
                raise
            finally:
                connection.close()

    @source_lifetime.invalidates
    def delete_episode(
        self,
        episode_key: str,
        *,
        reason: str = "admin",
        at: float | None = None,
    ) -> str:
        if type(episode_key) is not str or not episode_key:
            return "invalid"
        current = strict_timestamp(time.time() if at is None else at, name="at")
        with self._write_lock:
            connection = self._open_write()
            try:
                connection.execute("BEGIN IMMEDIATE")
                row = connection.execute(
                    "SELECT lifecycle FROM episodes WHERE episode_key=?",
                    (episode_key,),
                ).fetchone()
                if row is None:
                    connection.execute("ROLLBACK")
                    return "not_found"
                if str(row["lifecycle"]) == EpisodeLifecycle.DELETED.value:
                    connection.execute("ROLLBACK")
                    return "deleted"
                self._insert_tombstone(
                    connection,
                    "episode",
                    episode_key,
                    current,
                    reason,
                )
                for turn in connection.execute(
                    "SELECT turn_key FROM episode_turns WHERE episode_key=?",
                    (episode_key,),
                ):
                    self._insert_tombstone(
                        connection,
                        "turn",
                        str(turn[0]),
                        current,
                        reason,
                    )
                for item in connection.execute(
                    "SELECT kind, item_text FROM episode_items WHERE episode_key=?",
                    (episode_key,),
                ):
                    self._insert_tombstone(
                        connection,
                        "item",
                        _item_signature(episode_key, str(item[0]), str(item[1])),
                        current,
                        reason,
                    )
                connection.execute(
                    "UPDATE episode_turns SET status='deleted' WHERE episode_key=?",
                    (episode_key,),
                )
                connection.execute(
                    "UPDATE episode_items SET lifecycle=?, resolved_at=? "
                    "WHERE episode_key=?",
                    (
                        EpisodeItemLifecycle.DELETED.value,
                        current,
                        episode_key,
                    ),
                )
                connection.execute(
                    "UPDATE episodes SET lifecycle=?, closed_at=COALESCE(closed_at,?), "
                    "updated_at=? WHERE episode_key=?",
                    (
                        EpisodeLifecycle.DELETED.value,
                        current,
                        current,
                        episode_key,
                    ),
                )
                connection.execute(
                    "DELETE FROM episode_tokens WHERE episode_key=?",
                    (episode_key,),
                )
                self._refresh_episode_counts(connection, episode_key, current)
                connection.execute("COMMIT")
                return "deleted"
            except Exception:
                if connection.in_transaction:
                    connection.execute("ROLLBACK")
                raise
            finally:
                connection.close()

    @source_lifetime.invalidates
    def delete_participant(
        self,
        speaker_key: str,
        *,
        reason: str = "participant",
        at: float | None = None,
    ) -> int:
        if type(speaker_key) is not str or not speaker_key:
            return 0
        current = strict_timestamp(time.time() if at is None else at, name="at")
        with self._write_lock:
            connection = self._open_write()
            try:
                connection.execute("BEGIN IMMEDIATE")
                turns = connection.execute(
                    "SELECT turn_key, episode_key FROM episode_turns "
                    "WHERE speaker_key=? AND status='active'",
                    (speaker_key,),
                ).fetchall()
                affected_episodes = {str(row["episode_key"]) for row in turns}
                for turn in turns:
                    turn_key = str(turn["turn_key"])
                    self._insert_tombstone(
                        connection,
                        "turn",
                        turn_key,
                        current,
                        reason,
                    )
                    item_rows = connection.execute(
                        "SELECT i.item_key, i.episode_key, i.kind, i.item_text "
                        "FROM episode_items i JOIN episode_item_sources s "
                        "ON s.item_key=i.item_key WHERE s.turn_key=?",
                        (turn_key,),
                    ).fetchall()
                    for item in item_rows:
                        self._insert_tombstone(
                            connection,
                            "item",
                            _item_signature(
                                str(item["episode_key"]),
                                str(item["kind"]),
                                str(item["item_text"]),
                            ),
                            current,
                            reason,
                        )
                        connection.execute(
                            "UPDATE episode_items SET lifecycle=?, resolved_at=? "
                            "WHERE item_key=?",
                            (
                                EpisodeItemLifecycle.DELETED.value,
                                current,
                                str(item["item_key"]),
                            ),
                        )
                    connection.execute(
                        "UPDATE episode_turns SET status='deleted' WHERE turn_key=?",
                        (turn_key,),
                    )
                    connection.execute(
                        "DELETE FROM episode_tokens WHERE source_category=?",
                        (f"turn:{turn_key}",),
                    )
                for episode_key in affected_episodes:
                    self._refresh_episode_counts(connection, episode_key, current)
                    remaining = int(
                        connection.execute(
                            "SELECT source_turn_count FROM episodes WHERE episode_key=?",
                            (episode_key,),
                        ).fetchone()[0]
                    )
                    if remaining == 0:
                        self._insert_tombstone(
                            connection,
                            "episode",
                            episode_key,
                            current,
                            reason,
                        )
                        connection.execute(
                            "UPDATE episodes SET lifecycle=?, updated_at=? "
                            "WHERE episode_key=?",
                            (
                                EpisodeLifecycle.DELETED.value,
                                current,
                                episode_key,
                            ),
                        )
                    self._replace_tokens(connection, episode_key)
                connection.execute("COMMIT")
                return len(turns)
            except Exception:
                if connection.in_transaction:
                    connection.execute("ROLLBACK")
                raise
            finally:
                connection.close()

    @staticmethod
    def _replace_tokens(
        connection: sqlite3.Connection,
        episode_key: str,
    ) -> None:
        connection.execute(
            "DELETE FROM episode_tokens WHERE episode_key=? AND source_category='projection'",
            (episode_key,),
        )
        episode = connection.execute(
            "SELECT lifecycle, projection_state, active_revision_key "
            "FROM episodes WHERE episode_key=?",
            (episode_key,),
        ).fetchone()
        if (
            episode is None
            or str(episode["lifecycle"]) not in _RETRIEVABLE_LIFECYCLES
            or str(episode["projection_state"])
            != EpisodeProjectionState.VALIDATED.value
            or not episode["active_revision_key"]
        ):
            return
        rows = connection.execute(
            "SELECT item_text FROM episode_items WHERE episode_key=? "
            "AND revision_key=? AND lifecycle=?",
            (
                episode_key,
                str(episode["active_revision_key"]),
                EpisodeItemLifecycle.ACTIVE.value,
            ),
        ).fetchall()
        connection.executemany(
            "INSERT INTO episode_tokens VALUES (?,?,?)",
            (
                (episode_key, token, "projection")
                for token in lexical_tokens(*(str(row[0]) for row in rows))
            ),
        )

    def rebuild_tokens(self) -> int:
        with self._write_lock:
            connection = self._open_write()
            try:
                connection.execute("BEGIN IMMEDIATE")
                connection.execute("DELETE FROM episode_tokens WHERE source_category='projection'")
                keys = [
                    str(row[0])
                    for row in connection.execute(
                        "SELECT episode_key FROM episodes WHERE lifecycle IN (?,?) "
                        "AND projection_state=?",
                        (
                            EpisodeLifecycle.DORMANT.value,
                            EpisodeLifecycle.CLOSED.value,
                            EpisodeProjectionState.VALIDATED.value,
                        ),
                    )
                ]
                for episode_key in keys:
                    self._replace_tokens(connection, episode_key)
                connection.execute("COMMIT")
                return len(keys)
            except Exception:
                if connection.in_transaction:
                    connection.execute("ROLLBACK")
                raise
            finally:
                connection.close()

    def set_index_state(
        self,
        source: str,
        checkpoint: str,
        segmenter_version: str,
        projector_version: str,
        rebuild_state: str,
        *,
        at: float | None = None,
        commit_allowed: Callable[[], bool] | None = None,
    ) -> bool:
        values = tuple(
            strict_text(value, name=name, maximum=160)
            for value, name in (
                (source, "source"),
                (checkpoint, "checkpoint"),
                (segmenter_version, "segmenter_version"),
                (projector_version, "projector_version"),
                (rebuild_state, "rebuild_state"),
            )
        )
        current = strict_timestamp(time.time() if at is None else at, name="at")
        may_commit = commit_allowed or (lambda: True)
        with self._write_lock:
            connection = self._open_write()
            try:
                if not may_commit():
                    return False
                connection.execute(
                    "INSERT INTO index_state VALUES (?,?,?,?,?,?) "
                    "ON CONFLICT(source) DO UPDATE SET "
                    "checkpoint=excluded.checkpoint, "
                    "segmenter_version=excluded.segmenter_version, "
                    "projector_version=excluded.projector_version, "
                    "rebuild_state=excluded.rebuild_state, "
                    "updated_at=excluded.updated_at",
                    (*values, current),
                )
                return True
            finally:
                connection.close()

    def get_index_state(self, source: str) -> EpisodicIndexState | None:
        try:
            source_value = strict_text(source, name="source", maximum=160)
        except (TypeError, ValueError):
            return None
        if not self._path.is_file():
            return None
        connection = self._open_read_only()
        try:
            row = connection.execute(
                "SELECT source,checkpoint,segmenter_version,projector_version,"
                "rebuild_state,updated_at FROM index_state WHERE source=?",
                (source_value,),
            ).fetchone()
            if row is None:
                return None
            return EpisodicIndexState(
                source=str(row["source"]),
                checkpoint=str(row["checkpoint"]),
                segmenter_version=str(row["segmenter_version"]),
                projector_version=str(row["projector_version"]),
                rebuild_state=str(row["rebuild_state"]),
                updated_at=float(row["updated_at"]),
            )
        finally:
            connection.close()

    def export_private(self) -> dict[str, object]:
        connection = self._open_read_only()
        try:
            return {
                "schema_version": SCHEMA_VERSION,
                "episodes": [
                    dict(row)
                    for row in connection.execute(
                        "SELECT * FROM episodes ORDER BY episode_key"
                    )
                ],
                "turns": [
                    dict(row)
                    for row in connection.execute(
                        "SELECT * FROM episode_turns ORDER BY turn_key"
                    )
                ],
                "items": [
                    dict(row)
                    for row in connection.execute(
                        "SELECT * FROM episode_items ORDER BY item_key"
                    )
                ],
                "item_sources": [
                    dict(row)
                    for row in connection.execute(
                        "SELECT * FROM episode_item_sources "
                        "ORDER BY item_key, turn_key"
                    )
                ],
                "links": [
                    dict(row)
                    for row in connection.execute(
                        "SELECT * FROM episode_links "
                        "ORDER BY source_episode_key, target_episode_key"
                    )
                ],
                "tombstones": [
                    dict(row)
                    for row in connection.execute(
                        "SELECT * FROM episode_tombstones ORDER BY tombstone_key"
                    )
                ],
                "index_state": [
                    dict(row)
                    for row in connection.execute(
                        "SELECT * FROM index_state ORDER BY source"
                    )
                ],
            }
        finally:
            connection.close()

    def backup_to(self, target: Path) -> None:
        if (
            not isinstance(target, Path)
            or target.exists()
            or target.parent != self._directory
        ):
            raise ValueError("invalid backup target")
        source = self._open_read_only()
        descriptor = os.open(
            target,
            os.O_WRONLY | os.O_CREAT | os.O_EXCL,
            0o600,
        )
        os.close(descriptor)
        destination = sqlite3.connect(target)
        try:
            source.backup(destination)
            destination.commit()
            os.chmod(target, 0o600)
        except Exception:
            destination.close()
            source.close()
            target.unlink(missing_ok=True)
            raise
        destination.close()
        source.close()

    @source_lifetime.invalidates
    def reset(self) -> str:
        with self._write_lock:
            self._validate_directory(create=False)
            self._validate_database(allow_missing=True)
            removed = False
            for candidate in (
                Path(str(self._path) + "-wal"),
                Path(str(self._path) + "-shm"),
                self._path,
            ):
                try:
                    metadata = os.lstat(candidate)
                except FileNotFoundError:
                    continue
                if (
                    not stat.S_ISREG(metadata.st_mode)
                    or metadata.st_nlink != 1
                ):
                    raise sqlite3.OperationalError("unsafe storage")
                candidate.unlink()
                removed = True
            return "reset" if removed else "missing"

    def diagnostics(self) -> EpisodicRepositoryDiagnostics:
        if not self._path.exists():
            return EpisodicRepositoryDiagnostics(
                "missing",
                SCHEMA_VERSION,
                0,
                0,
                0,
                0,
                0,
                0,
                0,
                0,
                0,
            )
        try:
            connection = self._open_read_only()
            try:
                counts = {
                    str(row[0]): int(row[1])
                    for row in connection.execute(
                        "SELECT lifecycle, COUNT(*) FROM episodes "
                        "GROUP BY lifecycle"
                    )
                }
                return EpisodicRepositoryDiagnostics(
                    status="healthy",
                    schema_version=SCHEMA_VERSION,
                    episode_count=sum(counts.values()),
                    turn_count=int(
                        connection.execute(
                            "SELECT COUNT(*) FROM episode_turns"
                        ).fetchone()[0]
                    ),
                    item_count=int(
                        connection.execute(
                            "SELECT COUNT(*) FROM episode_items"
                        ).fetchone()[0]
                    ),
                    open_count=counts.get(EpisodeLifecycle.OPEN.value, 0),
                    dormant_count=counts.get(EpisodeLifecycle.DORMANT.value, 0),
                    closed_count=counts.get(EpisodeLifecycle.CLOSED.value, 0),
                    disabled_count=counts.get(EpisodeLifecycle.DISABLED.value, 0),
                    deleted_count=counts.get(EpisodeLifecycle.DELETED.value, 0),
                    tombstone_count=int(
                        connection.execute(
                            "SELECT COUNT(*) FROM episode_tombstones"
                        ).fetchone()[0]
                    ),
                )
            finally:
                connection.close()
        except Exception:
            return EpisodicRepositoryDiagnostics(
                "unhealthy",
                SCHEMA_VERSION,
                0,
                0,
                0,
                0,
                0,
                0,
                0,
                0,
                0,
            )
