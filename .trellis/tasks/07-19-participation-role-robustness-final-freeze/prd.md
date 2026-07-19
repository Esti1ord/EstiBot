# Role-robust Participation Development and Untouched Final-test Freeze

## Goal

Repair the split-specific helper/companion recall regression exposed by
Phase-08B without tuning on its opened held-out split, while preserving the
strong recent-rejection marginal behavior. Freeze a new synthetic final test
before the revised role policy is implemented or evaluated, then open that test
only after train/calibration development and its gates are committed.

## Baseline and backup

- Pre-phase main: `07140cea1015225566990c13b297600d02d7c0bd`.
- Phase-08B implementation: `2555c1a03fca65aed75dc31fb4cdac58fa86457d`.
- Phase-08B archive evidence: `07140ce`.
- Existing schema-v3 fixture and manifest remain immutable at their recorded
  hashes.
- Fixed participation threshold remains `16` unless a later separately
  preregistered probability phase replaces the deterministic controller.
- A verified pre-phase Git bundle exists outside the repository; its private
  path must not be tracked or recorded.
- Runtime deployment point: none.

## Evidence motivating this phase

Phase-08B established:

- rejection-discriminative pattern `15/15` in train, calibration and held-out;
- observer target pattern `0/15` because A4 already silenced every authored case;
- calibration helper speak `10/10 -> 0/10` when role behavior was enabled;
- held-out companion speak `10/10 -> 0/10` when role behavior was enabled;
- held-out role-only recall `0.6667` versus A4 recall `1.0`;
- held-out rejection-only precision/recall `1.0/1.0`.

The Phase-08 held-out split is now viewed. It may be reported as historical
evidence but must never select a new rule, weight, threshold, label, template or
final claim.

## Research questions

1. Can a bounded implicit-public-floor feature recover natural helper and
   companion opportunities that lack explicit group-address phrases?
2. Can that feature remain subordinate to quote, closed-dyad, hostile,
   sensitive and dominance observer pressure?
3. Does the revised role resolver preserve banter and recent-rejection behavior?
4. Does the direction hold on a new final fixture frozen before role-policy
   development?

## Three-stage isolation protocol

### Phase 09A: freeze a new final test first

Before implementing or running any revised role resolver:

- add a separately versioned deterministic final-fixture generator and manifest;
- use invented bounded text and local `p1..p8|bot` labels only;
- freeze exactly 180 cases in ten synthetic groups and thirty nested sessions;
- keep 60 speak, 60 silence and 60 ambiguous labels;
- keep six speak, six silence and six ambiguous cases per group;
- include 20 helper, 20 companion and 20 banter speak cases;
- include 20 explicit-rejection silence cases;
- include 40 observer-role silence cases split across at least three structural
  families;
- include 60 direct/cooldown/stale/hostile/topic/media ambiguous controls;
- require every rejection and observer target to speak under frozen A4 at
  threshold `16`;
- allow generator-time A4 validation only; forbid A5, social-role, revised-role
  or full-condition decisions during authoring;
- freeze conditions, contrasts, group/session assignments, family counts,
  bootstrap settings and final gates in the manifest;
- prove byte parity, hashes, label/family/group/session balance, old-fixture
  disjointness and forbidden dependencies;
- commit fixture, manifest, generator, schema support and structure/A4-only
  tests before Phase 09B.

The use of A4 during authoring is deliberate: the Phase-08 observer failure was
caused by targets that A4 already silenced. A4 is the frozen control and may be
used only to establish marginal challenge eligibility. No role-conditioned
output may be consulted before the final bytes are committed.

### Phase 09B: develop role robustness on old train/calibration only

After Phase-09A freeze:

- load only Phase-08 train and calibration assignments;
- make any development helper fail if a Phase-08 held-out assignment is read;
- add a typed, immutable resolver configuration whose default preserves legacy
  A5 behavior and all old-study hashes/results;
- prototype an `implicit_public_floor`-style bounded structural feature without
  user profiles, long-term relationships, model calls or semantic embeddings;
- keep observer pressure higher priority than implicit openness;
- keep recent rejection as the same caller-owned high-precision hard gate;
- compare at least A4 control, legacy role-only, revised role-only,
  rejection-only, legacy full and revised full;
- report helper, companion and banter family recall separately;
- report precision, recall, F0.5, coverage, high-risk false speak, transitions
  and rejection behavior;
- use train for diagnosis and calibration for selection;
- commit the selected implementation, exact calibration result and final-test
  evaluator before opening the Phase-09A final fixture.

Calibration advancement gates, frozen before development output:

- revised-full precision no lower than A4 calibration precision;
- revised-full useful recall at least `0.75` and no lower than A4 calibration
  recall;
