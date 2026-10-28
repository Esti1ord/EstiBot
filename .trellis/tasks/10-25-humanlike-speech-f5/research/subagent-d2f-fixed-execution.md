# D2f: fixed-execution diagnosis and human review (2026-10-28)

## Purpose and interpretation

D2e again exercised no workers. Distinguish selection from execution with an
explicitly fixed offline decision, not another policy tweak. This experiment
answers whether a worker can produce useful, grounded material within the shared
budget. It CANNOT prove autonomous selection or authorize production, regardless
of scores. The user's initial rollout scope preference has been requested; the
original autonomous rollout remains the default until they answer otherwise.

## Frozen variable and conditions

Use the same 72 ordinary inputs, model/settings, role, fixed documents and human
rubrics. Direct control is unchanged. In the execution arm only, the offline host
starts one worker for each of the 48 target tasks before the parent loop, asking
it to resolve the original question with its selected current context and the
existing fixed text tools. The 24 chat cases remain ordinary available-worker
regressions. No keyword route or forced decision enters runtime code.

The host action is explicitly recorded as fixed_worker_requested, consumes one
real tool-budget slot, and starts real model calls on the shared deadline/ledger.
It is not a fabricated model turn or fake assistant tool call. Insert the host
result as a source observation before the current question, register its ref,
and retain the actual Delegation owner for later evidence reads. Failure remains
an actual result; the parent can respond from valid available materials.

Freeze the exact host task text, selected refs/tools and source manifest before
paid calls. At most 144 arms / 1584 attempts; two concurrent pairs. Existing
exclusive starts and locks prevent paid retries. Freeze source snapshots before
any later changes. No QQ/runtime import, memory writes, cross-group sources or
production configuration changes. No hidden reasoning or raw chats in reports.

## Evaluation and stopping boundary

Retain all 72 blind pairs including failed answers and all original D2 human and
resource measures. Human fields stay null. Summaries label fixed-worker counts
separately from model delegate attempts and ALWAYS leave d3_eligible=false and
automatic_gate_candidate=false. No autonomous rate is inferred from host starts.

Before live calls, mock a completed worker and verify exact actual model-attempt
counts, no phantom parent attempt, shared tool spending, accessible report and
unchanged direct behavior. Validate failed workers and invalid fixed-arm input.
After execution, prepare the real-worker human packet and continue independent
rollout preparation. Human quality and the selected product scope require user
input; an execution-only result cannot waive either.

## Frozen result

144 arms / 600 actual model calls. All 48 fixed target workers started: 30
completed, 18 partial; no autonomous delegate calls occurred. Direct parent:
65 speak / 2 silence / 5 failures; execution parent: 69 speak / 2 silence / 1
failure. No ledger/deadline violations, all usage known, run-end source audit
matched. P95 direct/execution: 9.946/20.437s, ratio 2.055. Median estimated cost:
0.001066848/0.003426156 USD, ratio 3.211. Both original resource gates failed.
Human fields remain null. Do not demand 72 scores to overturn failed resource
gates; the real-worker packet is available for exploratory quality feedback.

Artifacts: `reports/subagent-d2f-execution-20261028/review.json` and `review.html`.
Freeze `f5931579865e8152d79419b40409699346545f306ec2801fd09390e98b14d361`.
Exact frozen source snapshots retained before the D2g scheduling-message repair.
The packet measures this historical version, not the later worker reminder.
Preflight after execution-label safeguards: 160 tests passed across ten modules.

The next bounded repair targets actual third-round stale read proposals, with
its own control and no budget expansion. Launch scope and human judgments remain
open; no production switch or service restart occurred.

Implementation checkpoint: `f00f141` (consolidated final candidate). Earlier
intermediate experiment code is retained in each run's private frozen-source
snapshot; this commit does not relabel those runs as the final version. Behavior
rollback: keep `SUBAGENT_ENABLED=false`; code rollback is a selective revert of
`f00f141`, preserving unrelated work. No database migration.
