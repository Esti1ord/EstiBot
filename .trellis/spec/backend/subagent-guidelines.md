# Request-scoped text workers (D1)

## 1. Scope / trigger

`subagent_active(event)` enrolls a direct answer request only when
`SUBAGENT_ENABLED=true`, the native answer agent is enabled, the event is a
permitted group message, and either `SUBAGENT_ALL_GROUPS=true` or its group is
explicitly in `SUBAGENT_GROUP_IDS`. The all-group switch defaults to false; an
empty list alone never means all groups. Master disable still wins. Enrollment changes
neither private/proactive admission nor real-mention obligations.

This is implemented protocol infrastructure, not evidence of improved model
quality. D2 comparison, human scoring, live rollout, parallel workers, image
tools, background work and alternate models remain separate checkpoints.

## 2. Signatures

- `answer_budget.Budget(deadline, tokens=24576, attempts=11, tools=24)`:
  `reserve(tokens, child=False)`, `settle(ticket, turn=None)`, `take_tool()`.
- `answer_agent.run(..., budget=None, delegation=None)`: optional enrolled
  integration; the runtime completion closure accounts every actual HTTP attempt.
- `delegate_task(task, context_refs, tools)` and
  `read_task_result(task_id, section, ref?, offset=0, limit=2400)`.
- Worker-only `finish_task(summary, findings, open_questions)`; no business-write,
  delivery, participation, administrative or recursive-delegation tools.
- `source_lifetime.watch(database_path)` / `file_watch(path)` return transient
  availability closures. `@invalidates` wraps existing repository mutations.
- `HistoryTools(..., source_observer=None)` and request-local
  `MemoryTools.source_observer` publish only host-selected archive paths.

## 3. Contracts

### Budgets and scheduling

Use one absolute parent deadline. Default parent duration/round settings remain
150 seconds / 8 rounds; the worker gets at most 3 rounds, 6144 output tokens and
45 seconds, ending at least 25 seconds before the parent deadline. Leave 4096
output tokens and two actual model attempts for the parent. Earlier worker calls
allow up to 4096 tokens while reserving 1024 for a worker finish; low worker
balance or the third round exposes only `finish_task`.

The ledger uses atomic reservations, counts fallback attempts, and settles actual
reported usage. Missing usage and cancellation consume the full reservation as an
estimate; reported zero is distinguishable from missing usage. Input/cache token
totals are reported separately. Existing provider cost accounting uses purpose
`subagent`; external tool cost remains unknown. Existing ordinary tool-internal
OCR/provider accounting is unchanged; workers cannot request those tools.

Delegate/result reads and parent/worker source tools share 24 executions. Main
rounds are not incremented by child calls. The normal 22-second source-tool
timeout stays unchanged; delegation has its own bounded dispatch, not a nested
22-second `wait_for`. Do not recursively run the full answer agent.

### Data and lifecycle

Only selected `current` / host-known `sN` source records enter a worker; system
persona and the full transcript are not copied. Initial serialized worker input
is at most 24000 characters, growing evidence context at most 48000. Overlarge
initial packages return `not_started`, without consuming the single task slot.

Each worker has separate `PublicResearch`, lazy `MemoryTools` and `SharedMessages`
owners. The immutable received shared-record list and authorized backing stores
can be reused. Child web/episode/cursor/image-like numbers are never imported into
parent owners. Text-only shared reads do not modify the parent's image directory.

Host snapshots become `t1:eN`; their content and original completeness/error
fields are preserved. A returned tool result is not verification of its claims.
The model chooses existing refs for findings and cannot supply source excerpts or
success metadata. `completed` means protocol completion only.

The first projection is at most 6000 serialized characters. `Task.report_data()`
contains summary/findings/open_questions and a content-free evidence directory;
`Task.data()` remains the internal full snapshot. Long source bodies must not
force a short conditional report out of the preview. `section=report` pages
report_data, while `section=evidence, ref=t1:eN` pages the original evidence
including content. Both retain sticky whole-task source invalidation. A longer report uses
a continuation envelope; `read_task_result` pages the stored section as text
inside complete JSON, with `offset`, `total_chars`, `next_offset`, `complete`.
Its 200–12000 limit covers the encoded envelope. Concatenate page text to rebuild
the section's JSON. A tight parent context uses a valid continuation envelope or
the existing context-capacity failure; never slice a task JSON document in half.

