# Input/output redesign 03: temporal recaps and inter-round arrivals

## Goal, hypothesis and scope

On 2026-10-21 the user authorized the next input/output step after reviewing
phase 02, retaining the explicit single-QQ-message requirement. This phase
addresses one continuity boundary: distinguish older summarized history from
new group observations received while the current model uses tools.

Hypothesis: source-bounded recaps reduce treating an old summary as a current
development, and appending new records between existing tool rounds lets the
model see relevant corrections/conditions before finalizing. No classifier,
extra model pass, new persona, new queue or autonomous trigger is introduced.
Model semantic improvement is a hypothesis, not a passing-test claim.

The baseline is phase 02: timestamped user-role history events, stable account
and message keys, main-model finalization, editor disabled, zero presentation
character cap and one-message delivery. Model/tool routes, retrieval policy,
participation rules, target snapshot, existing fuses and administrator persona
remain fixed. This phase does not change episode selection or daily facts.

## Reference and design decisions

The already inspected upstream snapshot (revision
`1fc5d60e3ac8db5ac4ab7bddc7e59b3e3393e0b2`) separates raw chronological chat,
source-range recaps and inter-round arrivals. Relevant implementation is
`crates/qbot-agent/src/run.rs`: `open` associates recaps with source line ranges;
`fold_arrivals` runs after complete tool turns and appends unseen chat. This
phase inspected the existing local snapshot, without claiming a new remote
revision or copying its multi-message send mechanism.

Local recent summaries had only text, so neither their source range nor time
could be recovered reliably. Current-turn history/targets are deliberately
snapshotted at enqueue; the answer session did not see subsequent messages.
Rebuilding the entire prompt after each query would erase useful tool context
and harm prefix reuse. Instead, append source-attributed observations only at
valid existing round boundaries and preserve all earlier messages/tool pairs.

The local summary is an asynchronous rotating aggregate, unlike the reference
recaps over retained raw episodes. Physically moving that aggregate before raw
history would reintroduce the cache invalidation fixed in the earlier cache
phase. Keep the suffix position and explicitly declare temporal position before
the raw window, with observed source metadata. Do not invent exact placement
inside raw history or reconstruct timestamps for old text-only summaries.

## Implementation

- `context_store.py` keeps old string summaries readable and adds normalized
  text/source records for new compactions. Metadata comes from the actual
  removed batch: count, first/last message IDs, earliest/latest known time and
  known-time count. Partial/unknown times remain explicit. Body limits and
  deduplication apply to text, separately from metadata.
- `runtime.py` persists optional source beside top-level text in the existing
  cache. Old readers can still load text when rolling back. Log snapshots and
  admin character counts continue using text. No local archive or fact-store
  rewrite, timestamp backfill, summary model/prompt change or extra extraction.
- `transcript_prompt.py` clarifies recap chronology while preserving the reusable
  history prefix. Extract a shared six-column source-event encoder so history
  and arrivals both clip before JSON serialization.
- `chat_arrivals.Reader` tracks seen platform IDs from the enqueue snapshot and
  current message. For no-ID new live posts, process-local observations preserve
  distinct identical posts; those numbers are stripped from saved cache. Legacy
  no-ID rows use their stable available metadata/body digest. Scope is always
  the current group's recent buffer; private/foreign/pending rows are excluded.
- `answer_agent.run` invokes the optional local reader only between rounds
  already needed after a retrieval batch or delivery-only control round. All
  tool results precede the appended user batch. No additional finalization round
  is scheduled to chase new arrivals. Supplemental records do not replace the
  original task, establish participation, change the immutable delivery catalog
  or remove a pending intent.
- Budgeting includes serialized JSON/message overhead and existing control
  reserve/message slots. Keep one bounded supplemental batch, use whole valid
  events and at most one clipped source body, and report missing material/window
  movement. Do not repeatedly resend omitted rows. A local read error retains
  useful tool results; trace only its fixed exception type. Existing detailed
  local traces can show actual appended batches.

## Verification and evidence

Initial focused regression: **117 passed in 10.73 seconds** after the new test
module was added (an earlier compatibility run passed 100 tests). New invented
fixtures cover recorded/partial/unknown recap spans, malformed metadata,
source text/cache/admin compatibility, actual compaction batches, identity,
ordering, duplicate/current IDs, removal before polling, identical no-ID posts,
window gaps, escape-heavy truncation and serialized input bounds. Tool-loop
tests check all tool results precede arrivals, prefixes/evidence remain intact,
seen arrivals do not repeat, local failures/limits preserve answers and optional
silence does not poll. A runtime integration carries a condition received during
mocked search into the original next request and sends one body once, while
leaving a later queued intent untouched. Additional tests cover recap-prefix
stability and the already-required body round after delivery-only controls.

