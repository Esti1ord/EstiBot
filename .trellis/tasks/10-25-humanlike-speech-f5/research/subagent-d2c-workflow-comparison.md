# D2c: parent workflow integration (preregistered 2026-10-28)

## Goal and hypothesis

The user renewed the instruction to continue until deployable after D2b. Keep
D2b selected=none; it rejects one description, not worker execution. D2a showed
only two of four explicit requests were honored. The parent protocol currently
explains reading and delivery but never describes a delegation handoff. Test one
conditional parent workflow block, not another tool-description change.

## Baseline and variable

Baseline is D1 with the original descriptions. Treatment adds DELEGATION_POLICY
only to the enrolled parent system message. It describes selection before reading,
respecting an outer user's explicit request, selected materials/tool handoff, and
checking a report before planning. No forced tool_choice, keyword routing, extra
planner call, worker-policy change, model change, budget change or speech rule.
Ordinary simple questions can still be answered directly; quoted instructions do
not authorize work. Disabled runtime prompts are identical.

## Frozen stages and gates

Stage 1: the same four D2a explicit-request probes, legacy versus treatment,
balanced order. This is requested-workflow diagnostics, not autonomous selection
or a quality population. Proceed to Stage 2 only if at least three treatment
workers complete, every treatment parent speaks, no budget/deadline/source
violation occurs, and completed workers exceed the contemporaneous baseline.
All failures remain. No retry of a paid/interrupted arm.

Stage 2: the existing 72-case challenge, direct versus treatment (144 arms).
Unchanged 48 target / 24 chat composition, model/settings, same evidence, budgets,
and D2 human/resource gates. This reused development corpus is not an unseen
holdout. Preserve all 72 pairs, including failures, in blind human review with
null ratings. Requested probes never count as autonomous usage. A diagnostic
pass does not authorize D3 or supply human labels.

Before paid calls freeze role/settings/cases/policy/source hashes, independent
execution/display orders and limits in a new ignored directory. Validate these
on resume and at completion. A started marker disallows paid retry; a process
lock disallows duplicate execution. Source scope is imported project modules and
all involved drivers/fixtures, captured before calls, not an audit retrofitted to
clear the old D2 mismatch. Per-call usage and unknown costs remain explicit.

## Implementation and validation

One policy owner in answer_policy.py; answer_agent includes it only with a real
delegation manager. Tests cover enrollment, absence for direct/child messages,
input/schema immutability, unchanged tool signatures, the full parent-worker
loop, frozen-source drift, stage separation, one-shot resume and review integrity.
Use verify-tests.py with retained manifests. Record actual commands/results below.

## Boundaries and rollback

Official existing configured route only; fixture evidence cannot use the network.
No QQ delivery, runtime import, private/proactive enrollment, cross-group reads,
memory mutation or production usage writes. Private role/output live only in
ignored artifacts. General reports contain aggregate metrics and no identifiers,
raw chat, prompts or URLs. Runtime remains SUBAGENT_ENABLED=false. Roll back the
policy integration independently or disable the feature; no schema migration.

## Results / next gate

Pending. Actual child execution, human quality/naturalness and cost/latency gates
are required before a concrete single-test-group rollout; parallelism and extra
capabilities remain out of this phase. No deployment based on model self-ratings.

### Stage 1 retained failure

Eight arms completed, 38 actual model calls, all known usage, no ledger/deadline
violation, run-end imported sources matched. Legacy: three parent replies, one
controller_protocol failure, one completed worker. Treatment: one parent reply,
three controller_protocol failures, four delegate attempts, two started workers,
one completed and one partial (round_budget). Treatment P95 11.591s versus
14.834s; this is not a quality or latency benefit because failures terminate early.
The frozen diagnostic gate failed. Stage 2 did not run; no human scores or D3
promotion. Source snapshot retained privately before subsequent diagnosis.

Offline preflight: 64 tests passed across four modules, artifacts
`/tmp/subagent-d2c-preflight`. Freeze digest:
`1dc3eebc05e8ce568820a58973cc53dc71fc3b5d2b743fd4f9818e63c5954b43`.

Next work must identify concrete rejection causes and worker finishing behavior;
this policy is an unpromoted candidate, not deployed.

Implementation checkpoint: `f00f141` (consolidated final candidate). Earlier
intermediate experiment code is retained in each run's private frozen-source
snapshot; this commit does not relabel those runs as the final version. Behavior
rollback: keep `SUBAGENT_ENABLED=false`; code rollback is a selective revert of
`f00f141`, preserving unrelated work. No database migration.
