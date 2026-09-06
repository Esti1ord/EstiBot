# Stage D4 Projection Fidelity Fixture and V1 Negative Result

## Status

The Stage D fidelity fixture and aggregate-only evaluator are implemented and
verified. The frozen `episodic-projector-v1` live fidelity gate failed. This is
retained negative evidence and does not authorize retrieval, prompt use, or
production projection enablement.

## Goal and hypothesis

Stage D4 tests whether one asynchronous semantic projection attempt can convert
a bounded invented episode snapshot into source-linked topic, summary, open
question, commitment, decision, outcome, and correction items without
unsupported high-risk details.

The v1 hypothesis was that the existing frozen prompt and strict parser would
meet all projection fidelity gates while leaving the reply path unchanged.

## Frozen inputs

- Fixture:
  `tests/fixtures/episodic_memory_projection_fidelity_v1.json`
- Fixture SHA-256:
  `b8446364fff030e603e196e96f81340e9e12083defefd576345ae8305475d4cc`
- Dataset schema: `episodic-projection-fidelity-v1`
- Projector: `episodic-projector-v1`
- Output schema: `episode-projection-v1`
- Cases: 60 total, ten required families, six cases per family.
- Partitions: 30 development and 30 confirmation cases with disjoint invented
  group, session, episode, and case keys.
- Semantic cases: 54.
- Strict parser adversaries: six.
- High-risk semantic cases: 24.

The fixture contains invented text only. Its authoring owner imports no
evaluator, provider, runtime, model, network, or external transport.

## Implementation

Added:

- `qq_hermes_bridge/episodic_memory_projection_fixture.py`
  - deterministic data-only fixture owner;
  - exact topology and source-label validation;
  - canonical UTF-8 JSON bytes;
  - aggregate-only summary.
- `tests/fixtures/episodic_memory_projection_fidelity_v1.json`
  - frozen authored bytes.
- `qq_hermes_bridge/episodic_memory_projection_replay.py`
  - independent hash-pinned loader;
  - exact provider-output receipt validation;
  - source-supported item precision, required-item recall,
    open-loop/outcome recall, source coverage, high-risk unsupported-detail,
    family, partition, adversarial, and determinism gates;
  - aggregate-only CLI.
- `tests/test_episodic_memory_projection_fixture.py`
- `tests/test_episodic_memory_projection_replay.py`

The evaluator does not import the fixture authoring owner, runtime, model,
network, OneBot, or process owners. Provider output receipts remain private
temporary inputs; public output contains aggregates only.

## Verification before live open

Commands:

~~~bash
./venv/bin/python -m py_compile \
  qq_hermes_bridge/episodic_memory_projection_fixture.py \
  qq_hermes_bridge/episodic_memory_projection_replay.py
./venv/bin/python -m pytest \
  tests/test_episodic_memory_projection_fixture.py \
  tests/test_episodic_memory_projection_replay.py \
  tests/test_episodic_memory_projection.py -q
~~~

Result: 37 tests passed.

The deterministic mechanical oracle passed every evaluator gate:

- 60/60 exact statuses;
- 54/54 supported topic/summary cases;
- 60/60 supported required items;
- 30/30 open-loop/outcome items;
- 168/168 complete source-linked semantic units;
- zero high-risk unsupported items;
- ten of ten family gates and two of two partition gates.

This proves evaluator mechanics only. It is not model fidelity evidence.

## Controlled v1 live run

One content-safe invented smoke completed within the frozen 15-second deadline
and parsed successfully. The official run then made exactly one primary request
for each of 54 semantic cases. There were no retries and no fallback attempts.

Provider transport outcomes:

- 53 `ok`;
- one `timeout`;
- zero explicit provider errors.

Strict semantic evaluation result:

- gate: failed;
- exact statuses: 47/60;
- supported topic/summary: 23/54;
- source-link coverage: 1.000;
- item precision: 0.304348;
- required-item recall: 0.350000;
- open-loop/outcome recall: 0.400000;
- high-risk unsupported count: 19;
- adversarial rejection: 6/6;
- deterministic replay: 60/60;
- family gates passed: 1/10;
- partition gates passed: 0/2.

## Failure analysis

The v1 failure is not a fetch, source reconstruction, parser nondeterminism, or
source-link completeness failure.

Structural diagnosis:

1. Twelve semantic responses were locally rejected because item `ref` values
   contained non-ASCII characters. The v1 prompt required a `ref` field but did
   not state the parser's `[A-Za-z0-9_-]{1,40}` contract.
2. Ordinary and no-projectable discussions frequently received unnecessary
   semantic items.
3. Resolved questions and callback outcomes were often omitted instead of
   retaining source-linked question/outcome state.
4. Correction and reversal cases did not consistently preserve the required
   typed transition while making the latest state dominant in the summary.
5. Interleaved omitted-subject cases often included irrelevant sources or
   unrelated topic material.
6. Source references were syntactically complete, but nine accepted projections
   used a different top-level source set than the exact supporting label.
7. One confirmation request timed out and was retained without retry.

The frozen fixture, labels, parser, and v1 result were not changed after opening
the provider output.

## Safety and behavior boundary

- Episodic projection, retrieval, and prompt switches remain default false.
- The run used invented sources only.
- No group message, prompt context, participation decision, generation result,
  validation decision, or send action changed.
- Raw provider responses remain outside Git.
- No production group store was written.
- Failed v1 output cannot enter retrieval or prompt use.

## Next single variable

The next experiment is `episodic-projector-v2`, changing only the projection
instruction text.

Fixed across v1 and v2:

- model, route, endpoint policy, credentials, deadline, output cap, and request
  transport;
- source selection, source bytes, aliases, and ordering;
- fixture bytes and SHA-256;
- parser, DTOs, repository, coordinator, evaluator metrics, thresholds, and
  output receipt schema;
- retrieval, prompt use, participation, generation, validation, and sending.

The v2 prompt may only make the existing contract explicit:

- ASCII `i01`, `i02`, ... item refs;
- minimal directly supporting sources;
- no items for descriptive discussion without an open loop, decision,
  commitment, outcome, or correction;
- retain source-linked question plus later outcome when a question is resolved;
- retain commitment plus outcome;
- make the latest corrected state dominant in the summary while preserving a
  typed correction item;
- exclude unrelated interleaved topic material;
- omit uncertain items rather than inventing them.

A v2 failure remains negative evidence. It cannot be repaired by changing the
model, source selection, fixture, parser, labels, or thresholds in the same
experiment.

## Commit and rollback

The frozen V1 fixture, evaluator, and negative implementation evidence are
archived in cumulative implementation commit 45122e9. That commit is the exact
code archive point; the V1 result remains negative and cannot authorize rollout.
