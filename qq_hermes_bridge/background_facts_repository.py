"""Private transactional SQLite repository for one group's learned facts."""
from __future__ import annotations

from . import source_lifetime

import hashlib
import json
import math
import os
import re
import sqlite3
import stat
import threading
import time
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from typing import Callable
from urllib.parse import quote

from .memory_assertion_repository import AssertionRepositoryMixin, TABLE_COLUMNS as ASSERTION_COLUMNS, SCHEMA_SQL, invalidate
from .memory_assertions import PREDICATES, encode

from .background_facts_contracts import (
    BackgroundEvidence,
    BackgroundEvidenceBundle,
    BackgroundQuery,
    ClaimPolarity,
    ConfidenceComponents,
    ConfidenceScoredFact,
    EvidenceAuthority,
    EvidenceSource,
    ExtractionCertainty,
    FactKind,
    FactLifecycle,
    FactObservation,
    Freshness,
    MIN_ELIGIBLE_CONFIDENCE,
    confidence_is_eligible,
)


SCHEMA_VERSION = 2
DATABASE_FILENAME = "background_facts.sqlite3"
MAX_FACT_ROWS = 50_000
MAX_OBSERVATION_ROWS = 200_000
_TOKEN_RE = re.compile(r"[a-z0-9_\-]{2,}|[\u3400-\u9fff]+", re.IGNORECASE)

_TABLE_COLUMNS = {
    "schema_meta": ("key", "value"),
    "fact_observations": (
        "observation_key", "fact_key", "subject_key", "subject_text", "predicate",
        "object_text", "kind", "polarity", "speaker_key", "source_turn_key",
        "observed_at", "extractor_confidence", "certainty", "self_claim",
        "correction", "extractor_version", "status", "expires_at",
    ),
    "facts": (
        "fact_key", "subject_key", "subject_text", "predicate", "canonical_object",
        "kind", "confidence", "lifecycle", "positive_observations",
        "negative_observations", "distinct_speakers", "mean_extractor_confidence",
        "explicit_ratio", "uncertainty_ratio", "self_claim", "correction",
        "active_conflicts", "first_seen", "last_seen", "eligible_since",
        "expires_at", "superseded_by",
    ),
    "fact_support": ("fact_key", "observation_key", "weight"),
    "fact_contradictions": (
        "left_fact_key", "right_fact_key", "relation", "first_seen", "last_seen", "resolution",
    ),
    "fact_tombstones": (
        "tombstone_key", "subject_key", "predicate", "object_key", "created_at", "reason",
    ),
    "fact_tokens": ("fact_key", "token"),
    "index_state": ("source", "checkpoint", "extractor_version", "updated_at"),
}
_LEGACY_COLUMNS = dict(_TABLE_COLUMNS)
_TABLE_COLUMNS.update(ASSERTION_COLUMNS)


@dataclass(frozen=True, slots=True)
class FactStoreResult:
    status: str
    fact_key: str = ""
    confidence: float = 0.0
    lifecycle: str = ""


@dataclass(frozen=True, slots=True)
class RepositoryDiagnostics:
    status: str
    schema_version: int
    fact_count: int
    observation_count: int
    eligible_count: int
    contradicted_count: int
    disabled_count: int
    deleted_count: int
    tombstone_count: int


def _canonical_text(value: str) -> str:
    return " ".join(unicodedata.normalize("NFKC", value).casefold().split())


def _stable_key(*parts: str) -> str:
    payload = "\x1f".join(_canonical_text(part) for part in parts).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def _fact_key(observation: FactObservation) -> str:
    return _stable_key(observation.subject_key, observation.predicate, observation.object_text)


def _tombstone_key(subject_key: str, predicate: str, object_text: str) -> str:
    return _stable_key("tombstone", subject_key, predicate, object_text)


def lexical_tokens(*values: str) -> tuple[str, ...]:
    tokens: set[str] = set()
    for value in values:
        normalized = _canonical_text(value)
        for match in _TOKEN_RE.findall(normalized):
            if re.fullmatch(r"[\u3400-\u9fff]+", match):
                tokens.update(match)
                tokens.update(match[index:index + 2] for index in range(max(0, len(match) - 1)))
            else:
                tokens.add(match[:64])
            if len(tokens) >= 128:
                break
        if len(tokens) >= 128:
            break
    return tuple(sorted(token for token in tokens if token))[:128]


def freshness_for(expires_at: float | None, last_seen: float, now: float) -> Freshness:
    if expires_at is None:
        return Freshness.TIMELESS
    remaining = expires_at - now
    if remaining <= 0:
        return Freshness.EXPIRED
    if remaining <= 7 * 86400:
        return Freshness.STALE
    if remaining <= 30 * 86400:
        return Freshness.AGING
    return Freshness.ACTIVE


