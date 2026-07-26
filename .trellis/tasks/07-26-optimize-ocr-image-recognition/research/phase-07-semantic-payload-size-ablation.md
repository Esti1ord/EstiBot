# Phase 07: Semantic Payload Size Controlled Ablation

## Phase Goal

Determine whether a semantic-provider-specific image payload bound can reduce
the remaining multi-second vision latency without losing fixed visible-text and
coarse visual-relation signals, before changing any production dispatch bytes.

## Goal Alignment

Phase 1 removed multi-minute deadline failure. In post-fix service generations,
six real provider calls all succeeded within the 30-second total deadline, with
observed latencies from 3.7 to 8.4 seconds. Phase 4 local OCR completes around
0.4 seconds for direct text, but context images and semantic continuation still
upload the Phase-3 payload and wait for the provider. Phase-5 real semantic skip
remains blocked behind its seven-day/100-eligible live gate.

This phase tests the next largest direct latency/resource variable: semantic
payload pixels and encoded bytes. It does not change participation, language,
dispatch count, prompt wait, context mutation, or production provider input.

## Baseline

- Current semantic payload bound: 8 MP and 4 MiB after bounded preprocessing.
- Current decoded-input bound: 24 MP; compressed fetch bound: 16 MiB.
- Post-deadline provider sample: six successes, approximately 3.7-8.4 seconds.
- Current live preprocessing evidence after Phase 3 is only one production
  observation, insufficient to lower the production bound directly.
- The same prepared image currently feeds both high-resolution local OCR and the
  semantic provider; lowering the shared bound would risk the fast text signal.

## Hypothesis

A semantic-only 4 MP / 2 MiB or 2 MP / 1 MiB derivative will retain all
pre-registered exact-code and visual-relation proxies on invented fixtures while
reducing provider request payload and paired latency relative to the unchanged
8 MP / 4 MiB control. Local OCR must continue to use the existing prepared image.

## Experimental Conditions

One factor changes: semantic provider payload bound.

| Condition | Max pixels | Max encoded bytes | Role |
|---|---:|---:|---|
| C0 | 8,000,000 | 4,194,304 | Current production control |
| C1 | 4,000,000 | 2,097,152 | Moderate semantic derivative |
| C2 | 2,000,000 | 1,048,576 | Aggressive semantic derivative |

All conditions retain the same source fixture, provider route, model, endpoint,
credential identity, 30-second total deadline, output-character cap, benchmark
prompt, call count, and scoring rules. Conditions use the existing
`image_preprocess.prepare_image()` owner with JPEG quality 88.

## Invented Fixtures

Three deterministic 3,200 x 2,400 RGB fixtures are generated in memory only:

1. `dense_text`: four exact uppercase code tokens on high-contrast panels;
2. `mixed_scene`: exact code text plus red-square/blue-circle left-right relations;
3. `layout_arrow`: two exact code panels plus a downward arrow and top-bottom relation.

The background is deterministic high-entropy invented pixels so the encoded-byte
treatments are exercised rather than trivially collapsing to tiny screenshots.
No private image, chat, URL, identifier, prompt, endpoint, model name, or provider
response is persisted.

## Execution Design

- Two repeats per fixture and condition: 18 total provider calls.
- Repeat one order: C0, C1, C2; repeat two order: C2, C1, C0.
- Fixture order is fixed before execution.
- Each call uses the same benchmark prompt asking for exact visible codes and
  coarse color/shape/position relations.
- Raw provider text exists only until deterministic scoring completes, is hidden
  from repr/output, and is then discarded.
- Output contains only condition, counts, success/error class, latency
  distributions, coarse/output aggregate bytes and pixels, exact-token recall,
  visual-feature recall, forbidden-feature count, and fixed pass/fail gates.

## Quality Proxies

For each fixture/condition:

- exact-token recall: required invented codes found after case normalization;
- visual-feature recall: each required synonym group has one observed term;
- forbidden-feature count: any fixture-specific absent code/color/shape claim;
- provider success and non-empty bounded result.

No semantic similarity model, human judgment, OCR text publication, or model
self-rating is used.

## Advancement Gate

A treatment may advance to a separate runtime implementation phase only if:

1. all six treatment calls succeed inside the 30-second deadline;
2. aggregate exact-token recall is 1.0;
3. aggregate visual-feature recall is 1.0;
4. forbidden-feature count is zero;
5. median encoded payload is at least 50% smaller than C0;
6. paired median provider latency is at least 10% lower than C0;
7. no privacy, service-health, or production-call side effect occurs.

