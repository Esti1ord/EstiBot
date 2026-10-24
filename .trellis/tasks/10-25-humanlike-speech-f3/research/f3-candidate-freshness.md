# F3: optional-candidate freshness before sending

## Authority, baseline and hypothesis

The user requested appropriate resolution of pending choices and continuous
implementation through the remaining repair plan. This supersedes the earlier
per-phase approval stop for this execution; separate variables, verification
and commits remain required. Baseline is F2 commit c5bda39. Chosen values are
30 seconds for enqueue-to-send age and 30 seconds for anchor age. F2 retains
the current withdrawal statement and the 10-minute model suggestion under the
user's delegated decision authority.

Hypothesis: suppressing optional candidates that expire during queueing,
generation or rate waiting prevents stale speech such as the recorded incident.
This is a mechanical age/window check, not a semantic topic-change classifier.

## Scope and implementation

- speech_gate.configured_seconds parses positive finite values for
  SPEECH_SEND_MAX_QUEUE_SECONDS and SPEECH_SEND_MAX_ANCHOR_SECONDS; missing or
  invalid values use 30. Runtime exposes effective values and separate counters.
- speech_gate.stale_reason compares the existing monotonic enqueue timestamp
  with runtime_now, separately from the platform message's wall-clock timestamp.
  It checks current group-window membership for the unchanged current anchor.
  Exactly 30 seconds is eligible; greater age expires. Missing/invalid queue
  metadata yields queue_age; missing time or an evicted/recalled anchor yields
  anchor_stale. No synthetic timestamp is substituted to admit speech.
- Runtime checks under the existing send lock after waiting, send lottery and
  F2 exit checking. It rechecks on every invocation, including quote fallback.
  Other source-epoch invalidation remains enforced before send; recalled anchors
  receive the specific stale reason.
- Only active optional opportunity/name requests are affected. A name addressed
  to the bot is still optional. Actual platform @ and disabled legacy sends
  retain their behavior. There are no new provider calls or content rules.
- A drop is successful speech_stale_drop silence; fixed reason, group_hash and
  count are the only new log fields. Sending/cooldown/bot-history do not occur.

## Test-first evidence

New send/config cases initially produced 14 failures and 12 passes against F2.
After implementation and realistic time/window metadata in synthetic helpers,
affected send/opportunity/name/exit/probe/scope tests pass 129 cases in 15.93s.
The probe comparison uses the same fixed anchor/time in both runs and retains
identical requests/sends with probing off/on. Configuration loading also tests
finite custom values and invalid-value defaults.

Coverage includes expiry, missing metadata, eviction/recall, exact boundaries,
actual-@/disabled exemptions, wait/draw ordering, name candidates, quote retry,
safe counters and successful-silence tracing. All traffic is invented/mocked.

## Verification and rollback

```bash
./venv/bin/python -m pytest tests/test_speech_send_gate.py tests/test_speech_opportunity.py tests/test_speech_name_mention.py tests/test_speech_exit_state.py tests/test_speech_feedback_runtime.py tests/test_speech_scope.py -q
./venv/bin/python -m pytest tests/test_speech_gate_config.py -q
./venv/bin/python -m py_compile bridge.py qq_hermes_bridge/*.py qq_hermes_bridge/search/*.py qq_hermes_bridge/search/providers/*.py
./venv/bin/python scripts/verify-tests.py --output-dir /tmp/qq-hermes-speech-f3-full
git diff --check
```

Compilation/diff checks pass. Full regression completed in 604.779 seconds:
5714 passed, 18 exact frozen research failures, 1 skipped, no errors and no new
failures. Reported/accounted totals match; actual pytest exit is 1. All 583
source fingerprints are unchanged. Configuration tests pass all 16 cases.
The run manifest identifies the tested workspace, including unrelated existing
edits. Only F3 hunks of shared runtime and .env.example belong to this commit.
Rollback is a selective revert to c5bda39, or keeping speech switches disabled.
There is no live configuration or service change in F3.
Implementation and this record are committed together as
`fix(speech): discard stale optional replies before sending`.

## Limits and next gate

The limits can suppress useful slow answers; they do not fix slow generation.
Actual @ is exempt. Human acceptance and a fresh F5 cohort remain necessary.
No old incident evidence, probabilities, accepted labels or privacy boundaries
are changed. After full verification and the independent commit, continue to
F4 under the user's explicit instruction.
