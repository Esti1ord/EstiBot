"""Group-scoped style profile orchestration without runtime dependencies."""
from __future__ import annotations

from pathlib import Path
import threading

from .contracts import (
    DEFAULT_STYLE_CARD,
    IngestionResult,
    LearningMode,
    MigrationResult,
    RepositoryDiagnostics,
    StyleCard,
    StyleLearningPolicy,
)
from .extraction import extract_style_observation
from .repository import SQLiteStyleProfileRepository


_FEATURE_PHRASES = {
    ("message_length", "very_short"): "多用很短的接话",
    ("message_length", "short"): "偏好短句",
    ("message_length", "balanced"): "句子通常不长不短",
    ("message_length", "detailed"): "聊正事时可以稍微展开",
    ("formality", "casual"): "语气随意",
    ("formality", "formal"): "措辞相对礼貌",
    ("directness", "soft"): "表达偏柔和",
    ("directness", "direct"): "说话比较直接",
    ("directness", "blunt"): "表达干脆",
    ("humor", "present"): "偶尔带点玩笑",
    ("mild_teasing", "present"): "熟悉时可以轻轻调侃",
    ("emoji_density", "none"): "很少用表情",
    ("emoji_density", "low"): "表情用得不多",
    ("emoji_density", "high"): "偶尔用表情加强语气",
    ("punctuation_density", "none"): "标点比较省",
    ("punctuation_density", "low"): "标点偏少",
    ("punctuation_density", "high"): "标点语气比较明显",
    ("code_switching", "common"): "技术词可以自然夹一点英文",
    ("technical_detail", "minimal"): "非技术话题别展开太多",
    ("technical_detail", "deep"): "技术问题可以多给一点关键细节",
}


