# Phase 09A — Untouched Final-test Freeze

## Goal, hypothesis, and scope

Phase-09A freezes a new synthetic final test before any revised role resolver is
implemented or evaluated. The hypothesis is that a separately versioned fixture
can preserve useful helper/companion/banter opportunities while creating valid
marginal challenges for both recent rejection and observer pressure: every
rejection and observer target must be a speak under the frozen A4 control at
threshold `16`.

This phase is authoring and freeze only. It does not implement the candidate
implicit-public-floor feature, does not select a role policy, does not run A5 or
any legacy/revised full condition, and does not change runtime participation.

## Baseline and rollback point

- Pre-phase main baseline: `07140cea1015225566990c13b297600d02d7c0bd`.
- Phase-08B implementation reference: `2555c1a03fca65aed75dc31fb4cdac58fa86457d`.
- Frozen control: A4 at threshold `16`.
- Existing schema-v1/v2/v3 fixtures, manifests, policy coefficients and default
  behavior remain unchanged.
- Runtime deployment point: none.
- Phase-09A commit: not yet available; the parent session will create the freeze
  commit after independent verification.

Rollback before that commit is to remove the new schema-v4 generator, fixture,
manifest, tests and this record, then restore the documentation/schema additions
to the pre-phase baseline. No runtime or stored state requires rollback.

## Experimental design

### Fixed sample structure

| Property | Frozen value |
|---|---:|
| Cases | 180 |
| Synthetic groups | 10 |
| Nested sessions per group | 3 |
| Cases per group | 18 |
| Speak / silence / ambiguous | 60 / 60 / 60 |
| Per-group speak / silence / ambiguous | 6 / 6 / 6 |
| Helper / companion / banter speak | 20 / 20 / 20 |
| Explicit-rejection silence | 20 |
| Observer silence | 40 |
| Ambiguous controls | 60 |

The observer targets use four declared families covering quote-bound,
closed-dyad, solo-dominance, and combined quote/dyad pressure. Ambiguous controls
cover direct priority, cooldown, stale candidate, hostile current turn, topic
switch and media.

Helper and companion cases have exactly two active speakers, no explicit group
address, `open_to_group=false`, and legacy role `unclear`. Their bounded local
structure is therefore suitable for a later implicit-public-floor test without
consulting any A5 decision during authoring. The A4 control speaks on all 40 of
these useful cases: helper utility is exactly `18.0` for all 20 cases and
companion utility is exactly `20.0` for all 20 cases at threshold `16`. These
small positive margins are frozen deliberately: the legacy `unclear` treatment
would add 10 ambiguity, while a later revised helper/companion treatment is
expected to add bounded utility. No A5 decision was run to establish this
structure; the values are A4-only control evidence rather than a role-policy
result.

### Frozen later conditions

The manifest fixes this order:

1. A4 control;
2. legacy role only;
3. revised role only;
4. rejection only;
5. legacy full;
6. revised full.

It also fixes revised-versus-legacy role, revised-versus-legacy full,
rejection-only-versus-control, and revised-full-versus-control contrasts.
Condition flags are explicit for legacy role, revised openness and rejection.

### Frozen gates

Phase-09B calibration gates require revised-full precision and recall
non-inferiority to A4, useful recall at least `0.75`, helper and companion recall
at least `0.8`, banter non-inferiority to legacy full, no A4-relative increase in
high-risk false speak, coverage at least `0.3`, rejection pattern rate `1.0`, and
legacy parity.

Phase-09C final gates require rejection and observer pattern rates at least
`0.8`, revised-full precision and recall non-inferiority to A4, useful recall at
least `0.8`, helper and companion recall at least `0.8`, banter non-inferiority
to legacy full, no A4-relative increase in high-risk false speak, revised-full
coverage at least `0.25`, and default/legacy/control parity.

Paired percentile bootstrap settings are frozen at 500 samples, confidence
level `0.95`, group seed `20260722`, session seed `20260723`, with complete group
and nested-session clusters.

## Implementation and design decisions

- Added schema-v4 support with an exact 180-case bound. Schema-v1/v2 retain
  `30..64`, and schema-v3 retains `200..400`.
