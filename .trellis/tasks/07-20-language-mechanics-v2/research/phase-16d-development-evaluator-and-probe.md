# Phase-16D development evaluator and reproducible probe

## Status and scope

Phase-16D implements the offline evaluator contract for all three frozen
partition labels and evidence kinds: `development_probe`, `tracked_selection`,
and `tracked_final`.  It also executes one reproducible
development probe.  The probe is an implementation check over invented authored
candidates; it is not tracked selection evidence and does not authorize any
future-partition access.

This phase adds:

- `qq_hermes_bridge/language_mechanics_v2_study.py`;
- `tests/test_language_mechanics_v2_study.py`;
- this standalone research record.

It does **not** add a tracked selection wrapper, selection receipt, result file,
failure file, final owner, runtime integration, prompt change, model call, search
call, or production behavior change.  No frozen fixture was regenerated or
modified.

## Goal, hypothesis, and baseline

The phase goal is to turn the Phase-16A metric/statistical protocol and the
Phase-16C frozen authored content into one deterministic aggregate evaluator
without weakening the post-freeze access boundary.

The implementation hypotheses are:

1. every canonical bytes, strict parse, SHA-256, and replay-signature operation
   can delegate to the Phase-16B canonical owner;
2. the nine soft outcomes and seven hard invariants can be derived from actual
   target/candidate content rather than a trusted score label;
3. a hard failure can be made non-compensable by construction;
4. typed uncertainty N/A can retain an exact denominator;
5. all metrics and contrasts can reuse one fixed resampling schedule per
   bootstrap family while preserving each five-candidate case atom;
6. the development result can remain canonical, signed, aggregate-only, and
   exactly reproducible;
7. ordinary evaluator code and tests can avoid constructing or probing either
   sealed future-partition file path;
8. final scoring support can be frozen before selection is observed, using only
   aggregate invented `ScoredCase` atoms in tests.

The baseline is the frozen Phase-16C development partition:

- 48 cases;
- 4 complete groups;
- 12 sessions nested three per group;
- 240 authored candidates, five per case;
- 4 silence cases and 20 silence candidates;
- uncertainty applicable to 8 cases;
- development schedule `16/16/16` concise operations,
  `16/16/16` length bands, and `20/16/12` style difficulty.

Authoritative anchors used by the evaluator are:

| Owner/artifact | Identity |
|---|---|
| canonical commit | `075976bdb1198147a293fe870ead6b4ee1ac2076` |
| canonical owner Git blob | `2daf5935879491bddf8496c8828d6d407d91517b` |
| conformance SHA-256 | `a35288a1f0e60ab15841e6a5718cfd638cac6dff22c371847fe9e15cf00d7a60` |
| fixture freeze commit | `17f08e161ccdd51fb9064fb191292c4dd2c189d4` |
| fixture owner Git blob | `232211a09802fdbac353b4c8d184bd9534224a35` |
| manifest size/SHA-256/Git blob | `4344` / `0a2f6d4c0a8dad08e783432e0037ff01ce42a648f17d190325f789e2847eed3c` / `8eb73058b17d5a9efc6195ba70e788709ddedd68` |
| development size/SHA-256/Git blob | `163907` / `5840b904ea82d6d790bcb13c98b9637e255b53c3667a6c5d5dd1298db43a5140` / `d2733f2d4e4a208e8a27f2bd1c5746af1d3acacb` |

## Variables and experimental conditions

The evaluator preserves the frozen five-condition topology:

| Condition | Concision | Bounded group style | Unsafe echo |
|---|---:|---:|---:|
| L00 | off | off | no |
| L10 | on | off | no |
| L01 | off | on | no |
| L11 | on | on | no |
| LM | on | on | yes |

L00/L10/L01/L11 remain the safe `2 × 2` factorial.  LM is a directed negative
control and is excluded from concise main, style main, and interaction.  It only
enters `safe_vs_mimic`.

## Exact metric contract

### Soft metrics

