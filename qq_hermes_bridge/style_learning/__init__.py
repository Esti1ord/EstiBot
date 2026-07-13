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
)
from .extraction import extract_style_observation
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
    "extract_style_observation",
]
