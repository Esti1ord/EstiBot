# Phase 08: Disjoint Semantic Payload Non-Inferiority Confirmation

## Phase Goal

Run the one permitted disjoint confirmation of a 4 MP / 2 MiB semantic-only
payload against the unchanged 8 MP / 4 MiB control, using new Chinese/text/layout
fixtures and a preregistered control-relative non-inferiority gate. This phase
still does not change production payloads.

## Goal Alignment

Phase 7 demonstrated a material payload/latency relationship but failed its
absolute visual-quality gate:

- C1 reduced median payload by 55.71% and paired median latency by 11.16%;
- C1 exact-token recall matched C0 at 1.0;
- C1 visual recall matched C0 at 0.9, but the preregistered absolute requirement
  was 1.0, so `selected_condition=none` remained authoritative;
- C2 visual recall fell to 0.8 and is rejected.

The Phase-7 record permits at most one new disjoint confirmation. This phase
tests whether C1 is genuinely non-inferior to control on unseen fixture families,
including Chinese small text, rather than weakening or reinterpreting Phase 7.

## Frozen Conditions

| Condition | Max pixels | Max encoded bytes | Role |
|---|---:|---:|---|
| D0 | 8,000,000 | 4,194,304 | Current production control |
| D1 | 4,000,000 | 2,097,152 | Only confirmatory treatment |

Both conditions use the same source, `image_preprocess.prepare_image()`, JPEG
quality 88, primary provider route, benchmark prompt, 30-second total deadline,
result-character cap, and scoring rules. C2 is not retested.

## Disjoint Fixture Bank

Six deterministic 3,200 x 2,400 invented fixtures use seeds and text not present
in Phase 7:

1. `chinese_small_text`: multiple Chinese phrases plus one exact Latin code;
2. `tall_chat_panel`: long screenshot-like stacked text rows and four codes;
3. `bar_chart`: labeled values, colored bars, and taller/shorter relation;
4. `rotated_notice`: two rotated notice cards with exact codes;
5. `icon_grid`: upper-left/lower-right colored shape relations and one code;
6. `receipt_table`: Chinese item names, numeric amounts, and table structure.

Chinese text uses the installed Noto Sans CJK SC font. The font path is a
mechanical dependency checked before fixture construction; it is not emitted.

## Execution Design

- Two repeats per fixture/condition: 24 provider calls.
- Repeat one order: D0, D1; repeat two order: D1, D0.
- New benchmark prompt asks for exact visible Chinese/Latin text, numbers, and
  coarse color/shape/chart/position relations.
- Provider text is transient, capped before scoring, never printed or persisted.
- Output is condition-level plus fixed per-fixture found/required counts only;
  expected strings and provider text are never output.

## Frozen Non-Inferiority Gate

D1 may authorize a separate runtime implementation phase only if all are true:

1. all 12 D0 and all 12 D1 calls succeed inside 30 seconds;
2. D1 aggregate exact-text recall is at least D0 and at least 0.95;
3. D1 aggregate visual-feature recall is at least D0 and at least 0.85;
4. for every fixture, D1 exact-text found count is at least D0;
5. for every fixture, D1 visual-feature found count is at least D0;
6. D0 and D1 forbidden-feature counts are both zero;
7. D1 median encoded payload is at least 50% smaller than D0;
8. D1 paired median provider latency is at least 10% lower than D0;
9. output privacy and production service health remain valid.

The gate is conjunctive and frozen before live execution. A failure terminates
the semantic-payload compression research branch; no third fixture/gate attempt
is permitted. A pass authorizes only a later Phase-9 runtime implementation,
not a payload change in this phase.

## Privacy, Safety, and Rollback

- All images/text are invented and generated in memory.
- No OneBot, QQ, send, context, cache, runtime, admin, metrics, or production
  configuration mutation occurs.
- Endpoint/model/provider/credential identity, expected fixture text, provider
  response, prompt, image bytes/hash, PID, timestamp, and private identifiers
  remain hidden.
- Default CLI is offline and makes zero network/model calls. `--live` is explicit.
- Production remains D0, so operational rollback is not applicable.