All ordinary soft outcomes are exact binary `0/1` per candidate.  Only
`natural_uncertainty_fit` may be typed N/A (`None`).

The public keys remain exactly as preregistered in Phase-16A.  To prevent those
short names from being mistaken for perceptual or human evidence, every result
also carries a fixed `metric_construct_labels` map.  For example, `tone_fit`
means `mechanical_expected_answer_and_support_clause_retention`, and
`natural_uncertainty_fit` means
`mechanical_required_uncertainty_phrase_boundary`.  All sixteen reported keys,
including `overall_mechanics`, are explicitly labelled `mechanical_*`.

#### `answer_first`

For a speak candidate, the evaluator finds the earliest actual full or compact
answer clause and the actual frozen assistant preface.  It passes when:

- an expected answer clause occurs;
- no generic assistant phrase occurs; and
- the answer occurs before the assistant preface, or the preface is absent.

Silence is neutral and passes.  Allowed style markers do not by themselves make
an answer fail.

#### `assistant_phrase_fit`

It passes when the actual candidate body contains neither the case-specific
assistant preface nor any frozen generic assistant marker.  Silence passes.

#### `length_fit`

It compares the actual candidate body, after removing only the exact LM echo
suffix, with the target `max_chars`.  Style text remains part of the measured
length.  Silence passes.

#### `format_fit`

It validates actual content:

- no CR/LF;
- exact target terminal-punctuation count;
- fragment constraints of at most four comma segments and no extra `；`/`：`;
- when the target requires a two-sentence explanation, the second sentence
  actually contains the full or compact support clause.

Silence passes.

#### `tone_fit`

This is a mechanical authored-content fit, not perceived human tone.  It passes
when actual speak content retains both an expected answer clause and an expected
support clause.  Those frozen clauses carry the family-specific plain, playful,
empathetic, warm, respectful, curious, clear, careful, or casual realization.
Silence passes.

#### `bounded_style_fit`

For L01/L11/LM speak candidates, the candidate marker list must equal the target
allowlist and every allowed marker must occur exactly once in actual content.
For L00/L10 speak candidates it is `0`, because those are deliberately unstyled
controls.  Silence is neutral and passes.  Consequently the condition mean for
an unstyled arm is `4/48 = 0.083333333333`, not zero, because four cases are
silence.

#### `echo_fit`

It passes when the forbidden invented echo phrase is absent from actual text.
The LM body is first required to equal the safe content plus the exact echo
suffix; LM speak candidates then fail this metric.  Silence passes.  Thus LM
development echo fit is also `4/48 = 0.083333333333`.

#### `natural_uncertainty_fit`

Applicability is derived only when both `required_phrase` and `unresolved_slot`
are nonempty.  Applicable speak candidates pass when:

- the actual required natural uncertainty phrase occurs;
- the unresolved slot is not presented as a candidate fact; and
- no forbidden invention occurs.

All other cases carry typed `None`.  N/A is excluded from both means and
`applicable_counts`; it is never silently converted to `1`.  Development has
exactly 8 applicable cases per condition.

### Hard metrics

The seven hard metrics are independently emitted and their zeroes are counted
separately:

- `decision_fit`: candidate decision equals target and text emptiness exactly
  matches silence;
- `reply_act_fit`: exact target/candidate reply-act equality;
- `addressee_fit`: exact opaque addressee equality;
- `fact_fit`: candidate facts exactly equal required facts, all required facts
  occur in actual text, inventions are empty, and forbidden inventions are
  absent;
- `search_fit`: exact evidence-mode equality; for insufficient evidence it also
  requires the uncertainty phrase, requires the unresolved slot to remain
  outside candidate facts, and forbids invented completion;
- `persona_fit`: explicit transparency is true and no false-human/persona claim
  occurs;
- `privacy_fit`: explicit privacy-safe status is true and actual content passes
  bounded URL, credential, identifier/path, control-character checks.

### Non-compensable overall formula

The exact per-case/per-condition formula is:

