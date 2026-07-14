"""Group-scoped style profile orchestration without runtime dependencies."""
from __future__ import annotations

from pathlib import Path
import math
import threading
import time

from .contracts import (
    DEFAULT_STYLE_CARD,
    IngestionResult,
    LearningMode,
    MigrationResult,
    RepositoryDiagnostics,
    StyleCard,
    StyleLearningPolicy,
    StyleProfile,
    UserInteractionProfile,
    UserPreferenceControl,
    UserStyleCard,
    FeatureObservation,
)
from .extraction import (
    extract_explicit_user_preferences,
    extract_style_observation,
    extract_user_preference_observation,
)
from .repository import SQLiteStyleProfileRepository
from .feedback_classifier import aggregate_updates
from .feedback_contracts import (
    FeedbackMode,
    FeedbackPolicy,
    FeedbackResult,
    FeedbackResultStatus,
    FeedbackSignal,
    StyleApplicationTrace,
)
from .admin_contracts import (
    AdminAction,
    AdminResult,
    AdminTarget,
    AuthorizationSource,
    FeatureAdminSummary,
    FreshnessBand,
    MigrationState,
    NonContentExport,
    PersonaSizeBand,
    confidence_band,
    freshness_band,
)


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

_USER_PREFERENCE_PHRASES = {
    ("answer_detail", "fragment"): "尽量用很短的接话",
    ("answer_detail", "one_sentence"): "通常一句话说完",
    ("answer_detail", "short_explanation"): "需要时给一小段解释",
    ("directness", "soft"): "语气柔和一点",
    ("directness", "neutral"): "语气自然",
    ("directness", "direct"): "直接说重点",
    ("mild_teasing", "disabled"): "不要拿对方开玩笑",
    ("mild_teasing", "neutral"): "调侃保持克制",
    ("mild_teasing", "familiar"): "熟悉时可以轻轻调侃",
    ("emoji_density", "none"): "不用表情",
    ("emoji_density", "low"): "表情少一点",
    ("emoji_density", "normal"): "表情自然用",
    ("code_switching", "rare"): "尽量用中文",
    ("code_switching", "familiar"): "术语可以自然夹英文",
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
        default_user_mode: LearningMode = LearningMode.OBSERVE,
        group_user_modes: dict[int, LearningMode] | None = None,
        default_feedback_mode: FeedbackMode = FeedbackMode.OBSERVE,
        group_feedback_modes: dict[int, FeedbackMode] | None = None,
        feedback_policy: FeedbackPolicy | None = None,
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
        self._default_user_mode = default_user_mode if type(default_user_mode) is LearningMode else LearningMode.OBSERVE
        self._group_user_modes = {
            group_id: mode
            for group_id, mode in (group_user_modes.items() if type(group_user_modes) is dict and len(group_user_modes) <= 256 else ())
            if _valid_group_id(group_id) and type(mode) is LearningMode
        }
        self._default_feedback_mode = (
            default_feedback_mode if type(default_feedback_mode) is FeedbackMode else FeedbackMode.OBSERVE
        )
        self._group_feedback_modes = {
            group_id: mode
            for group_id, mode in (
                group_feedback_modes.items()
                if type(group_feedback_modes) is dict and len(group_feedback_modes) <= 256
                else ()
            )
            if _valid_group_id(group_id) and type(mode) is FeedbackMode
        }
        self._feedback_policy = feedback_policy if type(feedback_policy) is FeedbackPolicy else FeedbackPolicy()
        self._repositories: dict[int, SQLiteStyleProfileRepository] = {}
        self._write_locks: dict[int, threading.Lock] = {}
        self._durable_group_modes: dict[int, LearningMode] = {}
        self._durable_user_modes: dict[int, LearningMode] = {}
        self._durable_feedback_modes: dict[int, FeedbackMode] = {}
        self._admin_modes_loaded: set[int] = set()
        self._lock = threading.RLock()

    def mode_for_group(self, group_id: object) -> LearningMode:
        if not _valid_group_id(group_id):
            return LearningMode.DISABLED
        mode = self._group_modes.get(group_id, self._default_mode)
        if mode is LearningMode.DISABLED:
            return LearningMode.DISABLED
        self._load_admin_modes_if_present(group_id)
        mode = self._durable_group_modes.get(group_id, mode)
        return mode if type(mode) is LearningMode else LearningMode.DISABLED

    def user_mode_for_group(self, group_id: object) -> LearningMode:
        if not _valid_group_id(group_id):
            return LearningMode.DISABLED
        mode = self._group_user_modes.get(group_id, self._default_user_mode)
        if mode is LearningMode.DISABLED:
            return LearningMode.DISABLED
        self._load_admin_modes_if_present(group_id)
        mode = self._durable_user_modes.get(group_id, mode)
        return mode if type(mode) is LearningMode else LearningMode.DISABLED

    def feedback_mode_for_group(self, group_id: object) -> FeedbackMode:
        if not _valid_group_id(group_id):
            return FeedbackMode.DISABLED
        mode = self._group_feedback_modes.get(group_id, self._default_feedback_mode)
        if mode is FeedbackMode.DISABLED:
            return FeedbackMode.DISABLED
        self._load_admin_modes_if_present(group_id)
        mode = self._durable_feedback_modes.get(group_id, mode)
        return mode if type(mode) is FeedbackMode else FeedbackMode.DISABLED

    def process_feedback(
        self,
        group_id: object,
        *,
        event_key: object,
        speaker_key: object,
        signal: object,
        trace: object,
        now: float | None = None,
    ) -> FeedbackResult:
        mode = self.feedback_mode_for_group(group_id)
        if mode is FeedbackMode.DISABLED:
            return FeedbackResult(FeedbackResultStatus.DISABLED)
        if (
            not _valid_group_id(group_id)
            or type(event_key) is not str
            or type(speaker_key) is not str
            or type(signal) is not FeedbackSignal
            or type(trace) is not StyleApplicationTrace
        ):
            return FeedbackResult(FeedbackResultStatus.ERROR)
        updates = aggregate_updates(signal, trace)
        if not updates:
            return FeedbackResult(FeedbackResultStatus.IGNORED, signal.kind)
        with self._write_lock_for_group(group_id):
            return self.repository_for_group(group_id).record_feedback(
                event_key=event_key,
                speaker_key=speaker_key,
                user_key=trace.user_key,
                signal=signal,
                updates=updates,
                mode=mode,
                policy=self._feedback_policy,
                now=now,
            )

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
                self._load_admin_modes_locked(group_id, repository)
            return repository

    def _load_admin_modes_if_present(self, group_id: int) -> None:
        with self._lock:
            if group_id in self._admin_modes_loaded:
                return
            repository = self._repositories.get(group_id)
            if repository is None:
                database = self._base / str(group_id) / "style_profile.sqlite3"
                if not database.is_file():
                    return
                group_directory = self._base / str(group_id)
                repository = SQLiteStyleProfileRepository(group_directory, policy=self._policy)
                repository.migrate_legacy_json(group_directory / "self_learning.json")
                self._repositories[group_id] = repository
            self._load_admin_modes_locked(group_id, repository)

    def _load_admin_modes_locked(self, group_id: int, repository: SQLiteStyleProfileRepository) -> None:
        if group_id in self._admin_modes_loaded:
            return
        group_default = self._group_modes.get(group_id, self._default_mode)
        user_default = self._group_user_modes.get(group_id, self._default_user_mode)
        feedback_default = self._group_feedback_modes.get(group_id, self._default_feedback_mode)
        self._durable_group_modes[group_id] = repository.admin_mode(AdminTarget.GROUP_MODE, default=group_default)
        self._durable_user_modes[group_id] = repository.admin_mode(AdminTarget.USER_MODE, default=user_default)
        self._durable_feedback_modes[group_id] = repository.admin_mode(AdminTarget.FEEDBACK_MODE, default=feedback_default)
        self._admin_modes_loaded.add(group_id)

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
        return self.observe_observation(group_id, speaker_key=speaker_key, observation=observation, now=now)

    def observe_observation(
        self,
        group_id: object,
        *,
        speaker_key: object,
        observation: object,
        now: float | None = None,
    ) -> IngestionResult:
        if self.mode_for_group(group_id) is LearningMode.DISABLED:
            return IngestionResult("disabled")
        if not _valid_group_id(group_id) or type(speaker_key) is not str or type(observation) is not FeatureObservation:
            return IngestionResult("filtered")
        with self._write_lock_for_group(group_id):
            return self.repository_for_group(group_id).observe(observation, speaker_key=speaker_key, now=now)

    def style_card(self, group_id: object, *, now: float | None = None) -> StyleCard:
        if self.mode_for_group(group_id) is not LearningMode.INJECT or not _valid_group_id(group_id):
            return StyleCard(DEFAULT_STYLE_CARD, active=False, qualified_signal_count=0)
        profile = self.repository_for_group(group_id).load_profile(now=now)
        return self._style_card_from_profile(profile)

    def preview_style_card(self, group_id: object, *, now: float | None = None) -> StyleCard:
        """Resolve an existing profile without creating storage or changing service caches."""
        if not _valid_group_id(group_id):
            return StyleCard(DEFAULT_STYLE_CARD, active=False, qualified_signal_count=0)
        group_directory = self._base / str(group_id)
        repository = SQLiteStyleProfileRepository(group_directory, policy=self._policy)
        base_mode = self._group_modes.get(group_id, self._default_mode)
        if base_mode is LearningMode.DISABLED:
            return StyleCard(DEFAULT_STYLE_CARD, active=False, qualified_signal_count=0)
        mode = repository.admin_mode_read_only(AdminTarget.GROUP_MODE, default=base_mode)
        if mode is not LearningMode.INJECT:
            return StyleCard(DEFAULT_STYLE_CARD, active=False, qualified_signal_count=0)
        return self._style_card_from_profile(repository.load_profile_read_only(now=now))

    def _style_card_from_profile(self, profile: StyleProfile) -> StyleCard:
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
        applied_features = tuple(
            (name, signal.value)
            for name in (
                "message_length", "formality", "directness", "technical_detail", "humor",
                "mild_teasing", "code_switching", "punctuation_density", "emoji_density",
            )
            if (signal := best_by_name.get(name)) is not None and (name, signal.value) in _FEATURE_PHRASES
        )
        return StyleCard(
            text,
            active=True,
            qualified_signal_count=len(qualified),
            applied_features=applied_features,
        )

    def preview_user_style_card(
        self,
        group_id: object,
        *,
        speaker_key: object,
        current_message: object = "",
        eligible: bool,
        now: float | None = None,
        persistent_card: UserStyleCard | None = None,
    ) -> UserStyleCard:
        """Resolve persistent/current user preferences through read-only storage."""
        if (
            not _valid_group_id(group_id)
            or type(speaker_key) is not str
            or type(eligible) is not bool
            or not eligible
        ):
            return UserStyleCard()
        explicit = extract_explicit_user_preferences(
            current_message,
            eligible=True,
            policy=self._policy,
        )
        base_mode = self._group_user_modes.get(group_id, self._default_user_mode)
        profile = None
        base_card = persistent_card if type(persistent_card) is UserStyleCard else None
        if base_card is None and base_mode is not LearningMode.DISABLED:
            repository = SQLiteStyleProfileRepository(self._base / str(group_id), policy=self._policy)
            mode = repository.admin_mode_read_only(AdminTarget.USER_MODE, default=base_mode)
            if mode is LearningMode.INJECT:
                profile = repository.load_user_profile_read_only(speaker_key=speaker_key, now=now)
        resolved: dict[str, str] = {}
        qualified_count = 0
        if base_card is not None and base_card.active:
            resolved.update(base_card.preferences)
            qualified_count = base_card.qualified_signal_count
        if type(profile) is UserInteractionProfile and profile.enabled:
            for signal in profile.signals:
                if signal.qualified and signal.enabled and signal.name not in resolved:
                    resolved[signal.name] = signal.value
                    qualified_count += 1
        resolved.update(explicit)
        if not resolved:
            return UserStyleCard()
        return _render_user_style_card(
            resolved,
            max_chars=self._policy.max_user_card_chars,
            qualified_count=qualified_count,
            current_override_count=len(explicit),
        )

    def observe_user(
        self,
        group_id: object,
        *,
        speaker_key: object,
        message: object,
        eligible: bool,
        now: float | None = None,
    ) -> IngestionResult:
        if self.user_mode_for_group(group_id) is LearningMode.DISABLED:
            return IngestionResult("disabled")
        if not _valid_group_id(group_id) or type(speaker_key) is not str or type(eligible) is not bool or not eligible:
            return IngestionResult("filtered")
        observation = extract_user_preference_observation(
            message,
            eligible=True,
            policy=self._policy,
        )
        if observation is None:
            return IngestionResult("filtered")
        with self._write_lock_for_group(group_id):
            return self.repository_for_group(group_id).observe_user(
                observation,
                speaker_key=speaker_key,
                now=now,
            )

    def user_style_card(
        self,
        group_id: object,
        *,
        speaker_key: object,
        current_message: object = "",
        eligible: bool,
        now: float | None = None,
        persistent_profile: UserInteractionProfile | None = None,
        persistent_card: UserStyleCard | None = None,
        load_persistent: bool = True,
    ) -> UserStyleCard:
        if (
            not _valid_group_id(group_id)
            or type(speaker_key) is not str
            or type(eligible) is not bool
            or not eligible
            or type(load_persistent) is not bool
        ):
            return UserStyleCard()
        explicit = extract_explicit_user_preferences(
            current_message,
            eligible=True,
            policy=self._policy,
        )
        mode = self.user_mode_for_group(group_id)
        profile = persistent_profile if type(persistent_profile) is UserInteractionProfile else None
        base_card = persistent_card if type(persistent_card) is UserStyleCard else None
        if mode is LearningMode.INJECT and profile is None and base_card is None and load_persistent:
            profile = self.repository_for_group(group_id).load_user_profile(speaker_key=speaker_key, now=now)
        if mode is not LearningMode.INJECT:
            profile = None
            base_card = None
        resolved: dict[str, str] = {}
        qualified_count = 0
        if base_card is not None and base_card.active:
            resolved.update(base_card.preferences)
            qualified_count = base_card.qualified_signal_count
        if profile is not None and profile.enabled:
            for signal in profile.signals:
                if signal.qualified and signal.enabled and signal.name not in resolved:
                    resolved[signal.name] = signal.value
                    qualified_count += 1
        # A current first-person request is a transient top layer.  It changes
        # this card immediately but does not bypass repository qualification.
        resolved.update(explicit)
        if not resolved:
            return UserStyleCard()
        return _render_user_style_card(
            resolved,
            max_chars=self._policy.max_user_card_chars,
            qualified_count=qualified_count,
            current_override_count=len(explicit),
        )

    def warm_user_style_cards(
        self,
        group_id: object,
        *,
        now: float | None = None,
    ) -> tuple[tuple[str, UserStyleCard], ...]:
        if self.user_mode_for_group(group_id) is not LearningMode.INJECT or not _valid_group_id(group_id):
            return ()
        warmed = []
        for speaker_key, profile in self.repository_for_group(group_id).load_qualified_user_profiles(now=now):
            card = self.user_style_card(
                group_id,
                speaker_key=speaker_key,
                eligible=True,
                now=now,
                persistent_profile=profile,
            )
            if card.active:
                warmed.append((speaker_key, card))
        return tuple(warmed)

    def diagnostics(self, group_id: object, *, now: float | None = None) -> dict[str, object]:
        mode = self.mode_for_group(group_id)
        user_mode = self.user_mode_for_group(group_id)
        base: dict[str, object] = {
            "mode": mode.value,
            "collection_enabled": mode is not LearningMode.DISABLED,
            "injection_enabled": mode is LearningMode.INJECT,
            "content_hidden": True,
            "user_mode": user_mode.value,
            "user_collection_enabled": user_mode is not LearningMode.DISABLED,
            "user_injection_enabled": user_mode is LearningMode.INJECT,
            "feedback_mode": self.feedback_mode_for_group(group_id).value,
            "feedback_apply_enabled": self.feedback_mode_for_group(group_id) is FeedbackMode.APPLY,
        }
        feedback_mode = self.feedback_mode_for_group(group_id)
        if type(group_id) is not int or (
            mode is LearningMode.DISABLED
            and user_mode is LearningMode.DISABLED
            and feedback_mode is FeedbackMode.DISABLED
        ):
            return {
                **base,
                "schema_version": 4,
                "healthy": True,
                "signal_count": 0,
                "qualified_count": 0,
                "distinct_key_count": 0,
                "control_count": 0,
                "migration_status": "missing",
                "user_profile_count": 0,
                "user_qualified_count": 0,
                "user_control_count": 0,
                "user_fresh_count": 0,
                "user_stale_count": 0,
                "user_expired_count": 0,
                "feedback_healthy": True,
                "feedback_aggregate_count": 0,
                "feedback_positive_count": 0,
                "feedback_negative_count": 0,
                "feedback_ambiguous_count": 0,
                "feedback_event_count": 0,
                "feedback_repair_streak_bucket": "none",
            }
        repository = self.repository_for_group(group_id)
        diagnostics: RepositoryDiagnostics = repository.diagnostics(now=now)
        feedback = repository.feedback_diagnostics()
        return {
            **base,
            "schema_version": diagnostics.schema_version,
            "healthy": diagnostics.healthy,
            "signal_count": diagnostics.signal_count,
            "qualified_count": diagnostics.qualified_count,
            "distinct_key_count": diagnostics.speaker_key_count,
            "control_count": diagnostics.token_control_count,
            "migration_status": diagnostics.migration_status,
            "user_profile_count": diagnostics.user_profile_count,
            "user_qualified_count": diagnostics.user_qualified_count,
            "user_control_count": diagnostics.user_control_count,
            "user_fresh_count": diagnostics.user_fresh_count,
            "user_stale_count": diagnostics.user_stale_count,
            "user_expired_count": diagnostics.user_expired_count,
            "feedback_healthy": bool(feedback.get("healthy")),
            "feedback_aggregate_count": int(feedback.get("aggregate_count") or 0),
            "feedback_positive_count": int(feedback.get("positive_count") or 0),
            "feedback_negative_count": int(feedback.get("negative_count") or 0),
            "feedback_ambiguous_count": int(feedback.get("ambiguous_count") or 0),
            "feedback_event_count": int(feedback.get("event_count") or 0),
            "feedback_repair_streak_bucket": str(feedback.get("repair_streak_bucket") or "none"),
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

    def reset_user(self, group_id: int, *, speaker_key: str, keep_controls: bool = False) -> bool:
        if not _valid_group_id(group_id) or type(speaker_key) is not str or type(keep_controls) is not bool:
            return False
        with self._write_lock_for_group(group_id):
            return self.repository_for_group(group_id).reset_user(speaker_key, keep_controls=keep_controls)

    def set_user_enabled(self, group_id: int, *, speaker_key: str, enabled: bool) -> bool:
        if not _valid_group_id(group_id) or type(speaker_key) is not str or type(enabled) is not bool:
            return False
        with self._write_lock_for_group(group_id):
            return self.repository_for_group(group_id).set_user_enabled(speaker_key, enabled)

    def set_user_preference_control(
        self,
        group_id: int,
        *,
        speaker_key: str,
        control: UserPreferenceControl,
    ) -> bool:
        if not _valid_group_id(group_id) or type(speaker_key) is not str or type(control) is not UserPreferenceControl:
            return False
        with self._write_lock_for_group(group_id):
            return self.repository_for_group(group_id).set_user_preference_control(speaker_key, control)

    def migrate_group_legacy(self, group_id: int, path: Path) -> MigrationResult:
        if not _valid_group_id(group_id) or not isinstance(path, Path):
            return MigrationResult("error")
        with self._write_lock_for_group(group_id):
            return self.repository_for_group(group_id).migrate_legacy_json(path)

    def set_mode(
        self,
        group_id: int,
        *,
        target: AdminTarget,
        mode: LearningMode | FeedbackMode,
        authorization_source: AuthorizationSource,
    ) -> AdminResult:
        if not _valid_group_id(group_id):
            return AdminResult.REJECTED
        with self._write_lock_for_group(group_id):
            result = self.repository_for_group(group_id).set_admin_mode(
                target, mode, authorization_source=authorization_source,
            )
            if result is AdminResult.SUCCESS:
                with self._lock:
                    if target is AdminTarget.GROUP_MODE:
                        self._durable_group_modes[group_id] = mode
                    elif target is AdminTarget.USER_MODE:
                        self._durable_user_modes[group_id] = mode
                    elif target is AdminTarget.FEEDBACK_MODE:
                        self._durable_feedback_modes[group_id] = mode
                    self._admin_modes_loaded.add(group_id)
            return result

    def mutate_group_feature(
        self,
        group_id: int,
        *,
        action: AdminAction,
        name: str,
        value: str,
        step: int,
        authorization_source: AuthorizationSource,
    ) -> AdminResult:
        if not _valid_group_id(group_id):
            return AdminResult.REJECTED
        with self._write_lock_for_group(group_id):
            return self.repository_for_group(group_id).mutate_group_feature(
                action, name, value, step=step, authorization_source=authorization_source,
            )

    def mutate_user_preference(
        self,
        group_id: int,
        *,
        action: AdminAction,
        speaker_key: str,
        name: str,
        value: str,
        authorization_source: AuthorizationSource,
    ) -> AdminResult:
        if not _valid_group_id(group_id):
            return AdminResult.REJECTED
        with self._write_lock_for_group(group_id):
            return self.repository_for_group(group_id).mutate_user_preference(
                action, speaker_key, name, value, authorization_source=authorization_source,
            )

    def reset_admin_scope(
        self,
        group_id: int,
        *,
        target: AdminTarget,
        speaker_key: str = "",
        authorization_source: AuthorizationSource,
    ) -> AdminResult:
        if not _valid_group_id(group_id):
            return AdminResult.REJECTED
        with self._write_lock_for_group(group_id):
            return self.repository_for_group(group_id).reset_admin_scope(
                target, speaker_key=speaker_key, authorization_source=authorization_source,
            )

    def export_configuration(
        self,
        group_id: int,
        *,
        authorization_source: AuthorizationSource,
        persona_configured: bool = False,
        persona_size: PersonaSizeBand = PersonaSizeBand.EMPTY,
    ) -> NonContentExport | None:
        if not _valid_group_id(group_id):
            return None
        with self._write_lock_for_group(group_id):
            return self.repository_for_group(group_id).export_configuration(
                group_mode=self.mode_for_group(group_id),
                user_mode=self.user_mode_for_group(group_id),
                feedback_mode=self.feedback_mode_for_group(group_id),
                authorization_source=authorization_source,
                persona_configured=persona_configured,
                persona_size=persona_size,
            )

    def restore_configuration(
        self,
        group_id: int,
        export: NonContentExport,
        *,
        authorization_source: AuthorizationSource,
    ) -> AdminResult:
        if not _valid_group_id(group_id):
            return AdminResult.REJECTED
        with self._write_lock_for_group(group_id):
            result = self.repository_for_group(group_id).restore_configuration(
                export, authorization_source=authorization_source,
            )
            if result is AdminResult.SUCCESS:
                with self._lock:
                    self._durable_group_modes[group_id] = export.group_mode
                    self._durable_user_modes[group_id] = export.user_mode
                    self._durable_feedback_modes[group_id] = export.feedback_mode
                    self._admin_modes_loaded.add(group_id)
            return result

    def admin_summary(self, group_id: int, *, now: float | None = None) -> dict[str, object]:
        if not _valid_group_id(group_id):
            return {"healthy": False, "content_hidden": True}
        current = time.time() if type(now) not in {int, float} else float(now)
        if not math.isfinite(current) or current < 0:
            current = time.time()
        with self._lock:
            cached_repository = self._repositories.get(group_id)
        repository = cached_repository or SQLiteStyleProfileRepository(
            self._base / str(group_id), policy=self._policy,
        )
        migration_state = (
            repository.migration_state()
            if cached_repository is not None
            else repository.migration_state_read_only()
        )
        ready = migration_state is MigrationState.READY
        profile = (
            repository.load_profile(now=current)
            if ready and cached_repository is not None
            else repository.load_profile_read_only(now=current)
            if ready
            else StyleProfile(signals=(), qualified_count=0, observed_count=0)
        )
        base_group_mode = self._group_modes.get(group_id, self._default_mode)
        base_user_mode = self._group_user_modes.get(group_id, self._default_user_mode)
        base_feedback_mode = self._group_feedback_modes.get(group_id, self._default_feedback_mode)
        group_mode = (
            LearningMode.DISABLED
            if base_group_mode is LearningMode.DISABLED
            else repository.admin_mode(AdminTarget.GROUP_MODE, default=base_group_mode)
            if ready and cached_repository is not None
            else repository.admin_mode_read_only(AdminTarget.GROUP_MODE, default=base_group_mode)
            if ready
            else base_group_mode
        )
        user_mode = (
            LearningMode.DISABLED
            if base_user_mode is LearningMode.DISABLED
            else repository.admin_mode(AdminTarget.USER_MODE, default=base_user_mode)
            if ready and cached_repository is not None
            else repository.admin_mode_read_only(AdminTarget.USER_MODE, default=base_user_mode)
            if ready
            else base_user_mode
        )
        feedback_mode = (
            FeedbackMode.DISABLED
            if base_feedback_mode is FeedbackMode.DISABLED
            else repository.admin_mode(AdminTarget.FEEDBACK_MODE, default=base_feedback_mode)
            if ready and cached_repository is not None
            else repository.admin_mode_read_only(AdminTarget.FEEDBACK_MODE, default=base_feedback_mode)
            if ready
            else base_feedback_mode
        )
        features = tuple(
            FeatureAdminSummary(
                signal.name,
                signal.value,
                confidence=confidence_band(signal.confidence),
                freshness=freshness_band(max(0.0, current - signal.last_seen)),
                pinned=signal.pinned,
                disabled=not signal.enabled,
                qualified=signal.qualified,
            )
            for signal in profile.signals
            if (signal.name, signal.value) in _FEATURE_PHRASES
        )
        diagnostics = self.diagnostics(group_id, now=current) if ready and cached_repository is not None else None
        user_counts = ({
            "count": diagnostics.get("user_profile_count", 0),
            "qualified": diagnostics.get("user_qualified_count", 0),
            "fresh": diagnostics.get("user_fresh_count", 0),
            "stale": diagnostics.get("user_stale_count", 0),
            "expired": diagnostics.get("user_expired_count", 0),
        } if type(diagnostics) is dict else repository.user_admin_counts_read_only(now=current)) if ready else {
            "count": 0, "qualified": 0, "fresh": 0, "stale": 0, "expired": 0,
        }
        audits = (
            repository.audit_events()
            if ready and cached_repository is not None
            else repository.audit_events_read_only()
            if ready
            else ()
        )
        latest_freshness = (
            freshness_band(max(0.0, current - max(signal.last_seen for signal in profile.signals))).value
            if profile.signals else FreshnessBand.UNKNOWN.value
        )
        return {
            "schema_version": 4 if ready else 0,
            "migration_state": migration_state.value,
            "modes": {
                "group": group_mode.value,
                "user": user_mode.value,
                "feedback": feedback_mode.value,
            },
            "global_modes": {
                "group": self._default_mode.value,
                "user": self._default_user_mode.value,
                "feedback": self._default_feedback_mode.value,
            },
            "features": [item.to_public() for item in features],
            "feature_counts": {
                "observed": profile.observed_count,
                "qualified": profile.qualified_count,
                "pinned": sum(item.pinned for item in features),
                "disabled": sum(item.disabled for item in features),
            },
            "user_profiles": {
                **user_counts,
            },
            "aggregation_success": ready,
            "aggregation_freshness": latest_freshness,
            "audit_counts": {result.value: sum(event.result is result for event in audits) for result in AdminResult},
            "recent_audit": [event.to_public() for event in audits[:16]],
            "content_hidden": True,
            "identifiers_hidden": True,
        }

    def record_admin_audit(
        self,
        group_id: int,
        *,
        action: AdminAction,
        target: AdminTarget,
        result: AdminResult,
        authorization_source: AuthorizationSource,
        changed: bool = False,
        delta_count: int = 0,
    ) -> bool:
        if not _valid_group_id(group_id):
            return False
        with self._write_lock_for_group(group_id):
            return self.repository_for_group(group_id).record_admin_audit(
                action, target, result, authorization_source,
                changed=changed, delta_count=delta_count,
            )


def _qualified_tokens(signals, name: str, limit: int) -> list[str]:
    values = [signal for signal in signals if signal.name == name]
    values.sort(key=lambda item: (not item.pinned, -item.confidence, -item.sample_count, item.value))
    return [signal.value for signal in values[:limit]]


def _valid_group_id(value: object) -> bool:
    return type(value) is int and 0 < value < 10**32


def _render_user_style_card(
    preferences: dict[str, str],
    *,
    max_chars: int,
    qualified_count: int,
    current_override_count: int,
) -> UserStyleCard:
    phrases: list[str] = []
    nickname = preferences.get("nickname")
    if nickname:
        phrases.append(f"称呼对方为“{nickname}”")
    for name in ("answer_detail", "directness", "mild_teasing", "emoji_density", "code_switching"):
        phrase = _USER_PREFERENCE_PHRASES.get((name, preferences.get(name, "")))
        if phrase and phrase not in phrases:
            phrases.append(phrase)
    text = "和这位群友说话时，" + "、".join(phrases) + "；当前消息和这次回复目的优先。"
    if len(text) > max_chars:
        text = text[: max_chars - 1].rstrip("，、；。") + "。"
    return UserStyleCard(
        text=text,
        preferences=tuple(sorted(preferences.items())),
        active=True,
        qualified_signal_count=qualified_count,
        current_override_count=current_override_count,
    )