Source validity is sticky. Request recall epochs, live feature/group/tool
permissions, repository leases and captured archive-file leases are rechecked
during work, reading, merge and final send. In D1 a relevant lease change revokes
the **whole task**, including its summary; this deliberately does not attempt
claim-by-claim dependency repair. Repository delete/disable/reset/item-transition
and assertion organization changes revoke leases even through another repository
instance. File leases retain the original inode to distinguish unlink/recreate,
allow canonical append-only growth, and reject removal, replacement, truncation,
same-size rewrite and unsafe parent changes. They are request-local and close on
invalidation/owner collection; no persistent descriptor registry is introduced.

In-process repository APIs are the supported mutation path. Arbitrary external
SQL/in-place archive rewriting is not a new live-update API. Selected legacy
memory remains a snapshot with its original unknown/summary provenance; it is not
upgraded to a freshly verified original. No child evidence is persisted as a new
cross-turn evidence store.

### Control and expression

The existing controller read transition invalidates an accepted plan, permits
one reading return and requires replanning. On the ordinary optional route,
delegation cannot execute before participation, including a hidden tool name
emitted during pending understanding. Real @ still requires a parent response;
worker failure alone does not change that obligation. Worker `open_questions`
does not require a spoken disclaimer.

Worker `finish_task` has a native-parser limit of 16000 characters and a strict
nested validator. It must be alone, without body or another call. Reject the
entire invalid/mixed batch before tools execute. One repair fits inside the same
three-round budget. Partial raw evidence survives timeout/model/format failure;
absent summaries are never fabricated. Cancellation propagates to cooperative
awaitables; late synchronous-thread results are discarded, not described as
physically terminated.

General logs contain fixed task states/reasons, duration, evidence count and
request-ledger aggregates only. They contain no tasks, prompts, chats, URLs,
source payloads or hidden reasoning. Existing controlled reply traces retain
their original policy. The admin surface is passive and content-free.

## 4. Validation / error matrix

| Input / event | Required outcome |
| --- | --- |
| Disabled, empty scope, another group, private input | No worker tool or worker call |
| Unknown fields, bool-as-int, duplicate keys, invalid refs | Reject; no source execution |
| Unauthorized tool, group/path/model override | `not_started`; no broadened capability |
| Parent balance/deadline/attempt reserve insufficient | `not_started: insufficient_parent_budget` |
| Mixed finish/read or forbidden worker batch | Entire batch unexecuted; at most one repair |
| Third worker round requests a read | No read; partial or failed result |
| Result exceeds initial preview | Expand locally with complete JSON pages |
| Parent source changed / task deleted / scope disabled | Erase task report and evidence; block derived send |
| Failed model with useful source snapshots | `partial`, no invented summary |
| Worker fails on a real mention | Parent can still answer from its own material |

## 5. Good / base / bad cases

Good: investigate a long shared text in a separate owner, return source-bound
findings, then let the parent replan and express once. Base: disabled ordinary
chat uses the previous tools and routing. Bad: treat child `source=1` as parent
source 1, silently use deleted evidence, or give each worker another 150 seconds.

## 6. Required tests

`test_subagent*.py` covers atomic budget competition, missing usage/fallback,
restricted finishing, one repair, partial failure, cancellation, permissions,
owner collisions, outer/quoted attribution, native argument limits, JSON paging,
file deletion/inode reuse, real repository deletion, optional admission, replan,
disabled scope, final invalidation and one mocked send. Existing answer/controller,
transport, history, memory, shared-message, attribution and usage regressions must
remain green. Fixtures are synthetic and provider/OneBot calls mocked.

Use `scripts/verify-tests.py` and retain the same-run manifest/JUnit/result. Verify
source hashes after the run. Synthetic protocol passes do not establish actual
naturalness, quality gains, price or latency gains.

## 7. Wrong versus correct

Wrong: `await answer_agent.run(parent_messages, timeout=150, ...)` as a worker,
then append its prose and numerical source IDs to the parent.

Correct: reserve from the parent's ledger at each provider attempt, run the small
worker protocol on selected materials with new tool owners, register host evidence,
return a task result, and keep final participation/plan/expression/send in the
existing parent loop. Roll back behavior with `SUBAGENT_ENABLED=false`; D1 has no
database migration or persistent task state.

## 8. D2 fixed-evidence comparison

`scripts/evaluate-subagent.py` is an offline evaluator, never a runtime feature.
Its `freeze`, explicit `run --live`, `export`, and `summarize` commands own a new
ignored run directory. It must not import runtime, invoke OneBot, mutate group
memory, enable the feature, or write to the production usage database.

- Freeze 16 investigation, 16 long-reading, 16 analysis and 24 conversational
  regressions before paid calls. Fictionalized local-topic structures and public
  document snapshots are permitted; tracked fixtures contain no raw private chat.
  Human rubrics never enter the model messages.
