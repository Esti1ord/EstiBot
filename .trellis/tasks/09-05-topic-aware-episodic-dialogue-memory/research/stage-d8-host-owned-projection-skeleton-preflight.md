# Stage D8 Host-Owned Projection Skeleton Preflight

## Status

Implementation and pre-output mechanical verification complete. The sealed V3
challenge is eligible for one controlled provider experiment. No provider output
was opened while this record was written.

Runtime projection, retrieval, and prompt consumption remain default off. The
production runtime still constructs `SemanticEpisodeProjector` with the frozen
V1 default; the new host-owned projector is not selected by runtime configuration
or used by any reply path.

## Implemented variable

D8 changes only structural projection authority. New deterministic host code
builds an immutable skeleton before a provider call and owns:

- top-level ordered provenance;
- item-slot existence and exact sequential references;
- item kinds and ordered source aliases;
- alias-to-turn-key materialization;
- exact response schema, bounds, secret rejection, and proposal construction.

The provider can emit bounded text or explicitly abstain for topic, summary, and
one record per preauthorized slot. Unknown, missing, extra, reordered, or altered
slot records fail closed. Provider JSON has no accepted `kind` or `sources` path.
An internally valid but noncanonical skeleton is rejected unless it exactly
equals a fresh deterministic rebuild from the same source snapshot.

The existing projection service now accepts either the frozen V1/V2 projector or
the exact host-skeleton projector type. A host topic/summary abstention becomes a
terminal rejected revision with zero item text; it is not retried and is not
misclassified as a transport failure. Existing V1/V2 behavior is unchanged.

## Files

Added:

- `qq_hermes_bridge/episodic_memory_host_projector.py`;
- `qq_hermes_bridge/episodic_memory_projection_fixture_v3.py`;
- `qq_hermes_bridge/episodic_memory_projection_replay_v3.py`;
- `tests/fixtures/episodic_memory_projection_fidelity_v3.json`;
- `tests/test_episodic_memory_host_projector.py`;
- `tests/test_episodic_memory_projection_fixture_v3.py`;
- `tests/test_episodic_memory_projection_replay_v3.py`.

Updated:

- `qq_hermes_bridge/episodic_memory_projection_service.py`;
- `tests/test_episodic_memory_projection.py`;
- the current Trellis implement/check context lists.

## Frozen identities

- Dataset: `episodic-projection-fidelity-v3`.
- Projector: `episodic-projector-v3-host-skeleton`.
- Skeleton: `episode-projection-skeleton-v1`.
- Output: `episode-projection-host-v1`.
- Fixture SHA-256:
  `d1a3ef1f357a50a3a66a1ac49c9324f88e72e3c8d9400db35d742377fa416d59`.
- Instruction length: 606 Unicode characters.
- Instruction SHA-256:
  `74e23dec09b31c8119ef29d422b36f7255e628fe9db11948ef000f85ceba3252`.
- Ordered sixty-case prompt-set SHA-256:
  `917be0f3986f89509791b613d33fd6ec17bfcff62f6867865aaffe2fc29eaadb`.

The challenge contains sixty invented cases, ten families with six cases each,
thirty development and thirty confirmation cases, fifty-four semantic cases,
six parser adversaries, and twenty-four high-risk cases. Identifiers, source
fingerprints, entities, locations, schedules, and wording are disjoint from V1
and V2.

## Mechanical result

The sealed mechanical oracle produced:

- exact skeletons: 60/60;
- exact statuses: 60/60;
- supported topic and summary: 54/54;
- projected and supported items: 84/84;
- required items matched: 84/84;
- open-loop/outcome items matched: 48/48;
- source-link coverage: 1.000000;
- high-risk unsupported items: zero;
- parser adversaries rejected: 6/6;
- deterministic replay: 60/60;
- family gates: 10/10;
- partition gates: 2/2;
- overall mechanical gate: passed.

Hostile tests reject duplicate keys, wrapper text, wrong/missing/extra/reordered
refs, injected kinds or sources, invalid actions, non-null abstention, empty emit,
secrets, stale summaries, response drift, forged DTOs, and valid-looking but
noncanonical skeletons. Item abstention is measured as recall loss. Topic or
summary abstention stores no proposal.

## Verification

Commands completed successfully:

- Python compilation for the D8 owners and the existing episodic/runtime modules;
- 38 focused Stage D/D8 projection tests;
- 161 complete `tests/test_episodic_memory*.py` Stage A-D regressions;
- Trellis context validation with 23 implementation and 20 check entries;
- `git diff --check`;
- fixture disjointness, import-boundary, aggregate-output, and invented-secret
  sentinel checks.

No linter or type-checker executable/configuration was present beyond Python
compilation and pytest.

## Privacy and behavior boundaries

The fixture and tests contain invented text only. The evaluator emits aggregate
counts, ratios, fixed versions, and public fixture/prompt hashes. Private provider
outputs, if opened later, must remain in one permission-restricted temporary
receipt outside Git. Research records may contain aggregates only.

No production archive or group database was read or written. No runtime feature
switch, prompt context, route, participation decision, reply generation,
validation, or sending behavior changed. `report.txt` and unrelated dirty files
were not read, edited, staged, or included.

## Authorized next gate

One complete provider run may now execute over all fifty-four semantic cases.
Each case receives exactly one primary HTTP request with a fifteen-second timeout,
a 12,000-character response cap, no retry, and no fallback. The six parser
adversaries use their frozen local output and make zero calls. The complete result
must be recorded in a new standalone research document whether it passes or
fails. No fixture, prompt, lexical detector, semantic alternative, threshold, or
opened confirmation data may be changed afterward to repair the result.