First expanded run: **897 passed, 3 failed in 72.87 seconds**. All three failures
are older group-policy/proactive assertions: global-profile admission, proactive
route selection and obsolete allowlist behavior. An isolated process loaded the
phase-entry copies of runtime, transcript, answer-agent and context-store code
and reproduced the same three failures (**3 failed in 0.90 seconds**). No on-disk
rollback or change to those unrelated assertions/permissions was performed.
The final scoped suite explicitly deselects those three known baseline failures;
results are recorded below. This is not a claim of an entirely green repository.

Pure local collector microbenchmark, 20 repetitions per invented workload,
14,000 serialized-character allowance:

| Available new records | Workload | Median ms | Maximum ms | Added serialized chars |
| --- | --- | --- | --- | --- |
| 20 | Short plain text | 0.751 | 1.135 | 2,225 |
| 100 | Long escape-heavy text | 1.681 | 1.847 | 14,000 |

These measurements cover only synchronous local assembly, not model latency or
money. New context can increase input tokens and influence a model's subsequent
retrieval decisions within unchanged fuses. The implementation adds no mandatory
model call, but does not promise unchanged end-to-end latency or spend.

## Boundaries, rollback and limitations

Tests use invented data, temporary persistence and mocked models/tools/QQ sends.
No paid probe, synthetic QQ message or provider replay of private history. Keep
group separation, effective deletion, credentials protection, source owners and
existing private/proactive switches. User-authored persona files remain untouched.

The live reader is bounded by the existing recent window. Bursts may evict unseen
records; gaps/omissions are not fabricated into continuity. History tools remain
available for explicit local checks. Already-finished no-tool answers are not
regenerated, and arrivals after the last model request belong to subsequent
handling. Deduplication covers initial/current and prior arrival observations;
it does not parse arbitrary tool prose to infer which full messages were shown.
A history-tool excerpt and an arrival can therefore overlap. No brittle text
parser or extra history read is added to suppress that possible overlap.

Phase-entry backups and SHA-256 manifest are in
`backups/chat-continuity-20261021-125032/`. No commit is created in the existing
dirty worktree. Restore only this phase's changed source/spec/test blocks;
remove the new arrival module/test only when restoring their call sites. Preserve
earlier finalization/history work and later user edits. Existing new cache rows
retain compatible top-level text, so rollback needs no data migration. Reload
only the idle bridge, not QQ login or providers.

## Final checks and deployment

Final scoped expanded regression: **912 passed, 3 deselected in 70.39 seconds**.
The three explicit deselections are the baseline failures described above.
After the final annotation-only cleanup, the new behavior module separately
passed **19 tests in 1.18 seconds**. Counts overlap, not additive. Expanded
coverage uses the phase-02 regression modules plus this phase's new module,
context/queue/group-isolation/content-analysis and generation-service tests.
No unrelated failing test or group policy was rewritten to make the run pass.

All phase-entry backup checksums matched; changed Python files parse, and scoped
`git diff --check` passed. Before restart all pending reply/worker/inflight/RPC
counts were zero and nightly organization was inactive (its scheduler was
running normally). Only `qq-bot.service` restarted at **13:03:28 Asia/Shanghai**.
At **13:03:59**, health returned `ok`, QQ was connected/online/confirmed with a
1.96-second-old heartbeat, all queues were idle and event/direct/send/model/trace
error counters were zero. Before/after native answering, delivery, editor and
model-route configuration compared equal. This is startup/connectivity evidence,
not natural-traffic semantic validation. Natural quality and billing remain an
observation gate.

Reproduce the focused new behavior checks with:

```bash
./venv/bin/python -m pytest -q tests/test_chat_continuity.py \
  tests/test_context_summarization.py tests/test_chat_event_input.py \
  tests/test_answer_agent.py tests/test_cache_prefix_optimization.py \
  tests/test_admin_routes.py
```

At this checkpoint, observe naturally received questions/corrections for actual
continuity and distinguish retrieval/provider defects from missing context.
Do not introduce another independent variable or claim model semantic quality
from structural tests or local microbenchmarks.
