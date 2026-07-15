# Calibrated Group-chat Participation Ablation Research

## Goal

Build an offline-first, reversible research path on top of qq-hermes for studying
when the bot should proactively speak or remain silent. The first implementation
must expose reproducible candidate windows, structured participation features,
frozen baselines, ablation experiments, and content-safe diagnostics without
changing live QQ behavior.

## What I Already Know

- The source protocol is the local, gitignored
  `docs/calibrated-group-chat-participation-research-protocol.md`.
- The repository is on clean `main` at `2ef0952d2f54`, synchronized with
  `origin/main` before this task started.
- A private pre-experiment snapshot exists at
  `/home/roxy/backups/qq-hermes/20260715T114819+0800-2ef0952d2f54`.
- The snapshot contains a verified Git bundle plus private configuration,
  group state databases, runtime context, release metadata, research drafts,
  and the user service unit. Git bundle verification, SQLite integrity checks,
  and whole-snapshot checksums passed while the service remained active.
- The current participation path uses a bounded activity heat score plus a
  natural-opening score, hard blocks, a threshold, queue revalidation, search
  policy, `ReplyBrief`, and naturalness suppression.
- Current participation candidates are only queued after the heuristic crosses
  its threshold. This is unsuitable as the only research sample source because
  it excludes heuristic-negative windows.
- The current prompt rollout shadow compares renderer metadata. It does not run
  a challenger participation policy and must not be overloaded to mean that it
  does.
- `conversation_state` already provides useful typed ontology for act,
  addressee, continuity, emotional temperature, fact mode, and bot-turn count.
- Current content-analysis logging is an opt-in qualitative debugging facility,
  but it retains identifiers and bounded text. It is not the protocol-compliant
  research store and must not be reused as one without a separate governance
  design.
- The existing Stage-0 prompt rollout remains a frozen live control with a
  metadata-only prompt candidate. This research task must not change that live
  rollout or its release gates.

## Requirements

- Freeze the current proactive heuristic, relevant configuration, prompt/reply
  strategy, search boundary, and Git revision as baseline B2.
- Define every eligible non-direct, non-command, non-system group message as a
  potential candidate before the current heuristic threshold is applied.
- Keep candidate observation side-effect free: no extra model, search, OCR,
  network, queue, context mutation, or QQ send.
- Introduce a typed, pure `ParticipationSnapshot` composed of bounded feature
  groups rather than passing raw runtime dictionaries through experiment code.
- Preserve the distinction between:
  1. candidate construction;
  2. participation decision;
  3. social action / `ReplyBrief`;
  4. language generation.
- Reuse existing `ReplyBrief` enums where they match the research ontology.
- Support explicit named feature groups and deterministic ablation specs.
- First implement only offline/synthetic evaluation and optional content-safe
  aggregate observation. Real text capture remains disabled and separate.
- Research storage, if later authorized, must be opt-in, group-scoped,
  private, independently deletable, and separate from runtime logs.
- Default configuration must preserve current production behavior exactly.
- Do not introduce long-term group style, user profiles, feedback learning,
  online RL, or per-message online randomization into the first experiment.
- Never describe an uncalibrated heuristic score as a calibrated probability.

## Initial Variable Topology

The first useful additions should target multiparty structure and agent
self-restraint, because they are cheap, interpretable, and do not require a
semantic model:

1. **Current-message signals**
   - open question, opinion request, help request, factual/search question;
   - joke/reaction, vent, hostility/sensitivity, message/media type.
2. **Turn-taking structure**
   - active speaker count, dominant speaker share, max same-speaker run;
   - turn alternation rate;
   - two-party closure / reciprocal dyad strength;
   - current sender run length.
3. **Addressing and continuity**
   - quote present, quote target class, explicit group address;
   - short follow-up, topic continuity, correction/callback;
   - addressee confidence.
4. **Bot and queue state**
   - recent bot turn count, time since bot reply, proactive cooldown;
   - direct request pending, candidate age, same-topic bot response.
5. **Semantic text view**
   - bounded recent text and current text, introduced only after the pure
     structural pipeline and privacy boundary are proven.

Dependencies flow from 1 to 5. Later groups may consume earlier derived state,
but no lower layer may depend on a model-generated reply.

## Recommended Initial Ablation Matrix

- A0: current message signals only.
- A1: A0 + bounded recent turn signals.
- A2: A1 + turn-taking aggregates.
- A3: A2 + quote/addressee/continuity.
- A4: A3 + recent bot participation and candidate age.
- A5: A4 + bounded semantic text representation.
- A6: full risk-sensitive decision plus independent calibration.

Also retain B0 Always Silent, B1 Always Speak, and B2 frozen Current Heuristic.
The first implementation should reach A4 with synthetic data; A5/A6 require a
separately approved data/model plan.

