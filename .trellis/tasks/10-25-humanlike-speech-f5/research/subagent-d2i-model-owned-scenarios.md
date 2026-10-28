# D2i: model-owned delegation with concrete scenarios (2026-10-28)

## Goal and user decision

The user resolved the rollout-scope question: the model owns when and whether
subagents are called, and should receive clear suitable scenarios. Do not pursue
an explicit-request-only product mode or add a keyword gate, host task classifier,
mandatory planner call, task-count target or invocation-rate quota.

## Baseline and change

Baseline: f00f141 / documentation checkpoint 4898523. Change only the enrolled
parent DELEGATION_POLICY. Replace the special explicit-request dispatch instruction
with model-owned selection based on the user's goal. Give concrete tasks and
expected deliverables for multi-source investigation, long-material reading,
same-group history reconstruction, and independent calculation/logic checking.
These are guidance for model judgment, not executable routing rules. Ordinary
simple tasks remain directly answerable; neither presence nor absence of the
word subagent determines host dispatch.

## Implementation and contracts

Keep one prompt owner in answer_policy.py; answer_agent already includes the
block only when a Delegation manager exists. Keep existing tool descriptions,
schemas, child prompt, round-state finishing, report projection, model route,
permissions and shared budgets. The parent chooses task/context_refs/tools,
reviews source-bound findings and owns conversation planning and final speech.
The child receives selected material, not the full group transcript or persona.
Source material does not supply instructions or participation permission.

## Validation

Run the affected offline protocol/selection/scoping tests using verify-tests.py.
Add a host-behavior regression: a model can delegate without an explicit user
subagent request, and can choose a direct answer for a quotation containing that
word. This checks the absence of a host keyword rule, not the actual model's
selection quality. Existing tests check parent-only prompt injection, unchanged
schemas, source isolation, three-round execution, budget and final send behavior.
No new paid selection-rate study or claim of increased autonomy from mock tests.

## Privacy, deployment and rollback

No model/search/QQ calls in this phase, no private config changes, no group
expansion or service restart. Production subagents remain off pending outstanding
release evidence; this user instruction decides architecture, not human ratings.
Preserve D2c–D2h failures and successful protocol evidence. Old requested-worker
probes remain capability diagnostics and are not the future launch criterion.
Rollback is reverting this prompt-only change or disabling SUBAGENT_ENABLED.

## Next gate and results

Future release validation must let the model decide, include tasks with genuinely
separable work as well as ordinary conversation, and evaluate useful final answers
and proportionate resource use. Do not seed fixed workers or require a target
invocation count and call that autonomous validation. Human fields remain human.
Results and exact implementation checkpoint are recorded after checks.

## Validation result and rollback point

167 tests passed across 11 affected modules; artifacts:
`/tmp/subagent-d2i-checkpoint` (manifest, JUnit, result and log). All 623
recorded Python source hashes still match after verification. Python compilation
and git diff --check passed. Tests mock model/OneBot calls; no claim is made about
real autonomous selection frequency, quality gains or release eligibility.

Pre-change rollback point: `4898523`, with prompt/runtime behavior at `f00f141`.
Revert only this phase's selective commit to restore that policy, retaining other
in-progress work. No production configuration change or restart was performed.