If C2 fails quality but C1 passes, only C1 may advance. If neither treatment
meets every gate, production semantic bytes remain unchanged. Payload reduction
alone cannot authorize rollout without latency and quality evidence.

## Privacy, Safety, and Rollback

- Live calls use invented in-memory images only and never call OneBot or QQ send.
- The benchmark loads existing environment configuration but emits no endpoint,
  credential name/value, model/provider identity, PID, group/user/message ID,
  prompt, image bytes/hash, or provider response.
- No ordinary runtime logs or research file receives content-bearing output.
- The service is not restarted and production configuration is not modified.
- Rollback is deletion/reversion of the benchmark owner; C0 production remains
  unchanged throughout this phase.

## Tests and Reproducibility Gate

- Offline generation is byte-deterministic for every fixture.
- Every C0/C1/C2 payload stays inside its exact pixels/bytes contract.
- Condition ordering and two-repeat schedule are fixed.
- Scoring rejects hostile/malformed results and hides raw text in repr/output.
- Default invocation is offline and makes zero network/model/OneBot/QQ calls.
- `--live` requires an explicitly ready canonical image route and prints only the
  fixed aggregate schema.
- Benchmark-focused tests, affected OCR regression, compilation, and
  `git diff --check` must pass.

## Known Limitations

- Eighteen calls are a controlled mechanics/latency probe, not a production
  quality estimate or a substitute for real traffic.
- Provider queue variance can dominate a small paired latency sample.
- Invented exact codes and geometric relations do not represent every meme,
  photograph, long screenshot, small font, animation, or Chinese OCR case.
- A passing condition still requires a separate runtime phase with independent
  cache identity, observability, rollback, tests, and deployment evidence.

## Results

The benchmark owner and frozen live execution completed. The live command made
18 invented-image provider calls and returned a valid negative gate result.
Production service health remained successful and no OneBot/QQ/send operation
was invoked.

Mechanical/offline results:

- focused benchmark tests: 7 passed;
- benchmark plus image preprocessing, vision, config/model-routing, model
  deadline, and documentation affected regression: 77 passed;
- full suite: 2,924 passed, one skipped, and the same 19 unrelated
  language-mechanics/repository-state/runtime-independence failures;
- default CLI: `offline_ready` with zero provider/network/OneBot/QQ calls;
- median C0/C1/C2 payload bytes: 3,909,065 / 1,731,206 / 956,140;
- median C0/C1/C2 payload pixels: 7,680,000 / 3,999,188 / 1,997,568.

Frozen live result:

| Metric | C0 | C1 | C2 |
|---|---:|---:|---:|
| Calls / successes | 6 / 6 | 6 / 6 | 6 / 6 |
| Provider latency P50 | 9,364 ms | 8,131 ms | 6,206 ms |
| Provider latency max | 14,996 ms | 10,430 ms | 9,561 ms |
| Payload reduction vs C0 | 0 | 55.71% | 75.54% |
| Paired median latency reduction | 0 | 11.16% | 32.92% |
| Exact-token recall | 1.0 | 1.0 | 1.0 |
| Visual-feature recall | 0.9 | 0.9 | 0.8 |
| Forbidden hits | 0 | 0 | 0 |
| Frozen gate | control | failed | failed |

`selected_condition=none` and `status=benchmark_gate_failed` are authoritative.
C1 met the success, text, forbidden, payload, and latency conditions and matched
C0 visual recall, but both C0 and C1 missed the preregistered absolute 1.0 visual
gate. C2 lost two additional visual-feature observations and is rejected more
strongly. The gate is not rewritten post hoc, and production semantic payload
remains C0.

## Interpretation and Next Gate

The result provides evidence that provider payload size materially affects
latency, but Phase 7 does not authorize rollout. At most one later confirmatory
phase may use a completely disjoint invented fixture bank and a preregistered
control-relative non-inferiority gate. It must not reuse Phase-7 fixture outputs,
weaken the retained negative result, or implement production bytes in the same
phase. If that disjoint confirmation does not pass, this payload-size branch
stops and work returns to another OCR variable.

## Commit / Rollback Point

Benchmark implementation commit: `bb5a5f159551b383389de12cd30397d3ee8eb809`.

Production rollback is not applicable because this phase does not alter
production behavior. Code rollback may revert the benchmark implementation
commit while retaining all Phase 1 through Phase 6 runtime checkpoints.
