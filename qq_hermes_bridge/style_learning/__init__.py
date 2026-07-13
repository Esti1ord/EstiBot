"""Pure group-culture style learning contracts and local persistence."""

from .contracts import (
    DEFAULT_STYLE_CARD,
    FeatureObservation,
    IngestionResult,
    LearningMode,
    MigrationResult,
    ProfileSignal,
    RepositoryDiagnostics,
    StyleCard,
    StyleLearningPolicy,
    StyleProfile,
    TokenControl,
    USER_PREFERENCE_NAMES,
    USER_PREFERENCE_VALUES,
    UserInteractionProfile,
    UserPreferenceControl,
    UserPreferenceObservation,
    UserPreferenceSignal,
    UserStyleCard,
    is_safe_user_nickname,
)
from .extraction import (
    extract_explicit_user_preferences,
    extract_style_observation,
    extract_user_preference_observation,
)
from .repository import SQLiteStyleProfileRepository, StyleProfileRepository
from .service import GroupStyleLearningService

__all__ = [
    "DEFAULT_STYLE_CARD",
    "FeatureObservation",
    "GroupStyleLearningService",
    "IngestionResult",
    "LearningMode",
    "MigrationResult",
    "ProfileSignal",
    "RepositoryDiagnostics",
    "SQLiteStyleProfileRepository",
    "StyleCard",
    "StyleLearningPolicy",
    "StyleProfile",
    "StyleProfileRepository",
    "TokenControl",
    "USER_PREFERENCE_NAMES",
    "USER_PREFERENCE_VALUES",
    "UserInteractionProfile",
    "UserPreferenceControl",
    "UserPreferenceObservation",
    "UserPreferenceSignal",
    "UserStyleCard",
    "is_safe_user_nickname",
    "extract_explicit_user_preferences",
    "extract_style_observation",
    "extract_user_preference_observation",
]
