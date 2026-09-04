# Dialogue Turn Attribution and Replay Foundation

## Goal

Implement Phase 0 of the structural dialogue refactor: a typed, content-safe, fail-open
turn trace that attributes direct and proactive reply outcomes to queue, context,
retrieval, planning, generation, validation, send, and outcome stages without changing
any production decision or output.

## Parent program

- Parent: .trellis/tasks/09-04-structural-dialogue-capability-refactor
- This child completes only Phase 0 in the parent completion matrix.
- Completing this task must not be reported as completing the full refactor.

## Baseline

- runtime.py owns the current direct/proactive lifecycle and perf dictionaries.
- runtime_stats.py owns content-safe JSONL sanitization.
- Existing interaction_id values are salted twenty-character hashes.
- direct_reply_result and proactive_reply_result already expose aggregate timing and
  outcome fields but do not provide one typed stage path or deterministic trace contract.
- Model generation dominates latency; the trace must not add network/model/tool calls or
  one JSONL write per stage.

## Single variable

Add one observer-only turn-trace contract and one content-safe final trace emission per
processed direct/proactive turn. No production behavior variable changes.

## Requirements

### Typed trace owner

- Add one focused module under qq_hermes_bridge for immutable route, stage, status,
  outcome, stage-observation, and finalized-turn contracts.
- Keep the module independent of runtime, environment, model, search, OCR, prompt,
  OneBot, storage, and network owners.
- Accept only fixed low-cardinality enums, bounded durations/counts, schema version,
  and the existing validated interaction hash.
- Provide deterministic canonical serialization or signature for the content-free
  finalized trace so identical inputs replay identically.
- Trace and observer failures must be fail-open and must not affect the reply.

### Runtime integration

- Reuse the existing interaction_id and monotonic timing data.
- Cover both process_direct_reply_intent and process_proactive_reply_intent, including
  early proactive skips, duplicate suppression, generation failure, send failure, and
  successful send.
- Emit at most one new persistent runtime-stat record for each completed turn.
- The trace must distinguish queue, context, retrieval, planning, generation,
  validation, send, and outcome.
- It must identify the first failed or suppressed stage using a fixed enum.
- It must not retain raw message, prompt, OCR/search evidence, output, exception text,
  group/user identifiers, provider/model identity, URLs, paths, or arbitrary labels.

### Sanitization and observability

- Extend runtime_stats with an exact stat-specific allowlist and fixed enums.
- Bound every integer before persistence.
- Reuse the existing interaction hash validator; do not create a second hash owner.
- Unknown or hostile values must normalize to safe fixed fallbacks.
- Existing Prometheus behavior may ignore the new stat; do not create high-cardinality
  labels in this phase.

### Output equivalence

- Do not change queue policy, OCR/search calls, context, prompt bytes, model selection,
  generation count, naturalness behavior, reply text, sending, feedback, or return values.
- Preserve bridge.py exec/globals compatibility.
- Do not add a new environment setting unless implementation evidence proves one is
  required; the existing runtime-stats control is the preferred owner.

### Tests

- Unit-test immutable typed contracts, stage ordering, deterministic replay, duration
  bounding, hostile values, repr/content privacy, and fail-open observer behavior.
- Add exact runtime_stats allowlist tests with private trap values and identifiers.
- Add direct and proactive runtime tests proving expected stage attribution and unchanged
  calls, outbound text, and returned results.
- Cover success, generation failure or silence, duplicate suppression, and send failure.
- Run Python compilation, focused tests, the existing direct/proactive/runtime-stat
  regression suites, full tests when practical, and git diff --check.

## Acceptance criteria

- [x] One content-safe typed turn trace exists outside runtime.py.
- [x] Direct and proactive paths emit at most one new final trace each.
- [x] The stage path and first failed/suppressed stage are deterministic.
- [x] Sanitization has an exact allowlist, enums, and bounded integers.
- [x] No content, raw identifier, provider, path, URL, prompt, or output can persist.
- [x] Observer failure cannot alter production return, calls, or send.
- [x] Affected existing behavior and regression suites remain green; unrelated
  full-suite workspace failures are classified in the research record.
- [x] Research record contains commands, results, limitations, rollback, and commit.

## Out of scope

- ConversationFrame or ApplicationContext extraction.
- Semantic understanding, planner, memory, prompt, model, search, OCR, participation,
  style, feedback-apply, or visible behavior changes.
- New remote calls or runtime databases.
- Production rollout decisions based on trace data.

## Rollback

Remove the trace module, its runtime_stats allowlist, runtime wiring, and focused tests.
The legacy direct/proactive paths remain the control throughout.

## Research reference

- research/phase-00-turn-attribution-replay-foundation.md
- Parent architecture-diagnosis-and-refactor-roadmap.md
- Parent program-completion-matrix.md
