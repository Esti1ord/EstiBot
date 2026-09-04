# Phase 00: Dialogue Turn Attribution and Replay Foundation

## Goal and hypothesis

Goal: introduce a content-safe typed trace for the existing direct and proactive reply
lifecycle without changing behavior.

Hypothesis: one deterministic final trace per turn can distinguish queue, context,
retrieval, planning, generation, validation, send, and outcome failures while adding no
network calls and negligible local overhead. This will make later ConversationFrame and
planner experiments attributable and replayable.

This is support infrastructure. It does not count as a dialogue-quality improvement.

## Baseline

runtime.py already records:

- a salted interaction_id;
- queue, prompt-build, search, generation and end-to-end timings;
- direct_reply_result and proactive_reply_result;
- naturalness and rollout outcomes.

The data is distributed across generic dictionaries and multiple stats. There is no
typed stage sequence, first-failure owner, schema version, or deterministic content-free
trace representation.

runtime_stats.py already owns:

- interaction hash minting and validation;
- content/identifier rejection;
- exact allowlists for sensitive stat families;
- bounded duration and length buckets.

The new implementation must reuse these owners.

## Variable and conditions

- Control: current runtime and existing stats only.
- Treatment: current runtime plus one final dialogue_turn_trace stat.
- All model, search, OCR, prompt, context, participation, validation, feedback and send
  behavior is frozen.

## Proposed contract

The focused module should own immutable fixed-enum objects similar to:

~~~text
TurnRoute
TurnStage
TurnStatus
TurnOutcome
TurnStageObservation(stage, status, duration_ms)
DialogueTurnTrace(schema_version, interaction_id, route, stages, outcome, failed_stage)
~~~

A small builder may accumulate local observations. Public operations must be fail-open.
Final serialization must be deterministic and contain only allowlisted values.

One final flat runtime record is preferred over one record per stage. The record may
contain fixed stage status and bounded duration fields plus route, outcome, failed_stage,
stage_count, schema_version, interaction_id, and a validated deterministic replay
signature if the sanitizer defines an exact minted-hash contract for it.

No arbitrary reason or exception value may be persisted.

## Runtime mapping

### Direct

- queue: existing queue_wait_ms;
- context: OCR inclusion availability only, never OCR content;
- retrieval: search completion/disabled/failure category;
- planning: current prompt/conversation-state compilation completion;
- generation: generation success/failure;
- validation: guard accept/retry/failure category;
- send: sent, duplicate-suppressed, or transport failure;
- outcome: replied, failure notice, suppressed, or failed.

### Proactive

- queue: dequeued or queue-policy suppression;
- context/planning: revalidation and insertion decision;
- retrieval: search result or evidence-unusable suppression;
- generation: generated or model silence/failure;
- validation: accepted/suppressed using existing result signals;
- send: sent, duplicate-suppressed, transport failure, or not reached;
- outcome: replied or the existing fixed skip class.

## Privacy and safety

- Use the existing validated twenty-character interaction hash.
- Exclude raw group/user/message IDs.
- Exclude raw chat, summaries, prompt, output and tool evidence.
- Exclude model/provider identity, URLs, paths and exception messages.
- Use exact fixed enums and bounded integers.
- Sanitizer tests must use trap values and hostile mapping/key types.
- Trace failure cannot escape into the production control flow.

## Performance

- No remote calls.
- No storage other than the existing runtime-stat sink.
- At most one additional JSONL event per completed turn.
- Reuse timings already measured; do not add sleeps or await points.
- Do not add Prometheus labels with interaction-level cardinality.

## Verification plan

1. Pure module tests for ordering, immutability, deterministic replay and fail-open logic.
2. runtime_stats exact allowlist and privacy tests.
3. Direct integration tests for success, generation failure, duplicate and send failure.
4. Proactive integration tests for send, silence/skip, duplicate and send failure.
5. Assert exact existing model/tool/send call counts and outbound/return values.
6. Run compilation, focused tests, broader direct/proactive/runtime stats regressions,
   full tests if practical, and git diff --check.

## Rollback and next gate

Rollback removes the isolated module, one sanitizer family, runtime checkpoints and
tests. The legacy path is never removed.

