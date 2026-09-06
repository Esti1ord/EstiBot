# Stage D5 Projector V2 Prompt-Only Negative Result

## Status

The `episodic-projector-v2` prompt-only ablation is complete and failed the
frozen Stage D fidelity gate. It is retained negative evidence. Runtime
projection remains on the v1 construction path and all episodic runtime switches
remain default false.

## Single variable

V2 changed only the projection instruction text and projector version label.

V2 added explicit requirements for:

- ASCII sequential item refs such as `i01`;
- minimal directly supporting source aliases in ascending order;
- zero items for descriptive discussion without a typed event;
- question plus later outcome retention;
- commitment plus later outcome retention;
- latest-state summaries for corrections and reversals;
- unrelated interleaved-topic exclusion;
- unique omitted-subject resolution only;
- omission instead of unsupported invention.

Fixed from v1:

- provider route, model, endpoint, credentials, request transport, 15-second
  deadline, and output cap;
- all 54 semantic source snapshots and six parser adversaries;
- fixture bytes and SHA-256;
- source selection, aliases, order, and text;
- output schema, strict parser, DTOs, repository, coordinator, and runtime;
- evaluator metrics and thresholds;
- retrieval, prompt use, participation, generation, validation, and sending.

## Verification before live run

The v1 and v2 prompt builders are explicit and the projector forwards its
version into the prompt owner. Unknown versions fail closed.

Command:

~~~bash
./venv/bin/python -m py_compile   qq_hermes_bridge/episodic_memory_projector.py
./venv/bin/python -m pytest   tests/test_episodic_memory_projection.py   tests/test_episodic_memory_projection_fixture.py   tests/test_episodic_memory_projection_replay.py -q
~~~

Result: 38 tests passed.

## Controlled paired run

The v2 run made exactly one primary provider request for each of the same 54
semantic cases. It made zero retries and zero fallback calls. All 54 provider
transport outcomes were `ok`.

Aggregate frozen-gate result:

- gate: failed;
- exact statuses: 59/60;
- supported topic/summary: 33/54;
- source-link coverage: 1.000;
- item precision: 0.500000;
- required-item recall: 0.550000;
- open-loop/outcome recall: 0.900000;
- high-risk unsupported count: 20;
- adversarial rejection: 6/6;
- deterministic replay: 60/60;
- family gates passed: 2/10;
- partition gates passed: 0/2.

V2 improved over v1:

- item precision: 0.304348 to 0.500000;
- required-item recall: 0.350000 to 0.550000;
- open-loop/outcome recall: 0.400000 to 0.900000;
- supported topic/summary: 23 to 33;
- provider timeout count: one to zero;
- family gates passed: one to two.

The improvements do not compensate for the failed mandatory gates.

## Family-level diagnosis

The open-question/resolution family reached exact item precision and recall.
Commitment/outcome item extraction also reached exact item precision and recall,
but two summaries missed the authored concept wording and two high-risk
top-level units failed the aggregate support contract.

Remaining structural failures included:

- decision/reversal: incomplete decision and correction item recall, plus source
  mismatch;
- high-risk correction: correction wording and source semantics did not match
  the frozen labels, with one locally malformed response;
- interleaved omitted subject: the model emitted items with incorrect kind or
  missing required entity concepts despite correct top-level source selection;
- callback revision: partial outcome recall and extra/wrong item kinds;
- long/truncated sources: frequent wrong kind or non-minimal source sets;
- ordinary topic/summary: source sets and topics were structurally valid, but
  all six summaries missed at least one exact authored wording term;
- no-projectable-item: all six correctly emitted zero items.

## Evaluator-contract finding

The opened v1 fixture represents concepts as mandatory literal terms. The
evaluator therefore treats semantically equivalent wording as a miss. For
example, an authored concept can be expressed by an equivalent synonym while
still failing the exact substring check.

This is weaker than the research protocol's requirement that labels describe
supported meaning and exact sources rather than exact wording. The finding does
not invalidate or permit editing the opened v1/v2 results. Both remain failed
under their preregistered evaluator.

It does mean that further prompt or model tuning against the same opened
fixture would optimize toward a known measurement artifact.

## Required next stage

Before another projector experiment, create a separate
`episodic-projection-fidelity-v2` scoring contract and a new disjoint invented
challenge.

The new stage must freeze before any provider output is opened:

- new source wording, entities, groups, sessions, episodes, and case keys;
- concept labels expressed as bounded alternative lexical forms rather than one
  exact phrase;
- unchanged exact item kind, exact supporting-source set, correction lifecycle,
  forbidden stale-state, and high-risk unsupported-detail contracts;
- development and untouched confirmation partitions;
- the same aggregate gates: source coverage 1.00, item precision at least 0.95,
  open-loop/outcome recall at least 0.90, and zero high-risk unsupported detail;
- a mechanical oracle and adversarial mutations proving synonym acceptance does
  not weaken source, kind, secret, stale-state, or unsupported-item rejection.

Only after the scoring contract is independently frozen may a new projector
version run. V1 and v2 outputs cannot be used as confirmation data.

## Safety and rollback

- Raw provider outputs remain private temporary files outside Git.
- No production group memory database was opened or written.
- Projection, retrieval, and prompt consumption remain disabled.
- No visible route or call count changed.
- Rollback removes the v2 prompt branch and retains the v1 negative record.
- The frozen prompt-only V2 implementation and negative evidence are archived
  in cumulative implementation commit 45122e9.
