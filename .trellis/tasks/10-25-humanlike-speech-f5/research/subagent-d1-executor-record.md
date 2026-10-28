# D1 — Request-scoped single text worker and shared budget

- Date: 2026-10-28
- Baseline: `b45528b` (reviewed general subagent design).
- Scope: D1 implementation, synthetic protocol validation only.
- Implementation commit: the commit introducing this record and the D1 files;
  resolve with `git log --diff-filter=A --format=%H -- .trellis/tasks/10-25-humanlike-speech-f5/research/subagent-d1-executor-record.md`.
- Deployment: not enabled, no service restart, no private configuration change,
  no live provider experiment and no group message sent by this work.

## Goal, hypothesis and experimental boundary

The user approved the general design and requested a detailed implementation
sequence followed by implementation. The sequence is recorded in
`docs/esti-subagent-implementation-plan.md` before source changes. This phase
directly enables independent investigation, long-text reading and analysis while
keeping participation, social action, addressee and final expression in the
existing main conversation.

The protocol hypothesis is that one small worker can return source-bound useful
work without resetting the parent's budget or acquiring independent speaking
authority. Synthetic tests can establish that mechanism. They cannot establish
better reasoning, naturalness, cost or response latency; those are D2 outcomes.

The sole new capability is opt-in single-worker delegation using the existing
authorized text route and tools. No cheaper model, additional provider, image
tool, background schedule, private/proactive enrollment, parallel worker or memory
write capability is introduced. Other existing dirty workspace changes are kept
separate from this phase's commit.

## Implementation and decisions

| Component | Implemented responsibility |
| --- | --- |
| `answer_budget.py` | Atomic per-attempt output reservation/settlement; parent reserves; shared deadlines, attempts and tool count |
| `subagent.py` | Main tool schemas, worker finish schema/validator, one task, three rounds, one in-budget repair, cancellation and partial results |
| `subagent_context.py` | Strict duplicate-key parsing, selected source projection, request-local evidence snapshots, compact preview and valid JSON continuation |
| `subagent_tools.py` | Separate text tool owners over existing authorized backing services |
| `source_lifetime.py` | Ephemeral repository mutation and append-only archive-file leases; no persistent task registry |
| Existing answer/runtime/native modules | Scoped exposure, dedicated delegation wait, controller re-read, actual-route attempt accounting and final-send availability check |
| Existing memory/history repositories and readers | Notify destructive/semantic mutations and expose host-selected original file lifetimes to the worker |

The main defaults remain 150 seconds, eight rounds and 24576 output tokens.
Enrolled requests share at most 11 actual text model attempts and 24 source-tool
executions. A worker has at most 6144 output tokens, three rounds and 45 seconds,
leaving at least 4096 tokens, two attempts and 25 seconds for the parent. Earlier
worker rounds allow up to 4096 tokens while retaining 1024 for a structured
finish. The existing native transport's budget-dependent reasoning behavior is
reused; this is not a claim that every differently sized request has identical
inference settings.

The ledger is attached at each actual primary/fallback attempt, rather than only
around a logical main-model round. Missing usage consumes the reservation as an
estimate; reported zero remains zero. Child calls do not increment the parent's
round count, consume its empty-output repair, or change its last successful route.
Input/cache totals are retained; existing provider accounting distinguishes the
`subagent` purpose. External tool prices are unknown. Existing ordinary tool-
internal provider costs are not redefined by this phase; worker image/provider
tools are unavailable.

Workers receive selected source records, not the parent system/persona/history.
`current` and host-declared view refs preserve existing outer/quoted attribution.
Each worker has an independent web source directory, memory handles/cursors and
shared-message cache. Shared records themselves are immutable received snapshots;
text-only reading does not expand the parent image array. No implicit source-ID
import or cross-turn child evidence persistence is implemented.

Worker evidence is host-captured and namespaced. `completed` means a valid finish,
not verified truth. A timeout or malformed response can leave `partial` source
material without an invented summary. Findings preserve conditions; unknown refs,
duplicate keys, extra fields and mixed finish/read batches fail validation before
tool execution. Last-round source reads are unavailable.

Result previews are bounded complete JSON. Long results can be reconstructed
through local `read_task_result` pages, whose limits include encoding/wrapper
overhead. The parent uses a valid continuation when its context cannot hold the
preview, rather than slicing a JSON document in half.

Existing controller planning owns re-reading and one return to reading.
Ordinary optional speech cannot delegate before participation, including hidden
tool names emitted while understanding is pending. Real mentions remain required
responses even if the worker fails; no forced disclaimer or spoken task-status
template is added.

## Lifecycle, privacy and operational limits

- Runtime tools are available only with `SUBAGENT_ENABLED=true` and explicit
  membership in `SUBAGENT_GROUP_IDS`. Empty scope means no enrollment.
- Current group, request epoch, feature permissions, tool permissions, selected
  memory permissions, repository mutation leases and captured original file
  lifetimes are checked during work, expansion and final sending.
- D1 conservatively invalidates the **whole task** on a relevant source change.
  It does not attempt to repair only individual dependent findings. Unrelated
  semantic changes in a watched repository can therefore cancel a task; measure
  this before considering finer granularity.
- Supported repository delete/disable/reset/item-transition/assertion changes
  invalidate even across repository instances. These leases are in-process and
  request-local; direct external SQL is not a supported live mutation API.