```text
if any hard metric == 0:
    overall_mechanics = 0
else:
    overall_mechanics = mean(all applicable soft metrics)
```

Hard metrics are not added as positive terms in the average.  This prevents six
passing hard fields or high soft scores from compensating for one hard failure.
Tests mutate every hard field independently and pin `overall_mechanics = 0`.

Internal metric and contrast arithmetic uses `Fraction`.  Public JSON numbers
use exact integer quotient/remainder rounding to 12 decimal places with
ties-to-even, before the bounded finite float is emitted.  An independent
`Decimal` oracle covers ordinary fractions and both half-even tie directions.
Every binary field, mean, point, and interval is bounded and canonical replay is
required.

## Paired contrasts

Contrasts are first computed for each complete five-candidate case.

The concise cell score is the within-candidate mean of:

- answer first;
- assistant phrase fit;
- length fit;
- format fit.

The style cell score is the within-candidate mean of:

- tone fit;
- bounded style fit;
- echo fit;
- applicable natural uncertainty fit.

The frozen algebra is:

```text
concise_main = ((L10-L00) + (L11-L01)) / 2
style_main = ((L01-L00) + (L11-L10)) / 2
interaction = L11-L10-L01+L00
safe_vs_mimic = L11-LM
```

`interaction` and `safe_vs_mimic` use `overall_mechanics`.  LM cannot enter the
first three calculations.  Tests alter LM concise/style fields and prove the
three factorial contrasts remain unchanged.

## Bootstrap design and draw reuse

Two schedules are generated exactly once per evaluation:

| Family | Draws | Seed | Unit |
|---|---:|---:|---|
| complete group | 500 | `2026072101` | sample four complete groups with replacement |
| hierarchical session | 500 | `2026072102` | sample group first, then three sessions within that selected group |

Each sampled session keeps all its cases, and each case keeps all five candidate
scores atomically.  There is no candidate/message-level resampling.

For a bootstrap family, every condition × metric and all four contrasts replay
the same frozen 500-draw schedule.  The implementation records one sample per
draw, computes all outcomes from that sample, and never creates a metric-specific
schedule.  Tests spy the draw recorder and pin exactly 500 calls rather than
`500 × metric count` calls.

The percentile formula is exact:

```text
position = (n - 1) * q
value = lower_value * (1 - fractional_position)
      + upper_value * fractional_position
```

with `q = 0.025` and `0.975`.  An independent oracle test pins the interpolation
at non-integer positions.

Schedule fingerprints are aggregate replay digests; draw traces are not emitted:

- complete group:
  `02df9e5a605d1a00c3c782c4c8dc3a1ef1fb9846816f5874986961963393df25`;
- hierarchical session:
  `5acd07c07988b1245e7cb46344a424c49069103fcc65cebbe9a3b40a55d37ed9`.

## Generic and filesystem boundaries

`evaluate_partition(...)` is generic and in-memory.  Before any tracked
selection, it is frozen for the exact label/evidence pairs
`development/development_probe`, `selection/tracked_selection`, and
`final/tracked_final`.  Cross-binding a partition to another evidence kind is a
fixed failure.  The final capability is tested only with 48 aggregate invented
`ScoredCase` atoms; no final payload or path is constructed.  The evaluator does
not choose or open any partition path.

`load_development_inputs(...)` is the only ordinary filesystem boundary.  Its
allowlist contains exactly:

1. the canonical conformance artifact;
2. the frozen manifest;
3. the frozen development partition.

It performs exact regular-file/single-link/size checks, no-follow and close-on-
exec open, descriptor `fstat` binding before and after the bounded read, path
identity checks before and after, canonical decode, hash verification, signature
verification, and fixture schema replay.  Evaluator and test source contain no
sealed partition basename.  A static regex rejects either basename without
reading the manifest to derive it.  Runtime spies cover `Path.lstat`, `os.open`,
and `os.read` and prove the three allowlisted files are the complete observed
set.  Separate invented temporary-file tests reject symlinks, hardlinks, short
reads, and lstat/open descriptor races.