def confidence_from_components(components: ConfidenceComponents) -> float:
    """Recompute confidence locally; a single third-party claim stays below 0.60."""
    if type(components) is not ConfidenceComponents:
        raise TypeError("components must be ConfidenceComponents")
    positive = max(0, min(10_000, components.positive_observations))
    negative = max(0, min(10_000, components.negative_observations))
    diversity = max(0, min(256, components.distinct_speakers))
    mean = components.mean_extractor_confidence
    explicit = components.explicit_ratio
    uncertain = components.uncertainty_ratio
    if not all(type(value) is float and math.isfinite(value) for value in (mean, explicit, uncertain)):
        return 0.0
    score = 0.19
    score += 0.25 * max(0.0, min(1.0, mean))
    score += 0.15 * max(0.0, min(1.0, explicit))
    score += 0.20 if components.self_claim else 0.0
    score += 0.10 if components.correction else 0.0
    score += 0.10 * min(1.0, max(0, diversity - 1) / 2.0)
    score += 0.10 * min(1.0, math.log2(max(1, positive)) / 3.0)
    score -= 0.25 * max(0.0, min(1.0, uncertain))
    score -= 0.30 * (negative / max(1, positive + negative))
    score -= 0.15 * min(1.0, max(0, components.active_conflicts))
    return round(max(0.0, min(1.0, score)), 6)


