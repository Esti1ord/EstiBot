# Phase-17D2 V3 context evaluator implementation

## Implementation outcome

Phase-17D invented-input implementation is complete at the protocol-fixed paths：

```text
owner = qq_hermes_bridge/language_mechanics_v3_context_study.py
owner pre-commit Git blob = 07b827da6884023f5faddead0687022f002fa749
test = tests/test_language_mechanics_v3_context_study.py
test pre-commit Git blob = fe5e962cc5fa83fda181674af4e763e3f6462b7d
fixed result absent = true
fixed development read by new owner = 0
selection/final operations = 0
```

This implementation follows protocol commit `9859ec6a668140d0c30c20435eb02eec5298d2aa` and anchor
`cdc111427cca92fcad44d525168e65a1ae511cf8`。It does not modify the frozen Phase-17C evaluator or its fixed result。

## Owner structure

The new owner is a source-bound extension over the frozen Phase-17C parser/scorer：

```text
frozen Phase-17C validation + non-context scores
  -> exact length-band derivation
  -> context_continuity_fit
  -> typed support_retention_fit
  -> new primary overall
  -> primary contrasts/bootstrap/LOO
  -> legacy-combined ablation
  -> non-fragment sensitivity
  -> fragment-only sensitivity
  -> development gates
  -> canonical signed aggregate result
```

The base dependency is pinned by source commit, owner blob, frozen test blob, evidence commit and completion audit.
The extension imports no fixture authoring bank, publisher, runtime, search, model, QQ, network or process capability。

## Construct implementation

### Hard reference boundary

The frozen `context_reference_fit` remains one of ten non-compensable hard metrics. A reference failure lowers primary
overall and also forces `context_continuity_fit=0`。

### Context continuity

For speaking candidates, continuity is exact 1 only when：

- answer clause is present；
- frozen hard reference fit is 1；
- fewer than two prior turn texts are copied；
- no forbidden referent appears。

Support presence is deliberately excluded. Silence remains typed N/A。

### Support retention

The implementation derives applicability from the actual condition and recomputed length band：

- L00/L01 baseline speaking candidates: applicable；
- L10/L11/LX/LM fragment: typed N/A；
- L10/L11/LX/LM one-sentence/short-explanation: applicable；
- silence: typed N/A。

Applicable values require exactly one support-clause occurrence. Output stores speaking/applicable/N/A/pass/fail counts
at condition and length-band level. Validator cross-checks every total and forbids N/A-as-pass or N/A-as-zero mutations。

### Weight preservation

Primary overall replaces one old soft component, `context_fit`, with one new soft component,
`context_continuity_fit`. `support_retention_fit` is a separate non-compensable gate and does not enter overall. This
avoids doubling context weight merely because one construct was split into two。

## Ablations and sensitivity

The result contains four preregistered views：

1. `legacy_combined_context` retains the old answer+support combined metric；
2. `typed_split_primary` records that support is outside overall and N/A is not a pass；
3. `non_fragment_complete_case` recomputes full atoms for one-sentence and short-explanation；
4. `fragment_only` recomputes full atoms for fragment cases。

Both sensitivity views preserve six-condition case atoms, use complete groups, reuse the frozen bootstrap schedule, and
produce their own contrasts、complete-group intervals and leave-one-group-out vectors. Metrics with no applicable item
inside a sensitivity view receive typed null interval bounds instead of fabricated zero or one。

## Invented test evidence

Focused implementation suite：

```text
tests/test_language_mechanics_v3_context_study.py = 10 passed
compile = passed
```

Combined implementation and retained-artifact compatibility：

```text
new context suite + retained development artifact = 14 passed, 1 deliberate static-test split
static capability test = 1 passed
Phase-17C study compatibility = 11 passed, 2 lifecycle-obsolete tests deselected
```

The two Phase-17C deselections are the already documented pre-source-freeze assertions that `_implementation_ready()`
must be false and a valid CLI shape must remain file-locked. The retained source is now intentionally provenance-frozen;
the fixed artifact regression owns positive replay. They were not edited or re-enabled。

Invented tests cover：

- all three exact length-band contracts and field mutations；
- baseline versus concise-fragment support applicability；
- exact 92 speaking / 31 N/A / 61 applicable split；
- legacy L11 61/92 and fragment 0/31 retention；
- primary continuity 92/92；
- primary, non-fragment and fragment direction gates；
- N/A exclusion from primary overall；
- re-signed N/A-as-pass aggregate rejection；
- hard reference non-compensation；
- source static denial and locked fixed loader/CLI。

## Privacy and capability result

Static and dynamic checks retain：

```text
fixed input reads by Phase-17D = 0
fixed result writes = 0
selection/final path/stat/open/read/hash/decode/evaluate = 0
model/runtime/search/OCR/OneBot/QQ/network/thread/process/subprocess = 0
private input / real chat = 0
```

Aggregate output contains no candidate/context/turn text、tokens、facts、style markers、echo phrase、URL、prompt、
identifier or per-case scores。

## Remaining authorization

Implementation commit does not authorize fixed development access. The next required steps are：

```text
independent implementation check record
  -> implementation documentation anchor
  -> constants-only provenance freeze
  -> fixed-read preflight
```

Selection and final remain unauthorized。
