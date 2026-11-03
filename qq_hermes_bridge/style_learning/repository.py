"""Per-group SQLite repository for aggregate style signals."""
from __future__ import annotations

from abc import ABC, abstractmethod
from contextlib import closing
import hashlib
import json
import math
import os
from pathlib import Path
import sqlite3
import stat
import threading
import time
from typing import Any
from urllib.parse import quote

from .contracts import (
    APPROVED_ADDRESS_TOKENS,
    APPROVED_DISCOURSE_TOKENS,
    FEATURE_VALUES,
    FeatureObservation,
    IngestionResult,
    LearningMode,
    MigrationResult,
    ProfileSignal,
    RepositoryDiagnostics,
    StyleLearningPolicy,
    StyleProfile,
    TokenControl,
    USER_PREFERENCE_NAMES,
    USER_PREFERENCE_VALUES,
    UserInteractionProfile,
    UserPreferenceControl,
    UserPreferenceObservation,
    UserPreferenceSignal,
    is_safe_user_nickname,
)
from .extraction import extract_style_observation
from .feedback_contracts import (
    AggregateFeedbackUpdate,
    FeedbackMode,
    FeedbackPolicy,
    FeedbackResult,
    FeedbackResultStatus,
    FeedbackSignal,
    FeedbackSignalKind,
    FeedbackTarget,
)
from .admin_contracts import (
    AdminAction,
    AdminResult,
    AdminTarget,
    AuditEvent,
    AuthorizationSource,
    ExportFeature,
    ExportUserPreference,
    MAX_AUDIT_EVENTS,
    MigrationState,
    NonContentExport,
    PersonaSizeBand,
    WeightBand,
)


SCHEMA_VERSION = 4
DATABASE_FILENAME = "style_profile.sqlite3"
LEGACY_BACKUP_FILENAME = "self_learning.v1.json.bak"
_V1_TABLE_COLUMNS = {
    "schema_meta": ("key", "value"),
    "aggregate_signals": (
        "feature_name", "feature_value", "sample_count", "legacy_sample_count",
        "first_seen", "last_seen", "source", "enabled", "pinned",
    ),
    "signal_speakers": (
        "feature_name", "feature_value", "speaker_key", "observation_count", "last_seen",
    ),
    "token_controls": (
        "token_kind", "token_value", "enabled", "pinned", "source", "first_seen", "last_seen",
    ),
}
_V2_USER_TABLE_COLUMNS = {
    "user_profiles": ("speaker_key", "first_seen", "last_seen", "interaction_count", "enabled"),
    "user_preference_signals": (
        "speaker_key", "preference_name", "preference_value", "sample_count", "explicit_count",
        "first_seen", "last_seen", "source", "enabled", "pinned",
    ),
    "user_preference_controls": (
        "speaker_key", "preference_name", "preference_value", "enabled", "pinned",
        "first_seen", "last_seen",
    ),
}
_V3_FEEDBACK_TABLE_COLUMNS = {
    "feedback_events": ("event_key", "signal_kind", "recorded_at"),
    "feedback_aggregates": (
        "target", "owner_key", "feature_name", "feature_value",
        "positive_count", "negative_count", "ambiguous_count",
        "positive_weight", "negative_weight", "ambiguous_weight",
        "repair_streak", "last_signal_kind", "last_observed_at",
    ),
    "feedback_speakers": (
        "target", "owner_key", "feature_name", "feature_value", "speaker_key",
        "observation_count", "last_observed_at",
    ),
}
_V4_ADMIN_TABLE_COLUMNS = {
    "admin_modes": ("target", "mode"),
    "admin_audit": (
        "sequence", "action", "target", "result", "authorization_source",
        "changed", "delta_count", "day_bucket",
    ),
    "admin_snapshots": ("snapshot_id", "digest", "payload", "day_bucket"),
}
_V4_ADMIN_TABLE_SHAPES = {
    "admin_modes": (
        ("target", "TEXT", 0, 1),
        ("mode", "TEXT", 1, 0),
    ),
    "admin_audit": (
        ("sequence", "INTEGER", 0, 1),
        ("action", "TEXT", 1, 0),
        ("target", "TEXT", 1, 0),
        ("result", "TEXT", 1, 0),
        ("authorization_source", "TEXT", 1, 0),
        ("changed", "INTEGER", 1, 0),
        ("delta_count", "INTEGER", 1, 0),
        ("day_bucket", "INTEGER", 1, 0),
    ),
    "admin_snapshots": (
        ("snapshot_id", "TEXT", 0, 1),
        ("digest", "TEXT", 1, 0),
        ("payload", "TEXT", 1, 0),
        ("day_bucket", "INTEGER", 1, 0),
    ),
}


class StyleProfileRepository(ABC):
    @abstractmethod
    def observe(self, observation: FeatureObservation, *, speaker_key: str, now: float | None = None, source: str = "auto") -> IngestionResult: ...

    @abstractmethod
    def load_profile(self, *, now: float | None = None) -> StyleProfile: ...

    @abstractmethod
    def set_token_control(self, control: TokenControl, *, now: float | None = None) -> bool: ...

    @abstractmethod
    def migrate_legacy_json(self, path: Path) -> MigrationResult: ...

    @abstractmethod
    def diagnostics(self, *, now: float | None = None) -> RepositoryDiagnostics: ...

    @abstractmethod
    def backup(self, destination: Path | None = None) -> bool: ...

    @abstractmethod
    def reset(self, *, keep_controls: bool = True) -> bool: ...

    @abstractmethod
    def observe_user(self, observation: UserPreferenceObservation, *, speaker_key: str, now: float | None = None) -> IngestionResult: ...

    @abstractmethod
    def load_user_profile(self, *, speaker_key: str, now: float | None = None) -> UserInteractionProfile: ...

    @abstractmethod
    def set_user_preference_control(self, speaker_key: str, control: UserPreferenceControl, *, now: float | None = None) -> bool: ...

    @abstractmethod
    def set_user_enabled(self, speaker_key: str, enabled: bool, *, now: float | None = None) -> bool: ...

    @abstractmethod
    def reset_user(self, speaker_key: str, *, keep_controls: bool = False) -> bool: ...

    @abstractmethod
    def record_feedback(
        self,
        *,
        event_key: str,
        speaker_key: str,
        user_key: str,
        signal: FeedbackSignal,
        updates: tuple[AggregateFeedbackUpdate, ...],
        mode: FeedbackMode,
        policy: FeedbackPolicy,
        now: float | None = None,
    ) -> FeedbackResult: ...


