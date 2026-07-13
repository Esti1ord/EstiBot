"""Per-group SQLite repository for aggregate style signals."""
from __future__ import annotations

from abc import ABC, abstractmethod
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

from .contracts import (
    APPROVED_ADDRESS_TOKENS,
    APPROVED_DISCOURSE_TOKENS,
    FEATURE_VALUES,
    FeatureObservation,
    IngestionResult,
    MigrationResult,
    ProfileSignal,
    RepositoryDiagnostics,
    StyleLearningPolicy,
    StyleProfile,
    TokenControl,
)
from .extraction import extract_style_observation


SCHEMA_VERSION = 1
DATABASE_FILENAME = "style_profile.sqlite3"
LEGACY_BACKUP_FILENAME = "self_learning.v1.json.bak"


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
        except Exception:
            connection.close()
            raise sqlite3.OperationalError("unsafe storage")
        connection.execute("PRAGMA journal_mode=WAL")
        connection.execute("PRAGMA synchronous=NORMAL")
        connection.execute("PRAGMA busy_timeout=3000")
        connection.execute("PRAGMA foreign_keys=ON")
        self._ensure_schema(connection)
        return connection

    @staticmethod
    def _ensure_schema(connection: sqlite3.Connection) -> None:
        existing = connection.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='schema_meta'"
        ).fetchone()
        if existing:
            row = connection.execute(
                "SELECT value FROM schema_meta WHERE key='schema_version'"
            ).fetchone()
            if row:
                try:
                    version = int(row[0])
                except (TypeError, ValueError) as exc:
                    raise sqlite3.DatabaseError("invalid schema") from exc
                if version > SCHEMA_VERSION:
                    raise sqlite3.DatabaseError("unsupported schema")
        connection.executescript(
            """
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
            """
        )
        connection.execute(
            "INSERT INTO schema_meta(key, value) VALUES('schema_version', ?) "
            "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
            (str(SCHEMA_VERSION),),
        )
        connection.execute(f"PRAGMA user_version={SCHEMA_VERSION}")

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
            with self._connect() as connection:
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
        current = _safe_time(now)
        try:
            with self._connect() as connection:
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
            with self._connect() as connection:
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
            with self._connect() as connection:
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
            with self._connect() as connection:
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
            with self._connect() as connection:
                connection.execute(
                    "INSERT INTO schema_meta(key, value) VALUES('legacy_migration_status', ?) "
                    "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                    (status,),
                )
        except Exception:
            return

    def diagnostics(self, *, now: float | None = None) -> RepositoryDiagnostics:
        profile = self.load_profile(now=now)
        try:
            with self._connect() as connection:
                speaker_count = int(connection.execute("SELECT COUNT(DISTINCT speaker_key) FROM signal_speakers").fetchone()[0])
                control_count = int(connection.execute("SELECT COUNT(*) FROM token_controls").fetchone()[0])
                row = connection.execute(
                    "SELECT value FROM schema_meta WHERE key='legacy_migration_status'"
                ).fetchone()
                migration_status = str(row[0]) if row else "missing"
            return RepositoryDiagnostics(
                schema_version=SCHEMA_VERSION,
                signal_count=profile.observed_count,
                qualified_count=profile.qualified_count,
                speaker_key_count=speaker_count,
                token_control_count=control_count,
                migration_status=migration_status if migration_status in {"missing", "migrated", "corrupt"} else "error",
                healthy=True,
            )
        except Exception:
            return RepositoryDiagnostics(SCHEMA_VERSION, 0, 0, 0, 0, "error", False)

    def backup(self, destination: Path | None = None) -> bool:
        target = destination if isinstance(destination, Path) else self._directory / "style_profile.sqlite3.bak"
        try:
            if target == self._path or not _safe_storage_path(target.parent) or not _safe_database_target(target):
                return False
            target.parent.mkdir(parents=True, exist_ok=True)
            with self._connect() as source, sqlite3.connect(target) as backup:
                source.backup(backup)
            target.chmod(0o600)
            return True
        except Exception:
            return False

    def reset(self, *, keep_controls: bool = True) -> bool:
        try:
            with self._connect() as connection:
                connection.execute("BEGIN IMMEDIATE")
                connection.execute("DELETE FROM signal_speakers")
                connection.execute("DELETE FROM aggregate_signals")
                if not keep_controls:
                    connection.execute("DELETE FROM token_controls")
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