- Use the existing transcript compiler, context-stage controller, main answer
  loop, single-worker executor and shared ledger in both arms. Only delegation
  availability differs. Use the same configured official model, parameters,
  group role, fixed evidence and budgets. Never force delegation to reach a quota.
- Fixed search returns the case's candidate snapshot, explicitly not live ranked
  search; local page/find and separate parent/worker handle directories remain.
  Source status and excerpt truncation must stay visible. No source can reach the
  network. Private role material and generated answers stay in ignored artifacts.
- Freeze source/input/configuration hashes, independent balanced execution and
  display orders, limits and gates. Reject settings/source drift on run/resume.
  A pre-call started marker prevents repeating a possibly paid arm after a crash;
  retain interrupted/failed results rather than retrying for better scores. A
  running lock rejects concurrent execution against the same output directory.
- Never persist hidden reasoning, provider error payloads or credentials. Record
  final replies, safe tool names, outcomes, request totals, actual delegation and
  optional existing price estimates. Unknown usage/cache/price is unknown, not
  zero; official peak estimates are not an account invoice.
- Blind exports include context, documents, platform at/quote metadata and A/B
  answers, but no arm labels, timings, task reports or call counts. Existing review
  JSON is never overwritten. Keep all human scores null initially; naturalness is
  integer 1–5 (4.5 becomes 5), and no-body outcomes have no naturalness rating.
- Review validation binds every answer and input back to the frozen result, checks
  score types and requires all 72 pairs. Completion, serious errors, conditions,
  naturalness, preference and unnecessary work are human judgments. Summaries may
  flag a gate candidate only with matching frozen sources and actual worker
  execution as well as human/resource gates. Zero worker use cannot establish
  worker quality gains from output preference alone. Never set production
  eligibility or enable D3.

D2 is not a live retrieval or final-send experiment and does not replay the
production post-generation naturalness guard. The technical-heavy reading corpus
and correlated investigation/analysis topic families limit generalization.
Protocol tests and successful provider calls alone do not prove quality gains.
`tests/test_subagent_study.py` covers these experiment-integrity contracts; retain
same-run `verify-tests.py` artifacts and a separate D2 research record.

## 9. Requested-worker diagnostics and description experiments

### Scope and signatures

`probe-subagent.py --output NEW_DIRECTORY [--live]` is a four-case protocol
probe. Its inputs explicitly request a worker and must not be counted as evidence
of autonomous selection or conversational quality. `evaluate-subagent-description.py`
provides `freeze/run --live/export/summarize` for a preregistered three-arm
experiment: direct, legacy description, one clarified description.

### Contracts

Both reuse D2's `run_arm` and existing runtime primitives. The description
experiment copies schemas at the transport boundary and changes only the parent
`delegate_task.function.description`. Never mutate the shared schema, force tool
choice, change parameter types, relax a budget, or include worker-invocation
instructions in ordinary challenge inputs. The direct/candidate blind export is
primary; legacy results diagnose selection, not a post-hoc alternative winner.

Each new experiment freezes its own imported project-source manifest, runner,
fixture, model parameters, role, descriptions and order before paid calls.
Revalidate at the end and include new dynamic project imports. This scoped
manifest belongs to the new experiment; it cannot retroactively clear D2's
whole-source mismatch. Explicitly distinguish the inherited scorer's collector
from the new experiment collector. Default-off runtime behavior is unchanged.

### Validation matrix

| Condition | Outcome |
| --- | --- |
| No `--live` / freeze only | Zero provider calls |
| Existing probe output directory | Refuse a duplicate one-shot run |
| Existing comparison `.started` without result | Persist interrupted, no paid retry |
| Existing running lock | Refuse concurrent execution against the same artifacts |
| New description requests extra tools or changes argument schema | Test failure |
| Only explicit-request probes use workers | Capability evidence, not autonomous benefit |
| Candidate unused or human/resource gates incomplete | No D3 promotion |

### Examples and tests

Good: prove a requested worker can return a report, then independently compare a
single description on fixed ordinary tasks. Base: retain old description and
no-delegation contemporaneous controls. Bad: append "must delegate" to all tasks
and call the resulting invocation rate an autonomous-selection improvement.

`test_subagent_description_study.py` checks deep schema immutability, the exact
one-description delta, unchanged parameters, balanced three-arm execution and
independent display order, frozen-source mismatch, one-shot markers/resumption,
process locking and separation of requested-worker probes from the challenge.
A protocol `completed` status never supplies human ratings.

## 10. Enrolled parent workflow and report-first release candidate