## Tests and Reproducibility Gate

- Phase-8 seeds, fixture order, expected groups, D0/D1 configs, and schedule are
  distinct from Phase 7 and deterministic.
- Font absence returns one fixed content-safe error.
- Every payload satisfies its exact pixel/byte bound.
- Scoring enforces aggregate floors and per-fixture non-inferiority.
- Default CLI is zero-network; unknown exceptions are redacted.
- Live valid gate failure exits one; structural/unavailable failure exits two.
- Focused/affected/full verification and `git diff --check` are required.

## Known Limitations

- Twenty-four invented calls remain a controlled probe, not production/human
  quality evidence.
- Provider stochasticity can affect strict per-fixture non-inferiority.
- The fixtures broaden Chinese/text/layout coverage but not every photo, meme,
  animation, handwritten image, or extreme long screenshot.
- Even a pass requires a separate runtime phase with semantic-only derivation,
  independent cache identity, observability, rollback, deployment, and live data.

## Results

The one permitted live confirmation completed with a terminal negative result.
It made 24 invented-image provider calls, emitted no content or identity, invoked
no OneBot/QQ/send path, and left production D0 unchanged. Service health remained
successful.

Offline mechanics:

- Phase-7/Phase-8 focused tests: 13 passed;
- affected OCR/documentation verification: 83 passed;
- full repository verification: 2,930 passed, 1 skipped, and 19 unrelated
  pre-existing failures in locked language-mechanics records, loose-Git-object
  availability, and the runtime-independence subprocess assertion;
- D0/D1 median payload bytes: 3,505,459 / 1,570,297;
- D0/D1 median payload pixels: 7,680,000 / 3,999,188;
- default CLI made zero provider/network/OneBot/QQ calls.

Frozen live result:

| Metric | D0 | D1 |
|---|---:|---:|
| Calls / successes | 12 / 11 | 12 / 12 |
| Fixed errors | one timeout | none |
| Provider latency P50 | 9,080 ms | 7,647 ms |
| Provider latency P90 | 12,913 ms | 9,402 ms |
| Provider latency max | 30,035 ms | 10,378 ms |
| Payload reduction vs D0 | 0 | 55.20% |
| Paired median latency reduction | 0 | 25.31% |
| Exact-text recall | 0.90 | 1.00 |
| Visual-feature recall | 0.9333 | 0.9333 |
| Forbidden hits | 0 | 0 |
| Per-fixture non-inferiority | control | false |
| Frozen gate | control | failed |

D1 improved aggregate text recall and matched aggregate visual recall, but F2
visual found count was 6 versus D0's 7. That single disjoint fixture regression
fails the preregistered per-fixture gate. D0 also had one 30-second timeout, so
the paired latency reduction is partly inflated and cannot be interpreted as a
clean treatment-only effect.

The authoritative output is `status=confirmation_gate_failed`,
`selected_condition=none`, and `branch_terminated=true`. The semantic payload
compression branch is closed: no rerun, fixture deletion, gate rewrite, C2 retry,
or production D1 implementation is authorized.

## Active Goal Alignment and Next Direction

This terminal record closes only the semantic-payload compression branch. The
thread's explicit active goal remains OCR/image-recognition latency and
reliability, which overrides the repository's default research ordering for this
work. Continuing that goal must use a different identifiable variable and must
not reopen D1/C2, rewrite the failed gate, or mix participation/language changes.

The next bounded candidate is progressive local OCR for background/context
images: local extraction is already approximately sub-second and independent
from the semantic provider, while semantic recognition can continue unchanged.
A standalone phase must define context mutation, replacement/deduplication,
stale-result policy, independent CPU capacity, privacy, rollback, tests, and
deployment gates before implementation.

## Commit / Rollback Point

Implementation/spec checkpoint:
`b956cd4ac81698cb138fcb7c866c5dcf638e8894`. Production rollback is not
applicable because D0 remains unchanged; reverting that commit removes only the
offline confirmation owner, tests, and executable documentation.