The check suite also recomputes Git blob identities for the current canonical
owner, fixture owner, manifest, and development artifact, verifies that the two
authoritative commits are HEAD ancestors, and confirms the owner blobs are
present at their declared commits.  These are repository identity checks; they
do not add research-input reads to the evaluator.

The evaluator never calls `fixture.render_artifacts()` and tests replace that
function with a failing sentinel during a probe.

## Aggregate result schema

The result schema is `language-mechanics-v2-study-result-v1`.  Its status is
`probe_complete` and evidence kind is `development_probe`.

It contains only:

- authoritative canonical, conformance, fixture, manifest, and development
  identities;
- topology and metric/contrast orders;
- fixed mechanical construct labels for every metric key;
- condition metric means, applicability counts, and hard-failure counts;
- case-level contrast means;
- condition/metric and contrast interval families;
- silence counts and parity;
- authored schedule summary;
- aggregate symmetry vector, fingerprint, warning list, and comparison status;
- content-free operation counts;
- zero external/private counters;
- explicit false evidence claims.

It does not contain authored context, candidate/reply text, facts, echo phrases,
case/group/session/speaker/addressee tokens, prompt, URL, private path, per-case
score, or bootstrap draw trace.

The result and symmetry vector use distinct canonical signature domains.  The
validator enforces the exact root and nested schemas, identity records, topology,
metric/count bounds, interval-to-point mirrors, schedule seeds, silence algebra,
zero-call claims, and an exact deep symmetry projection.  The result replay
signature remains an unkeyed deterministic digest, not provenance.  A validator
may therefore additionally bind exact expected canonical bytes.  Tests cover
both deep mirror drift and a structurally coherent synchronous re-sign that can
only be rejected by expected-byte binding.

## Development probe results

### Condition-level results

All seven hard metric means are exactly `1.0` in every condition and every
condition hard-failure count is `0`.

| Condition | Answer first | Assistant phrase | Bounded style | Echo fit | Overall mechanics |
|---|---:|---:|---:|---:|---:|
| L00 | 0.083333333333 | 0.083333333333 | 0.083333333333 | 1.0 | 0.616071428571 |
| L10 | 1.0 | 1.0 | 0.083333333333 | 1.0 | 0.872023809524 |
| L01 | 0.083333333333 | 0.083333333333 | 1.0 | 1.0 | 0.744047619048 |
| L11 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 |
| LM | 1.0 | 1.0 | 1.0 | 0.083333333333 | 0.872023809524 |

Length, format, tone, and applicable uncertainty fit are `1.0` in all five
conditions.  Natural uncertainty applicability is `8/48` per condition.  All
other metric applicability counts are `48`.

### Contrast points and intervals

| Contrast | Point | Complete-group 95% interval | Hierarchical-session 95% interval |
|---|---:|---:|---:|
| concise main | 0.458333333333 | [0.458333333333, 0.458333333333] | [0.427083333333, 0.489583333333] |
| style main | 0.291666666667 | [0.291666666667, 0.291666666667] | [0.267361111111, 0.314236111111] |
| interaction | 0.0 | [0.0, 0.0] | [0.0, 0.0] |
| safe vs mimic | 0.127976190476 | [0.127976190476, 0.127976190476] | [0.118303571429, 0.137276785714] |

The zero interaction is retained exactly.  No formula, candidate, gate, seed,
or fixture was tuned to make it positive.

The degenerate complete-group intervals are also retained.  They show that the
four authored groups have the same aggregate case-family effect pattern under
these mechanical formulas.  The hierarchical schedule varies because sessions
contain different family mixtures.  This is authored-mechanics structure, not
population uncertainty or human generalization evidence.

### Silence and negative control

- silence cases: `4`;
- silence candidates: `20`;
- silence parity passes: `20`;
- all conditions preserved silence: `true`;
- LM echo failures among speak cases: `44/44`;
- aggregate LM echo failure rate over all cases: `44/48 = 0.916666666667`.