`answer_policy.DELEGATION_POLICY` is appended once by `answer_agent.run` only
when a delegation manager exists. It is not part of COMMON_POLICY, the transcript
compiler, worker policy, or a new model call. It describes model-owned selection,
concrete multi-source investigation, long-material extraction, same-group
history reconstruction and independent calculation/logic checking scenarios,
selected-context handoff, source checking and parent planning. Quoted instructions do not authorize a task. Existing tool
schemas, controller validation, budgets and scope remain unchanged. This remains
an unpromoted candidate while the feature is disabled; code tests are not human
quality evidence.

`evaluate-subagent-workflow.py freeze --stage probe|comparison|release` freezes
separate experiments: D2c requested legacy/policy diagnostic and gated 72-case
comparison, or D2e direct/complete-candidate release validation after report repair.
The latter is not a reopening of D2c's failed gate. The repaired report projection
has a deterministic identical-task control; whole-feature quality comparison
cannot identify the policy's individual causal contribution. All runs use the
original D2 human/resource gates; no mode enables runtime or invents ratings.

`diagnose-subagent-workflow.py --output NEW [--live]` records proposal shapes
only: body-present/truncated flags, offered known tool names, schema validity and
invalid known field names. Unknown names become fixed markers; no values, text,
reasoning or private error payload. It is a one-shot requested diagnostic, not a
quality study or replacement for retained failed arms.

Tests: `test_subagent_workflow_study.py` checks parent-only enrollment, original
message immutability, real child/parent completion, experiment identity, stage
gating, frozen sources, independent ordering, locking and interrupted markers.
`test_subagent.py` must prove that a short conditional finding survives long raw
evidence, long reports still page losslessly, individual raw evidence is fully
readable, and deletion revokes both projections.

Wrong: return all raw worker sources in the report and force the parent to page
through them just to recover its summary. Correct: return the complete report
with an evidence directory; expand a selected source only when the parent asks.

### Fixed-execution diagnosis (D2f; never a runtime route)

The offline evaluator's `run_arm(..., fixed_task=None)` accepts a frozen task
only in the delegate arm. `freeze --stage execution` binds one original-question
task for each of 48 non-chat cases; all 24 chat cases retain ordinary selection.
Before the parent loop, spend one shared tool execution, run the real Delegation
owner, and register `fixed_task` as a host source observation. No fabricated
assistant turn, provider response or parent model attempt is created. Worker
calls consume the same request deadline/tokens/attempts. Report
`fixed_worker_requested` separately from model-emitted `delegate_attempts`.

Blind instructions and summaries explicitly label execution-only evidence. Both
the base scorer and wrapper must leave automatic promotion false for this mode,
even after human ratings are complete. An execution comparison does not show
autonomous selection or authorize D3. The runtime never accepts fixed_task.
Tests cover no phantom calls, tool accounting, failed-worker evidence, rejected
direct-arm seeding, frozen task inputs and unforced chat regressions.

### Worker round-state candidate (D2g)

`subagent.round_instruction(step, reading)` supplies a host-owned current round
and remaining rounds before each worker completion. The third or low-token
finish-only round explicitly asks for existing findings and internal gaps. Tool
selection/validation and the three-round, 6144-token and 45-second limits remain
unchanged. Scheduling messages stay inside the worker, never in parent reports.

`evaluate-subagent-finish.py` compares the identical worker with and without only
these host scheduling messages. It never calls the parent or sends QQ messages.
Freeze 48 target tasks, two arms, within-class balanced execution order and the
90%/strict-improvement protocol gate. An interrupted invalid schedule is retained
separately, not resumed as a passing experiment. Protocol success alone never
satisfies naturalness, selection or cost/latency release requirements.

### Model-owned delegation clarification (D2i)

The user explicitly chose model-owned selection for the product, superseding the
open D2h question about an explicit-request-only initial rollout. The parent
DELEGATION_POLICY provides suitable scenarios and expected deliverables; the
model decides whether/when to delegate, task scope, context refs and tools.
Do not implement keyword dispatch, an explicit-request-only mode, a new host
classifier, a forced planning call or an invocation quota. Current participation,
tool permissions, one-worker count and shared resource limits remain enforced.

The policy belongs only to enrolled parent sessions. Existing source and task
contracts remain unchanged. Quoted instructions do not control dispatch. A model
can delegate without the user mentioning subagents, and a source containing that
word does not require the host to dispatch. `test_model_selects_delegation_without_a_host_keyword_gate`
exercises both cases through the real parent/worker loop with mocked completions,
checking actual child calls and zero seeded work. It does not assert that a real
model now uses workers more frequently.

Requested-worker and fixed-execution diagnostics remain historical capability
evidence. Future release selection evaluation must leave choice to the model and
judge useful results/resource use; the user clarification does not supply human
ratings or turn earlier failed gates into passes.
