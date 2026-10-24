# P2: answer-loop integration

## Goal, hypothesis and baseline

Integrate the content-proposal owner into the existing answer loop per plan
30772bd P2, on baseline 47e0952. Explicit point formation should prevent ordinary
candidates without content from proceeding to prose. This is a mechanical
implementation hypothesis, not evidence of improved human judgment or flavor.
The root objective remains all phases, including human/live acceptance.

## Resolved contract dependency

The original plan prescribed unconditional no-point silence while preserving
real-at mandatory responses. On 2026-10-24 the user confirmed bounded revision
for real-at and clarified that the obligation is to speak, without prescribing
topic, target, stance or answering the sender's question. The earlier pending
question is resolved; the clarification supersedes that part of the plan.

Ordinary false submissions become successful silence_no_point immediately,
without another model request. For real-at, false submissions trigger at most
two repairs within existing budgets, then the existing generation-failure reply.
The mode-specific reminder explicitly allows context/persona/memory-derived
content. Legacy disabled prompts and delivery-control semantics stay unchanged.

## Implementation and experimental conditions

- Optional SpeechIntent in answer_agent.run binds the same targets. Missing
  understanding state is constructed from the same catalogs/callbacks; runtime
  explicitly constructs both. Order is understanding, sole intent, then existing
  participation/body. Pending intent rejects mixed/body/control/read submissions.
- Accepted point is fed back as tool data with the prescribed point reminder.
  Shape/source acceptance is not semantic confirmation or permission to send.
- Understanding revision and new successful reads invalidate intent and stale
  partial drafts. Both owners share observation IDs; no duplicated labels.
  A failed intent revision cannot resurrect a previous draft. Existing selected
  delivery stays fixed during subsequent evidence/interpretation revisions.
- Availability is checked before and after model/tool awaits. Both owners bind
  the group's deletion epoch and same live image directory. Source revocation
  suppresses even the ordinary failure notice, preventing stale-source reuse.
- No new quota: intent consumes existing rounds/deadline/token/context budgets
  and the single existing wrap-up slot. Pending stages survive empty repair and
  last-round handling; truncated fallback cannot bypass an absent point.
- SPEECH_INTENT_ENABLED defaults false. It requires native agent and reply
  actions; enabling it also enables understanding in that path. Admin state
  distinguishes configured/active and exposes an aggregate silence count.
- Native transport accepts 8000 raw argument characters for the new tool;
  understanding/ordinary/legacy finish bounds stay 16000/6000/100000.
- REPORT_FRAMING retry uses the exact plan wording to preserve conclusion and
  necessary evidence while changing tone. No guard logic changed.

The enabled condition is tested against the disabled existing flow using mocked
native turns. No model, endpoint, role file, persistent memory format, opportunity
route, rate limit, private/proactive switch or real deployment setting changes.

## Tests and evidence

Tests were written before implementation:

- Transport: 3 failures / 5 passes before adding the 8000-character branch;
  all 8 pass afterwards.
- New loop module: 26 failures before the new argument/state machine existed;
  all passed after implementation. Four additional boundary tests cover shared
  token/deadline exhaustion, late revocation and shared observation numbering.
- Runtime module: 5 failures before the switch/wiring existed; mocked enabled,
  disabled, ordinary silence, real-at exhaustion and epoch revocation now pass.
  Four dependency/admin-state combinations also pass.
- Existing answer/understanding tests plus new intent/transport/replay/runtime
  tests: 276 passed in 3.71 seconds (before the additional 40 cases).
- New loop/runtime and 32-case local corpus loop replay: 71 passed in 2.55 seconds.
  This includes the additional 40 cases added after full-suite collection began;
  their dedicated run supplements the full regression rather than pretending
  they were collected by the earlier invocation.
- Combined focused suite (including all new boundary/corpus cases): 349 passed
  in 4.66 seconds.
- Disabled parity against the actual 47e0952 answer_agent source: 6 cases have
  identical model messages/schemas/allow flags/token budgets and Answer values
  (direct, optional speak, silence, understanding, empty repair, truncation).
  Local script: /tmp/qq-hermes-speech-p2-parity.py.
- First full regression: 5449 passed, 19 failed, 1 skipped in 684.78 seconds.
  Same-invocation JUnit classification found the exact 18 frozen failures plus
  one old literal retry-text assertion in test_direct_reply_inflight. That
  assertion is updated to the plan's exact new wording; no behavior was weakened.
  Its complete test module now passes (47 tests, 8.78 seconds). Retain this
  initial negative result at /tmp/qq-hermes-speech-p2-full-result.json.
- Final full regression after that test correction, including all 40 extra
  cases: **5490 passed, 18 failed, 1 skipped** in 669.84 seconds. The exit code
  remains 1; same-invocation JUnit classification confirms exactly the 18 frozen
  failures, zero unexpected failures/errors, and matching totals (5509). Output:
  /tmp/qq-hermes-speech-p2-final.log, /tmp/qq-hermes-speech-p2-final.xml and
  /tmp/qq-hermes-speech-p2-final-result.json. No runtime code changed between
  the first and final full runs. Source hashes are retained in
  /tmp/qq-hermes-speech-p2-final-manifest.json.
- Required Python compilation and git diff --check pass at the current source.

The 32 corpus cases pass through the actual answer loop with explicitly scripted
synthetic interpretations/points/body. Gold is poisoned to prove it is never
injected. Scripted action is based solely on the platform obligation, deliberately
not the human action labels. These are protocol checks, NOT point accuracy,
silence reasonableness, human flavor or production participation measurements.
No real corpus content is sent externally or printed in the result summary.

## Privacy, observability and rollback

New passive events contain only fixed stages, round/count, boolean and bounded
stance enum. Ordinary no-point silence increments speech_intent_silence. Content
is transient model-session data; the existing explicitly enabled sensitive trace
facility remains separate. No new archive/provider/QQ calls are made by tests.
No services have been restarted and no runtime flags have been enabled.

Runtime.py and .env.example had unrelated user changes before this stage. Their
pre-P2 contents are saved under /tmp/qq-hermes-speech-p2-before, and only P2 deltas
enter the phase commit. Do not revert or commit the other user edits.
Rollback is SPEECH_INTENT_ENABLED=false or reverting this independent phase
commit; the exact pre-P2 rollback baseline is 47e0952. The implementation commit
is discoverable via git log for this record and reported in the user checkpoint. The retry wording/transport bound are inert
compatibility changes when the stage is disabled.

## Limitations and next gates

Human comparison and provider latency are unmeasured. Local mocked test timings
must not stand in for the design's 32-case human evaluation or real request
latency distribution. Corpus approval permits local use, not external replay.

P3 has an identified contract conflict: admitting ordinary messages at the entry
lottery does not bypass existing downstream invitation/proactive eligibility.
The plan simultaneously asks for expanded entry and unchanged inner paths. A
specific mode-local interpretation question is pending; no route expansion has
been silently implemented. P6 separately still needs explicit test-group scope,
human thresholds and completed live/human review. P2 code passing does not mean
those stages or the root goal are complete.
