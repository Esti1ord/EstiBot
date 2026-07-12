"""Search Runtime v2 contracts and migration facade.

Phase 1 intentionally keeps all provider transports and search decisions in the
existing v1 modules.  The exports here are the typed boundary that later phases
will move behind without changing the bridge entry-point contract.
"""

from .contracts import (
    Evidence,
    EvidenceAssessment,
    EvidenceProvenance,
    PageVerification,
    QueryVariant,
    RetrievalBudget,
    RetrievalPlan,
    SearchIntent,
    SearchExecutionSummary,
    SearchOutcome,
    SearchRequest,
    SearchResponse,
    SearchTurn,
)
from .policy import SearchSubjectMemory, classify_search_intent, sanitize_search_query
from .planner import PlannerOptions, build_retrieval_plan


def __getattr__(name: str):
    # Keep policy/contracts importable by the legacy compatibility module
    # without eagerly importing the facade back through search_service.
    if name == "SearchRuntime":
        from .runtime import SearchRuntime
        return SearchRuntime
    if name in {
        "OrchestrationResult", "PageVerifier", "SearchOrchestrator",
        "SearchTransition", "execute_plan",
    }:
        from . import orchestrator
        return getattr(orchestrator, name)
    raise AttributeError(name)

__all__ = (
    "Evidence",
    "EvidenceAssessment",
    "EvidenceProvenance",
    "PageVerification",
    "PlannerOptions",
    "QueryVariant",
    "RetrievalBudget",
    "RetrievalPlan",
    "SearchIntent",
    "SearchExecutionSummary",
    "SearchOutcome",
    "OrchestrationResult",
    "PageVerifier",
    "SearchOrchestrator",
    "SearchRequest",
    "SearchResponse",
    "SearchRuntime",
    "SearchSubjectMemory",
    "SearchTurn",
    "SearchTransition",
    "build_retrieval_plan",
    "classify_search_intent",
    "execute_plan",
    "sanitize_search_query",
)