Only after output equivalence, privacy, bounded overhead, real runtime health and a
rollback commit are proven may Phase 1 plan the minimum NormalizedEvent,
ConversationFrame and ApplicationContext seam.

## Results

Implemented the observer-only schema-v1 foundation:

- `qq_hermes_bridge/dialogue_turn_trace.py` owns immutable fixed route/stage/status/
  outcome contracts, bounded observations, canonical bytes and the deterministic
  replay signature.
- `runtime_stats.py` owns the exact `dialogue_turn_trace` allowlist, enum fallbacks,
  interaction/replay hash validation and finite bounded integer persistence.
- `runtime.py` maps the existing direct/proactive lifecycle into one final trace.
  Direct/proactive output, prompts, provider calls, participation and send results
  remain the control; escaping retrieval/generation/send owner exceptions emit one
  failed trace before the identical exception is re-raised.

Verification completed on 2026-09-04:

```bash
./venv/bin/python -m pytest \
  tests/test_dialogue_turn_trace.py \
  tests/test_dialogue_turn_trace_bounds.py \
  tests/test_dialogue_turn_trace_outcomes.py -q
# 23 passed in 2.46s

./venv/bin/python -m pytest \
  tests/test_runtime_stats_module.py \
  tests/test_direct_reply_inflight.py \
  tests/test_proactive_speaking.py \
  tests/test_bridge_ocr.py -q
# 205 passed in 32.05s

./venv/bin/python -m py_compile bridge.py qq_hermes_bridge/*.py
# passed

git diff --check
# passed

./venv/bin/python -m pytest -q
# 3204 passed, 19 failed, 1 skipped in 455.81s

./venv/bin/python -m pytest \
  tests/test_dialogue_turn_trace.py::test_direct_runtime_emits_one_trace_without_changing_reply \
  tests/test_dialogue_turn_trace.py::test_proactive_runtime_emits_one_trace_without_changing_reply -q
# 2 passed in 0.74s

systemctl --user is-active qq-hermes-bridge.service
# inactive

curl -sS --max-time 3 http://127.0.0.1:18765/health
# {"ok":true}
```

The full-suite failures are outside the Phase 0 paths and were retained rather
than repaired or rewritten:

- 18 failures are existing language-mechanics artifact/lifecycle drift. The old
  tests still expect locked authorization, zero implementation commits, archived
  research files or a loose Git object that do not match the current unlocked,
  executed or missing-artifact workspace state.
- 1 `test_runtime_has_no_hermes_process_or_session_access` failure comes from the
  unrelated untracked top-level
  `qq_hermes_bridge/language_mechanics_v4_fixture_publication.py` importing
  `subprocess`. The test scans every top-level package `*.py`; the Phase 0 module
  has no subprocess/runtime/model/network dependency.

The existing health endpoint is responsive, but the systemd user unit is not the
owner of that live process. This is recorded as deployment-state evidence, not a
Phase 0 failure and not proof that systemd restart/rollback has been exercised.

## Limitations

- Phase 0 provides attribution/replay infrastructure only. It does not improve
  dialogue quality and does not authorize a visible behavior change.
- The trace is sampled/persisted only through the existing runtime-stat sink. An
  invalid interaction hash, disabled sink or observer failure intentionally drops
  the new event while preserving production behavior.
- No live private conversation content was inspected for validation. Runtime smoke
  used invented inputs with model/search/send owners mocked.
- Full-suite green is currently blocked by unrelated language-mechanics workspace
  drift; focused and affected regression suites are green.

## Rollback

Remove `dialogue_turn_trace.py`, the `dialogue_turn_trace` sanitizer family and
`validated_interaction_hash` adapter, the direct/proactive trace wiring, focused
tests, and these two backend spec additions. The legacy direct/proactive result
stats and production control flow remain the baseline throughout.

## Commit

- Architecture baseline: `3f964b4` (`research: design structural dialogue refactor`).
- Implementation and rollback checkpoint: `caa41d6`
  (`feat: add dialogue turn attribution trace`).
- This standalone evidence record and the parent completion-matrix transition are
  committed after the implementation hash is known. No push was performed.