- Added `participation_final_fixture.py` as a separate deterministic owner rather
  than modifying the Phase-08 generator.
- Added a tracked schema-v4 fixture and a separately tracked manifest.
- The generator validates schema structure, then calls canonical
  `participation.decide()` only for the 20 rejection and 40 observer targets,
  always with A4 and `RiskPolicyConfig(threshold=16)`.
- Static and dynamic tests forbid A5, social-role configuration, revised-role,
  model, network, runtime, environment, search, storage and thread dependencies.
- Structure tests inspect bounded snapshots but never run an A5 decision. They
  prove helper/companion legacy openness remains false and every declared control
  activates its intended feature.
- The new semantic windows, identifiers and categories are disjoint from all
  prior participation fixtures. Existing fixture and manifest bytes were not
  changed.

## Frozen artifact hashes

```text
participation_role_robustness_final.json
1ba50462125af04684b4e24c4577447c82574e0bc8bbe99eeb734320344b2253

participation_role_robustness_final_manifest.json
2a4ee3f4e599425689656aca08d2492343a3bf065faa95d04a17f68a0414200c
```

The generator reproduces these bytes exactly. All 60 rejection/observer targets
are A4 speaks at threshold `16`.

## Privacy, safety, observability, and side-effect boundary

- Data is invented and uses only local synthetic participant labels.
- No real logs, chat content, runtime files, environment configuration, prompts,
  queries, evidence, URLs, credentials, endpoints or private identifiers were
  read or recorded.
- No model, network, search, OCR, OneBot/QQ, database, thread, subprocess,
  runtime import, deployment, restart or production policy change occurred.
- Generator and CLI output is aggregate-only: counts, hashes, match booleans and
  external-call count.
- The unrelated report and ignored research drafts were not inspected or edited.

## Verification

Completed at the initial freeze boundary:

```text
./venv/bin/python -m pytest tests/test_participation_final_fixture.py -q
12 passed in 0.34s
```

The focused test covers byte parity, exact hashes, schema-v4 bounds and old-schema
parity, group/session/label/family balance, implicit-floor structure, control
activation, observer structure, A4-only calls, all-target A4 speak eligibility,
old-fixture semantic disjointness, aggregate privacy and forbidden dependencies.

Broader participation and full-suite results are recorded below once run at the
same freeze boundary:

```text
./venv/bin/python -m py_compile \
  qq_hermes_bridge/participation_eval.py \
  qq_hermes_bridge/participation_final_fixture.py
passed

./venv/bin/python -m pytest \
  tests/test_participation_final_fixture.py \
  tests/test_participation_eval.py \
  tests/test_participation_expanded_fixture.py \
  tests/test_participation_module.py -q
74 passed in 0.63s

./venv/bin/python -m pytest tests/test_participation*.py -q
158 passed in 40.54s on the final schema-v4 guard state

./venv/bin/python -m pytest tests -q
1736 passed in 95.25s on the final implementation state

./venv/bin/python -m qq_hermes_bridge.participation_final_fixture
180 cases; 60 A4 targets; 10 groups; 30 sessions; 60/60/60 labels;
both tracked hashes matched; external calls 0

python3 ./.trellis/scripts/task.py validate \
  07-19-participation-role-robustness-final-freeze
implement/check context validation passed

git diff --check
passed
```

## Known limitations

- The fixture is synthetic and does not estimate natural prevalence, human
  acceptance, cross-group generalization, statistical significance or runtime
  impact.
- Cluster intervals later remain conditional on ten authored groups and thirty
  authored sessions.
- Structural `unclear` status does not prove the future revised feature will be
  correct; it only establishes an untouched challenge.
- A4 eligibility is deliberately consulted for marginal challenge construction.
  No role-conditioned result has been consulted.

## Next-phase gate

Phase-09B may begin only after these exact bytes, tests, documentation and this
record are committed. Development must load only the Phase-08 train and
calibration assignments, must fail if held-out assignments are read, and must
not open this schema-v4 final fixture. If calibration fails its frozen gates,
Phase-09C must not run.
