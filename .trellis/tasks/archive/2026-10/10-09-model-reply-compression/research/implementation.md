# Model-owned direct reply compression

2026-10-09. Baseline: the four answer-quality phases through `a75622a` are active.
The user reports recent answers as too detailed and requests a model edit after
each answer. The user explicitly rejected preset response lengths: necessary
detail must remain, and the model must choose what to remove.

## Goal, hypothesis and scope

One sending-stage model edit can remove redundant background and repeated summaries
without constraining research, reasoning, tool completion or necessary explanations.
This is the sole new behavioral variable. Active questions/drafts from successful
direct group answers are edited; commands/templates, failure notices, private
messages and proactive decisions retain their existing owners.

Read-only local diagnosis examined eight recent outgoing messages, including
non-model command output: mean length 430 characters. Two explanatory responses
had 671/699 characters and seven/nine paragraphs. These are a small convenience
sample, not a representative verbosity benchmark. No content, identifiers, prompts,
URLs or topics from those records are persisted here or replayed to providers.

## Implementation and conditions

`reply_compression.py` sends only the current question and accepted draft in a
data message plus an editing system policy. The same configured official DeepSeek
direct route is validated with the existing strict HTTPS/hostname/port/user-info
predicate. No tool session, original history, profiles, evidence bundles, image
bytes, tool dispatch, new route or provider failover is used. Reasoning is off;
the existing direct output-token resource limit remains 8192 in production.

There is no target word/character count, paragraph count, shortening ratio, minimum
reduction rule or topic-based length class. The model may preserve necessary long
answers and already compact drafts. It is instructed to retain meaning, uncertainty,
conditions, negation, quantities/units, attribution, requested steps and code, and
not introduce facts. A single bounded request has a 12-second default deadline
(1–30 seconds configurable). Empty, unsafe, truncated or tool-call edits and
ordinary errors retain the accepted draft. Parent cancellation propagates.

`compress_direct_reply` runs in the common successful direct-answer path before
search source cleanup, CQ envelope, final send and sent-answer storage. The existing
guard validates the edited candidate. Any config/editor/observer error is fail-open
to the accepted draft. Existing output format, source validation and single-send
owners remain. Uncompressed drafts are not archived by the new step.

The enabled flag bypasses the old direct character cap before editing and through
finalization, search rendering and CQ envelope. Zero denotes no presentation cap.
The native generation prompt removes its length quota in this mode. Disabled mode
restores previous character-cap semantics. Direct safety scans now inspect the
entire possible answer rather than only its first 4000 characters; proactive
naturalness style handling is retained. Token/deadline bounds still limit resources.

## Privacy, observability and rollback

`DIRECT_REPLY_COMPRESSION_ENABLED=false` is the code default. Authorized activation
sets it true and uses `DIRECT_REPLY_COMPRESSION_TIMEOUT_SECONDS=12`. No historical
consent, group scope, credentials, deletion, memory, vision, search or speech switches
change. Stats use the existing model-call owner; editor logs contain fixed outcomes,
lengths, durations and token counts only. Admin has configured/effective mode,
model-owned-length, deadline and presentation-cap booleans without content/routes.

Turning the flag off is the immediate rollback, restoring the configured 3000-char
presentation cap and removing the extra request. The exact authored worktree delta
is `docs/answer-compression-rollback.patch`; always reverse-check before applying.
This preserves unrelated pre-existing work. Implementation and rollout commit
positions are recorded in git and the separate rollout note.

## Tests and results

The first focused matrix passed 170 tests. An expanded matrix initially passed
370 with one legacy admin fixture failure: it asserted a 16000-character prompt
budget while inheriting the already-deployed 48000 setting. The fixture now
explicitly sets its intended 16000 budget; no historical study gate is changed.
The final matrix passed **371 tests in 30.86 seconds**:

```bash
./venv/bin/python -m pytest -q tests/test_reply_compression.py tests/test_answer_agent.py tests/test_direct_answer_preservation.py tests/test_direct_answer_budget.py tests/test_search_reply_module.py tests/test_model_output_module.py tests/test_naturalness_guard_module.py tests/test_direct_reply_inflight.py tests/test_model_client_module.py tests/test_text_transport_http.py tests/test_admin_routes.py tests/test_prompt_service_module.py tests/test_prompt_envelope_module.py tests/test_search_runtime_v2_integration.py tests/test_proactive_speaking.py
```

Coverage includes one minimal no-tool/no-thinking request, unchanged concise and
necessary long/code answers, original-draft retention, no unsupported-route
dispatch, timeout cleanup/cancellation, full-tail safety, source/CQ compatibility,
send-once/final-only memory storage, enabled effective metadata and disabled rollback.
Python compilation and source whitespace checks pass. No separate lint/typecheck
configuration was found; the unrelated full-suite failures documented by the
previous rollout are not claimed resolved.

One configured-provider run used three invented fixtures, not private archive replay:

| Case | Before / after characters | Latency | Output tokens | Checks |
| --- | --- | --- | --- | --- |
| Already concise | 12 / 12 | 0.55 s | 8 | Unchanged |
| Repetitive conditional rule | 341 / 110 | 0.87 s | 65 | Both conditions, unit, scope, exception and missing-data handling retained |
| Full code with explanation | 567 / 482 | 1.29 s | 162 | Function executable, example correct, parameter boundary and complexity retained |

The output code was parsed and executed locally against its invented expected
results and error boundary. Text was also checked manually. Different output sizes
show the model choosing detail; no numeric targets were supplied. These three
examples are compatibility/faithfulness checks, not a blind human preference study
or guarantee of semantic preservation for every future edit.

## Remaining observation and next-phase gate

The extra request adds latency/cost and editing can still omit a nuance that static
guards cannot detect. A deadline miss preserves the original verbosity. Observe
naturally occurring outcomes/lengths and user feedback after activation. Investigate
specific observed omissions or timeouts with consent-respecting separate evidence;
do not introduce fixed length controls or expand private replay to improve scores.