- Original archive files remain append-only under their existing owners. File
  leases reject deletion, replacement, truncation, same-size rewrite and unsafe
  parent changes; an open descriptor prevents inode reuse from reviving a deleted
  source. This does not establish arbitrary external rewrite detection.
- Selected legacy summaries keep their original snapshot/unknown provenance.
  A worker does not turn a summary into newly checked source text merely by
  reading it. No archive scan or second retrieval is added on every validity check.
- Cancellation reaches cooperative HTTP/tool tasks. Existing `to_thread` work
  may continue physically; late results are discarded. Parent cancellation has
  its own fixed reason. There is no restart recovery or delayed group posting.
- General task logs contain fixed state/reason, duration and aggregate counters,
  not task text, chat content, source payloads, URLs or private identifiers. Existing
  controlled local reply-trace policy is retained. No hidden reasoning is returned
  as a task result.

## Validation, failures found and results

All cases use invented inputs, mocked provider/OneBot I/O and temporary storage.
No real conversation was replayed or sent to a model in this phase.

Development checks found and corrected:

1. A source-file lease based only on inode/size could appear valid again after an
   unlink/recreate reused an inode. A regression reproduced it; the final lease
   retains the original inode and invalidation is sticky. A real temporary history
   archive test verifies removal/recreation invalidates the worker's snapshot.
2. Two early new tests had invalid temporary-store setup (uninitialized reset and
   mismatched synthetic group fixture). Their setup was corrected; no production
   behavior was altered to satisfy them.
3. The expanded run initially reported 567 passes and one failure in the existing
   context-budget-recovery test. Running the **HEAD baseline implementation** in
   the same isolated fixture reproduced one executed tool rather than its expected
   two. Initial serialized context was 5538 characters; the old 6000-character
   fixture no longer left its intended room after earlier prompt growth. The test
   budget alone became 9000, still below the second observation's 10500 characters,
   preserving all assertions about earlier evidence, truncation and closure. No
   runtime budget or model-quality threshold changed.
4. Review identified two bypass risks and added regression coverage: a hidden
   delegate tool emitted before ordinary optional participation, and memory
   permission revocation during a pure-analysis worker with no memory tool calls.

Final verification command (use a fresh output directory for another invocation):

```bash
CONVERSATION_CANDIDATE_STAGE= ./venv/bin/python scripts/verify-tests.py \
  --output-dir /tmp/subagent-d1-checkpoint \
  tests/test_subagent.py tests/test_subagent_budget.py tests/test_subagent_runtime.py \
  tests/test_subagent_tools.py tests/test_answer_agent.py tests/test_answer_agent_budget_recovery.py \
  tests/test_answer_final_repair.py tests/test_answer_context_capacity.py tests/test_direct_answer_budget.py \
  tests/test_direct_answer_preservation.py tests/test_conversation_controller.py tests/test_conversation_controller_runtime.py \
  tests/test_controller_context_budget.py tests/test_conversation_candidate_runtime.py tests/test_conversation_expression.py \
  tests/test_reply_actions.py tests/test_address_semantics.py tests/test_speech_intent_agent.py \
  tests/test_speech_intent_runtime.py tests/test_speech_intent_transport.py tests/test_history_query.py \
  tests/test_history_lexical.py tests/test_memory_tools.py tests/test_shared_messages.py \
  tests/test_shared_messages_runtime.py tests/test_shared_message_improvements.py tests/test_model_usage.py \
  tests/test_memory_assertions.py tests/test_background_facts.py tests/test_background_facts_runtime.py \
  tests/test_background_fact_lifecycle.py tests/test_episodic_memory_repository.py
```

Final result: **570 passed, 0 failed, 0 errors, 0 skipped**, in 32 modules.
JUnit and reported totals agree. The invocation retains `manifest.json`,
`junit.xml`, `result.json` and `pytest.log` under the output directory above.
The source manifest covers 619 Python files; post-run hash audit found no changed
source files. `git diff --check` passes. This is the affected regression set,
not a claim that the entire repository suite was run. No project-configured
lint/type-check command is present; Python import/compilation and behavioral
tests provide this phase's automated code checks.

Coverage includes shared budget races, fallback cost, unknown usage, final-round
permissions, one repair, partial results, cancellation and late reads, per-owner
source collisions, quote attribution, JSON reconstruction, deletion and inode
reuse, actual repository mutations, empty/outside/private scope, hidden tool
admission, controller replanning, real-mention fallback and exactly one mocked
final send.

## Rollback and next checkpoint

Behavior rollback is `SUBAGENT_ENABLED=false`, with empty explicit group scope as
an additional non-enrollment configuration. In-flight enrolled results lose their
availability and cannot be sent. Code rollback is to revert this phase's isolated
commit, not unrelated worktree changes. There is no schema migration, new task
database, copied chat archive or persisted worker history to remove.

D1 is complete as a default-off protocol checkpoint. D2 is **not run**. Its next
variable is same-route single-worker task performance on the frozen 48 target
tasks and 24 ordinary/attribution regressions described in the plan. Human blind
review supplies task quality, serious errors, necessary conditions, preference
and naturalness 1–5. Model self-evaluation cannot replace those fields. Keep
quality, cost and latency gates frozen before the comparison, preserve negative
results, and review this checkpoint before adding that variable or enabling a
live group.
