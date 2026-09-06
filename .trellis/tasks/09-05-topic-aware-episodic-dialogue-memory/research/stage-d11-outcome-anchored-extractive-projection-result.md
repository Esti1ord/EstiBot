# Stage D11 Outcome-Anchored Extractive Projection Result

## Status

Stage D11 passed its frozen offline gate and controlled write-only production
smoke. The outcome-anchored deterministic projector is now eligible for the
separately gated runtime integration recorded in this stage. Retrieval Shadow
and prompt consumption remain disabled and unauthorized.

The cumulative Stage A-through-D implementation commit and exact D11 rollback
archive point is 45122e9.

## Hypothesis and single variable

Relative to the frozen D10 negative result, D11 changes only outcome item text
composition. An outcome now contains ordered extractive evidence from every
host-authorized source, including both the opening item and its later
resolution. Topic, summary, non-outcome items, skeleton construction,
provenance, budgets, secret rejection, persistence contracts, and reply behavior
remain fixed.

The hypothesis was that this one change would restore omitted-subject outcome
meaning without provider, model, network, retry, fallback, or subprocess work.

## V5 preflight

The renderer-free V5 preflight passed before any confirmation renderer output
was opened:

- 60 cases, 10 six-case families, and two 30-case partitions;
- 240 current identifiers with zero overlap against 960 V1-through-V4
  identifiers;
- 157 current normalized source fingerprints with zero overlap against 496
  earlier fingerprints;
- six new entity tokens with zero occurrence in earlier fixtures;
- source-satisfiable topic, summary, and item labels for all 60 cases;
- exact host skeletons and expected local statuses for all 60 cases;
- zero renderer calls.

The frozen fixture SHA-256 is
91635b899a4a5073e5aea52cfe343d6ad7a37efcea2826e6901263ea5ad0ff2a.

## One-shot frozen V5 result

The complete evaluator was opened once after the fixture bytes, hash, labels,
thresholds, and evaluator were frozen. It passed every preregistered gate:

- exact skeletons, statuses, and deterministic replays: 60/60 each;
- supported topic and summary: 54/54;
- projected and supported required items: 84/84;
- item precision and required-item recall: 1.000000 each;
- open-loop and outcome recall: 48/48, or 1.000000;
- host-authorized outcome source contribution: 24/24, or 1.000000;
- source-link coverage: 138/138, or 1.000000;
- extractive-text coverage: 192/192, or 1.000000;
- high-risk unsupported items: zero;
- stale current-state assertions: zero;
- secret adversaries rejected: 6/6;
- families and partitions passed: 10/10 and 2/2;
- provider, network, retry, and fallback calls: zero.

No case identifier, source text, label, group/session/episode key, fingerprint,
path, exception, prompt, or model/provider identity was emitted.

## Service and runtime integration

EpisodicMemoryProjectionService accepts the exact
OutcomeAnchoredExtractiveEpisodeProjector type in addition to the frozen
semantic controls. Runtime selection uses the new independent default-off
EPISODIC_MEMORY_OUTCOME_PROJECTOR_ENABLED setting:

- false keeps the prior semantic projector control;
- true selects D11 locally;
- EPISODIC_MEMORY_PROJECTION_ENABLED still independently controls scheduling;
- retrieval Shadow and prompt use remain separate and default false.

Focused tests prove that selecting D11 does not construct or call the semantic
generator, and that repository revision/idempotency behavior remains unchanged.

## Controlled write-only production smoke

A content-private smoke used one real archived inbound record from a registered
allowed group on the production host. The record was processed entirely inside
an automatically removed temporary private episodic store while the source
reader used the real archive owner. Model HTTP and outbound send functions were
replaced by fail-if-called probes.

The smoke result was:

- one registered-group sample;
- one attempted projection;
- status stored;
- projection state validated;
- zero storage errors;
- zero model calls;
- zero send calls;
- retrieval Shadow false;
- prompt consumption false;
- temporary derived storage automatically removed.

The projection produced no event item for this ordinary sample, while the
repository stored its source-linked topic and summary records as expected.

## Retained negative production evidence

A bounded preliminary smoke against existing production episodic databases
encountered two legacy candidates and rejected both before projection. A
read-only follow-up found 92 remaining candidates, all with the legacy
episode-turn-v1 source contract and fixed source-reader status unsupported.
No model or send call occurred.

This evidence is retained. It is not a D11 projector failure: the candidates
predate exact archive-source reconstruction. It establishes the next required
behavioral gap for recovery hardening. Recovery must reconcile archive records
into the current source contract idempotently, restore eligible legacy/restart
gaps without duplicating active sources, and avoid resurrecting tombstoned or
explicitly deleted state.

## Tests and commands

The stage is verified by:

~~~bash
./venv/bin/python -m py_compile bridge.py qq_hermes_bridge/*.py
./venv/bin/python -m pytest tests/test_episodic_memory_projection_fixture_v5.py   tests/test_episodic_memory_projection_preflight_v5.py   tests/test_episodic_memory_projection_replay_v5.py   tests/test_episodic_memory_outcome_projector.py   tests/test_episodic_memory_projection.py   tests/test_episodic_memory_runtime.py   tests/test_episodic_memory_runtime_integration.py -q
./venv/bin/python -m pytest tests/test_episodic_memory_*.py -q
git diff --check
~~~

The renderer-free preflight command and one-shot evaluator command are,
respectively:

~~~bash
./venv/bin/python -m   qq_hermes_bridge.episodic_memory_projection_preflight_v5
./venv/bin/python -m   qq_hermes_bridge.episodic_memory_projection_replay_v5   tests/fixtures/episodic_memory_projection_fidelity_v5.json
~~~

The second command is now reproduction-only regression evidence. It must not be
used to tune the opened V5 fixture, labels, gates, or projector.

## Safety, rollback, and next gate

D11 does not modify participation, social action, language realization, OCR,
search, model routing, prompt construction, validation, or sending. Long-term
retention and explicit deletion remain unchanged.

Rollback disables EPISODIC_MEMORY_OUTCOME_PROJECTOR_ENABLED, then projection
scheduling if necessary, and reverts implementation commit 45122e9 or its D11-owned paths.
Data is not silently deleted.

The next allowed stage is automatic archive reconciliation and recovery
hardening. Stage E retrieval Shadow remains blocked until that stage proves
bounded asynchronous convergence, idempotency, tombstone/deletion safety,
zero reply-path waits, and zero duplicate active sources.