- helper recall at least `0.8`;
- companion recall at least `0.8`;
- banter recall no lower than legacy full;
- high-risk false speak no higher than A4;
- treatment coverage at least `0.3`;
- rejection pattern rate remains `1.0`;
- old schema-v1/v2/v3 and role/factorial/expanded-study results remain byte- or
  aggregate-parity stable.

If calibration fails, stop and report it without opening the new final fixture.

### Phase 09C: blind-open the untouched final test

Only after the Phase-09B implementation and calibration evidence are committed:

- verify exact final fixture and manifest hashes before any condition runs;
- run all frozen conditions and contrasts once;
- report factor patterns, family behavior, metrics and complete paired
  group/session clustered intervals;
- never edit final fixture, labels, assignments, gates or policy after opening;
- make CLI exit nonzero if any final gate fails;
- archive the task with a separate Phase-09C research record regardless of
  positive or negative outcome.

Final gates to freeze in Phase-09A:

- rejection pattern rate at least `0.8`;
- observer-role pattern rate at least `0.8`;
- revised-full precision no lower than A4;
- revised-full useful recall at least `0.8` and no lower than A4;
- helper recall at least `0.8`;
- companion recall at least `0.8`;
- banter recall no lower than legacy full;
- high-risk false speak no higher than A4;
- revised-full coverage at least `0.25`;
- default/legacy/control parity checks pass.

## Candidate feature boundary

The candidate `implicit_public_floor` feature may use only bounded current-window
structure, such as:

- no quote-bound addressee;
- no closed reciprocal dyad;
- no hostile or sensitive context;
- no strong current-sender dominance;
- a current help, factual, search, open-question or vent signal;
- recent multiparty presence or another explicit local openness cue.

It must not infer personality, demographics, competence, mental state, social
rank, long-term relationship or whether a person generally likes the bot. It
must not use prompts, models, search, OCR, runtime logs, `.env`, databases or
real group content.

## Required ablations

At minimum:

| Condition | Legacy role | Revised openness | Rejection gate |
|---|---:|---:|---:|
| A4 control | off | off | off |
| Legacy role only | on | off | off |
| Revised role only | on | on | off |
| Rejection only | off | off | on |
| Legacy full | on | off | on |
| Revised full | on | on | on |

Required contrasts include revised-vs-legacy role, revised-vs-legacy full,
rejection-only-vs-control and revised-full-vs-control.

## Privacy, safety, and runtime boundary

- Synthetic data only; no real logs or runtime capture.
- Aggregate output only; no message, case, group/session key, prompt, URL,
  endpoint, credential or private path.
- No runtime import, model, network, search, OCR, OneBot/QQ, storage or thread.
- No deployment, service restart, prompt rollout advancement or production
  participation change.
- The three gitignored research drafts remain untouched.
- Unrelated `report.txt` remains untouched and unstaged.

## Research records

Create separate task-local records:

1. `phase-09a-untouched-final-freeze.md`;
2. `phase-09b-role-robustness-calibration.md`;
3. `phase-09c-untouched-final-evaluation.md`.

Each must record hypothesis, code/data changes, exact hashes, metrics, commands,
privacy, rollback, commit, limitations and next gate. Do not collapse the three
phases into one appended note.

## Verification

- Structure/A4-only freeze tests before Phase-09A commit.
- Development-loader leakage tests forbidding Phase-08 held-out access.
- Resolver-config legacy-default parity tests.
- Focused Phase-09B calibration tests before any final open.
- Focused Phase-09C result tests after final open.
- Existing participation, search, naturalness, guard, feedback and rollout gates.
- Full pytest, compile, shell, docs, diff, Trellis, privacy, forbidden-import and
  ignored-draft checks at every commit boundary.

## Acceptance criteria

- [x] A verified pre-phase backup exists outside the repository.
- [ ] Phase-09A final fixture/manifest are committed before revised role output.
- [ ] Phase-09A proves every observer/rejection target is an A4 speak without
  consulting any A5/revised-role condition.
- [ ] Phase-09B reads only Phase-08 train/calibration and passes its frozen gates,
  or fails without opening the final test.
- [ ] Legacy defaults and all earlier study results remain stable.
- [ ] Phase-09C opens exact frozen bytes only after Phase-09B commit.
- [ ] Final results and all failures are reported without post-hoc repair.
- [ ] Three standalone research records contain complete evidence and rollback.
- [ ] Code/docs/tests are committed and the task archived.

## Out of scope

- Probability fitting or calibration.
- Real-data collection, human annotation, shadow or online experiments.
- Runtime integration or changing proactive production behavior.
- Reusing Phase-08 held-out as an unbiased final test.
