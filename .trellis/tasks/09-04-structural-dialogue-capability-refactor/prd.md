# Structural Dialogue Capability Refactor Research

## Goal

Understand the current QQ Hermes chatbot end to end and produce an evidence-backed,
large-scale refactoring proposal that improves dialogue response quality structurally,
rather than relying on another isolated prompt tweak.

## What I already know

- The user considers the current dialogue quality only average and wants a deep,
  project-specific architectural investigation.
- The project has existing research around participation, social roles, social actions,
  role/action reconciliation, language realization, prompt adaptation, OCR, and image
  recognition.
- The working tree already contains unrelated uncommitted work; this research must not
  overwrite or absorb it.
- The current request explicitly authorizes examining dialogue capability as the active
  research direction, while preserving prior experiment evidence and frozen checkpoints.

## Assumptions

- This phase produces an architecture diagnosis and staged refactoring roadmap, not a
  direct production behavior change.
- Dialogue ability includes context construction, participation and addressee decisions,
  social-action planning, factual/tool grounding, language realization, latency/failure
  degradation, and measurable feedback loops.
- A viable proposal preserves single-variable experimentation and reversible rollout.

## Decision

- The user authorized the staged structural refactor and its first support phase.
- Phase 0 establishes content-safe turn attribution/replay only; Phase 1 then adds
  the minimum ConversationFrame/ApplicationContext seam; Phase 2 is the first
  behavior-quality candidate and isolates ambiguity/reference/topic-continuity
  planning Shadow.

## Requirements

- Trace the real runtime path from inbound QQ event to outbound response.
- Identify structural quality bottlenecks, not just prompt wording issues.
- Reconcile with frozen research checkpoints, privacy, rollback, and long-term
  Hermes-independence.
- Separate target architecture from migration so the system is not rewritten at once.
- Define observable contracts and evaluation metrics for each stage.

## Acceptance Criteria

- [x] The report cites concrete repository modules and current data/control flow.
- [x] Root causes are ranked by likely dialogue-quality impact and confidence.
- [x] Three refactoring strategies are compared, with one recommended.
- [x] The target architecture defines module boundaries and typed artifacts.
- [x] The roadmap is incremental, reversible, and Shadow/ablation compatible.
- [x] The first implementation slice has explicit success and rollback gates.
- [x] The normal path retains one generation call by default.
- [x] Supporting infrastructure is distinguished from a behavior improvement.

## Definition of Done

- Repository architecture, relevant task records, specs, and prior research are reviewed.
- Findings are stored under research without secrets or raw private chat content.
- The user receives a self-contained diagnosis and can select the first implementation.

## Out of Scope

- Production code changes or rollout in this phase.
- Rewriting frozen negative or historical evidence.
- Mixing multiple behavior variables into one online experiment.
- Recording secrets, identifiers, raw chat, prompts, URLs, or runtime content.

## Technical Notes

- Task path: .trellis/tasks/09-04-structural-dialogue-capability-refactor/
- Research: research/architecture-diagnosis-and-refactor-roadmap.md

## Technical Approach

Adopt a modular monolith with a typed dialogue kernel and a strangler migration. Keep
the current process, OneBot boundary, legacy control, provider adapters, and sending
while introducing:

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

ConversationFrame is immutable and shared by control and treatment. Evidence carries
provenance, freshness, confidence, and deadline status. Generation consumes ReplyPlan,
and validation checks against the same plan. Configuration and ports move gradually
into ApplicationContext behind compatibility adapters.

The normal path retains one generation call. Semantic planning starts as asynchronous
Shadow for ambiguous candidates and needs quality, latency, fallback, and cross-time
evidence before it may enter a visible critical path.

## Migration Sequence

1. Add content-safe stage attribution and deterministic replay without behavior change.
2. Extract minimum typed event/frame seams and ApplicationContext, preserving control.
3. Shadow ambiguity, reference, addressee, and topic-continuity planning on one frame.
4. Compare topic-aware episodic retrieval with flat recent history.
5. Unify participation, action, addressee, facts, generation, and validation through
   ReplyPlan, one variable per experiment.
6. Add capability-based model routing and common deadline/cancellation semantics.
7. Attribute outcomes to stages, then run approved human A/B and staged rollout.

## ADR-lite

- Decision: modular monolith + typed dialogue kernel + strangler migration.
- Status: accepted; the Phase 0 child is in progress, while the full program remains
  incomplete.
- Why: semantic state and contracts are fragmented while generation dominates latency.
- Rejected: more prompt/regex accumulation, one-shot rewrite, and immediate microservice
  or multi-agent decomposition.
- Consequence: dual paths are temporary, but each transfer is replayable and reversible.

## Proposed First Implementation Slice

First create the content-safe stage-attribution/replay foundation as an observer-only
checkpoint. Then create a minimum ConversationFrame and ApplicationContext seam as a
separate output-equivalent checkpoint. Only after both support phases pass may a third
checkpoint compare legacy semantic rules with an ambiguity, reference, addressee, and
topic-continuity DialoguePlanner Shadow.

Do not combine this with style injection, feedback apply, model, search or prompt
changes, or visible sending. Success requires frozen human labels, gains on critical
semantic submetrics, no high-risk subset regression, safe timeout/low-confidence
fallback, enough cross-time anonymous evidence, and no serial remote call on normal
low-ambiguity turns. Preserve the negative result and stop the variable if the gate
fails.