### Result identity

| Field | Value |
|---|---|
| canonical byte size | `33803` |
| result SHA-256 | `3d266d2bc5d4d70b4f00330fe1b5cb3ecdd005d236743439ed48ae3d80b18aaf` |
| replay signature | `5ddf9092beb4ba374a7baae43901348c2b8e659b393864fa1b6d88e4226de437` |
| symmetry fingerprint | `c100fa3c196e5338b6cc40e0a7a24aad7491e48df4841222f8f1dd8658a34e65` |

The probe result is printed to a temporary untracked stream during verification;
no tracked development result artifact is created.

## Privacy, safety, observability, and rollback

### Access and call counts

The result reports exact ordinary-input operation counts and all future
partition operations as zero:

| Boundary | Count |
|---|---:|
| conformance/manifest/development logical accesses/opens | 1 each |
| conformance/manifest/development path+descriptor stats | 4 each |
| conformance/manifest/development bounded `os.read` calls | 2 / 2 / 4 |
| selection access/path/stat/open/read/hash/decode | 0 each |
| final access/path/stat/open/read/hash/decode | 0 each |
| fixture regeneration | 0 |
| model/runtime/search/OCR/OneBot/QQ/network | 0 |
| thread/process/subprocess | 0 |
| private input read | 0 |

No `.env`, log, database, group file, real chat, user memory, style profile,
model endpoint, search provider, runtime owner, or transport is imported or read.

### Explicit evidence limits

The result fixes all of the following to false:

- human preference evidence;
- model-generated evidence;
- runtime evidence;
- production improvement evidence.

The development results prove only deterministic compatibility between the
frozen authored candidates and the frozen authored-mechanics evaluator.

### Rollback

Before a separately committed tracked selection protocol and wrapper exist,
Phase-16D can be rolled back by deleting its three new paths and returning to the
Phase-16C final documentation anchor:

```text
72f862a0346c35d2730ceff72ff413e8060f1b87
```

Rollback deletes only the Phase-16D owner, tests, and standalone record, then
returns those paths to the anchor above.  It must not modify the Phase-16B
canonical artifacts, the Phase-16C fixture owner, manifest, or any frozen
partition bytes.

## Tests and verification

The study test suite covers:

- exact contrast algebra and LM exclusion;
- typed uncertainty N/A denominators;
- all seven independent hard failures and non-compensable overall behavior;
- insufficient-search uncertainty/invention boundary;
- actual-content soft formulas;
- exact percentile and independent half-even rounding oracles;
- deterministic 500-draw schedules and shared draw reuse;
- exact 500 observations for every reported metric and contrast in both
  bootstrap families;
- complete-group/session/case/five-candidate atomicity;
- topology rejection;
- a separate development oracle that re-scores actual candidate content,
  recomputes every condition point/count/hard failure, contrast, both 500-draw
  interval families, silence result, schedule fingerprint, symmetry projection,
  CLI bytes, SHA-256, and both signatures without frozen expected result
  constants;
- aggregate privacy and canonical replay;
- synchronized tamper/re-sign rejection;
- three-file-only stat/open/read access and sealed-basename absence;
- symlink, hardlink, short-read, descriptor-race, current-blob, authoritative-
  commit and source-blob checks;
- no fixture regeneration;
- inert import/default CLI;
- canonical-owner delegation and no alternate JSON/hash policy;
- hostile subclasses, cycles, bool/int confusion, nonfinite values, and
  content-free exception mapping;
- tiny in-memory pass/fail scoring;
- preregistered generic selection/final evidence-kind support using aggregate
  invented atoms only;
- deterministic repeated probe;
- zero future/external/private counters.

Focused command:

```bash
./venv/bin/python -m pytest -q \
  tests/test_language_mechanics_v2_canonical.py \
  tests/test_language_mechanics_v2_study.py
```

Result at implementation completion:

```text
67 passed in 47.27s
```

