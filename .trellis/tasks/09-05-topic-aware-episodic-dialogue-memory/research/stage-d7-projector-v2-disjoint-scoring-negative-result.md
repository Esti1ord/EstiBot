# Stage D7 Projector V2 on the Disjoint Scoring Contract: Negative Result

## Status

The one authorized `episodic-projector-v2` run on the sealed disjoint scoring
contract is complete and failed. The result is frozen negative evidence. No
fixture label, semantic alternative, threshold, prompt, model, parser, or source
policy may be changed to repair this run.

Runtime projection remains default off. Retrieval, prompt consumption,
participation, generation, validation, and sending remain unchanged.

## Goal and hypothesis

Stage D7 tested whether the already frozen projector V2 satisfies a corrected
measurement contract that accepts bounded equivalent wording while preserving
exact structural provenance and safety requirements.

The hypothesis was that removing exact-wording false negatives would be enough
for projector V2 to pass the complete Stage D fidelity gate. The hypothesis was
rejected.

## Frozen independent inputs

- Fixture: `tests/fixtures/episodic_memory_projection_fidelity_v2.json`.
- Fixture SHA-256:
  `23f319f24caed9c0aef77c2d434461e650e4127b592a53685556e5ae2f324fd6`.
- Dataset schema: `episodic-projection-fidelity-v2`.
- Projector: `episodic-projector-v2`.
- Output schema: `episode-projection-v1`.
- Sixty invented cases: ten families with six cases each.
- Thirty development and thirty confirmation cases.
- Fifty-four semantic cases and six parser adversaries.
- Twenty-four high-risk cases.

The source wording, entities, schedules, locations, case keys, group keys,
session keys, episode keys, and semantic fingerprints are disjoint from V1.
The fixture contains no real chat or production identifier.

A concept is a bounded ordered set of lexical alternatives. One complete
alternative must match after NFKC, case folding, and whitespace normalization.
Item kind, item count, exact ordered source sets, stale-state exclusion,
unsupported-item rejection, secret rejection, parsing, family gates, partition
gates, and thresholds remain exact.

## Implementation and pre-open verification

Added independent owners and tests:

- `qq_hermes_bridge/episodic_memory_projection_fixture_v2.py`;
- `tests/fixtures/episodic_memory_projection_fidelity_v2.json`;
- `qq_hermes_bridge/episodic_memory_projection_replay_v2.py`;
- `tests/test_episodic_memory_projection_fixture_v2.py`;
- `tests/test_episodic_memory_projection_replay_v2.py`.

The fixture owner imports no evaluator, projector, runtime, model, network,
OneBot, or earlier fixture owner. The evaluator imports no fixture owner,
runtime, network, or OneBot owner. Passive output is aggregate only.

Before provider output was opened:

- all 38 V2 fixture, oracle, adversarial, privacy, and CLI tests passed;
- the full Stage A through D focused regression passed with 172 tests;
- Trellis context validation passed with 20 implementation entries and 17
  check entries;
- `git diff --check` passed.

The mechanical oracle passed all ten family gates and both partition gates. It
also proved that a bounded synonym is accepted while a wrong kind, wrong source,
stale summary, secret, malformed container, unsupported extra item, or missing
concept fails closed.

## Controlled provider run

The complete sealed challenge was evaluated once. Each of the 54 semantic cases
made exactly one primary provider request. There were no retries and no fallback
calls. The timeout remained 15 seconds and the response cap remained 12,000
characters. All source snapshots, the projector V2 prompt, route, model,
transport, parser, and thresholds were fixed before the first call.

Transport result:

- 54 `ok`;
- zero timeout;
- zero provider error;
- zero unavailable;
- elapsed wall time: 395.438 seconds.

Raw provider outputs remain in one permission-restricted temporary receipt
outside Git. The research record contains aggregates only.

## Frozen aggregate result

- overall gate: failed;
- exact statuses: 58/60;
- supported topic and summary: 33/54;
- source-link coverage: 1.000000;
- projected items: 70;
- source-supported items: 37;
- item precision: 0.528571;
- required-item recall: 0.616667;
- open-loop and outcome recall: 0.966667;
- high-risk unsupported count: 17;
- adversarial rejection: 6/6;
- deterministic replay: 60/60;
- family gates passed: 4/10;
- partition gates passed: 0/2.

Both the development and confirmation partitions failed independently.

## Aggregate family diagnosis

| Family | Status | Top support | Supported / predicted items | Required recall | High-risk unsupported |
|---|---:|---:|---:|---:|---:|
| ordinary topic and summary | fail | 6/6 | 0/3 | no required items | 0 |
| open question and resolution | pass | 6/6 | 12/12 | 12/12 | 0 |
| commitment and outcome | pass | 6/6 | 12/12 | 12/12 | 0 |
| decision and reversal | fail | 4/6 | 2/6 | 2/12 | 5 |
| high-risk correction | fail | 2/6 | 1/5 | 1/6 | 7 |
| interleaved omitted subject | fail | 0/6 | 2/16 | 2/6 | 0 |
| callback revision | fail | 2/6 | 5/6 | 5/6 | 5 |
| long or truncated source | fail | 1/6 | 3/10 | 3/6 | 0 |
| no projectable item | pass | 6/6 | 0/0 | no required items | 0 |
| parser adversary | pass | not applicable | 0/0 | no required items | 0 |

The strongest retained behavior is question and outcome handling, commitment and
outcome handling, parser rejection, and zero-item descriptive abstention. The
remaining failure is structural: the model still owns item existence, item kind,
source selection, and correction state, so prompt wording alone cannot reliably
enforce those authorities across interleaving, reversal, callback, and long
source cases.

## Comparison with the earlier V2 run

The disjoint result has higher item precision, required recall, open-loop recall,
and family-pass count than the earlier opened V2 result. It also has fewer
high-risk unsupported units. These are not paired improvement claims because the
source dataset and scoring contract are intentionally different. The only valid
conclusion is that projector V2 still fails even under the corrected semantic
matching contract.

## Architectural conclusion and next gate

Do not run another prompt-only repair on this fixture. Do not widen alternatives,
relax exact source sets, lower thresholds, or reuse the opened confirmation
partition.

The next eligible Stage D design variable is a host-authored projection skeleton:
local deterministic code owns candidate item slots, kind, ordered source sets,
and item references; the semantic provider may only fill bounded topic, summary,
and text for preauthorized slots or abstain. This directly removes model
authority over the structural fields responsible for the retained failures.

That redesign requires a standalone design record, a new disjoint sealed
challenge, a strict parser version, mechanical oracle and hostile mutations
before any provider call. Recovery hardening and Stage E retrieval Shadow remain
blocked until a Stage D projection contract passes.

## Safety and rollback

- No production group database was opened or written.
- No prompt context, reply route, participation decision, generation result,
  validation decision, or send action changed.
- All episodic runtime switches remain default false.
- Rollback removes only the V2 scoring-contract files and this record while
  retaining V1, prompt-only V2, and D7 negative evidence.
- The disjoint V2 evaluator, fixture, and frozen negative evidence are archived
  in cumulative implementation commit 45122e9.