class SQLiteStyleProfileRepository(StyleProfileRepository):
    """One isolated stdlib SQLite database for exactly one group."""

    def __init__(self, group_directory: Path, *, policy: StyleLearningPolicy | None = None) -> None:
        if not isinstance(group_directory, Path):
            raise TypeError("group_directory must be Path")
        self._directory = group_directory
        self._path = group_directory / DATABASE_FILENAME
        self._policy = policy if type(policy) is StyleLearningPolicy else StyleLearningPolicy()
        self._write_lock = threading.Lock()

    def _connect(self) -> sqlite3.Connection:
        if not _safe_storage_path(self._directory) or not _safe_database_target(self._path):
            raise sqlite3.OperationalError("unsafe storage")
        self._directory.mkdir(parents=True, exist_ok=True, mode=0o700)
        try:
            directory_mode = self._directory.stat().st_mode
            if stat.S_ISDIR(directory_mode) and directory_mode & 0o077:
                self._directory.chmod(directory_mode & ~0o077)
        except OSError:
            raise sqlite3.OperationalError("unsafe storage")
        connection = sqlite3.connect(self._path, timeout=3.0, isolation_level=None)
        try:
            metadata = self._path.stat()
            if not stat.S_ISREG(metadata.st_mode) or metadata.st_nlink != 1:
                raise sqlite3.OperationalError("unsafe storage")
            self._path.chmod(0o600)
            connection.execute("PRAGMA journal_mode=WAL")
            connection.execute("PRAGMA synchronous=NORMAL")
            connection.execute("PRAGMA busy_timeout=3000")
            connection.execute("PRAGMA foreign_keys=ON")
            self._ensure_schema(connection)
        except Exception:
            connection.close()
            raise
        return connection

    def _connect_readonly(self) -> sqlite3.Connection:
        """Open an existing current-schema database without creating or migrating it."""
        if (
            not _safe_storage_path(self._directory)
            or not _safe_database_target(self._path)
            or not self._path.is_file()
        ):
            raise sqlite3.OperationalError("unsafe storage")
        metadata = self._path.stat()
        if not stat.S_ISREG(metadata.st_mode) or metadata.st_nlink != 1:
            raise sqlite3.OperationalError("unsafe storage")
        uri = f"file:{quote(self._path.resolve().as_posix(), safe='/')}?mode=ro&immutable=1"
        connection = sqlite3.connect(uri, uri=True, timeout=3.0, isolation_level=None)
        try:
            connection.execute("PRAGMA query_only=ON")
            connection.execute("PRAGMA busy_timeout=3000")
            connection.execute("PRAGMA foreign_keys=ON")
            self._require_current_schema(connection)
        except Exception:
            connection.close()
            raise
        return connection

    @staticmethod
    def _require_current_schema(connection: sqlite3.Connection) -> None:
        version = int(connection.execute("PRAGMA user_version").fetchone()[0])
        row = connection.execute(
            "SELECT value FROM schema_meta WHERE key='schema_version'"
        ).fetchone()
        if version != SCHEMA_VERSION or row is None or str(row[0]) != str(SCHEMA_VERSION):
            raise sqlite3.DatabaseError("invalid schema")
        table_names = {
            str(item[0])
            for item in connection.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
            if not str(item[0]).startswith("sqlite_")
        }
        expected = {
            **_V1_TABLE_COLUMNS,
            **_V2_USER_TABLE_COLUMNS,
            **_V3_FEEDBACK_TABLE_COLUMNS,
            **_V4_ADMIN_TABLE_COLUMNS,
        }
        if table_names != set(expected):
            raise sqlite3.DatabaseError("invalid schema")
        _require_no_views_or_triggers(connection)
        _require_exact_table_columns(connection, expected)
        _require_exact_table_shapes(connection, _V4_ADMIN_TABLE_SHAPES)
        _require_safe_schema_meta(connection)

    @staticmethod
    def _ensure_schema(connection: sqlite3.Connection) -> None:
        existing = connection.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='schema_meta'"
        ).fetchone()
        version = 0
        pragma_version = int(connection.execute("PRAGMA user_version").fetchone()[0])
        if existing:
            row = connection.execute(
                "SELECT value FROM schema_meta WHERE key='schema_version'"
            ).fetchone()
            if row is None:
                raise sqlite3.DatabaseError("invalid schema")
            try:
                version = int(row[0])
            except (TypeError, ValueError) as exc:
                raise sqlite3.DatabaseError("invalid schema") from exc
            if version > SCHEMA_VERSION:
                raise sqlite3.DatabaseError("unsupported schema")
        if version not in {0, 1, 2, 3, SCHEMA_VERSION} or pragma_version != version:
            raise sqlite3.DatabaseError("invalid schema")
        table_names = {
            str(row[0])
            for row in connection.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
            if not str(row[0]).startswith("sqlite_")
        }
        expected_tables: set[str]
        if version == 0:
            expected_tables = {"schema_meta"} if existing else set()
        elif version == 1:
            expected_tables = set(_V1_TABLE_COLUMNS)
        elif version == 2:
            expected_tables = set(_V1_TABLE_COLUMNS) | set(_V2_USER_TABLE_COLUMNS)
        elif version == 3:
            expected_tables = set(_V1_TABLE_COLUMNS) | set(_V2_USER_TABLE_COLUMNS) | set(_V3_FEEDBACK_TABLE_COLUMNS)
        else:
            expected_tables = set(_V1_TABLE_COLUMNS) | set(_V2_USER_TABLE_COLUMNS) | set(_V3_FEEDBACK_TABLE_COLUMNS) | set(_V4_ADMIN_TABLE_COLUMNS)
        if table_names != expected_tables:
            raise sqlite3.DatabaseError("invalid schema")
        _require_no_views_or_triggers(connection)
        if existing:
            _require_safe_schema_meta(connection)
        if version == 1:
            _require_exact_table_columns(connection, _V1_TABLE_COLUMNS)
        elif version == 2:
            _require_exact_table_columns(connection, {**_V1_TABLE_COLUMNS, **_V2_USER_TABLE_COLUMNS})
        elif version == 3:
            _require_exact_table_columns(connection, {
                **_V1_TABLE_COLUMNS, **_V2_USER_TABLE_COLUMNS, **_V3_FEEDBACK_TABLE_COLUMNS,
            })
        elif version == SCHEMA_VERSION:
            _require_exact_table_columns(connection, {
                **_V1_TABLE_COLUMNS, **_V2_USER_TABLE_COLUMNS, **_V3_FEEDBACK_TABLE_COLUMNS,
                **_V4_ADMIN_TABLE_COLUMNS,
            })
            _require_exact_table_shapes(connection, _V4_ADMIN_TABLE_SHAPES)
        try:
            connection.executescript(
                f"""
            BEGIN IMMEDIATE;
            CREATE TABLE IF NOT EXISTS schema_meta (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS aggregate_signals (
                feature_name TEXT NOT NULL,
                feature_value TEXT NOT NULL,
                sample_count INTEGER NOT NULL DEFAULT 0,
                legacy_sample_count INTEGER NOT NULL DEFAULT 0,
                first_seen REAL NOT NULL,
                last_seen REAL NOT NULL,
                source TEXT NOT NULL,
                enabled INTEGER NOT NULL DEFAULT 1,
                pinned INTEGER NOT NULL DEFAULT 0,
                PRIMARY KEY(feature_name, feature_value)
            );
            CREATE TABLE IF NOT EXISTS signal_speakers (
                feature_name TEXT NOT NULL,
                feature_value TEXT NOT NULL,
                speaker_key TEXT NOT NULL,
                observation_count INTEGER NOT NULL DEFAULT 1,
                last_seen REAL NOT NULL,
                PRIMARY KEY(feature_name, feature_value, speaker_key),
                FOREIGN KEY(feature_name, feature_value)
                    REFERENCES aggregate_signals(feature_name, feature_value)
                    ON DELETE CASCADE
            );
            CREATE TABLE IF NOT EXISTS token_controls (
                token_kind TEXT NOT NULL,
                token_value TEXT NOT NULL,
                enabled INTEGER NOT NULL DEFAULT 1,
                pinned INTEGER NOT NULL DEFAULT 0,
                source TEXT NOT NULL DEFAULT 'manual',
                first_seen REAL NOT NULL,
                last_seen REAL NOT NULL,
                PRIMARY KEY(token_kind, token_value)
            );
            CREATE INDEX IF NOT EXISTS signal_speakers_last_seen
                ON signal_speakers(feature_name, feature_value, last_seen);
            CREATE TABLE IF NOT EXISTS user_profiles (
                speaker_key TEXT PRIMARY KEY,
                first_seen REAL NOT NULL,
                last_seen REAL NOT NULL,
                interaction_count INTEGER NOT NULL DEFAULT 0,
                enabled INTEGER NOT NULL DEFAULT 1
            );
            CREATE TABLE IF NOT EXISTS user_preference_signals (
                speaker_key TEXT NOT NULL,
                preference_name TEXT NOT NULL,
                preference_value TEXT NOT NULL,
                sample_count INTEGER NOT NULL DEFAULT 0,
                explicit_count INTEGER NOT NULL DEFAULT 0,
                first_seen REAL NOT NULL,
                last_seen REAL NOT NULL,
                source TEXT NOT NULL DEFAULT 'auto',
                enabled INTEGER NOT NULL DEFAULT 1,
                pinned INTEGER NOT NULL DEFAULT 0,
                PRIMARY KEY(speaker_key, preference_name, preference_value),
                FOREIGN KEY(speaker_key) REFERENCES user_profiles(speaker_key) ON DELETE CASCADE
            );
            CREATE TABLE IF NOT EXISTS user_preference_controls (
                speaker_key TEXT NOT NULL,
                preference_name TEXT NOT NULL,
                preference_value TEXT NOT NULL,
                enabled INTEGER NOT NULL DEFAULT 1,
                pinned INTEGER NOT NULL DEFAULT 1,
                first_seen REAL NOT NULL,
                last_seen REAL NOT NULL,
                PRIMARY KEY(speaker_key, preference_name),
                FOREIGN KEY(speaker_key) REFERENCES user_profiles(speaker_key) ON DELETE CASCADE
            );
            CREATE INDEX IF NOT EXISTS user_profiles_last_seen
                ON user_profiles(last_seen);
            CREATE INDEX IF NOT EXISTS user_preference_signals_last_seen
                ON user_preference_signals(last_seen);
            CREATE TABLE IF NOT EXISTS feedback_events (
                event_key TEXT PRIMARY KEY,
                signal_kind TEXT NOT NULL,
                recorded_at REAL NOT NULL
            );
            CREATE TABLE IF NOT EXISTS feedback_aggregates (
                target TEXT NOT NULL,
                owner_key TEXT NOT NULL,
                feature_name TEXT NOT NULL,
                feature_value TEXT NOT NULL,
                positive_count INTEGER NOT NULL DEFAULT 0,
                negative_count INTEGER NOT NULL DEFAULT 0,
                ambiguous_count INTEGER NOT NULL DEFAULT 0,
                positive_weight REAL NOT NULL DEFAULT 0,
                negative_weight REAL NOT NULL DEFAULT 0,
                ambiguous_weight REAL NOT NULL DEFAULT 0,
                repair_streak INTEGER NOT NULL DEFAULT 0,
                last_signal_kind TEXT NOT NULL,
                last_observed_at REAL NOT NULL,
                PRIMARY KEY(target, owner_key, feature_name, feature_value)
            );
            CREATE TABLE IF NOT EXISTS feedback_speakers (
                target TEXT NOT NULL,
                owner_key TEXT NOT NULL,
                feature_name TEXT NOT NULL,
                feature_value TEXT NOT NULL,
                speaker_key TEXT NOT NULL,
                observation_count INTEGER NOT NULL DEFAULT 0,
                last_observed_at REAL NOT NULL,
                PRIMARY KEY(target, owner_key, feature_name, feature_value, speaker_key),
                FOREIGN KEY(target, owner_key, feature_name, feature_value)
                    REFERENCES feedback_aggregates(target, owner_key, feature_name, feature_value)
                    ON DELETE CASCADE
            );
            CREATE INDEX IF NOT EXISTS feedback_events_recorded_at
                ON feedback_events(recorded_at);
            CREATE INDEX IF NOT EXISTS feedback_speakers_last_observed
                ON feedback_speakers(last_observed_at);
            CREATE TABLE IF NOT EXISTS admin_modes (
                target TEXT PRIMARY KEY,
                mode TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS admin_audit (
                sequence INTEGER PRIMARY KEY AUTOINCREMENT,
                action TEXT NOT NULL,
                target TEXT NOT NULL,
                result TEXT NOT NULL,
                authorization_source TEXT NOT NULL,
                changed INTEGER NOT NULL,
                delta_count INTEGER NOT NULL,
                day_bucket INTEGER NOT NULL
            );
            CREATE TABLE IF NOT EXISTS admin_snapshots (
                snapshot_id TEXT PRIMARY KEY,
                digest TEXT NOT NULL,
                payload TEXT NOT NULL,
                day_bucket INTEGER NOT NULL
            );
            INSERT INTO schema_meta(key, value) VALUES('schema_version', '{SCHEMA_VERSION}')
                ON CONFLICT(key) DO UPDATE SET value=excluded.value;
            PRAGMA user_version={SCHEMA_VERSION};
            COMMIT;
            """
            )
        except Exception:
            if connection.in_transaction:
                connection.execute("ROLLBACK")
            raise
        _require_exact_table_columns(connection, {
            **_V1_TABLE_COLUMNS, **_V2_USER_TABLE_COLUMNS, **_V3_FEEDBACK_TABLE_COLUMNS,
            **_V4_ADMIN_TABLE_COLUMNS,
        })
        _require_exact_table_shapes(connection, _V4_ADMIN_TABLE_SHAPES)
        if int(connection.execute("PRAGMA user_version").fetchone()[0]) != SCHEMA_VERSION:
            raise sqlite3.DatabaseError("invalid schema")
        schema_row = connection.execute(
            "SELECT value FROM schema_meta WHERE key='schema_version'"
        ).fetchone()
        if schema_row is None or str(schema_row[0]) != str(SCHEMA_VERSION):
            raise sqlite3.DatabaseError("invalid schema")
        _require_safe_schema_meta(connection)

    def observe(self, observation: FeatureObservation, *, speaker_key: str, now: float | None = None, source: str = "auto") -> IngestionResult:
        if type(observation) is not FeatureObservation:
            return IngestionResult("filtered")
        current = _safe_time(now)
        normalized_source = source if source in {"auto", "legacy", "manual"} else "auto"
        if normalized_source != "legacy" and not _valid_speaker_key(speaker_key):
            return IngestionResult("filtered")
        entries = list(observation.features)
        entries.extend(("address_token", token) for token in observation.address_tokens)
        entries.extend(("discourse_token", token) for token in observation.discourse_tokens)
        entries = [(name, value) for name, value in entries[:32] if _valid_signal(name, value)]
        if not entries:
            return IngestionResult("filtered")
        if not self._write_lock.acquire(timeout=3.5):
            return IngestionResult("busy")
        try:
            with closing(self._connect()) as connection, connection:
                connection.execute("BEGIN IMMEDIATE")
                for name, value in entries:
                    self._upsert_signal(connection, name, value, current, normalized_source)
                    if normalized_source != "legacy":
                        self._upsert_speaker(connection, name, value, speaker_key, current)
                connection.execute("COMMIT")
            return IngestionResult(
                "stored",
                feature_count=len(observation.features),
                token_count=len(observation.address_tokens) + len(observation.discourse_tokens),
            )
        except sqlite3.OperationalError as exc:
            if "locked" in str(exc).lower() or "busy" in str(exc).lower():
                return IngestionResult("busy")
            return IngestionResult("error")
        except Exception:
            return IngestionResult("error")
        finally:
            self._write_lock.release()

    def _upsert_signal(self, connection: sqlite3.Connection, name: str, value: str, now: float, source: str) -> None:
        if not _valid_signal(name, value):
            return
        legacy_increment = 1 if source == "legacy" else 0
        connection.execute(
            """
            INSERT INTO aggregate_signals(
                feature_name, feature_value, sample_count, legacy_sample_count,
                first_seen, last_seen, source, enabled, pinned
            ) VALUES(?, ?, 1, ?, ?, ?, ?, 1, 0)
            ON CONFLICT(feature_name, feature_value) DO UPDATE SET
                sample_count=MIN(?, aggregate_signals.sample_count + 1),
                legacy_sample_count=MIN(?, aggregate_signals.legacy_sample_count + excluded.legacy_sample_count),
                first_seen=MIN(aggregate_signals.first_seen, excluded.first_seen),
                last_seen=MAX(aggregate_signals.last_seen, excluded.last_seen),
                source=CASE
                    WHEN aggregate_signals.source=excluded.source THEN aggregate_signals.source
                    ELSE 'mixed'
                END
            """,
            (
                name, value, legacy_increment, now, now, source,
                self._policy.max_sample_count, self._policy.max_sample_count,
            ),
        )

    def _upsert_speaker(self, connection: sqlite3.Connection, name: str, value: str, speaker_key: str, now: float) -> None:
        connection.execute(
            """
            INSERT INTO signal_speakers(feature_name, feature_value, speaker_key, observation_count, last_seen)
            VALUES(?, ?, ?, 1, ?)
            ON CONFLICT(feature_name, feature_value, speaker_key) DO UPDATE SET
                observation_count=MIN(?, signal_speakers.observation_count + 1),
                last_seen=MAX(signal_speakers.last_seen, excluded.last_seen)
            """,
            (name, value, speaker_key, now, self._policy.max_sample_count),
        )
        count = connection.execute(
            "SELECT COUNT(*) FROM signal_speakers WHERE feature_name=? AND feature_value=?",
            (name, value),
        ).fetchone()[0]
        overflow = max(0, int(count) - self._policy.max_speakers_per_signal)
        if overflow:
            connection.execute(
                """
                DELETE FROM signal_speakers WHERE rowid IN (
                    SELECT rowid FROM signal_speakers
                    WHERE feature_name=? AND feature_value=?
                    ORDER BY last_seen ASC, speaker_key ASC LIMIT ?
                )
                """,
                (name, value, overflow),
            )

    def load_profile(self, *, now: float | None = None) -> StyleProfile:
        return self._load_profile(now=now, readonly=False)

    def load_profile_read_only(self, *, now: float | None = None) -> StyleProfile:
        return self._load_profile(now=now, readonly=True)

    def _load_profile(self, *, now: float | None, readonly: bool) -> StyleProfile:
        current = _safe_time(now)
        try:
            connect = self._connect_readonly if readonly else self._connect
            with closing(connect()) as connection, connection:
                rows = connection.execute(
                    """
                    SELECT s.feature_name, s.feature_value, s.sample_count,
                           s.legacy_sample_count, s.first_seen, s.last_seen,
                           s.source, s.enabled, s.pinned,
                           COALESCE(sp.distinct_speakers, 0),
                           COALESCE(sp.balanced_samples, 0)
                    FROM aggregate_signals s
                    LEFT JOIN (
                        SELECT feature_name, feature_value,
                               COUNT(*) AS distinct_speakers,
                               SUM(MIN(observation_count, ?)) AS balanced_samples
                        FROM signal_speakers
                        GROUP BY feature_name, feature_value
                    ) sp ON sp.feature_name=s.feature_name AND sp.feature_value=s.feature_value
                    ORDER BY s.feature_name ASC, s.feature_value ASC
                    LIMIT ?
                    """,
                    (
                        max(1, math.ceil(self._policy.min_samples / self._policy.min_distinct_speakers)),
                        max(64, self._policy.max_profile_signals * 8),
                    ),
                ).fetchall()
                controls = {
                    (row[0], row[1]): (bool(row[2]), bool(row[3]), str(row[4] or "manual"))
                    for row in connection.execute(
                        "SELECT token_kind, token_value, enabled, pinned, source FROM token_controls"
                    ).fetchall()
                }
        except Exception:
            return StyleProfile(signals=(), qualified_count=0, observed_count=0)

        signals: list[ProfileSignal] = []
        for row in rows:
            name, value = str(row[0]), str(row[1])
            sample_count = max(0, min(self._policy.max_sample_count, int(row[2] or 0)))
            legacy_count = max(0, min(sample_count, int(row[3] or 0)))
            first_seen = _safe_time(row[4], fallback=current)
            last_seen = min(current, _safe_time(row[5], fallback=current))
            source = str(row[6] or "auto")
            enabled = bool(row[7])
            pinned = bool(row[8])
            manual_override = False
            speakers = max(0, min(self._policy.max_speakers_per_signal, int(row[9] or 0)))
            balanced_samples = max(0, min(self._policy.max_sample_count, int(row[10] or 0)))
            if name in {"address_token", "discourse_token"}:
                kind = "address" if name == "address_token" else "discourse"
                control = controls.get((kind, value))
                if control is not None:
                    enabled, pinned, control_source = control
                    manual_override = control_source in {"manual", "legacy"}
            age_days = max(0.0, (current - last_seen) / 86400.0)
            decay = math.exp(-math.log(2.0) * age_days / self._policy.half_life_days)
            auto_count = max(0, sample_count - legacy_count)
            effective_samples = (min(auto_count, balanced_samples) + legacy_count * 0.15) * decay
            sample_score = min(1.0, effective_samples / self._policy.min_samples)
            speaker_score = min(1.0, speakers / self._policy.min_distinct_speakers)
            confidence = round(max(0.0, min(1.0, sample_score * speaker_score)), 4)
            qualified = bool(
                enabled
                and (pinned or source == "manual" or manual_override or (
                    balanced_samples >= self._policy.min_samples
                    and speakers >= self._policy.min_distinct_speakers
                    and confidence >= self._policy.confidence_threshold
                ))
            )
            signals.append(ProfileSignal(
                name=name,
                value=value,
                sample_count=sample_count,
                distinct_speaker_count=speakers,
                confidence=confidence,
                first_seen=first_seen,
                last_seen=last_seen,
                decay=round(decay, 4),
                source=source if source in {"auto", "legacy", "manual", "mixed"} else "auto",
                enabled=enabled,
                pinned=pinned,
                qualified=qualified,
            ))
        signals.sort(key=lambda item: (not item.qualified, -item.confidence, item.name, item.value))
        selected = tuple(signals[: self._policy.max_profile_signals])
        return StyleProfile(
            signals=selected,
            qualified_count=sum(1 for signal in selected if signal.qualified),
            observed_count=len(selected),
        )

    def observe_user(
        self,
        observation: UserPreferenceObservation,
        *,
        speaker_key: str,
        now: float | None = None,
    ) -> IngestionResult:
        if type(observation) is not UserPreferenceObservation or not _valid_speaker_key(speaker_key):
            return IngestionResult("filtered")
        entries = [
            (name, value, explicit)
            for name, value, explicit in observation.preferences[: len(USER_PREFERENCE_NAMES)]
            if _valid_user_preference(name, value)
        ]
        if not entries:
            return IngestionResult("filtered")
        current = _safe_time(now)
        if not self._write_lock.acquire(timeout=3.5):
            return IngestionResult("busy")
        try:
            with closing(self._connect()) as connection, connection:
                connection.execute("BEGIN IMMEDIATE")
                prior = connection.execute(
                    "SELECT last_seen FROM user_profiles WHERE speaker_key=?",
                    (speaker_key,),
                ).fetchone()
                if prior is not None:
                    prior_last_seen = min(current, _safe_time(prior[0], fallback=current))
                    if current - prior_last_seen > self._policy.user_expiry_days * 86400.0:
                        # Expiry resets automatic history. Administrator controls
                        # live separately and remain available until disabled/reset.
                        connection.execute(
                            "DELETE FROM user_preference_signals WHERE speaker_key=?",
                            (speaker_key,),
                        )
                        connection.execute(
                            "UPDATE user_profiles SET first_seen=?, interaction_count=0 WHERE speaker_key=?",
                            (current, speaker_key),
                        )
                connection.execute(
                    """
                    INSERT INTO user_profiles(speaker_key, first_seen, last_seen, interaction_count, enabled)
                    VALUES(?, ?, ?, 1, 1)
                    ON CONFLICT(speaker_key) DO UPDATE SET
                        first_seen=MIN(user_profiles.first_seen, excluded.first_seen),
                        last_seen=MAX(user_profiles.last_seen, excluded.last_seen),
                        interaction_count=MIN(?, user_profiles.interaction_count + 1)
                    """,
                    (speaker_key, current, current, self._policy.max_sample_count),
                )
                for name, value, explicit in entries:
                    connection.execute(
                        """
                        INSERT INTO user_preference_signals(
                            speaker_key, preference_name, preference_value, sample_count,
                            explicit_count, first_seen, last_seen, source, enabled, pinned
                        ) VALUES(?, ?, ?, 1, ?, ?, ?, 'auto', 1, 0)
                        ON CONFLICT(speaker_key, preference_name, preference_value) DO UPDATE SET
                            sample_count=MIN(?, user_preference_signals.sample_count + 1),
                            explicit_count=MIN(?, user_preference_signals.explicit_count + excluded.explicit_count),
                            first_seen=MIN(user_preference_signals.first_seen, excluded.first_seen),
                            last_seen=MAX(user_preference_signals.last_seen, excluded.last_seen)
                        """,
                        (
                            speaker_key, name, value, int(explicit), current, current,
                            self._policy.max_sample_count, self._policy.max_sample_count,
                        ),
                    )
                self._enforce_user_signal_cap(connection, speaker_key)
                self._enforce_user_profile_cap(connection)
                retained = connection.execute(
                    "SELECT 1 FROM user_profiles WHERE speaker_key=?",
                    (speaker_key,),
                ).fetchone() is not None
                connection.execute("COMMIT")
            return IngestionResult(
                "stored" if retained else "filtered",
                feature_count=len(entries) if retained else 0,
                token_count=0,
            )
        except sqlite3.OperationalError as exc:
            if "locked" in str(exc).lower() or "busy" in str(exc).lower():
                return IngestionResult("busy")
            return IngestionResult("error")
        except Exception:
            return IngestionResult("error")
        finally:
            self._write_lock.release()

    def _enforce_user_signal_cap(self, connection: sqlite3.Connection, speaker_key: str) -> None:
        hard_cap = self._policy.max_user_signals * 3
        count = int(connection.execute(
            "SELECT COUNT(*) FROM user_preference_signals WHERE speaker_key=?",
            (speaker_key,),
        ).fetchone()[0])
        overflow = max(0, count - hard_cap)
        if overflow:
            connection.execute(
                """
                DELETE FROM user_preference_signals WHERE rowid IN (
                    SELECT rowid FROM user_preference_signals
                    WHERE speaker_key=? AND pinned=0
                    ORDER BY last_seen ASC, preference_name ASC, preference_value ASC LIMIT ?
                )
                """,
                (speaker_key, overflow),
            )

    def _enforce_user_profile_cap(
        self,
        connection: sqlite3.Connection,
        *,
        protected_key: str = "",
    ) -> bool:
        count = int(connection.execute("SELECT COUNT(*) FROM user_profiles").fetchone()[0])
        overflow = max(0, count - self._policy.max_user_profiles)
        if not overflow:
            return True
        candidates = connection.execute(
            """
            SELECT p.speaker_key FROM user_profiles p
            LEFT JOIN user_preference_controls c
              ON c.speaker_key=p.speaker_key AND c.enabled=1 AND c.pinned=1
            WHERE p.speaker_key<>?
            GROUP BY p.speaker_key
            HAVING COUNT(c.preference_name)=0
            ORDER BY p.last_seen ASC, p.speaker_key ASC
            LIMIT ?
            """,
            (protected_key, overflow),
        ).fetchall()
        if len(candidates) < overflow:
            return False
        connection.executemany(
            "DELETE FROM user_profiles WHERE speaker_key=?",
            [(str(row[0]),) for row in candidates],
        )
        return True

    def load_user_profile(
        self,
        *,
        speaker_key: str,
        now: float | None = None,
    ) -> UserInteractionProfile:
        return self._load_user_profile(speaker_key=speaker_key, now=now, readonly=False)

    def load_user_profile_read_only(
        self,
        *,
        speaker_key: str,
        now: float | None = None,
    ) -> UserInteractionProfile:
        return self._load_user_profile(speaker_key=speaker_key, now=now, readonly=True)

    def _load_user_profile(
        self,
        *,
        speaker_key: str,
        now: float | None,
        readonly: bool,
    ) -> UserInteractionProfile:
        if not _valid_speaker_key(speaker_key):
            return UserInteractionProfile()
        current = _safe_time(now)
        try:
            connect = self._connect_readonly if readonly else self._connect
            with closing(connect()) as connection, connection:
                profile_row = connection.execute(
                    "SELECT last_seen, enabled FROM user_profiles WHERE speaker_key=?",
                    (speaker_key,),
                ).fetchone()
                if profile_row is None:
                    return UserInteractionProfile()
                rows = connection.execute(
                    """
                    SELECT preference_name, preference_value, sample_count, explicit_count,
                           first_seen, last_seen, source, enabled, pinned
                    FROM user_preference_signals
                    WHERE speaker_key=?
                    ORDER BY preference_name ASC, preference_value ASC
                    LIMIT ?
                    """,
                    (speaker_key, self._policy.max_user_signals * 3),
                ).fetchall()
                controls = connection.execute(
                    """
                    SELECT preference_name, preference_value, enabled, pinned, first_seen, last_seen
                    FROM user_preference_controls WHERE speaker_key=?
                    ORDER BY preference_name ASC
                    """,
                    (speaker_key,),
                ).fetchall()
        except Exception:
            return UserInteractionProfile(enabled=False)

        last_seen = min(current, _safe_time(profile_row[0], fallback=current))
        profile_enabled = bool(profile_row[1])
        expired = current - last_seen > self._policy.user_expiry_days * 86400.0
        candidates: list[UserPreferenceSignal] = []
        controlled_names: set[str] = set()
        active_admin_control = False
        for row in controls:
            name, value = str(row[0]), str(row[1])
            if not _valid_user_preference(name, value):
                continue
            controlled_names.add(name)
            enabled = bool(row[2]) and profile_enabled
            pinned = bool(row[3])
            active_admin_control = active_admin_control or bool(enabled and pinned)
            candidates.append(UserPreferenceSignal(
                name=name,
                value=value,
                sample_count=0,
                explicit_count=0,
                confidence=1.0 if enabled and pinned else 0.0,
                first_seen=_safe_time(row[4], fallback=last_seen),
                last_seen=min(current, _safe_time(row[5], fallback=last_seen)),
                decay=1.0,
                source="admin",
                enabled=enabled,
                pinned=pinned,
                qualified=bool(enabled and pinned),
            ))
        for row in rows:
            name, value = str(row[0]), str(row[1])
            if name in controlled_names or not _valid_user_preference(name, value):
                continue
            sample_count = max(0, min(self._policy.max_sample_count, int(row[2] or 0)))
            explicit_count = max(0, min(sample_count, int(row[3] or 0)))
            first_seen = min(current, _safe_time(row[4], fallback=current))
            signal_last_seen = min(current, _safe_time(row[5], fallback=current))
            age_days = max(0.0, (current - signal_last_seen) / 86400.0)
            decay = math.exp(-math.log(2.0) * age_days / self._policy.user_half_life_days)
            span = max(0.0, signal_last_seen - first_seen)
            sample_score = min(1.0, sample_count * decay / self._policy.user_min_samples)
            span_score = min(1.0, span / self._policy.user_min_span_seconds)
            confidence = round(max(0.0, min(1.0, sample_score * span_score)), 4)
            enabled = bool(row[7]) and profile_enabled and not expired
            pinned = bool(row[8])
            qualified = bool(
                enabled
                and (
                    pinned
                    or (
                        sample_count >= self._policy.user_min_samples
                        and span >= self._policy.user_min_span_seconds
                        and confidence >= self._policy.user_confidence_threshold
                    )
                )
            )
            source = str(row[6] or "auto")
            candidates.append(UserPreferenceSignal(
                name=name,
                value=value,
                sample_count=sample_count,
                explicit_count=explicit_count,
                confidence=confidence,
                first_seen=first_seen,
                last_seen=signal_last_seen,
                decay=round(decay, 4),
                source=source if source in {"auto", "admin", "mixed"} else "auto",
                enabled=enabled,
                pinned=pinned,
                qualified=qualified,
            ))
        best_by_name: dict[str, UserPreferenceSignal] = {}
        for signal in candidates:
            current_best = best_by_name.get(signal.name)
            score = (
                signal.source == "admin",
                signal.qualified,
                signal.pinned,
                signal.confidence,
                signal.explicit_count,
                signal.sample_count,
                signal.last_seen,
                signal.value,
            )
            if current_best is None or score > (
                current_best.source == "admin",
                current_best.qualified,
                current_best.pinned,
                current_best.confidence,
                current_best.explicit_count,
                current_best.sample_count,
                current_best.last_seen,
                current_best.value,
            ):
                best_by_name[signal.name] = signal
        selected = tuple(
            sorted(
                best_by_name.values(),
                key=lambda item: (not item.qualified, item.name, item.value),
            )[: self._policy.max_user_signals]
        )
        return UserInteractionProfile(
            signals=selected,
            qualified_count=sum(1 for signal in selected if signal.qualified),
            observed_count=len(selected),
            enabled=profile_enabled and (not expired or active_admin_control),
            last_seen=last_seen,
        )

    def load_qualified_user_profiles(
        self,
        *,
        now: float | None = None,
        limit: int | None = None,
    ) -> tuple[tuple[str, UserInteractionProfile], ...]:
        current = _safe_time(now)
        bounded_limit = max(1, min(self._policy.max_user_profiles, limit if type(limit) is int else self._policy.max_user_profiles))
        try:
            with closing(self._connect()) as connection, connection:
                keys = [
                    str(row[0])
                    for row in connection.execute(
                        "SELECT speaker_key FROM user_profiles WHERE enabled=1 ORDER BY last_seen DESC LIMIT ?",
                        (bounded_limit,),
                    ).fetchall()
                    if _valid_speaker_key(row[0])
                ]
        except Exception:
            return ()
        loaded = []
        for key in keys:
            profile = self.load_user_profile(speaker_key=key, now=current)
            if profile.enabled and profile.qualified_count:
                loaded.append((key, profile))
        return tuple(loaded)

    def set_user_preference_control(
        self,
        speaker_key: str,
        control: UserPreferenceControl,
        *,
        now: float | None = None,
    ) -> bool:
        if not _valid_speaker_key(speaker_key) or type(control) is not UserPreferenceControl:
            return False
        current = _safe_time(now)
        try:
            with closing(self._connect()) as connection, connection:
                connection.execute("BEGIN IMMEDIATE")
                connection.execute(
                    """
                    INSERT INTO user_profiles(speaker_key, first_seen, last_seen, interaction_count, enabled)
                    VALUES(?, ?, ?, 0, 1)
                    ON CONFLICT(speaker_key) DO UPDATE SET last_seen=MAX(user_profiles.last_seen, excluded.last_seen)
                    """,
                    (speaker_key, current, current),
                )
                connection.execute(
                    """
                    INSERT INTO user_preference_controls(
                        speaker_key, preference_name, preference_value, enabled, pinned, first_seen, last_seen
                    ) VALUES(?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(speaker_key, preference_name) DO UPDATE SET
                        preference_value=excluded.preference_value,
                        enabled=excluded.enabled,
                        pinned=excluded.pinned,
                        last_seen=excluded.last_seen
                    """,
                    (
                        speaker_key, control.name, control.value, int(control.enabled), int(control.pinned),
                        current, current,
                    ),
                )
                if not self._enforce_user_profile_cap(connection, protected_key=speaker_key):
                    connection.execute("ROLLBACK")
                    return False
                connection.execute("COMMIT")
            return True
        except Exception:
            return False

    def set_user_enabled(self, speaker_key: str, enabled: bool, *, now: float | None = None) -> bool:
        if not _valid_speaker_key(speaker_key) or type(enabled) is not bool:
            return False
        current = _safe_time(now)
        try:
            with closing(self._connect()) as connection, connection:
                cursor = connection.execute(
                    "UPDATE user_profiles SET enabled=?, last_seen=MAX(last_seen, ?) WHERE speaker_key=?",
                    (int(enabled), current, speaker_key),
                )
            return cursor.rowcount == 1
        except Exception:
            return False

    def reset_user(self, speaker_key: str, *, keep_controls: bool = False) -> bool:
        if not _valid_speaker_key(speaker_key) or type(keep_controls) is not bool:
            return False
        try:
            with closing(self._connect()) as connection, connection:
                connection.execute("BEGIN IMMEDIATE")
                connection.execute(
                    "DELETE FROM feedback_aggregates WHERE target='user' AND owner_key=?",
                    (speaker_key,),
                )
                connection.execute("DELETE FROM user_preference_signals WHERE speaker_key=?", (speaker_key,))
                if keep_controls:
                    has_controls = connection.execute(
                        "SELECT 1 FROM user_preference_controls WHERE speaker_key=? LIMIT 1",
                        (speaker_key,),
                    ).fetchone()
                    if has_controls:
                        connection.execute(
                            "UPDATE user_profiles SET interaction_count=0 WHERE speaker_key=?",
                            (speaker_key,),
                        )
                    else:
                        connection.execute("DELETE FROM user_profiles WHERE speaker_key=?", (speaker_key,))
                else:
                    connection.execute("DELETE FROM user_profiles WHERE speaker_key=?", (speaker_key,))
                connection.execute("COMMIT")
            return True
        except Exception:
            return False

    def record_feedback(
        self,
        *,
        event_key: str,
        speaker_key: str,
        user_key: str,
        signal: FeedbackSignal,
        updates: tuple[AggregateFeedbackUpdate, ...],
        mode: FeedbackMode,
        policy: FeedbackPolicy,
        now: float | None = None,
    ) -> FeedbackResult:
        """Persist aggregate feedback and optionally apply bounded profile effects."""
        if (
            not _valid_speaker_key(event_key)
            or type(speaker_key) is not str
            or (speaker_key and not _valid_speaker_key(speaker_key))
            or (user_key and not _valid_speaker_key(user_key))
            or type(signal) is not FeedbackSignal
            or type(updates) is not tuple
            or len(updates) > 64
            or any(type(update) is not AggregateFeedbackUpdate for update in updates)
            or type(mode) is not FeedbackMode
            or type(policy) is not FeedbackPolicy
        ):
            return FeedbackResult(FeedbackResultStatus.ERROR)
        try:
            signal = FeedbackSignal(
                kind=signal.kind,
                polarity=signal.polarity,
                strength=signal.strength,
                rejected_preferences=signal.rejected_preferences,
            )
            updates = tuple(
                AggregateFeedbackUpdate(
                    target=update.target,
                    feature_name=update.feature_name,
                    feature_value=update.feature_value,
                    positive_weight=update.positive_weight,
                    negative_weight=update.negative_weight,
                    ambiguous_weight=update.ambiguous_weight,
                    repair_increment=update.repair_increment,
                )
                for update in updates
            )
        except (AttributeError, TypeError, ValueError):
            return FeedbackResult(FeedbackResultStatus.ERROR)
        if not _feedback_updates_match_signal(signal, updates, user_key=user_key):
            return FeedbackResult(FeedbackResultStatus.ERROR, signal.kind)
        if mode is FeedbackMode.DISABLED:
            return FeedbackResult(FeedbackResultStatus.DISABLED, signal.kind)
        if not updates:
            return FeedbackResult(FeedbackResultStatus.IGNORED, signal.kind)
        current = _safe_time(now)
        if not self._write_lock.acquire(timeout=3.5):
            return FeedbackResult(FeedbackResultStatus.BUSY, signal.kind)
        try:
            with closing(self._connect()) as connection, connection:
                connection.execute("BEGIN IMMEDIATE")
                inserted = connection.execute(
                    "INSERT OR IGNORE INTO feedback_events(event_key, signal_kind, recorded_at) VALUES(?, ?, ?)",
                    (event_key, signal.kind.value, current),
                )
                if inserted.rowcount != 1:
                    connection.execute("ROLLBACK")
                    return FeedbackResult(FeedbackResultStatus.IGNORED, signal.kind)
                applied_count = 0
                maximum_streak = 0
                for update in updates:
                    owner_key = user_key if update.target is FeedbackTarget.USER else ""
                    prior = connection.execute(
                        """
                        SELECT repair_streak FROM feedback_aggregates
                        WHERE target=? AND owner_key=? AND feature_name=? AND feature_value=?
                        """,
                        (update.target.value, owner_key, update.feature_name, update.feature_value),
                    ).fetchone()
                    prior_streak = max(0, min(policy.max_feedback_count, int(prior[0] or 0))) if prior else 0
                    repair_streak = min(
                        policy.max_feedback_count,
                        prior_streak + 1 if update.repair_increment else 0,
                    )
                    maximum_streak = max(maximum_streak, repair_streak)
                    connection.execute(
                        """
                        INSERT INTO feedback_aggregates(
                            target, owner_key, feature_name, feature_value,
                            positive_count, negative_count, ambiguous_count,
                            positive_weight, negative_weight, ambiguous_weight,
                            repair_streak, last_signal_kind, last_observed_at
                        ) VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        ON CONFLICT(target, owner_key, feature_name, feature_value) DO UPDATE SET
                            positive_count=MIN(?, feedback_aggregates.positive_count + excluded.positive_count),
                            negative_count=MIN(?, feedback_aggregates.negative_count + excluded.negative_count),
                            ambiguous_count=MIN(?, feedback_aggregates.ambiguous_count + excluded.ambiguous_count),
                            positive_weight=MIN(?, feedback_aggregates.positive_weight + excluded.positive_weight),
                            negative_weight=MIN(?, feedback_aggregates.negative_weight + excluded.negative_weight),
                            ambiguous_weight=MIN(?, feedback_aggregates.ambiguous_weight + excluded.ambiguous_weight),
                            repair_streak=excluded.repair_streak,
                            last_signal_kind=excluded.last_signal_kind,
                            last_observed_at=MAX(feedback_aggregates.last_observed_at, excluded.last_observed_at)
                        """,
                        (
                            update.target.value, owner_key, update.feature_name, update.feature_value,
                            1 if update.positive_weight else 0,
                            1 if update.negative_weight or update.repair_increment else 0,
                            1 if update.ambiguous_weight else 0,
                            update.positive_weight, update.negative_weight, update.ambiguous_weight,
                            repair_streak, signal.kind.value, current,
                            policy.max_feedback_count, policy.max_feedback_count, policy.max_feedback_count,
                            float(policy.max_feedback_count), float(policy.max_feedback_count), float(policy.max_feedback_count),
                        ),
                    )
                    distinct_speakers = 0
                    if update.ambiguous_weight and speaker_key:
                        connection.execute(
                            """
                            INSERT INTO feedback_speakers(
                                target, owner_key, feature_name, feature_value, speaker_key,
                                observation_count, last_observed_at
                            ) VALUES(?, ?, ?, ?, ?, 1, ?)
                            ON CONFLICT(target, owner_key, feature_name, feature_value, speaker_key) DO UPDATE SET
                                observation_count=MIN(?, feedback_speakers.observation_count + 1),
                                last_observed_at=MAX(feedback_speakers.last_observed_at, excluded.last_observed_at)
                            """,
                            (
                                update.target.value, owner_key, update.feature_name, update.feature_value,
                                speaker_key, current, policy.max_feedback_count,
                            ),
                        )
                        distinct_speakers = int(connection.execute(
                            """
                            SELECT COUNT(*) FROM feedback_speakers
                            WHERE target=? AND owner_key=? AND feature_name=? AND feature_value=?
                            """,
                            (update.target.value, owner_key, update.feature_name, update.feature_value),
                        ).fetchone()[0])
                    if mode is FeedbackMode.APPLY:
                        applied_count += self._apply_feedback_effect(
                            connection,
                            update=update,
                            signal=signal,
                            speaker_key=owner_key,
                            repair_streak=repair_streak,
                            ambiguous_distinct_speakers=distinct_speakers,
                            policy=policy,
                            now=current,
                        )
                connection.execute(
                    """
                    DELETE FROM feedback_events WHERE event_key IN (
                        SELECT event_key FROM feedback_events
                        ORDER BY recorded_at DESC, event_key DESC LIMIT -1 OFFSET ?
                    )
                    """,
                    (policy.max_feedback_count,),
                )
                connection.execute("COMMIT")
            status = FeedbackResultStatus.OBSERVED
            if mode is FeedbackMode.APPLY and applied_count:
                status = FeedbackResultStatus.APPLIED
            elif signal.kind is FeedbackSignalKind.NATURALNESS_REPAIR:
                status = FeedbackResultStatus.REPAIR_TRACKED
            return FeedbackResult(
                status,
                signal.kind,
                update_count=len(updates),
                applied_count=min(128, applied_count),
                repair_streak_bucket=_repair_bucket(maximum_streak),
            )
        except sqlite3.OperationalError as exc:
            status = FeedbackResultStatus.BUSY if "locked" in str(exc).lower() or "busy" in str(exc).lower() else FeedbackResultStatus.ERROR
            return FeedbackResult(status, signal.kind)
        except Exception:
            return FeedbackResult(FeedbackResultStatus.ERROR, signal.kind)
        finally:
            self._write_lock.release()

    def _apply_feedback_effect(
        self,
        connection: sqlite3.Connection,
        *,
        update: AggregateFeedbackUpdate,
        signal: FeedbackSignal,
        speaker_key: str,
        repair_streak: int,
        ambiguous_distinct_speakers: int,
        policy: FeedbackPolicy,
        now: float,
    ) -> int:
        if update.target is FeedbackTarget.SESSION:
            return 0
        is_repair = bool(update.repair_increment)
        if is_repair and repair_streak < policy.repair_threshold:
            return 0
        if update.ambiguous_weight and ambiguous_distinct_speakers < policy.ambiguous_min_distinct_speakers:
            return 0
        positive = bool(update.positive_weight or update.ambiguous_weight)
        negative = bool(update.negative_weight or is_repair)
        if update.target is FeedbackTarget.GROUP:
            if signal.kind is FeedbackSignalKind.ADMIN_DISABLE:
                cursor = connection.execute(
                    "UPDATE aggregate_signals SET enabled=0, pinned=0 WHERE feature_name=? AND feature_value=?",
                    (update.feature_name, update.feature_value),
                )
                return max(0, cursor.rowcount)
            if positive:
                if not self._group_feedback_target_qualified(
                    connection,
                    update.feature_name,
                    update.feature_value,
                    now,
                ):
                    return 0
                cursor = connection.execute(
                    """
                    UPDATE aggregate_signals
                    SET sample_count=MIN(?, sample_count + 1), last_seen=MAX(last_seen, ?)
                    WHERE feature_name=? AND feature_value=? AND enabled=1
                    """,
                    (self._policy.max_sample_count, now, update.feature_name, update.feature_value),
                )
                return max(0, cursor.rowcount)
            if negative:
                cursor = connection.execute(
                    """
                    UPDATE aggregate_signals
                    SET sample_count=MAX(0, sample_count - ?)
                    WHERE feature_name=? AND feature_value=? AND pinned=0
                    """,
                    (2 if signal.strength.value == "high" else 1, update.feature_name, update.feature_value),
                )
                return max(0, cursor.rowcount)
            return 0
        if not speaker_key:
            return 0
        if (
            update.feature_name == "nickname"
            and signal.kind not in {FeedbackSignalKind.ADMIN_DISABLE, FeedbackSignalKind.PREFERENCE_REJECTION}
        ):
            return 0
        value_clause = "" if update.feature_name == "nickname" else " AND preference_value=?"
        parameters: tuple[object, ...] = (speaker_key, update.feature_name)
        if value_clause:
            parameters = (*parameters, update.feature_value)
        if signal.kind is FeedbackSignalKind.ADMIN_DISABLE:
            signal_cursor = connection.execute(
                f"UPDATE user_preference_signals SET enabled=0, pinned=0 WHERE speaker_key=? AND preference_name=?{value_clause}",
                parameters,
            )
            control_cursor = connection.execute(
                "UPDATE user_preference_controls SET enabled=0, pinned=0 WHERE speaker_key=? AND preference_name=?",
                (speaker_key, update.feature_name),
            )
            return max(0, signal_cursor.rowcount) + max(0, control_cursor.rowcount)
        if signal.kind is FeedbackSignalKind.PREFERENCE_REJECTION:
            cursor = connection.execute(
                f"UPDATE user_preference_signals SET enabled=0, pinned=0 WHERE speaker_key=? AND preference_name=?{value_clause} AND pinned=0",
                parameters,
            )
            return max(0, cursor.rowcount)
        if positive:
            rows = connection.execute(
                f"""
                SELECT preference_value, sample_count, first_seen, last_seen
                FROM user_preference_signals
                WHERE speaker_key=? AND preference_name=?{value_clause} AND enabled=1
                """,
                parameters,
            ).fetchall()
            applied = 0
            for preference_value, _sample_count, _first_seen, _last_seen in rows:
                if not self._user_feedback_target_qualified(
                    connection,
                    speaker_key,
                    update.feature_name,
                    str(preference_value),
                    now,
                ):
                    continue
                applied += max(0, connection.execute(
                    """
                    UPDATE user_preference_signals
                    SET sample_count=MIN(?, sample_count + 1), last_seen=MAX(last_seen, ?)
                    WHERE speaker_key=? AND preference_name=? AND preference_value=? AND enabled=1
                    """,
                    (
                        self._policy.max_sample_count,
                        now,
                        speaker_key,
                        update.feature_name,
                        str(preference_value),
                    ),
                ).rowcount)
                break
            return applied
        if negative:
            cursor = connection.execute(
                f"""
                UPDATE user_preference_signals SET sample_count=MAX(0, sample_count - ?)
                WHERE speaker_key=? AND preference_name=?{value_clause} AND pinned=0
                """,
                (2 if signal.strength.value == "high" else 1, *parameters),
            )
            return max(0, cursor.rowcount)
        return 0

    def _group_feedback_target_qualified(
        self,
        connection: sqlite3.Connection,
        feature_name: str,
        feature_value: str,
        now: float,
    ) -> bool:
        row = connection.execute(
            """
            SELECT s.sample_count, s.legacy_sample_count, s.last_seen, s.source,
                   s.enabled, s.pinned, COUNT(sp.speaker_key),
                   COALESCE(SUM(MIN(sp.observation_count, ?)), 0)
            FROM aggregate_signals s
            LEFT JOIN signal_speakers sp
              ON sp.feature_name=s.feature_name AND sp.feature_value=s.feature_value
            WHERE s.feature_name=? AND s.feature_value=?
            GROUP BY s.feature_name, s.feature_value
            """,
            (
                max(1, math.ceil(self._policy.min_samples / self._policy.min_distinct_speakers)),
                feature_name,
                feature_value,
            ),
        ).fetchone()
        if row is None or not bool(row[4]):
            return False
        if bool(row[5]) or str(row[3] or "") == "manual":
            return True
        sample_count = max(0, min(self._policy.max_sample_count, int(row[0] or 0)))
        legacy_count = max(0, min(sample_count, int(row[1] or 0)))
        last_seen = min(now, _safe_time(row[2], fallback=now))
        decay = math.exp(
            -math.log(2.0) * max(0.0, (now - last_seen) / 86400.0) / self._policy.half_life_days
        )
        speakers = max(0, min(self._policy.max_speakers_per_signal, int(row[6] or 0)))
        balanced_samples = max(0, min(self._policy.max_sample_count, int(row[7] or 0)))
        effective_samples = (min(max(0, sample_count - legacy_count), balanced_samples) + legacy_count * 0.15) * decay
        confidence = min(1.0, effective_samples / self._policy.min_samples) * min(
            1.0,
            speakers / self._policy.min_distinct_speakers,
        )
        return bool(
            balanced_samples >= self._policy.min_samples
            and speakers >= self._policy.min_distinct_speakers
            and confidence >= self._policy.confidence_threshold
        )

    def _user_feedback_target_qualified(
        self,
        connection: sqlite3.Connection,
        speaker_key: str,
        preference_name: str,
        preference_value: str,
        now: float,
    ) -> bool:
        row = connection.execute(
            """
            SELECT s.sample_count, s.first_seen, s.last_seen, s.enabled, s.pinned,
                   p.enabled, p.last_seen
            FROM user_preference_signals s
            JOIN user_profiles p ON p.speaker_key=s.speaker_key
            WHERE s.speaker_key=? AND s.preference_name=? AND s.preference_value=?
            """,
            (speaker_key, preference_name, preference_value),
        ).fetchone()
        if row is None or not bool(row[3]) or not bool(row[5]):
            return False
        if bool(row[4]):
            return True
        profile_last_seen = min(now, _safe_time(row[6], fallback=now))
        if now - profile_last_seen > self._policy.user_expiry_days * 86400.0:
            return False
        sample_count = max(0, min(self._policy.max_sample_count, int(row[0] or 0)))
        first_seen = min(now, _safe_time(row[1], fallback=now))
        last_seen = min(now, _safe_time(row[2], fallback=now))
        span = max(0.0, last_seen - first_seen)
        age_days = max(0.0, (now - last_seen) / 86400.0)
        decay = math.exp(-math.log(2.0) * age_days / self._policy.user_half_life_days)
        confidence = min(1.0, sample_count * decay / self._policy.user_min_samples) * min(
            1.0,
            span / self._policy.user_min_span_seconds,
        )
        return bool(
            sample_count >= self._policy.user_min_samples
            and span >= self._policy.user_min_span_seconds
            and confidence >= self._policy.user_confidence_threshold
        )

    def feedback_diagnostics(self) -> dict[str, int | str | bool]:
        try:
            with closing(self._connect()) as connection, connection:
                row = connection.execute(
                    """
                    SELECT COUNT(*), COALESCE(SUM(positive_count), 0),
                           COALESCE(SUM(negative_count), 0), COALESCE(SUM(ambiguous_count), 0),
                           COALESCE(MAX(repair_streak), 0)
                    FROM feedback_aggregates
                    """
                ).fetchone()
                event_count = int(connection.execute("SELECT COUNT(*) FROM feedback_events").fetchone()[0])
            return {
                "healthy": True,
                "aggregate_count": max(0, int(row[0] or 0)),
                "positive_count": max(0, int(row[1] or 0)),
                "negative_count": max(0, int(row[2] or 0)),
                "ambiguous_count": max(0, int(row[3] or 0)),
                "repair_streak_bucket": _repair_bucket(max(0, int(row[4] or 0))),
                "event_count": max(0, event_count),
            }
        except Exception:
            return {
                "healthy": False, "aggregate_count": 0, "positive_count": 0,
                "negative_count": 0, "ambiguous_count": 0,
                "repair_streak_bucket": "none", "event_count": 0,
            }

    def admin_mode(self, target: AdminTarget, *, default: LearningMode | FeedbackMode) -> LearningMode | FeedbackMode:
        return self._admin_mode(target, default=default, readonly=False)

    def admin_mode_read_only(
        self,
        target: AdminTarget,
        *,
        default: LearningMode | FeedbackMode,
    ) -> LearningMode | FeedbackMode:
        return self._admin_mode(target, default=default, readonly=True)

    def _admin_mode(
        self,
        target: AdminTarget,
        *,
        default: LearningMode | FeedbackMode,
        readonly: bool,
    ) -> LearningMode | FeedbackMode:
        if target not in {AdminTarget.GROUP_MODE, AdminTarget.USER_MODE, AdminTarget.FEEDBACK_MODE}:
            return default
        try:
            connect = self._connect_readonly if readonly else self._connect
            with closing(connect()) as connection, connection:
                row = connection.execute("SELECT mode FROM admin_modes WHERE target=?", (target.value,)).fetchone()
            if row is None:
                return default
            return FeedbackMode.normalize(row[0], default=default) if target is AdminTarget.FEEDBACK_MODE else LearningMode.normalize(row[0], default=default)
        except Exception:
            return default

    def set_admin_mode(
        self,
        target: AdminTarget,
        mode: LearningMode | FeedbackMode,
        *,
        authorization_source: AuthorizationSource,
        now: float | None = None,
    ) -> AdminResult:
        valid = (
            (target in {AdminTarget.GROUP_MODE, AdminTarget.USER_MODE} and type(mode) is LearningMode)
            or (target is AdminTarget.FEEDBACK_MODE and type(mode) is FeedbackMode)
        )
        if not valid or type(authorization_source) is not AuthorizationSource:
            return AdminResult.REJECTED
        try:
            with closing(self._connect()) as connection, connection:
                connection.execute("BEGIN IMMEDIATE")
                prior = connection.execute("SELECT mode FROM admin_modes WHERE target=?", (target.value,)).fetchone()
                connection.execute(
                    "INSERT INTO admin_modes(target, mode) VALUES(?, ?) ON CONFLICT(target) DO UPDATE SET mode=excluded.mode",
                    (target.value, mode.value),
                )
                changed = prior is None or str(prior[0]) != mode.value
                self._append_audit(connection, AdminAction.SET_MODE, target, AdminResult.SUCCESS, authorization_source, changed, 1 if changed else 0, now)
                connection.execute("COMMIT")
            return AdminResult.SUCCESS
        except Exception:
            return AdminResult.ERROR

    def mutate_group_feature(
        self,
        action: AdminAction,
        name: str,
        value: str,
        *,
        step: int = 1,
        authorization_source: AuthorizationSource,
        now: float | None = None,
    ) -> AdminResult:
        if (
            action not in {AdminAction.PIN, AdminAction.WEAKEN, AdminAction.DISABLE}
            or not _valid_signal(name, value)
            or name not in FEATURE_VALUES
            or type(step) is not int or not 1 <= step <= 10
            or type(authorization_source) is not AuthorizationSource
        ):
            if type(action) is AdminAction and action in {AdminAction.PIN, AdminAction.WEAKEN, AdminAction.DISABLE} and type(authorization_source) is AuthorizationSource:
                self.record_admin_audit(action, AdminTarget.GROUP_FEATURE, AdminResult.REJECTED, authorization_source)
            return AdminResult.REJECTED
        try:
            with closing(self._connect()) as connection, connection:
                connection.execute("BEGIN IMMEDIATE")
                row = connection.execute(
                    "SELECT sample_count, enabled, pinned, source FROM aggregate_signals WHERE feature_name=? AND feature_value=?",
                    (name, value),
                ).fetchone()
                if row is None:
                    result = AdminResult.NOT_FOUND
                    changed = False
                    delta = 0
                elif action is AdminAction.PIN:
                    if not bool(row[1]):
                        result, changed, delta = AdminResult.CONFLICT, False, 0
                    else:
                        changed = not bool(row[2])
                        connection.execute(
                            "UPDATE aggregate_signals SET pinned=1 WHERE feature_name=? AND feature_value=? AND enabled=1",
                            (name, value),
                        )
                        result, delta = AdminResult.SUCCESS, 1 if changed else 0
                elif action is AdminAction.DISABLE:
                    changed = bool(row[1]) or bool(row[2])
                    connection.execute(
                        "UPDATE aggregate_signals SET enabled=0, pinned=0 WHERE feature_name=? AND feature_value=?",
                        (name, value),
                    )
                    result, delta = AdminResult.SUCCESS, -1 if changed else 0
                elif bool(row[2]) or str(row[3]) == "manual":
                    result, changed, delta = AdminResult.CONFLICT, False, 0
                else:
                    before = max(0, int(row[0] or 0))
                    after = max(0, before - step)
                    changed = after != before
                    connection.execute(
                        "UPDATE aggregate_signals SET sample_count=? WHERE feature_name=? AND feature_value=?",
                        (after, name, value),
                    )
                    result, delta = AdminResult.SUCCESS, after - before
                self._append_audit(connection, action, AdminTarget.GROUP_FEATURE, result, authorization_source, changed, delta, now)
                connection.execute("COMMIT")
            return result
        except Exception:
            return AdminResult.ERROR

    def mutate_user_preference(
        self,
        action: AdminAction,
        speaker_key: str,
        name: str,
        value: str,
        *,
        authorization_source: AuthorizationSource,
        now: float | None = None,
    ) -> AdminResult:
        if (
            action not in {AdminAction.REINFORCE_USER, AdminAction.DISABLE_USER}
            or not _valid_speaker_key(speaker_key)
            or not _valid_user_preference(name, value)
            or name == "nickname"
            or type(authorization_source) is not AuthorizationSource
        ):
            if type(action) is AdminAction and action in {AdminAction.REINFORCE_USER, AdminAction.DISABLE_USER} and type(authorization_source) is AuthorizationSource:
                self.record_admin_audit(action, AdminTarget.USER_PREFERENCE, AdminResult.REJECTED, authorization_source)
            return AdminResult.REJECTED
        current = _safe_time(now)
        try:
            with closing(self._connect()) as connection, connection:
                connection.execute("BEGIN IMMEDIATE")
                row = connection.execute(
                    "SELECT enabled, pinned FROM user_preference_signals "
                    "WHERE speaker_key=? AND preference_name=? AND preference_value=?",
                    (speaker_key, name, value),
                ).fetchone()
                if row is None:
                    result, changed = AdminResult.NOT_FOUND, False
                else:
                    enabled = action is AdminAction.REINFORCE_USER
                    prior_control = connection.execute(
                        "SELECT preference_value, enabled, pinned FROM user_preference_controls "
                        "WHERE speaker_key=? AND preference_name=?",
                        (speaker_key, name),
                    ).fetchone()
                    desired = (value, int(enabled), int(enabled))
                    changed = (
                        prior_control is None
                        or (str(prior_control[0]), int(prior_control[1]), int(prior_control[2])) != desired
                        or (int(row[0]), int(row[1])) != (int(enabled), int(enabled))
                    )
                    connection.execute(
                        "INSERT INTO user_preference_controls(speaker_key, preference_name, preference_value, enabled, pinned, first_seen, last_seen) "
                        "VALUES(?, ?, ?, ?, ?, ?, ?) ON CONFLICT(speaker_key, preference_name) DO UPDATE SET "
                        "preference_value=excluded.preference_value, enabled=excluded.enabled, pinned=excluded.pinned, last_seen=excluded.last_seen",
                        (speaker_key, name, value, int(enabled), int(enabled), current, current),
                    )
                    connection.execute(
                        "UPDATE user_preference_signals SET enabled=?, pinned=? WHERE speaker_key=? AND preference_name=? AND preference_value=?",
                        (int(enabled), int(enabled), speaker_key, name, value),
                    )
                    result = AdminResult.SUCCESS
                self._append_audit(connection, action, AdminTarget.USER_PREFERENCE, result, authorization_source, changed, 1 if changed else 0, now)
                connection.execute("COMMIT")
            return result
        except Exception:
            return AdminResult.ERROR

    def audit_events(self, *, limit: int = 32) -> tuple[AuditEvent, ...]:
        return self._audit_events(limit=limit, readonly=False)

    def audit_events_read_only(self, *, limit: int = 32) -> tuple[AuditEvent, ...]:
        return self._audit_events(limit=limit, readonly=True)

    def _audit_events(self, *, limit: int, readonly: bool) -> tuple[AuditEvent, ...]:
        bounded = max(0, min(64, limit if type(limit) is int else 32))
        try:
            connect = self._connect_readonly if readonly else self._connect
            with closing(connect()) as connection, connection:
                rows = connection.execute(
                    "SELECT sequence, action, target, result, authorization_source, changed, delta_count, day_bucket "
                    "FROM admin_audit ORDER BY sequence DESC LIMIT ?", (bounded,),
                ).fetchall()
            return tuple(AuditEvent(int(row[0]), AdminAction(row[1]), AdminTarget(row[2]), AdminResult(row[3]),
                                    AuthorizationSource(row[4]), bool(row[5]), int(row[6]), int(row[7])) for row in rows)
        except Exception:
            return ()

    def user_admin_counts_read_only(self, *, now: float | None = None) -> dict[str, int]:
        current = _safe_time(now)
        try:
            with closing(self._connect_readonly()) as connection, connection:
                rows = connection.execute(
                    "SELECT speaker_key, last_seen FROM user_profiles ORDER BY speaker_key LIMIT ?",
                    (self._policy.max_user_profiles,),
                ).fetchall()
        except Exception:
            return {"count": 0, "qualified": 0, "fresh": 0, "stale": 0, "expired": 0}
        fresh = stale = expired = qualified = 0
        for raw_key, raw_last_seen in rows:
            age_days = max(
                0.0,
                (current - min(current, _safe_time(raw_last_seen, fallback=current))) / 86400.0,
            )
            if age_days > self._policy.user_expiry_days:
                expired += 1
            elif age_days > self._policy.user_half_life_days:
                stale += 1
            else:
                fresh += 1
            profile = self.load_user_profile_read_only(speaker_key=str(raw_key), now=current)
            if profile.qualified_count:
                qualified += 1
        return {
            "count": len(rows),
            "qualified": qualified,
            "fresh": fresh,
            "stale": stale,
            "expired": expired,
        }

    def record_admin_audit(
        self,
        action: AdminAction,
        target: AdminTarget,
        result: AdminResult,
        authorization_source: AuthorizationSource,
        *,
        changed: bool = False,
        delta_count: int = 0,
        now: float | None = None,
    ) -> bool:
        if any((type(action) is not AdminAction, type(target) is not AdminTarget,
                type(result) is not AdminResult, type(authorization_source) is not AuthorizationSource,
                type(changed) is not bool, type(delta_count) is not int)):
            return False
        try:
            with closing(self._connect()) as connection, connection:
                connection.execute("BEGIN IMMEDIATE")
                self._append_audit(connection, action, target, result, authorization_source, changed, delta_count, now)
                connection.execute("COMMIT")
            return True
        except Exception:
            return False

    @staticmethod
    def _append_audit(
        connection: sqlite3.Connection,
        action: AdminAction,
        target: AdminTarget,
        result: AdminResult,
        authorization_source: AuthorizationSource,
        changed: bool,
        delta_count: int,
        now: float | None,
    ) -> None:
        day = int(_safe_time(now) // 86400)
        connection.execute(
            "INSERT INTO admin_audit(action, target, result, authorization_source, changed, delta_count, day_bucket) VALUES(?, ?, ?, ?, ?, ?, ?)",
            (action.value, target.value, result.value, authorization_source.value, int(changed), max(-10000, min(10000, delta_count)), day),
        )
        connection.execute(
            "DELETE FROM admin_audit WHERE sequence NOT IN (SELECT sequence FROM admin_audit ORDER BY sequence DESC LIMIT ?)",
            (MAX_AUDIT_EVENTS,),
        )

    def export_configuration(
        self,
        *,
        group_mode: LearningMode,
        user_mode: LearningMode,
        feedback_mode: FeedbackMode,
        authorization_source: AuthorizationSource,
        persona_configured: bool = False,
        persona_size: PersonaSizeBand = PersonaSizeBand.EMPTY,
        now: float | None = None,
    ) -> NonContentExport | None:
        if (type(group_mode) is not LearningMode or type(user_mode) is not LearningMode
                or type(feedback_mode) is not FeedbackMode or type(authorization_source) is not AuthorizationSource):
            return None
        try:
            with closing(self._connect()) as connection, connection:
                connection.execute("BEGIN IMMEDIATE")
                features_rows = connection.execute(
                    "SELECT feature_name, feature_value, enabled, pinned, sample_count FROM aggregate_signals "
                    "WHERE (pinned=1 OR enabled=0) ORDER BY feature_name, feature_value LIMIT 64"
                ).fetchall()
                user_rows = connection.execute(
                    "SELECT speaker_key, preference_name, preference_value, enabled, pinned FROM user_preference_controls "
                    "WHERE preference_name!='nickname' ORDER BY speaker_key, preference_name LIMIT 256"
                ).fetchall()
                owners = {owner: f"u{index + 1}" for index, owner in enumerate(sorted({str(row[0]) for row in user_rows}))}
                features = tuple(
                    ExportFeature(str(row[0]), str(row[1]), pinned=bool(row[3]), disabled=not bool(row[2]),
                                  weight=(
                                      WeightBand.WEAK
                                      if int(row[4] or 0) < self._policy.min_samples
                                      else WeightBand.STRONG
                                      if int(row[4] or 0) >= self._policy.min_samples * 2
                                      else WeightBand.NORMAL
                                  ))
                    for row in features_rows if str(row[0]) in FEATURE_VALUES and str(row[1]) in FEATURE_VALUES[str(row[0])]
                )
                users = tuple(
                    ExportUserPreference(owners[str(row[0])], str(row[1]), str(row[2]), pinned=bool(row[4]), disabled=not bool(row[3]))
                    for row in user_rows if str(row[1]) in USER_PREFERENCE_VALUES and str(row[2]) in USER_PREFERENCE_VALUES[str(row[1])]
                )
                payload = json.dumps({
                    "version": 1,
                    "owners": [[slot, owner] for owner, slot in sorted(owners.items())],
                    "features": [[item.name, item.value, item.pinned, item.disabled, item.weight.value] for item in features],
                    "users": [[item.slot, item.name, item.value, item.pinned, item.disabled] for item in users],
                    "modes": [group_mode.value, user_mode.value, feedback_mode.value],
                }, ensure_ascii=True, sort_keys=True, separators=(",", ":"))
                identity_payload = json.dumps({
                    "configuration": json.loads(payload),
                    "persona_configured": bool(persona_configured),
                    "persona_size": (
                        persona_size.value
                        if type(persona_size) is PersonaSizeBand
                        else PersonaSizeBand.EMPTY.value
                    ),
                }, ensure_ascii=True, sort_keys=True, separators=(",", ":"))
                snapshot_id = hashlib.sha256(
                    os.fspath(self._path.absolute()).encode("utf-8", "surrogatepass")
                    + b"\0"
                    + identity_payload.encode("ascii")
                ).hexdigest()[:32]
                export = NonContentExport(
                    group_mode=group_mode, user_mode=user_mode, feedback_mode=feedback_mode,
                    features=features, users=users, persona_configured=bool(persona_configured),
                    persona_size=persona_size if type(persona_size) is PersonaSizeBand else PersonaSizeBand.EMPTY,
                    snapshot_id=snapshot_id,
                )
                connection.execute("DELETE FROM admin_snapshots WHERE snapshot_id=?", (snapshot_id,))
                connection.execute(
                    "INSERT INTO admin_snapshots(snapshot_id, digest, payload, day_bucket) VALUES(?, ?, ?, ?)",
                    (snapshot_id, export.digest(), payload, int(_safe_time(now) // 86400)),
                )
                connection.execute(
                    "DELETE FROM admin_snapshots WHERE rowid NOT IN "
                    "(SELECT rowid FROM admin_snapshots ORDER BY rowid DESC LIMIT 8)"
                )
                self._append_audit(connection, AdminAction.EXPORT, AdminTarget.CONFIGURATION,
                                   AdminResult.SUCCESS, authorization_source, True,
                                   len(features) + len(users), now)
                connection.execute("COMMIT")
            return export
        except Exception:
            return None

    def restore_configuration(
        self,
        export: NonContentExport,
        *,
        authorization_source: AuthorizationSource,
        now: float | None = None,
    ) -> AdminResult:
        if type(export) is not NonContentExport or not export.snapshot_id or type(authorization_source) is not AuthorizationSource:
            if type(authorization_source) is AuthorizationSource:
                self.record_admin_audit(AdminAction.RESTORE, AdminTarget.CONFIGURATION, AdminResult.REJECTED, authorization_source)
            return AdminResult.REJECTED
        try:
            with closing(self._connect()) as connection, connection:
                connection.execute("BEGIN IMMEDIATE")
                row = connection.execute(
                    "SELECT digest, payload FROM admin_snapshots WHERE snapshot_id=?", (export.snapshot_id,),
                ).fetchone()
                if row is None or str(row[0]) != export.digest():
                    self._append_audit(connection, AdminAction.RESTORE, AdminTarget.CONFIGURATION,
                                       AdminResult.NOT_FOUND, authorization_source, False, 0, now)
                    connection.execute("COMMIT")
                    return AdminResult.NOT_FOUND
                raw_payload = str(row[1])
                if len(raw_payload) > 128_000:
                    connection.execute("ROLLBACK")
                    return AdminResult.REJECTED
                payload = json.loads(raw_payload)
                if type(payload) is not dict or set(payload) != {"version", "owners", "features", "users", "modes"} or payload.get("version") != 1:
                    connection.execute("ROLLBACK")
                    return AdminResult.REJECTED
                expected_features = [
                    [item.name, item.value, item.pinned, item.disabled, item.weight.value]
                    for item in export.features
                ]
                expected_users = [
                    [item.slot, item.name, item.value, item.pinned, item.disabled]
                    for item in export.users
                ]
                expected_modes = [export.group_mode.value, export.user_mode.value, export.feedback_mode.value]
                if (
                    payload.get("features") != expected_features
                    or payload.get("users") != expected_users
                    or payload.get("modes") != expected_modes
                    or type(payload.get("owners")) is not list
                    or len(payload["owners"]) > 256
                ):
                    connection.execute("ROLLBACK")
                    return AdminResult.REJECTED
                owners: dict[str, str] = {}
                for item in payload["owners"]:
                    if (
                        type(item) is not list
                        or len(item) != 2
                        or type(item[0]) is not str
                        or item[0] in owners
                        or not _valid_speaker_key(item[1])
                    ):
                        connection.execute("ROLLBACK")
                        return AdminResult.REJECTED
                    owners[item[0]] = item[1]
                self._store_pre_restore_snapshot(connection, now)
                for target, mode in ((AdminTarget.GROUP_MODE, export.group_mode), (AdminTarget.USER_MODE, export.user_mode), (AdminTarget.FEEDBACK_MODE, export.feedback_mode)):
                    connection.execute(
                        "INSERT INTO admin_modes(target, mode) VALUES(?, ?) ON CONFLICT(target) DO UPDATE SET mode=excluded.mode",
                        (target.value, mode.value),
                    )
                connection.execute(
                    "UPDATE aggregate_signals SET enabled=1, pinned=0 WHERE feature_name IN (%s)"
                    % ",".join("?" for _ in FEATURE_VALUES),
                    tuple(FEATURE_VALUES),
                )
                for item in export.features:
                    current = _safe_time(now)
                    sample_count = _sample_count_for_weight(item.weight, self._policy)
                    connection.execute(
                        """
                        INSERT INTO aggregate_signals(
                            feature_name, feature_value, sample_count, legacy_sample_count,
                            first_seen, last_seen, source, enabled, pinned
                        ) VALUES(?, ?, ?, 0, ?, ?, 'manual', ?, ?)
                        ON CONFLICT(feature_name, feature_value) DO UPDATE SET
                            sample_count=excluded.sample_count,
                            enabled=excluded.enabled,
                            pinned=excluded.pinned
                        """,
                        (
                            item.name,
                            item.value,
                            sample_count,
                            current,
                            current,
                            int(not item.disabled),
                            int(item.pinned and not item.disabled),
                        ),
                    )
                connection.execute("DELETE FROM user_preference_controls WHERE preference_name!='nickname'")
                for item in export.users:
                    key = owners.get(item.slot)
                    if not key:
                        raise ValueError("invalid snapshot binding")
                    connection.execute(
                        "INSERT INTO user_preference_controls(speaker_key, preference_name, preference_value, enabled, pinned, first_seen, last_seen) "
                        "VALUES(?, ?, ?, ?, ?, ?, ?)",
                        (key, item.name, item.value, int(not item.disabled), int(item.pinned and not item.disabled), _safe_time(now), _safe_time(now)),
                    )
                self._append_audit(connection, AdminAction.RESTORE, AdminTarget.CONFIGURATION, AdminResult.SUCCESS,
                                   authorization_source, True, len(export.features) + len(export.users), now)
                connection.execute("COMMIT")
            return AdminResult.SUCCESS
        except Exception:
            return AdminResult.ERROR

    def _store_pre_restore_snapshot(self, connection: sqlite3.Connection, now: float | None) -> None:
        mode_rows = connection.execute("SELECT target, mode FROM admin_modes ORDER BY target").fetchall()
        feature_rows = connection.execute(
            "SELECT feature_name, feature_value, enabled, pinned FROM aggregate_signals "
            "WHERE pinned=1 OR enabled=0 ORDER BY feature_name, feature_value LIMIT 64"
        ).fetchall()
        user_rows = connection.execute(
            "SELECT speaker_key, preference_name, preference_value, enabled, pinned FROM user_preference_controls "
            "WHERE preference_name!='nickname' ORDER BY speaker_key, preference_name LIMIT 256"
        ).fetchall()
        payload = json.dumps({
            "version": 1,
            "kind": "pre_restore",
            "modes": [[str(row[0]), str(row[1])] for row in mode_rows],
            "features": [[str(row[0]), str(row[1]), bool(row[2]), bool(row[3])] for row in feature_rows],
            "users": [[str(row[0]), str(row[1]), str(row[2]), bool(row[3]), bool(row[4])] for row in user_rows],
        }, ensure_ascii=True, sort_keys=True, separators=(",", ":"))
        snapshot_id = os.urandom(16).hex()
        digest = hashlib.sha256(payload.encode("ascii")).hexdigest()
        connection.execute(
            "INSERT INTO admin_snapshots(snapshot_id, digest, payload, day_bucket) VALUES(?, ?, ?, ?)",
            (snapshot_id, digest, payload, int(_safe_time(now) // 86400)),
        )
        connection.execute(
            "DELETE FROM admin_snapshots WHERE snapshot_id NOT IN "
            "(SELECT snapshot_id FROM admin_snapshots ORDER BY rowid DESC LIMIT 8)"
        )

    def reset_admin_scope(
        self,
        target: AdminTarget,
        *,
        speaker_key: str = "",
        authorization_source: AuthorizationSource,
        now: float | None = None,
    ) -> AdminResult:
        if target not in {AdminTarget.GROUP_AUTOMATIC, AdminTarget.USER_PROFILE, AdminTarget.FEEDBACK, AdminTarget.ALL_LEARNED}:
            return AdminResult.REJECTED
        if target is AdminTarget.USER_PROFILE and not _valid_speaker_key(speaker_key):
            if type(authorization_source) is AuthorizationSource:
                self.record_admin_audit(AdminAction.RESET, target, AdminResult.REJECTED, authorization_source)
            return AdminResult.REJECTED
        try:
            with closing(self._connect()) as connection, connection:
                connection.execute("BEGIN IMMEDIATE")
                before = connection.total_changes
                if target in {AdminTarget.GROUP_AUTOMATIC, AdminTarget.ALL_LEARNED}:
                    connection.execute("DELETE FROM signal_speakers")
                    connection.execute("DELETE FROM aggregate_signals WHERE pinned=0 AND source!='manual'")
                if target is AdminTarget.USER_PROFILE:
                    connection.execute("DELETE FROM user_profiles WHERE speaker_key=?", (speaker_key,))
                    connection.execute("DELETE FROM feedback_aggregates WHERE target='user' AND owner_key=?", (speaker_key,))
                elif target is AdminTarget.ALL_LEARNED:
                    connection.execute("DELETE FROM user_preference_signals")
                    connection.execute("DELETE FROM user_profiles WHERE speaker_key NOT IN (SELECT speaker_key FROM user_preference_controls)")
                if target in {AdminTarget.FEEDBACK, AdminTarget.ALL_LEARNED}:
                    connection.execute("DELETE FROM feedback_speakers")
                    connection.execute("DELETE FROM feedback_aggregates")
                    connection.execute("DELETE FROM feedback_events")
                delta = max(0, connection.total_changes - before)
                self._append_audit(connection, AdminAction.RESET, target, AdminResult.SUCCESS, authorization_source, bool(delta), -min(10000, delta), now)
                connection.execute("COMMIT")
            return AdminResult.SUCCESS
        except Exception:
            return AdminResult.ERROR

    def migration_state(self) -> MigrationState:
        try:
            with closing(self._connect()) as connection, connection:
                version = int(connection.execute("PRAGMA user_version").fetchone()[0])
            return MigrationState.READY if version == SCHEMA_VERSION else MigrationState.NEEDS_RETRY
        except sqlite3.DatabaseError:
            return MigrationState.CORRUPT
        except Exception:
            return MigrationState.NEEDS_RETRY

    def migration_state_read_only(self) -> MigrationState:
        try:
            if not self._path.exists() and not self._path.is_symlink():
                return MigrationState.MISSING
            with closing(self._connect_readonly()):
                return MigrationState.READY
        except sqlite3.DatabaseError:
            try:
                if not _safe_storage_path(self._directory) or not _safe_database_target(self._path):
                    return MigrationState.CORRUPT
                connection = sqlite3.connect(
                    f"file:{quote(self._path.resolve().as_posix(), safe='/')}?mode=ro&immutable=1",
                    uri=True,
                    timeout=3.0,
                    isolation_level=None,
                )
                try:
                    version = int(connection.execute("PRAGMA user_version").fetchone()[0])
                finally:
                    connection.close()
                return MigrationState.FUTURE if version > SCHEMA_VERSION else MigrationState.NEEDS_RETRY
            except Exception:
                return MigrationState.CORRUPT
        except Exception:
            return MigrationState.NEEDS_RETRY

    def set_token_control(self, control: TokenControl, *, now: float | None = None) -> bool:
        return self._set_token_control(control, now=now, source="manual")

    def _set_token_control(self, control: TokenControl, *, now: float | None = None, source: str) -> bool:
        if type(control) is not TokenControl:
            return False
        allowed = APPROVED_ADDRESS_TOKENS if control.kind == "address" else APPROVED_DISCOURSE_TOKENS
        if control.token not in allowed:
            return False
        current = _safe_time(now)
        try:
            with closing(self._connect()) as connection, connection:
                connection.execute("BEGIN IMMEDIATE")
                self._ensure_manual_token_signal(connection, control, current)
                self._upsert_control_row(connection, control, current, source)
                connection.execute("COMMIT")
            return True
        except Exception:
            return False

    @staticmethod
    def _upsert_control_row(connection: sqlite3.Connection, control: TokenControl, now: float, source: str) -> None:
        connection.execute(
            """
            INSERT INTO token_controls(token_kind, token_value, enabled, pinned, source, first_seen, last_seen)
            VALUES(?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(token_kind, token_value) DO UPDATE SET
                enabled=excluded.enabled,
                pinned=excluded.pinned,
                source=excluded.source,
                last_seen=excluded.last_seen
            """,
            (
                control.kind, control.token, int(control.enabled), int(control.pinned),
                "legacy" if source == "legacy" else "manual", now, now,
            ),
        )

    @staticmethod
    def _ensure_manual_token_signal(connection: sqlite3.Connection, control: TokenControl, now: float) -> None:
        name = "address_token" if control.kind == "address" else "discourse_token"
        connection.execute(
            """
            INSERT INTO aggregate_signals(
                feature_name, feature_value, sample_count, legacy_sample_count,
                first_seen, last_seen, source, enabled, pinned
            ) VALUES(?, ?, 0, 0, ?, ?, 'manual', ?, ?)
            ON CONFLICT(feature_name, feature_value) DO UPDATE SET
                source=CASE
                    WHEN aggregate_signals.source IN ('manual', 'legacy') THEN 'manual'
                    ELSE 'mixed'
                END,
                enabled=excluded.enabled,
                pinned=excluded.pinned,
                last_seen=MAX(aggregate_signals.last_seen, excluded.last_seen)
            """,
            (name, control.token, now, now, int(control.enabled), int(control.pinned)),
        )

    def migrate_legacy_json(self, path: Path) -> MigrationResult:
        if not isinstance(path, Path) or not path.exists():
            return MigrationResult("missing")
        if path.is_symlink() or not _safe_storage_path(path.parent):
            return MigrationResult("error")
        try:
            raw = _read_regular_bounded(path, 2_000_000)
            digest = hashlib.sha256(raw).hexdigest()
        except Exception:
            return MigrationResult("error")

        backup_path = path.with_name(LEGACY_BACKUP_FILENAME)
        try:
            backup_created = _write_private_backup(backup_path, raw)
        except Exception:
            return MigrationResult("error")
        if not backup_created and not _existing_private_backup(backup_path):
            return MigrationResult("error")
        try:
            parsed = json.loads(raw.decode("utf-8"))
        except Exception:
            self._set_migration_status("corrupt")
            return MigrationResult("corrupt", backup_created=backup_created)
        if type(parsed) is not dict:
            self._set_migration_status("corrupt")
            return MigrationResult("corrupt", backup_created=backup_created)
        try:
            with closing(self._connect()) as connection, connection:
                prior = connection.execute(
                    "SELECT value FROM schema_meta WHERE key='legacy_v1_digest'"
                ).fetchone()
                if prior and prior[0] == digest:
                    return MigrationResult("already_migrated")
                samples_row = connection.execute(
                    "SELECT value FROM schema_meta WHERE key='legacy_samples_imported'"
                ).fetchone()
                samples_already_imported = bool(samples_row and samples_row[0] == "1")
        except Exception:
            return MigrationResult("error")

        legacy_observations: list[tuple[FeatureObservation, float, bool]] = []
        legacy_controls: dict[tuple[str, str], TokenControl] = {}
        samples = parsed.get("samples")
        if not samples_already_imported and type(samples) is list:
            for item in samples[: self._policy.max_sample_count]:
                if type(item) is not dict or _legacy_disabled(item):
                    continue
                observation = extract_style_observation(item.get("text"), policy=self._policy)
                if observation is None:
                    continue
                reinforcement = item.get("reinforcement")
                strengthened = bool(
                    item.get("admin_strengthened") is True
                    or (type(reinforcement) is int and not isinstance(reinforcement, bool) and reinforcement > 0)
                )
                legacy_observations.append((observation, _safe_time(item.get("ts")), strengthened))
                if strengthened:
                    for kind, tokens in (
                        ("address", observation.address_tokens),
                        ("discourse", observation.discourse_tokens),
                    ):
                        for token in tokens:
                            legacy_controls[(kind, token)] = TokenControl(kind, token, enabled=True, pinned=True)
        entries = parsed.get("manual_entries")
        if type(entries) is list:
            for item in entries[:256]:
                if type(item) is not dict:
                    continue
                token = item.get("text")
                if type(token) is not str:
                    continue
                clean = token.strip()
                kind = "address" if clean in APPROVED_ADDRESS_TOKENS else "discourse" if clean in APPROVED_DISCOURSE_TOKENS else ""
                if not kind:
                    continue
                reinforcement = item.get("reinforcement")
                strengthened = type(reinforcement) is int and not isinstance(reinforcement, bool) and reinforcement > 0
                control = TokenControl(
                    kind=kind,
                    token=clean,
                    enabled=not _legacy_disabled(item),
                    pinned=bool(item.get("admin_strengthened") is True or strengthened),
                )
                legacy_controls[(kind, clean)] = control
        imported_signals = sum(
            len(observation.features) + len(observation.address_tokens) + len(observation.discourse_tokens)
            for observation, _timestamp, _strengthened in legacy_observations
        )
        imported_controls = len(legacy_controls)
        try:
            with closing(self._connect()) as connection, connection:
                connection.execute("BEGIN IMMEDIATE")
                for observation, timestamp, strengthened in legacy_observations:
                    signal_entries = list(observation.features)
                    signal_entries.extend(("address_token", token) for token in observation.address_tokens)
                    signal_entries.extend(("discourse_token", token) for token in observation.discourse_tokens)
                    for name, value in signal_entries[:32]:
                        self._upsert_signal(connection, name, value, timestamp, "legacy")
                        if strengthened and _legacy_pinnable_signal(name, value):
                            connection.execute(
                                "UPDATE aggregate_signals SET pinned=1 WHERE feature_name=? AND feature_value=?",
                                (name, value),
                            )
                for control in legacy_controls.values():
                    self._ensure_manual_token_signal(connection, control, _safe_time(None))
                    self._upsert_control_row(connection, control, _safe_time(None), "legacy")
                existing_legacy = connection.execute(
                    "SELECT token_kind, token_value FROM token_controls WHERE source='legacy'"
                ).fetchall()
                for kind, token in existing_legacy:
                    if (str(kind), str(token)) not in legacy_controls:
                        connection.execute(
                            "UPDATE token_controls SET enabled=0, pinned=0 WHERE token_kind=? AND token_value=? AND source='legacy'",
                            (kind, token),
                        )
                connection.execute(
                    "INSERT INTO schema_meta(key, value) VALUES('legacy_v1_digest', ?) "
                    "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                    (digest,),
                )
                connection.execute(
                    "INSERT INTO schema_meta(key, value) VALUES('legacy_samples_imported', '1') "
                    "ON CONFLICT(key) DO UPDATE SET value='1'"
                )
                connection.execute(
                    "INSERT INTO schema_meta(key, value) VALUES('legacy_migration_status', 'migrated') "
                    "ON CONFLICT(key) DO UPDATE SET value='migrated'"
                )
                connection.execute("COMMIT")
        except Exception:
            return MigrationResult("error")
        return MigrationResult("migrated", imported_signals, imported_controls, backup_created)

    def _set_migration_status(self, status: str) -> None:
        try:
            with closing(self._connect()) as connection, connection:
                connection.execute(
                    "INSERT INTO schema_meta(key, value) VALUES('legacy_migration_status', ?) "
                    "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                    (status,),
                )
        except Exception:
            return

    def diagnostics(self, *, now: float | None = None) -> RepositoryDiagnostics:
        profile = self.load_profile(now=now)
        current = _safe_time(now)
        try:
            with closing(self._connect()) as connection, connection:
                speaker_count = int(connection.execute("SELECT COUNT(DISTINCT speaker_key) FROM signal_speakers").fetchone()[0])
                control_count = int(connection.execute("SELECT COUNT(*) FROM token_controls").fetchone()[0])
                user_rows = connection.execute(
                    "SELECT speaker_key, last_seen, enabled FROM user_profiles"
                ).fetchall()
                user_control_count = int(connection.execute(
                    "SELECT COUNT(*) FROM user_preference_controls"
                ).fetchone()[0])
                qualified_control_keys = {
                    str(row[0])
                    for row in connection.execute(
                        "SELECT DISTINCT speaker_key FROM user_preference_controls WHERE enabled=1 AND pinned=1"
                    ).fetchall()
                }
                user_signal_rows = connection.execute(
                    """
                    SELECT speaker_key, sample_count, first_seen, last_seen, enabled, pinned
                    FROM user_preference_signals
                    ORDER BY speaker_key ASC
                    LIMIT ?
                    """,
                    (self._policy.max_user_profiles * self._policy.max_user_signals * 3,),
                ).fetchall()
                row = connection.execute(
                    "SELECT value FROM schema_meta WHERE key='legacy_migration_status'"
                ).fetchone()
                migration_status = str(row[0]) if row else "missing"
            user_qualified_count = 0
            user_fresh_count = 0
            user_stale_count = 0
            user_expired_count = 0
            enabled_profiles: dict[str, bool] = {}
            fresh_profiles: dict[str, bool] = {}
            for speaker_key, raw_last_seen, raw_enabled in user_rows[: self._policy.max_user_profiles]:
                age_days = max(0.0, (current - min(current, _safe_time(raw_last_seen, fallback=current))) / 86400.0)
                if age_days > self._policy.user_expiry_days:
                    user_expired_count += 1
                elif age_days > self._policy.user_half_life_days:
                    user_stale_count += 1
                else:
                    user_fresh_count += 1
                enabled_profiles[str(speaker_key)] = bool(raw_enabled)
                fresh_profiles[str(speaker_key)] = bool(raw_enabled) and age_days <= self._policy.user_expiry_days
            qualified_keys = {
                key for key in qualified_control_keys if enabled_profiles.get(key, False)
            }
            for raw_key, raw_count, raw_first_seen, raw_last_seen, raw_enabled, raw_pinned in user_signal_rows:
                key = str(raw_key)
                if key in qualified_keys or not fresh_profiles.get(key, False) or not bool(raw_enabled):
                    continue
                sample_count = max(0, min(self._policy.max_sample_count, int(raw_count or 0)))
                first_seen = min(current, _safe_time(raw_first_seen, fallback=current))
                signal_last_seen = min(current, _safe_time(raw_last_seen, fallback=current))
                span = max(0.0, signal_last_seen - first_seen)
                age_days = max(0.0, (current - signal_last_seen) / 86400.0)
                decay = math.exp(-math.log(2.0) * age_days / self._policy.user_half_life_days)
                confidence = min(1.0, sample_count * decay / self._policy.user_min_samples) * min(
                    1.0, span / self._policy.user_min_span_seconds
                )
                if bool(raw_pinned) or (
                    sample_count >= self._policy.user_min_samples
                    and span >= self._policy.user_min_span_seconds
                    and confidence >= self._policy.user_confidence_threshold
                ):
                    qualified_keys.add(key)
            user_qualified_count = len(qualified_keys)
            return RepositoryDiagnostics(
                schema_version=SCHEMA_VERSION,
                signal_count=profile.observed_count,
                qualified_count=profile.qualified_count,
                speaker_key_count=speaker_count,
                token_control_count=control_count,
                migration_status=migration_status if migration_status in {"missing", "migrated", "corrupt"} else "error",
                healthy=True,
                user_profile_count=len(user_rows),
                user_qualified_count=user_qualified_count,
                user_control_count=user_control_count,
                user_fresh_count=user_fresh_count,
                user_stale_count=user_stale_count,
                user_expired_count=user_expired_count,
            )
        except Exception:
            return RepositoryDiagnostics(SCHEMA_VERSION, 0, 0, 0, 0, "error", False)

    def backup(self, destination: Path | None = None) -> bool:
        target = destination if isinstance(destination, Path) else self._directory / "style_profile.sqlite3.bak"
        try:
            if target == self._path or not _safe_storage_path(target.parent) or not _safe_database_target(target):
                return False
            target.parent.mkdir(parents=True, exist_ok=True)
            with closing(self._connect()) as source, source, closing(sqlite3.connect(target)) as backup, backup:
                source.backup(backup)
            target.chmod(0o600)
            return True
        except Exception:
            return False

    def reset(self, *, keep_controls: bool = True) -> bool:
        try:
            with closing(self._connect()) as connection, connection:
                connection.execute("BEGIN IMMEDIATE")
                connection.execute("DELETE FROM signal_speakers")
                connection.execute("DELETE FROM aggregate_signals")
                connection.execute("DELETE FROM user_preference_signals")
                connection.execute("DELETE FROM feedback_speakers")
                connection.execute("DELETE FROM feedback_aggregates")
                connection.execute("DELETE FROM feedback_events")
                if not keep_controls:
                    connection.execute("DELETE FROM token_controls")
                    connection.execute("DELETE FROM user_profiles")
                else:
                    connection.execute(
                        "DELETE FROM user_profiles WHERE speaker_key NOT IN "
                        "(SELECT DISTINCT speaker_key FROM user_preference_controls)"
                    )
                    connection.execute("UPDATE user_profiles SET interaction_count=0")
                connection.execute("COMMIT")
            return True
        except Exception:
            return False


def _safe_time(value: object, *, fallback: float | None = None) -> float:
    default = time.time() if fallback is None else fallback
    if type(value) not in {int, float}:
        return default
    result = float(value)
    if not math.isfinite(result) or result < 0:
        return default
    return result


def _repair_bucket(value: int) -> str:
    if value <= 0:
        return "none"
    if value == 1:
        return "one"
    if value <= 3:
        return "repeated"
    return "high"


def _sample_count_for_weight(weight: WeightBand, policy: StyleLearningPolicy) -> int:
    if weight is WeightBand.WEAK:
        return max(0, policy.min_samples - 1)
    if weight is WeightBand.STRONG:
        return min(policy.max_sample_count, max(policy.min_samples, policy.min_samples * 2))
    return min(policy.max_sample_count, policy.min_samples)


def _require_exact_table_columns(
    connection: sqlite3.Connection,
    expected: dict[str, tuple[str, ...]],
) -> None:
    for table, columns in expected.items():
        rows = connection.execute(f'PRAGMA table_info("{table}")').fetchall()
        if tuple(str(row[1]) for row in rows) != columns:
            raise sqlite3.DatabaseError("invalid schema")


def _require_no_views_or_triggers(connection: sqlite3.Connection) -> None:
    row = connection.execute(
        "SELECT 1 FROM sqlite_master WHERE type IN ('view', 'trigger') LIMIT 1"
    ).fetchone()
    if row is not None:
        raise sqlite3.DatabaseError("invalid schema")


def _require_exact_table_shapes(
    connection: sqlite3.Connection,
    expected: dict[str, tuple[tuple[str, str, int, int], ...]],
) -> None:
    for table, shape in expected.items():
        rows = connection.execute(f'PRAGMA table_info("{table}")').fetchall()
        actual = tuple(
            (str(row[1]), str(row[2]).upper(), int(row[3]), int(row[5]))
            for row in rows
        )
        if actual != shape:
            raise sqlite3.DatabaseError("invalid schema")


def _require_safe_schema_meta(connection: sqlite3.Connection) -> None:
    rows = connection.execute("SELECT key, value FROM schema_meta").fetchall()
    if len(rows) > 4:
        raise sqlite3.DatabaseError("invalid schema")
    for raw_key, raw_value in rows:
        if type(raw_key) is not str or type(raw_value) is not str:
            raise sqlite3.DatabaseError("invalid schema")
        if raw_key == "schema_version" and raw_value in {"0", "1", "2", "3", "4"}:
            continue
        if raw_key == "legacy_v1_digest" and len(raw_value) == 64 and all(char in "0123456789abcdef" for char in raw_value):
            continue
        if raw_key == "legacy_samples_imported" and raw_value in {"0", "1"}:
            continue
        if raw_key == "legacy_migration_status" and raw_value in {"missing", "migrated", "corrupt", "error"}:
            continue
        raise sqlite3.DatabaseError("invalid schema")


def _valid_speaker_key(value: object) -> bool:
    return type(value) is str and len(value) == 32 and all(char in "0123456789abcdef" for char in value)


def _valid_signal(name: object, value: object) -> bool:
    if type(name) is not str or type(value) is not str:
        return False
    if name in FEATURE_VALUES:
        return value in FEATURE_VALUES[name]
    if name == "address_token":
        return value in APPROVED_ADDRESS_TOKENS
    if name == "discourse_token":
        return value in APPROVED_DISCOURSE_TOKENS
    return False


def _valid_user_preference(name: object, value: object) -> bool:
    if type(name) is not str or type(value) is not str or name not in USER_PREFERENCE_NAMES:
        return False
    if name == "nickname":
        return is_safe_user_nickname(value)
    return value in USER_PREFERENCE_VALUES[name]


def _feedback_updates_match_signal(
    signal: FeedbackSignal,
    updates: tuple[AggregateFeedbackUpdate, ...],
    *,
    user_key: str,
) -> bool:
    keys = [(item.target, item.feature_name, item.feature_value) for item in updates]
    if len(set(keys)) != len(keys):
        return False
    for update in updates:
        if update.target is FeedbackTarget.USER and not _valid_speaker_key(user_key):
            return False
        if signal.kind is FeedbackSignalKind.NATURALNESS_REPAIR:
            if (
                update.repair_increment != 1
                or update.positive_weight
                or update.negative_weight
                or update.ambiguous_weight
            ):
                return False
            continue
        if signal.polarity.value == "positive":
            if update.positive_weight != 1.0 or update.negative_weight or update.ambiguous_weight or update.repair_increment:
                return False
            continue
        if signal.polarity.value == "negative":
            if update.negative_weight != 1.0 or update.positive_weight or update.ambiguous_weight or update.repair_increment:
                return False
            if signal.kind is FeedbackSignalKind.PREFERENCE_REJECTION and (
                update.target is not FeedbackTarget.USER
                or update.feature_name not in signal.rejected_preferences
            ):
                return False
            continue
        if signal.polarity.value == "ambiguous":
            if update.ambiguous_weight != 0.1 or update.positive_weight or update.negative_weight or update.repair_increment:
                return False
            continue
        return False
    return True


def _legacy_disabled(item: dict[str, Any]) -> bool:
    status = item.get("status")
    return bool(
        item.get("disabled") is True
        or item.get("enabled") is False
        or (type(status) is str and status.strip().lower() == "disabled")
    )


def _legacy_pinnable_signal(name: str, value: str) -> bool:
    if name in {"message_length", "formality", "directness"}:
        return True
    return (name, value) in {
        ("humor", "present"),
        ("mild_teasing", "present"),
        ("emoji_density", "low"),
        ("emoji_density", "medium"),
        ("emoji_density", "high"),
        ("punctuation_density", "low"),
        ("punctuation_density", "medium"),
        ("punctuation_density", "high"),
        ("code_switching", "common"),
        ("technical_detail", "balanced"),
        ("technical_detail", "deep"),
        ("address_token", value),
        ("discourse_token", value),
    }


def _read_regular_bounded(path: Path, max_bytes: int) -> bytes:
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
    descriptor = os.open(path, flags)
    try:
        metadata = os.fstat(descriptor)
        if not stat.S_ISREG(metadata.st_mode) or metadata.st_nlink != 1 or metadata.st_size > max_bytes:
            raise OSError("invalid legacy file")
        chunks: list[bytes] = []
        remaining = max_bytes + 1
        while remaining > 0:
            chunk = os.read(descriptor, min(65536, remaining))
            if not chunk:
                break
            chunks.append(chunk)
            remaining -= len(chunk)
        raw = b"".join(chunks)
        if len(raw) > max_bytes:
            raise OSError("legacy file too large")
        return raw
    finally:
        os.close(descriptor)


def _write_private_backup(path: Path, raw: bytes) -> bool:
    if path.exists() or path.is_symlink():
        return False
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0)
    try:
        descriptor = os.open(path, flags, 0o600)
    except FileExistsError:
        return False
    try:
        view = memoryview(raw)
        while view:
            written = os.write(descriptor, view)
            if written <= 0:
                raise OSError("backup write failed")
            view = view[written:]
        os.fsync(descriptor)
    except Exception:
        try:
            path.unlink()
        except OSError:
            pass
        raise
    finally:
        os.close(descriptor)
    return True


def _existing_private_backup(path: Path) -> bool:
    try:
        metadata = path.lstat()
        return (
            stat.S_ISREG(metadata.st_mode)
            and metadata.st_nlink == 1
            and metadata.st_uid == os.geteuid()
            and not metadata.st_mode & 0o077
        )
    except OSError:
        return False


def _safe_storage_path(path: Path) -> bool:
    try:
        absolute = path.absolute()
        current = Path(absolute.anchor)
        for part in absolute.parts[1:]:
            current /= part
            try:
                metadata = current.lstat()
            except FileNotFoundError:
                continue
            if stat.S_ISLNK(metadata.st_mode):
                return False
        return True
    except OSError:
        return False


def _safe_database_target(path: Path) -> bool:
    for candidate in (path, Path(f"{path}-wal"), Path(f"{path}-shm"), Path(f"{path}-journal")):
        try:
            metadata = candidate.lstat()
        except FileNotFoundError:
            continue
        except OSError:
            return False
        if not stat.S_ISREG(metadata.st_mode) or metadata.st_nlink != 1:
            return False
    return True