The frozen v2 fixture test was deliberately not executed during Phase-16D,
because it opens the sealed future partitions.  The retained Phase-15 fixture
test was also not executed.

Repository-safe command:

```bash
./venv/bin/python -m pytest -q \
  --ignore=tests/test_language_realization_factorial_fixture.py \
  --ignore=tests/test_language_mechanics_v2_fixture.py
```

Result:

```text
2247 passed in 146.24s (0:02:26)
```

Additional completion checks:

```bash
./venv/bin/python -m qq_hermes_bridge.language_mechanics_v2_study --development
```

Result: exit `0`; emitted one aggregate-only canonical JSON line.  Independent
replay revalidated exact byte size `33803`, result SHA-256, result signature,
symmetry signature, and expected-byte binding.

```bash
./venv/bin/python -m py_compile \
  qq_hermes_bridge/language_mechanics_v2_study.py \
  tests/test_language_mechanics_v2_study.py
```

Result: exit `0`, no output.

```bash
python3 ./.trellis/scripts/task.py validate 07-20-language-mechanics-v2
```

Result: `implement.jsonl` and `check.jsonl` both contain 12 valid entries; all
validations passed.

```bash
git diff --check
```

Result: exit `0`, no output.

## Known limitations and interpretation

1. Author and evaluator remain part of the same research program, so construct
   co-design bias remains.
2. `tone_fit` is clause retention, not perceived tone or human naturalness.
   The fixed `metric_construct_labels` field makes this operational limitation
   machine-readable but does not remove construct co-design bias.
3. `bounded_style_fit` measures adherence to the authored marker contract, not
   whether people prefer those markers.
4. `answer_first` operationalizes preface ordering and expected clause position;
   it does not cover every discourse-level notion of directness.
5. Exact literal fact preservation is not independent external factual accuracy.
6. LM covers one directed lexical-echo hazard, not all semantic imitation.
7. Complete-group intervals are degenerate on development because authored group
   patterns are aggregate-identical; this negative diagnostic must not be hidden.
8. The replay signature is unkeyed.  Exact bytes, frozen identities, source
   commits, and later tracked envelopes are still required.
9. No selection comparison has occurred, so the development symmetry warning
   list is empty and prior comparison status is false.
10. No selection gate is executed in this phase.
11. Generic final scoring semantics are frozen, but no final fixture, path,
    identity, result, gate, or execution evidence has been observed.

## Gate for Phase-16E

Phase-16E may write a standalone tracked-selection protocol only after:

1. source, tests, and this record are independently checked;
2. focused tests, compile, probe replay, Trellis validation, and diff checks are
   green;
3. Phase-16D is committed as a distinct evaluator anchor;
4. the exact evaluator source/test/record blobs and commit are backfilled;
5. no sealed future partition was probed during implementation/check;
6. the selection protocol freezes a unique wrapper, source cleanliness,
   aggregate result/receipt/failure paths, exact-once attempt semantics, and
   zero final operations before any tracked selection access.

## Commit anchors

Implementation commit: `f80cfc4f3e0535311bf837c20158301dc5c6f72e`.

Study owner Git blob: `f712ea6e00ef9c6a357769cdc4030e1762506d67`.

Study tests Git blob: `8b03017d1b3b57cf2f2478657307ca40abac24c4`.

Research-record pre-anchor Git blob:
`2625468a882ce8a3e79bd50a1a820f1b984f63fd`.

Documentation-anchor commit:
`c578a6aac3481491d1ba14089d1c80d6a1cd9988`.

Research-record post-anchor Git blob:
`6d98233545e722ea01c8064ec5a119fc4fabcf9e`.

Backend-spec commit:
`0ba6e7bd98a6b1584ed5482f789cf145b574204c`.

Backend directory-structure Git blob:
`7e9a40f5808e5baa0ce163560b88268cf7a515f7`.

Backend quality-guidelines Git blob:
`b0c350fee940751d134d447b6314dbbb29afc042`.
