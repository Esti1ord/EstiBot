# Structural Dialogue Refactor Program Completion Matrix

## Purpose

This file tracks the full user-authorized refactor. A completed child phase is progress,
not completion of the program. The program remains incomplete until every row below has
authoritative implementation and verification evidence.

## Frozen target

The target architecture is the typed pipeline defined in
architecture-diagnosis-and-refactor-roadmap.md:

~~~text
NormalizedEvent
  -> ConversationFrame
  -> EvidenceBundle
  -> DialogueState
  -> ParticipationDecision
  -> ReplyPlan
  -> PromptEnvelope
  -> GenerationCandidate
  -> ValidationResult
  -> OutcomeEvent
~~~

The migration must retain a working legacy control, preserve one generation call on the
normal path, and keep each behavior experiment single-variable, content-safe, gated,
and reversible.

## Completion matrix

| Phase | Required result | Authoritative completion evidence | Status |
| --- | --- | --- | --- |
| 0 | Content-safe per-turn stage attribution and deterministic trace replay | Typed trace contract, direct/proactive integration, privacy and output-equivalence tests, runtime smoke, phase research record, rollback commit `caa41d6` | Complete |
| 1 | Minimum NormalizedEvent, ConversationFrame and ApplicationContext seam | Immutable contracts, compatibility adapters, direct/proactive golden replay equivalence, no call/prompt/send drift, phase record and rollback commit `6563798b6310b33c69d9583b123a2b7fa1efbde2` | Complete |
| 2 | Ambiguity, reference, addressee and topic-continuity planner Shadow | Frozen labeled challenge, same-frame control/treatment, critical-submetric gain, no high-risk regression, cross-time anonymous Shadow gate, safe fallback | In progress: implementation and machine-label mechanics pass; human-adjudicated labels and >=7-day runtime gate pending |
| 3 | Topic-thread and episodic retrieval Shadow | Provenance/TTL retrieval contracts, flat-history control, thread-aware treatment, recall and false-retrieval gates, privacy deletion and latency evidence | In progress: Stage A-C gates passed; Stage D projection design is frozen and an uncommitted draft exists, but its gates have not passed; retrieval, human, and visible gates remain pending |
| 4 | Unified ReplyPlan and plan-consistency validation | Participation/action/addressee/tool contracts connected through one plan, separated plan/realization/validator experiments, visible path gated and reversible | Not started |
| 5 | Capability-based model routing and common budgets | Explicit capability route, deadline/cancellation contracts, one-call normal path, p50/p95, factuality, fallback, cost and tail-latency gates | Not started |
| 6 | Stage-attributed outcome learning | OutcomeEvent attribution, human labels, precision/sample gates, TTL/revoke semantics, one-at-a-time style/preference apply experiments | Not started |
| 7 | Controlled visible rollout of the complete pipeline | Frozen replay, runtime Shadow, approved blind human A/B, independent visible experiments, kill switch, error budget, staged expansion | Not started |
| Final | Legacy dialogue control can be retired without capability loss | Requirement-by-requirement audit, full tests, production health, stable observation window, documentation/spec update, rollback artifact | Not started |

## Non-completion evidence

The following do not complete a row by themselves:

- a new module, dataclass or directory;
- passing unit tests without production-path coverage;
- a Shadow that runs without a frozen control comparison;
- model self-evaluation without blind human labels;
- averages that hide critical-subset or tail-latency regressions;
- a successful child task while later rows remain unimplemented.

## Current child

`09-04-dialogue-reference-planner-shadow` owns Phase 2 implementation and
remains incomplete until its frozen human and runtime gates pass.
`09-05-topic-aware-episodic-dialogue-memory` owns Phase 3. Stages A through C
have focused implementation and write-health evidence. Stage D projection has a
frozen design and an uncommitted, unverified implementation draft; retrieval,
human, and visible gates remain pending. The full program remains incomplete.