class BackgroundFactRepository(AssertionRepositoryMixin):
    """Short-lived connections plus a per-group process write lock."""

    def __init__(self, group_directory: Path) -> None:
        if not isinstance(group_directory, Path):
            raise TypeError("group_directory must be Path")
        self._directory = group_directory
        self._path = group_directory / DATABASE_FILENAME
        self._write_lock = threading.Lock()

    @property
    def database_path(self) -> Path:
        return self._path

    def _validate_directory(self, *, create: bool) -> None:
        if create:
            self._directory.mkdir(mode=0o700, parents=True, exist_ok=True)
        metadata = os.lstat(self._directory)
        if not stat.S_ISDIR(metadata.st_mode) or stat.S_ISLNK(metadata.st_mode):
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
        if not stat.S_ISREG(metadata.st_mode) or stat.S_ISLNK(metadata.st_mode) or metadata.st_nlink != 1:
            raise sqlite3.OperationalError("unsafe storage")
        if hasattr(os, "getuid") and metadata.st_uid != os.getuid():
            raise sqlite3.OperationalError("unsafe storage")
        if stat.S_IMODE(metadata.st_mode) & 0o077:
            raise sqlite3.OperationalError("unsafe storage")

    def _enforce_family_modes(self) -> None:
        for candidate in (self._path, Path(str(self._path) + "-wal"), Path(str(self._path) + "-shm")):
            try:
                metadata = os.lstat(candidate)
            except FileNotFoundError:
                continue
            if stat.S_ISREG(metadata.st_mode) and metadata.st_nlink == 1:
                os.chmod(candidate, 0o600)

    def _open_write(self) -> sqlite3.Connection:
        self._validate_directory(create=True)
        self._validate_database(allow_missing=True)
        connection = sqlite3.connect(self._path, timeout=3.0, isolation_level=None)
        try:
            connection.row_factory = sqlite3.Row
            connection.execute("PRAGMA busy_timeout=3000")
            connection.execute("PRAGMA foreign_keys=ON")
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
            self._require_schema(connection)
            return connection
        except Exception:
            connection.close()
            raise

    @staticmethod
    def _table_names(connection: sqlite3.Connection) -> set[str]:
        return {
            str(row[0])
            for row in connection.execute("SELECT name FROM sqlite_master WHERE type='table'")
            if not str(row[0]).startswith("sqlite_")
        }

    @staticmethod
    def _require_schema(connection: sqlite3.Connection, expected_version: int | None = None) -> None:
        version = int(connection.execute("PRAGMA user_version").fetchone()[0])
        if version not in (1, SCHEMA_VERSION) or (expected_version is not None and version != expected_version):
            raise sqlite3.DatabaseError("invalid schema")
        meta = connection.execute("SELECT key, value FROM schema_meta").fetchall()
        if [(str(row[0]), str(row[1])) for row in meta] != [("schema_version", str(version))]:
            raise sqlite3.DatabaseError("invalid schema")
        expected_columns = _LEGACY_COLUMNS if version == 1 else _TABLE_COLUMNS
        if BackgroundFactRepository._table_names(connection) != set(expected_columns):
            raise sqlite3.DatabaseError("invalid schema")
        views_or_triggers = connection.execute(
            "SELECT 1 FROM sqlite_master WHERE type IN ('view','trigger') LIMIT 1"
        ).fetchone()
        if views_or_triggers is not None:
            raise sqlite3.DatabaseError("invalid schema")
        for table, expected in expected_columns.items():
            columns = tuple(str(row[1]) for row in connection.execute(f"PRAGMA table_info({table})"))
            if columns != expected:
                raise sqlite3.DatabaseError("invalid schema")

    @staticmethod
    def _ensure_schema(connection: sqlite3.Connection) -> None:
        version = int(connection.execute("PRAGMA user_version").fetchone()[0])
        tables = BackgroundFactRepository._table_names(connection)
        if version == 0 and not tables:
            connection.executescript(
                """
                BEGIN IMMEDIATE;
                CREATE TABLE schema_meta (key TEXT PRIMARY KEY, value TEXT NOT NULL) WITHOUT ROWID;
                INSERT INTO schema_meta(key, value) VALUES ('schema_version', '1');
                CREATE TABLE fact_observations (
                    observation_key TEXT PRIMARY KEY, fact_key TEXT NOT NULL, subject_key TEXT NOT NULL,
                    subject_text TEXT NOT NULL, predicate TEXT NOT NULL, object_text TEXT NOT NULL,
                    kind TEXT NOT NULL, polarity TEXT NOT NULL, speaker_key TEXT NOT NULL,
                    source_turn_key TEXT NOT NULL, observed_at REAL NOT NULL,
                    extractor_confidence REAL NOT NULL, certainty TEXT NOT NULL,
                    self_claim INTEGER NOT NULL, correction INTEGER NOT NULL,
                    extractor_version TEXT NOT NULL, status TEXT NOT NULL, expires_at REAL
                ) WITHOUT ROWID;
                CREATE TABLE facts (
                    fact_key TEXT PRIMARY KEY, subject_key TEXT NOT NULL, subject_text TEXT NOT NULL,
                    predicate TEXT NOT NULL, canonical_object TEXT NOT NULL, kind TEXT NOT NULL,
                    confidence REAL NOT NULL, lifecycle TEXT NOT NULL,
                    positive_observations INTEGER NOT NULL, negative_observations INTEGER NOT NULL,
                    distinct_speakers INTEGER NOT NULL, mean_extractor_confidence REAL NOT NULL,
                    explicit_ratio REAL NOT NULL, uncertainty_ratio REAL NOT NULL,
                    self_claim INTEGER NOT NULL, correction INTEGER NOT NULL,
                    active_conflicts INTEGER NOT NULL, first_seen REAL NOT NULL, last_seen REAL NOT NULL,
                    eligible_since REAL, expires_at REAL, superseded_by TEXT
                ) WITHOUT ROWID;
                CREATE TABLE fact_support (
                    fact_key TEXT NOT NULL, observation_key TEXT NOT NULL, weight REAL NOT NULL,
                    PRIMARY KEY(fact_key, observation_key),
                    FOREIGN KEY(fact_key) REFERENCES facts(fact_key) ON DELETE CASCADE,
                    FOREIGN KEY(observation_key) REFERENCES fact_observations(observation_key) ON DELETE CASCADE
                ) WITHOUT ROWID;
                CREATE TABLE fact_contradictions (
                    left_fact_key TEXT NOT NULL, right_fact_key TEXT NOT NULL, relation TEXT NOT NULL,
                    first_seen REAL NOT NULL, last_seen REAL NOT NULL, resolution TEXT NOT NULL,
                    PRIMARY KEY(left_fact_key, right_fact_key),
                    FOREIGN KEY(left_fact_key) REFERENCES facts(fact_key) ON DELETE CASCADE,
                    FOREIGN KEY(right_fact_key) REFERENCES facts(fact_key) ON DELETE CASCADE
                ) WITHOUT ROWID;
                CREATE TABLE fact_tombstones (
                    tombstone_key TEXT PRIMARY KEY, subject_key TEXT NOT NULL, predicate TEXT NOT NULL,
                    object_key TEXT NOT NULL, created_at REAL NOT NULL, reason TEXT NOT NULL
                ) WITHOUT ROWID;
                CREATE TABLE fact_tokens (
                    fact_key TEXT NOT NULL, token TEXT NOT NULL,
                    PRIMARY KEY(fact_key, token),
                    FOREIGN KEY(fact_key) REFERENCES facts(fact_key) ON DELETE CASCADE
                ) WITHOUT ROWID;
                CREATE TABLE index_state (
                    source TEXT PRIMARY KEY, checkpoint TEXT NOT NULL,
                    extractor_version TEXT NOT NULL, updated_at REAL NOT NULL
                ) WITHOUT ROWID;
                CREATE INDEX facts_subject_predicate_idx ON facts(subject_key, predicate);
                CREATE INDEX facts_eligibility_idx ON facts(lifecycle, confidence, last_seen);
                CREATE INDEX observations_fact_idx ON fact_observations(fact_key, observed_at);
                CREATE INDEX tokens_token_idx ON fact_tokens(token, fact_key);
                PRAGMA user_version=1;
                COMMIT;
                """
            )
        if int(connection.execute("PRAGMA user_version").fetchone()[0]) == 1:
            BackgroundFactRepository._require_schema(connection, 1)
            connection.execute("BEGIN IMMEDIATE")
            try:
                for statement in SCHEMA_SQL:
                    connection.execute(statement)
                for predicate in PREDICATES:
                    connection.execute("INSERT INTO assertion_predicates VALUES (?,?)", (predicate["name"], encode(predicate)))
                connection.execute("UPDATE schema_meta SET value='2' WHERE key='schema_version'")
                connection.execute("PRAGMA user_version=2")
                BackgroundFactRepository._require_schema(connection, 2)
                connection.execute("COMMIT")
            except BaseException:
                if connection.in_transaction:
                    connection.execute("ROLLBACK")
                raise
        BackgroundFactRepository._require_schema(connection, 2)

    @staticmethod
    def _component_rows(connection: sqlite3.Connection, fact_key: str) -> list[sqlite3.Row]:
        return connection.execute(
            """SELECT o.* FROM fact_observations o
               JOIN fact_support s ON s.observation_key=o.observation_key
               WHERE s.fact_key=? AND o.status='active' ORDER BY o.observed_at, o.observation_key""",
            (fact_key,),
        ).fetchall()

    @staticmethod
    def _active_conflicts(connection: sqlite3.Connection, fact_key: str) -> int:
        return int(connection.execute(
            """SELECT COUNT(*) FROM fact_contradictions
               WHERE (left_fact_key=? OR right_fact_key=?) AND resolution='active'""",
            (fact_key, fact_key),
        ).fetchone()[0])

    @classmethod
    def _recompute_fact(cls, connection: sqlite3.Connection, fact_key: str, now: float) -> None:
        fact = connection.execute("SELECT * FROM facts WHERE fact_key=?", (fact_key,)).fetchone()
        if fact is None:
            return
        rows = cls._component_rows(connection, fact_key)
        positive_rows = [row for row in rows if row["polarity"] in {ClaimPolarity.SUPPORTS.value, ClaimPolarity.CORRECTION.value}]
        negative_rows = [row for row in rows if row["polarity"] in {ClaimPolarity.CONTRADICTS.value, ClaimPolarity.RETRACTS.value}]
        positive = len(positive_rows)
        negative = len(negative_rows)
        speakers = len({str(row["speaker_key"]) for row in positive_rows})
        mean = round(sum(float(row["extractor_confidence"]) for row in positive_rows) / max(1, positive), 6)
        explicit_ratio = round(sum(row["certainty"] == ExtractionCertainty.EXPLICIT.value for row in positive_rows) / max(1, positive), 6)
        uncertainty_ratio = round(sum(row["certainty"] == ExtractionCertainty.UNCERTAIN.value for row in positive_rows) / max(1, positive), 6)
        self_claim = any(bool(row["self_claim"]) for row in positive_rows)
        correction = any(bool(row["correction"]) or row["polarity"] == ClaimPolarity.CORRECTION.value for row in positive_rows)
        conflicts = cls._active_conflicts(connection, fact_key)
        components = ConfidenceComponents(
            positive_observations=positive,
            negative_observations=negative,
            distinct_speakers=speakers,
            mean_extractor_confidence=float(mean),
            explicit_ratio=float(explicit_ratio),
            uncertainty_ratio=float(uncertainty_ratio),
            self_claim=self_claim,
            correction=correction,
            active_conflicts=conflicts,
        )
        confidence = confidence_from_components(components) if positive else 0.0
        existing = FactLifecycle(str(fact["lifecycle"]))
        freshness = freshness_for(fact["expires_at"], float(fact["last_seen"]), now)
        if existing in {FactLifecycle.DISABLED, FactLifecycle.DELETED, FactLifecycle.SUPERSEDED}:
            lifecycle = existing
        elif conflicts or negative:
            lifecycle = FactLifecycle.CONTRADICTED
        elif confidence_is_eligible(confidence) and freshness is not Freshness.EXPIRED:
            lifecycle = FactLifecycle.ELIGIBLE
        else:
            lifecycle = FactLifecycle.CANDIDATE
        eligible_since = fact["eligible_since"]
        if lifecycle is FactLifecycle.ELIGIBLE and eligible_since is None:
            eligible_since = now
        elif lifecycle is not FactLifecycle.ELIGIBLE:
            eligible_since = None
        connection.execute(
            """UPDATE facts SET confidence=?, lifecycle=?, positive_observations=?,
               negative_observations=?, distinct_speakers=?, mean_extractor_confidence=?,
               explicit_ratio=?, uncertainty_ratio=?, self_claim=?, correction=?,
               active_conflicts=?, eligible_since=? WHERE fact_key=?""",
            (
                confidence, lifecycle.value, positive, negative, speakers, mean,
                explicit_ratio, uncertainty_ratio, int(self_claim), int(correction),
                conflicts, eligible_since, fact_key,
            ),
        )
        cls._replace_tokens(connection, fact_key, enabled=lifecycle is FactLifecycle.ELIGIBLE)

    @staticmethod
    def _replace_tokens(connection: sqlite3.Connection, fact_key: str, *, enabled: bool) -> None:
        connection.execute("DELETE FROM fact_tokens WHERE fact_key=?", (fact_key,))
        if not enabled:
            return
        row = connection.execute(
            "SELECT subject_text, predicate, canonical_object FROM facts WHERE fact_key=?", (fact_key,)
        ).fetchone()
        if row is None:
            return
        connection.executemany(
            "INSERT INTO fact_tokens(fact_key, token) VALUES (?, ?)",
            ((fact_key, token) for token in lexical_tokens(str(row[0]), str(row[1]), str(row[2]))),
        )

    def store_observation(
        self, observation: FactObservation, *, commit_allowed: Callable[[], bool] | None = None,
    ) -> FactStoreResult:
        if type(observation) is not FactObservation:
            return FactStoreResult("invalid")
        fact_key = _fact_key(observation)
        tombstone = _tombstone_key(observation.subject_key, observation.predicate, observation.object_text)
        may_commit = commit_allowed or (lambda: True)
        with self._write_lock:
            connection = self._open_write()
            try:
                connection.execute("BEGIN IMMEDIATE")
                if not may_commit():
                    connection.execute("ROLLBACK")
                    return FactStoreResult("cancelled")
                if connection.execute(
                    "SELECT 1 FROM fact_observations WHERE observation_key=?", (observation.observation_key,)
                ).fetchone() is not None:
                    connection.execute("ROLLBACK")
                    return FactStoreResult("duplicate", fact_key=fact_key)
                if connection.execute(
                    "SELECT 1 FROM fact_tombstones WHERE tombstone_key=?", (tombstone,)
                ).fetchone() is not None or connection.execute(
                    "SELECT 1 FROM assertion_tombstones WHERE target=?",
                    ("subject:" + observation.subject_key,),
                ).fetchone() is not None:
                    connection.execute("ROLLBACK")
                    return FactStoreResult("tombstoned", fact_key=fact_key)
                fact_count = int(connection.execute("SELECT COUNT(*) FROM facts").fetchone()[0])
                observation_count = int(connection.execute("SELECT COUNT(*) FROM fact_observations").fetchone()[0])
                if fact_count >= MAX_FACT_ROWS or observation_count >= MAX_OBSERVATION_ROWS:
                    connection.execute("ROLLBACK")
                    return FactStoreResult("capacity")
                expires_at = observation.expires_at
                connection.execute(
                    """INSERT INTO fact_observations VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                    (
                        observation.observation_key, fact_key, observation.subject_key,
                        observation.subject_text, observation.predicate, observation.object_text,
                        observation.kind.value, observation.polarity.value, observation.speaker_key,
                        observation.source_turn_key, observation.observed_at,
                        observation.extractor_confidence, observation.certainty.value,
                        int(observation.self_claim), int(observation.correction),
                        observation.extractor_version, "active", expires_at,
                    ),
                )
                positive = observation.polarity in {ClaimPolarity.SUPPORTS, ClaimPolarity.CORRECTION}
                existing_fact = connection.execute("SELECT 1 FROM facts WHERE fact_key=?", (fact_key,)).fetchone()
                if positive and existing_fact is None:
                    connection.execute(
                        """INSERT INTO facts VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                        (
                            fact_key, observation.subject_key, observation.subject_text,
                            observation.predicate, observation.object_text, observation.kind.value,
                            0.0, FactLifecycle.CANDIDATE.value, 0, 0, 0, 0.0, 0.0, 0.0,
                            0, 0, 0, observation.observed_at, observation.observed_at,
                            None, expires_at, None,
                        ),
                    )
                if positive:
                    connection.execute(
                        "INSERT INTO fact_support(fact_key, observation_key, weight) VALUES (?,?,?)",
                        (fact_key, observation.observation_key, observation.extractor_confidence),
                    )
                    connection.execute(
                        "UPDATE facts SET last_seen=?, expires_at=COALESCE(?, expires_at) WHERE fact_key=?",
                        (observation.observed_at, expires_at, fact_key),
                    )
                    conflicts = connection.execute(
                        """SELECT fact_key FROM facts WHERE subject_key=? AND predicate=?
                           AND fact_key<>? AND lifecycle NOT IN (?,?)""",
                        (
                            observation.subject_key, observation.predicate, fact_key,
                            FactLifecycle.DELETED.value, FactLifecycle.SUPERSEDED.value,
                        ),
                    ).fetchall()
                    for row in conflicts:
                        other = str(row[0])
                        left, right = sorted((fact_key, other))
                        resolution = "superseded" if observation.correction or observation.polarity is ClaimPolarity.CORRECTION else "active"
                        connection.execute(
                            """INSERT INTO fact_contradictions VALUES (?,?,?,?,?,?)
                               ON CONFLICT(left_fact_key,right_fact_key) DO UPDATE SET
                               last_seen=excluded.last_seen, resolution=excluded.resolution""",
                            (left, right, "object_conflict", observation.observed_at, observation.observed_at, resolution),
                        )
                        if resolution == "superseded":
                            connection.execute(
                                "UPDATE facts SET lifecycle=?, superseded_by=? WHERE fact_key=?",
                                (FactLifecycle.SUPERSEDED.value, fact_key, other),
                            )
                elif existing_fact is not None:
                    connection.execute(
                        "INSERT INTO fact_support(fact_key, observation_key, weight) VALUES (?,?,?)",
                        (fact_key, observation.observation_key, -observation.extractor_confidence),
                    )
                    connection.execute("UPDATE facts SET last_seen=? WHERE fact_key=?", (observation.observed_at, fact_key))
                affected = {
                    str(row[0]) for row in connection.execute(
                        "SELECT fact_key FROM facts WHERE subject_key=? AND predicate=?",
                        (observation.subject_key, observation.predicate),
                    )
                }
                for affected_key in affected:
                    self._recompute_fact(connection, affected_key, observation.observed_at)
                if not may_commit():
                    connection.execute("ROLLBACK")
                    return FactStoreResult("cancelled")
                connection.execute("COMMIT")
                row = connection.execute("SELECT confidence, lifecycle FROM facts WHERE fact_key=?", (fact_key,)).fetchone()
                if row is None:
                    return FactStoreResult("stored_negative", fact_key=fact_key)
                return FactStoreResult("stored", fact_key=fact_key, confidence=float(row[0]), lifecycle=str(row[1]))
            except Exception:
                if connection.in_transaction:
                    connection.execute("ROLLBACK")
                raise
            finally:
                connection.close()
                self._enforce_family_modes()

    @staticmethod
    def _row_to_fact(row: sqlite3.Row, now: float) -> ConfidenceScoredFact:
        components = ConfidenceComponents(
            positive_observations=int(row["positive_observations"]),
            negative_observations=int(row["negative_observations"]),
            distinct_speakers=int(row["distinct_speakers"]),
            mean_extractor_confidence=float(row["mean_extractor_confidence"]),
            explicit_ratio=float(row["explicit_ratio"]),
            uncertainty_ratio=float(row["uncertainty_ratio"]),
            self_claim=bool(row["self_claim"]),
            correction=bool(row["correction"]),
            active_conflicts=int(row["active_conflicts"]),
        )
        return ConfidenceScoredFact(
            fact_key=str(row["fact_key"]), subject_key=str(row["subject_key"]),
            subject_text=str(row["subject_text"]), predicate=str(row["predicate"]),
            object_text=str(row["canonical_object"]), kind=FactKind(str(row["kind"])),
            confidence=float(row["confidence"]), lifecycle=FactLifecycle(str(row["lifecycle"])),
            freshness=freshness_for(row["expires_at"], float(row["last_seen"]), now),
            components=components, first_seen=float(row["first_seen"]),
            last_seen=float(row["last_seen"]),
            expires_at=float(row["expires_at"]) if row["expires_at"] is not None else None,
        )

    def get_fact(self, fact_key: str, *, now: float | None = None) -> ConfidenceScoredFact | None:
        if type(fact_key) is not str or not fact_key:
            return None
        connection = self._open_read_only()
        try:
            row = connection.execute("SELECT * FROM facts WHERE fact_key=?", (fact_key,)).fetchone()
            return self._row_to_fact(row, float(time.time() if now is None else now)) if row is not None else None
        finally:
            connection.close()

    def retrieve(self, query: BackgroundQuery, *, now: float | None = None) -> BackgroundEvidenceBundle:
        if type(query) is not BackgroundQuery:
            return BackgroundEvidenceBundle.empty("invalid", "query")
        current = float(time.time() if now is None else now)
        tokens = lexical_tokens(query.text, *query.topic_terms)
        connection = self._open_read_only()
        try:
            rows = connection.execute(
                """SELECT * FROM facts WHERE lifecycle=? AND confidence>=?
                   AND (expires_at IS NULL OR expires_at>?) ORDER BY last_seen DESC LIMIT 512""",
                (FactLifecycle.ELIGIBLE.value, MIN_ELIGIBLE_CONFIDENCE, current),
            ).fetchall()
            token_map: dict[str, set[str]] = {}
            if rows:
                keys = [str(row["fact_key"]) for row in rows]
                placeholders = ",".join("?" for _ in keys)
                for token_row in connection.execute(
                    f"SELECT fact_key, token FROM fact_tokens WHERE fact_key IN ({placeholders})", keys
                ):
                    token_map.setdefault(str(token_row[0]), set()).add(str(token_row[1]))
            scored: list[tuple[float, sqlite3.Row]] = []
            token_set = set(tokens)
            participant_set = set(query.participant_keys)
            for row in rows:
                fact_tokens = token_map.get(str(row["fact_key"]), set())
                overlap = len(token_set & fact_tokens)
                participant = 1 if str(row["subject_key"]) in participant_set else 0
                if token_set and overlap == 0 and participant == 0:
                    continue
                score = overlap * 2.0 + participant * 3.0 + float(row["confidence"])
                score += min(4, int(row["distinct_speakers"])) * 0.05
                scored.append((score, row))
            scored.sort(key=lambda item: (-item[0], -float(item[1]["last_seen"]), str(item[1]["fact_key"])))
            selected: list[BackgroundEvidence] = []
            rendered_chars = 0
            for _score, row in scored:
                text = f"{row['subject_text']} {row['predicate']} {row['canonical_object']}".strip()
                cost = len(text) + (1 if selected else 0)
                if rendered_chars + cost > query.max_chars:
                    continue
                fact = self._row_to_fact(row, current)
                selected.append(BackgroundEvidence(
                    fact_key=fact.fact_key, text=text, kind=fact.kind,
                    source=EvidenceSource.LEARNED_FACT,
                    authority=EvidenceAuthority.SYSTEM_INFERRED,
                    confidence=fact.confidence, freshness=fact.freshness,
                    support_count=fact.components.positive_observations,
                    distinct_speakers=fact.components.distinct_speakers,
                    deletion_key=fact.fact_key,
                ))
                rendered_chars += cost
                if len(selected) >= query.max_facts:
                    break
            status = "selected" if selected else "empty"
            return BackgroundEvidenceBundle(
                status=status, evidence=tuple(selected), candidate_count=len(scored),
                selected_count=len(selected), rendered_chars=rendered_chars,
            )
        finally:
            connection.close()

    def list_private(self, *, lifecycle: FactLifecycle | None = None, limit: int = 100) -> list[dict[str, object]]:
        bounded = max(1, min(500, limit if type(limit) is int else 100))
        connection = self._open_read_only()
        try:
            if type(lifecycle) is FactLifecycle:
                rows = connection.execute(
                    "SELECT * FROM facts WHERE lifecycle=? ORDER BY last_seen DESC LIMIT ?",
                    (lifecycle.value, bounded),
                ).fetchall()
            else:
                rows = connection.execute("SELECT * FROM facts ORDER BY last_seen DESC LIMIT ?", (bounded,)).fetchall()
            return [dict(row) for row in rows]
        finally:
            connection.close()

    @source_lifetime.invalidates
    def set_enabled(self, fact_key: str, enabled: bool, *, now: float | None = None) -> str:
        if type(fact_key) is not str or type(enabled) is not bool:
            return "invalid"
        current = float(time.time() if now is None else now)
        with self._write_lock:
            connection = self._open_write()
            try:
                connection.execute("BEGIN IMMEDIATE")
                row = connection.execute("SELECT lifecycle FROM facts WHERE fact_key=?", (fact_key,)).fetchone()
                if row is None:
                    assertion = connection.execute("SELECT body,status FROM memory_assertions WHERE id=?", (fact_key,)).fetchone()
                    if assertion is not None:
                        if assertion[1] == "deleted":
                            connection.execute("ROLLBACK")
                            return "deleted"
                        if enabled:
                            inactive_premise = connection.execute(
                                "SELECT 1 FROM assertion_dependencies d JOIN memory_assertions a ON a.id=d.premise "
                                "WHERE d.conclusion=? AND a.status!='active' LIMIT 1", (fact_key,)).fetchone()
                            if inactive_premise:
                                connection.execute("ROLLBACK")
                                return "inactive_premise"
                            body = json.loads(assertion[0])
                            body["status"] = "active"
                            connection.execute("UPDATE memory_assertions SET body=?,status='active' WHERE id=?", (encode(body), fact_key))
                        else:
                            invalidate(connection, [fact_key], "disabled")
                        connection.execute("COMMIT")
                        return "enabled" if enabled else "disabled"
                    connection.execute("ROLLBACK")
                    return "not_found"
                if str(row[0]) == FactLifecycle.DELETED.value:
                    connection.execute("ROLLBACK")
                    return "deleted"
                if enabled:
                    connection.execute("UPDATE facts SET lifecycle=? WHERE fact_key=?", (FactLifecycle.CANDIDATE.value, fact_key))
                    self._recompute_fact(connection, fact_key, current)
                else:
                    connection.execute("UPDATE facts SET lifecycle=?, eligible_since=NULL WHERE fact_key=?", (FactLifecycle.DISABLED.value, fact_key))
                    self._replace_tokens(connection, fact_key, enabled=False)
                connection.execute("COMMIT")
                return "enabled" if enabled else "disabled"
            except Exception:
                if connection.in_transaction:
                    connection.execute("ROLLBACK")
                raise
            finally:
                connection.close()

    @source_lifetime.invalidates
    def delete_fact(self, fact_key: str, *, reason: str = "admin", now: float | None = None) -> str:
        if type(fact_key) is not str or not fact_key or type(reason) is not str or not reason:
            return "invalid"
        current = float(time.time() if now is None else now)
        with self._write_lock:
            connection = self._open_write()
            try:
                connection.execute("BEGIN IMMEDIATE")
                row = connection.execute(
                    "SELECT subject_key, predicate, canonical_object FROM facts WHERE fact_key=?", (fact_key,)
                ).fetchone()
                if row is None:
                    if connection.execute("SELECT 1 FROM memory_assertions WHERE id=?", (fact_key,)).fetchone():
                        invalidate(connection, [fact_key], forget=True, now=current)
                        connection.execute("COMMIT")
                        return "deleted"
                    connection.execute("ROLLBACK")
                    return "not_found"
                tombstone = _tombstone_key(str(row[0]), str(row[1]), str(row[2]))
                connection.execute(
                    "INSERT OR IGNORE INTO fact_tombstones VALUES (?,?,?,?,?,?)",
                    (tombstone, str(row[0]), str(row[1]), _stable_key(str(row[2])), current, reason[:80]),
                )
                connection.execute("UPDATE fact_observations SET status='deleted' WHERE fact_key=?", (fact_key,))
                connection.execute("DELETE FROM fact_support WHERE fact_key=?", (fact_key,))
                connection.execute("DELETE FROM fact_tokens WHERE fact_key=?", (fact_key,))
                connection.execute(
                    "UPDATE facts SET lifecycle=?, confidence=0, eligible_since=NULL WHERE fact_key=?",
                    (FactLifecycle.DELETED.value, fact_key),
                )
                assertion_ids = [r[0] for r in connection.execute("SELECT id,body FROM memory_assertions WHERE status!='deleted'")
                                 if any(e.get("legacy_fact") == fact_key for e in json.loads(r[1]).get("evidence", []))]
                invalidate(connection, assertion_ids, forget=True, now=current)
                connection.execute("COMMIT")
                return "deleted"
            except Exception:
                if connection.in_transaction:
                    connection.execute("ROLLBACK")
                raise
            finally:
                connection.close()

    @source_lifetime.invalidates
    def delete_subject(self, subject_key: str, *, reason: str = "admin", now: float | None = None) -> int:
        if type(subject_key) is not str or not subject_key:
            return 0
        # Publish the existing durable subject tombstone before enumerating old
        # facts, so an in-flight extraction cannot insert an unseen new claim.
        assertion_count = self.delete_assertions(subject=subject_key, now=now)
        connection = self._open_read_only()
        try:
            keys = [str(row[0]) for row in connection.execute("SELECT fact_key FROM facts WHERE subject_key=?", (subject_key,))]
        finally:
            connection.close()
        count = sum(self.delete_fact(key, reason=reason, now=now) == "deleted" for key in keys)
        return count + assertion_count

    def rebuild_index(self) -> int:
        with self._write_lock:
            connection = self._open_write()
            try:
                connection.execute("BEGIN IMMEDIATE")
                connection.execute("DELETE FROM fact_tokens")
                keys = [str(row[0]) for row in connection.execute(
                    "SELECT fact_key FROM facts WHERE lifecycle=? AND confidence>=?",
                    (FactLifecycle.ELIGIBLE.value, MIN_ELIGIBLE_CONFIDENCE),
                )]
                for key in keys:
                    self._replace_tokens(connection, key, enabled=True)
                connection.execute("COMMIT")
                return len(keys)
            except Exception:
                if connection.in_transaction:
                    connection.execute("ROLLBACK")
                raise
            finally:
                connection.close()

    def set_index_state(self, source: str, checkpoint: str, extractor_version: str, *, now: float | None = None) -> None:
        if not all(type(item) is str and item and len(item) <= 160 for item in (source, checkpoint, extractor_version)):
            raise ValueError("invalid index state")
        current = float(time.time() if now is None else now)
        with self._write_lock:
            connection = self._open_write()
            try:
                connection.execute(
                    """INSERT INTO index_state VALUES (?,?,?,?) ON CONFLICT(source) DO UPDATE SET
                       checkpoint=excluded.checkpoint, extractor_version=excluded.extractor_version,
                       updated_at=excluded.updated_at""",
                    (source, checkpoint, extractor_version, current),
                )
            finally:
                connection.close()

    def export_private(self) -> dict[str, object]:
        connection = self._open_read_only()
        try:
            return {
                "schema_version": SCHEMA_VERSION,
                "structured_memory": {table: [dict(row) for row in connection.execute(f"SELECT * FROM {table}")] for table in ASSERTION_COLUMNS}
                    if int(connection.execute("PRAGMA user_version").fetchone()[0]) >= 2 else {},
                "facts": [dict(row) for row in connection.execute("SELECT * FROM facts ORDER BY fact_key")],
                "observations": [dict(row) for row in connection.execute("SELECT * FROM fact_observations ORDER BY observation_key")],
                "support": [dict(row) for row in connection.execute("SELECT * FROM fact_support ORDER BY fact_key, observation_key")],
                "contradictions": [dict(row) for row in connection.execute("SELECT * FROM fact_contradictions ORDER BY left_fact_key, right_fact_key")],
                "tombstones": [dict(row) for row in connection.execute("SELECT * FROM fact_tombstones ORDER BY tombstone_key")],
                "index_state": [dict(row) for row in connection.execute("SELECT * FROM index_state ORDER BY source")],
            }
        finally:
            connection.close()

    def backup_to(self, target: Path) -> None:
        if not isinstance(target, Path) or target.exists() or target.parent != self._directory:
            raise ValueError("invalid backup target")
        source = self._open_read_only()
        flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
        descriptor = os.open(target, flags, 0o600)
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
            for candidate in (Path(str(self._path) + "-wal"), Path(str(self._path) + "-shm"), self._path):
                try:
                    metadata = os.lstat(candidate)
                except FileNotFoundError:
                    continue
                if not stat.S_ISREG(metadata.st_mode) or metadata.st_nlink != 1:
                    raise sqlite3.OperationalError("unsafe storage")
                candidate.unlink()
                removed = True
            return "reset" if removed else "missing"

    def diagnostics(self) -> RepositoryDiagnostics:
        if not self._path.exists():
            return RepositoryDiagnostics("missing", SCHEMA_VERSION, 0, 0, 0, 0, 0, 0, 0)
        try:
            connection = self._open_read_only()
            try:
                counts = {
                    str(row[0]): int(row[1])
                    for row in connection.execute("SELECT lifecycle, COUNT(*) FROM facts GROUP BY lifecycle")
                }
                return RepositoryDiagnostics(
                    status="healthy", schema_version=SCHEMA_VERSION,
                    fact_count=sum(counts.values()),
                    observation_count=int(connection.execute("SELECT COUNT(*) FROM fact_observations").fetchone()[0]),
                    eligible_count=counts.get(FactLifecycle.ELIGIBLE.value, 0),
                    contradicted_count=counts.get(FactLifecycle.CONTRADICTED.value, 0),
                    disabled_count=counts.get(FactLifecycle.DISABLED.value, 0),
                    deleted_count=counts.get(FactLifecycle.DELETED.value, 0),
                    tombstone_count=int(connection.execute("SELECT COUNT(*) FROM fact_tombstones").fetchone()[0]),
                )
            finally:
                connection.close()
        except Exception:
            return RepositoryDiagnostics("unhealthy", SCHEMA_VERSION, 0, 0, 0, 0, 0, 0, 0)