## Technical Approach

### Layer 1: Candidate eligibility

Create a pure eligibility function at the event-routing boundary. It accepts an
already prechecked group event and returns an enum reason for eligible/excluded.
It runs before the current proactive threshold but after deduplication,
allowlisting, command detection, and direct-trigger detection.

### Layer 2: Feature extraction

Create a pure participation feature module that accepts a bounded view of the
current event, recent attributed turns, bot state, and queue state. It returns
immutable typed values with no raw IDs in repr/diagnostics. Existing proactive
helpers may be reused through adapters, but the research representation cannot
be coupled to mutable runtime dictionaries.

### Layer 3: Policy adapters

Expose one interface for B0/B1/B2 and later challengers. A decision contains
`speak`, abstention/hard-block reason, score components, act/addressee proposal,
and latency. Probability fields remain optional until a real calibration stage.

### Layer 4: Experiment runner

Build an offline runner over synthetic JSON fixtures. It selects named feature
groups, executes baselines/challengers, and emits aggregate metrics and failure
taxonomy only. Raw examples stay in fixtures or the future private store, never
in ordinary runtime stats.

### Layer 5: Runtime shadow adapter

Only after offline gates pass, add a disabled-by-default local challenger hook.
It observes all eligible candidates, computes a decision without side effects,
and records content-safe aggregate disagreement/latency/reason counters. It does
not generate candidate text and does not reuse prompt-rollout assignment.

### Layer 6: Governed research capture

Design later, after explicit ethics/consent approval. It uses research-specific
per-group pseudonyms, bounded windows, encryption/access controls, retention,
deletion, and a store outside normal logs. This is not part of the initial code
slice.

## Decision (ADR-lite)

**Context:** Directly replacing the current heuristic would mix research,
production behavior, language quality, search quality, and prompt rollout. It
would also sample only windows selected by the old policy.

**Decision:** Start with an NLP/Agent-method, offline-first research slice:
candidate eligibility + typed feature extraction + baseline adapters + synthetic
ablation evaluator. Preserve live behavior and defer real capture/shadow sending.

**Consequences:** This produces slower visible product change, but gives clean
ablation evidence, prevents selection bias, and establishes the interfaces
needed for later calibrated classifiers and governed shadow deployment.

## Acceptance Criteria

- [x] A verified pre-experiment rollback snapshot exists outside the repository.
- [x] The baseline manifest records the code/config/schema versions without
      secrets or private IDs.
- [x] Eligibility covers every synthetic non-direct candidate and excludes
      direct, command, duplicate, system, unsafe, and disallowed cases.
- [x] Typed feature extraction is deterministic, bounded, group-isolated, and
      content-safe in repr/diagnostics.
- [x] A0-A4 feature-group ablations can run from one deterministic fixture set.
- [x] B0/B1/B2 baselines run through the same evaluation contract.
- [x] Metrics include precision/recall/F0.5, high-risk false speak,
      ambiguous abstention, coverage, latency, and failure reason counts.
- [x] No new runtime mode changes live search/model/send behavior.
- [x] Default/off mode adds no candidate content log and no network call.
- [x] Existing proactive, search, prompt, privacy, group-isolation, and full
      project tests pass.
- [x] The private snapshot records the Python runtime/dependency manifest, and a
      temporary clone restored the exact baseline commit without touching the
      live directory or service.

## Definition of Done

- Tests added or updated for pure modules and integration boundaries.
- Full test suite, strict search evaluator, prompt/naturalness evaluators,
  compile, shell checks, and privacy scans pass.
- Research docs describe schemas, feature groups, ablation names, baseline
  versioning, and safe rollout/rollback.
- Implementation is independently reviewed before any runtime shadow mode.
- Changes are committed through the Trellis finish flow.

## Out of Scope

- Real-message research capture before consent and governance approval.
- Training or selecting a semantic model on private chat data.
- Online RL, implicit feedback learning, or long-term style/user adaptation.
- Real proactive challenger sending.
- Changes to current search orchestration, language generation, or prompt
  rollout stage.
- Claims of calibration before an independent calibration split exists.

## Open Question

- Confirm whether the first implementation should follow the recommended
  NLP/Agent-method route (A0-A4 synthetic/offline), rather than starting with an
  HCI-oriented real-group capture and annotation tool.

## Technical Notes

- Main runtime seam: non-direct branch in `qq_hermes_bridge/runtime.py`.
- Current heuristic owner: `qq_hermes_bridge/proactive.py`.
- Shared social ontology: `qq_hermes_bridge/conversation_state.py`.
- Route enqueue boundary: `qq_hermes_bridge/handlers.py`.
- Runtime stats are content-safe; content-analysis logs are not a substitute for
  the future governed research store.
- See `research/current-platform-mapping.md` and
  `research/initial-ablation-design.md`.