class GroupStyleLearningService:
    """Repository cache and deterministic abstract-card compiler."""

    def __init__(
        self,
        base_directory: Path,
        *,
        policy: StyleLearningPolicy | None = None,
        default_mode: LearningMode = LearningMode.OBSERVE,
        group_modes: dict[int, LearningMode] | None = None,
    ) -> None:
        if not isinstance(base_directory, Path):
            raise TypeError("base_directory must be Path")
        self._base = base_directory
        self._policy = policy if type(policy) is StyleLearningPolicy else StyleLearningPolicy()
        self._default_mode = default_mode if type(default_mode) is LearningMode else LearningMode.OBSERVE
        self._group_modes = {
            group_id: mode
            for group_id, mode in (group_modes.items() if type(group_modes) is dict and len(group_modes) <= 256 else ())
            if _valid_group_id(group_id) and type(mode) is LearningMode
        }
        self._repositories: dict[int, SQLiteStyleProfileRepository] = {}
        self._write_locks: dict[int, threading.Lock] = {}
        self._lock = threading.RLock()

    def mode_for_group(self, group_id: object) -> LearningMode:
        if not _valid_group_id(group_id):
            return LearningMode.DISABLED
        mode = self._group_modes.get(group_id, self._default_mode)
        return mode if type(mode) is LearningMode else LearningMode.DISABLED

    def repository_for_group(self, group_id: int) -> SQLiteStyleProfileRepository:
        if not _valid_group_id(group_id):
            raise ValueError("invalid group")
        with self._lock:
            repository = self._repositories.get(group_id)
            if repository is None:
                group_directory = self._base / str(group_id)
                repository = SQLiteStyleProfileRepository(group_directory, policy=self._policy)
                repository.migrate_legacy_json(group_directory / "self_learning.json")
                self._repositories[group_id] = repository
            return repository

    def _write_lock_for_group(self, group_id: int) -> threading.Lock:
        with self._lock:
            lock = self._write_locks.get(group_id)
            if lock is None:
                lock = threading.Lock()
                self._write_locks[group_id] = lock
            return lock

    def observe(self, group_id: object, *, speaker_key: object, message: object, now: float | None = None) -> IngestionResult:
        if self.mode_for_group(group_id) is LearningMode.DISABLED:
            return IngestionResult("disabled")
        if not _valid_group_id(group_id) or type(speaker_key) is not str:
            return IngestionResult("filtered")
        observation = extract_style_observation(message, policy=self._policy)
        if observation is None:
            return IngestionResult("filtered")
        with self._write_lock_for_group(group_id):
            return self.repository_for_group(group_id).observe(observation, speaker_key=speaker_key, now=now)

    def style_card(self, group_id: object, *, now: float | None = None) -> StyleCard:
        if self.mode_for_group(group_id) is not LearningMode.INJECT or not _valid_group_id(group_id):
            return StyleCard(DEFAULT_STYLE_CARD, active=False, qualified_signal_count=0)
        profile = self.repository_for_group(group_id).load_profile(now=now)
        qualified = [signal for signal in profile.signals if signal.qualified]
        if not qualified:
            return StyleCard(DEFAULT_STYLE_CARD, active=False, qualified_signal_count=0)

        best_by_name = {}
        for signal in qualified:
            current = best_by_name.get(signal.name)
            if current is None or (signal.pinned, signal.confidence, signal.sample_count, signal.value) > (
                current.pinned, current.confidence, current.sample_count, current.value
            ):
                best_by_name[signal.name] = signal
        phrases = []
        for name in (
            "message_length", "formality", "directness", "technical_detail", "humor",
            "mild_teasing", "code_switching", "punctuation_density", "emoji_density",
        ):
            signal = best_by_name.get(name)
            phrase = _FEATURE_PHRASES.get((name, signal.value)) if signal is not None else None
            if phrase and phrase not in phrases:
                phrases.append(phrase)
            if len(phrases) >= 5:
                break

        address = _qualified_tokens(qualified, "address_token", self._policy.max_tokens_per_kind)
        discourse = _qualified_tokens(qualified, "discourse_token", self._policy.max_tokens_per_kind)
        parts = []
        if phrases:
            parts.append("这个群平时" + "、".join(phrases) + "。")
        if address:
            parts.append("需要叫大家时，可以偶尔用“" + "、".join(address) + "”。")
        if discourse:
            parts.append("接话时可以自然地偶尔用“" + "、".join(discourse) + "”，别刻意堆。")
        parts.append("当前消息和这次回复目的优先，不要照搬任何人的原话。")
        text = "".join(parts)
        if len(text) > self._policy.max_card_chars:
            text = text[: self._policy.max_card_chars - 1].rstrip("，、。；") + "。"
        return StyleCard(text, active=True, qualified_signal_count=len(qualified))

    def diagnostics(self, group_id: object, *, now: float | None = None) -> dict[str, object]:
        mode = self.mode_for_group(group_id)
        base: dict[str, object] = {
            "mode": mode.value,
            "collection_enabled": mode is not LearningMode.DISABLED,
            "injection_enabled": mode is LearningMode.INJECT,
            "content_hidden": True,
        }
        if type(group_id) is not int or mode is LearningMode.DISABLED:
            return {
                **base,
                "schema_version": 1,
                "healthy": True,
                "signal_count": 0,
                "qualified_count": 0,
                "distinct_key_count": 0,
                "control_count": 0,
                "migration_status": "missing",
            }
        diagnostics: RepositoryDiagnostics = self.repository_for_group(group_id).diagnostics(now=now)
        return {
            **base,
            "schema_version": diagnostics.schema_version,
            "healthy": diagnostics.healthy,
            "signal_count": diagnostics.signal_count,
            "qualified_count": diagnostics.qualified_count,
            "distinct_key_count": diagnostics.speaker_key_count,
            "control_count": diagnostics.token_control_count,
            "migration_status": diagnostics.migration_status,
        }

    def backup_group(self, group_id: int) -> bool:
        if not _valid_group_id(group_id):
            return False
        with self._write_lock_for_group(group_id):
            return self.repository_for_group(group_id).backup()

    def reset_group(self, group_id: int, *, keep_controls: bool = True) -> bool:
        if not _valid_group_id(group_id) or type(keep_controls) is not bool:
            return False
        with self._write_lock_for_group(group_id):
            return self.repository_for_group(group_id).reset(keep_controls=keep_controls)

    def migrate_group_legacy(self, group_id: int, path: Path) -> MigrationResult:
        if not _valid_group_id(group_id) or not isinstance(path, Path):
            return MigrationResult("error")
        with self._write_lock_for_group(group_id):
            return self.repository_for_group(group_id).migrate_legacy_json(path)


def _qualified_tokens(signals, name: str, limit: int) -> list[str]:
    values = [signal for signal in signals if signal.name == name]
    values.sort(key=lambda item: (not item.pinned, -item.confidence, -item.sample_count, item.value))
    return [signal.value for signal in values[:limit]]


def _valid_group_id(value: object) -> bool:
    return type(value) is int and 0 < value < 10**32
