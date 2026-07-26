# Phase 14: Semantic OCR Model-Only Ablation

## Phase Goal

Determine whether the already configured secondary image model can materially
reduce semantic OCR latency while preserving text transcription and visual
understanding. This phase is an invented-image, no-production-mutation benchmark.
It does not alter fallback behavior, runtime model selection, local OCR, context,
participation, language, or sends.

## Goal Alignment and Baseline

The active goal is OCR/image-recognition latency and reliability. Post-Phase-3
production evidence identifies semantic provider work as the dominant remaining
stage, while fetch, preprocessing, local OCR, and provider queue wait are already
bounded and comparatively small. Phase 12 closed the output-token branch, and
Phase 13 actual suppression remains blocked by its live sample/time gate.

Baseline checkpoints are 412d164db501f262ead54664fc1d811917c90d48 for the
background redundancy Shadow implementation and
307aba7 for its completed deployment record.

A zero-request preflight on 2026-07-27 established that the configured primary
and secondary image routes are both ready, use the same normalized transport,
credential identity, deadline, result-character cap, and zero explicit token
override, while their model identities differ. Model identity is therefore the
only permitted condition variable.

## Hypothesis and Conditions

- M0 is the effective primary image model control.
- M1 clones the exact M0 provider object and changes only its model field to the
  configured secondary image model.
- M1 passes only if it is at least 20 percent faster on paired median provider
  latency and satisfies every frozen quality, success, privacy, and health gate.

Held fixed:

- normalized endpoint and credential route;
- provider adapter and total deadline;
- result-character cap and request token derivation;
- effective production image prompt;
- one 8 MP / 4 MiB prepared payload per fixture;
- JPEG policy, fixture bytes, call schedule, scoring, and no-fallback execution;
- local OCR, cache, queue, context, participation, language, OneBot, QQ, and sends.

## Executable Zero-Request Control Preflight

Before the first live request, the benchmark must prove all of the following:

1. M0 and the configured secondary route are ready OpenAI-compatible providers;
2. their normalized endpoint, credential environment identity, deadline,
   result-character cap, and explicit token override are exactly equal;
3. the provider model fields are both nonempty and different;
4. the effective preprocess control is exactly 8,000,000 output pixels,
   4,194,304 output bytes, maximum dimension 8192, and JPEG quality 88;
5. the effective image prompt is nonempty;
6. the fixture bank, schedule, aliases, scoring, and gate schema are complete.

Any mismatch returns fixed control_mismatch, exits two, and performs zero model,
network, OneBot, QQ, send, or persistence calls.

## Disjoint Invented Fixture Bank

Six deterministic 3,200 by 2,400 fixtures are disjoint from Phases 7, 8, 11, and
12 in seed, expected text, layout, and visual relations:

1. a Chinese schedule board with times and a late-region code;
2. a colored network diagram with directed edges and node labels;
3. a weather-card grid with temperatures, icons, colors, and positions;
4. a bilingual inventory table with quantities and totals;
5. two rotated shipping labels with different orientations;
6. a noisy scene panel with colored objects, relative position, and overlaid text.

All fixtures are generated in memory and normalized once through the frozen
production payload control. Expected text and visual groups are code-owned,
bounded, and unavailable in aggregate output.

## Schedule and Scoring

Two repeats per fixture and two conditions produce exactly 24 calls. Condition
order alternates M0/M1 then M1/M0 within every fixture. There is no fallback,
retry, cache, or shared runtime single-flight.

Provider text is transient and bounded before scoring. The benchmark records only
whether each frozen exact-text item and each coarse visual relation group was
found, whether a forbidden invented claim appeared, fixed error class, returned
length, and provider duration. Raw output is discarded immediately.

## Frozen Advancement Gate

M1 passes only when every conjunct is true:

1. all 12 M0 and all 12 M1 calls succeed within the same total deadline;
2. M1 aggregate exact-text recall is at least M0 and at least 0.97;
3. M1 aggregate visual recall is at least M0 and at least 0.90;
4. every F0 through F5 M1 text-found count is at least M0;
5. every F0 through F5 M1 visual-found count is at least M0;
6. M0 and M1 have zero forbidden claims;
7. all late-region fixture sentinels are found in both conditions;
8. M1 paired median provider latency is at least 20 percent lower than M0;
9. M1 latency P90 is no greater than M0 P90;
10. aggregate output privacy and post-live service health remain valid.

A pass authorizes only a separately frozen runtime rollout phase. It does not
change production in Phase 14. Any false gate selects none and closes this model
candidate without rerunning, dropping fixtures, or rewriting thresholds.

## Privacy, Safety, Observability, and Rollback

- Default execution is deterministic, offline, and zero-network.
- Live execution is explicit, one-shot, and allowed only from committed source.
- Output contains M0/M1, F0 through F5 counts, fixed errors, latency/length
  summaries, booleans, and zero-side-effect claims only.
- Output excludes fixture/expected text, image bytes/hash, image prompt, provider
  response, model/provider/endpoint/credential identity, PID, timestamp, URLs,
  private identifiers, and filesystem paths.
- No production configuration or runtime state is mutated. Source rollback
  removes only the benchmark owner, tests, specs, and research record.
- The running service must remain active, healthy, and at zero unexpected restarts
  before and after the live open.

## Tests and Reproducibility

Tests must cover deterministic disjoint fixtures, exact payload bounds, rotated
schedule, provider-clone isolation, zero-request control mismatch, default
zero-call output, aggregate and per-fixture quality gates, success/error gates,
late sentinels, latency gates, fixed exception redaction, and output privacy.

Focused/adjacent OCR tests, compile, full proportional regression, diff checks,
service health, and the committed-source one-shot live command are required.

## Known Limitations

- Invented fixtures do not represent the full production image distribution.
- A strict paired result can still be affected by provider load drift.
- Text/visual proxies do not replace human inspection of every image family.
- A passing model still requires a separate runtime rollout with independent
  rollback and production observation.

## Stop Rule and Next Gate

Freeze and commit this protocol before implementation and before any live request.
Run the live schedule exactly once after implementation is committed and all
preflight/tests pass. Preserve positive or negative evidence. A failed gate ends
this candidate. A passed gate permits only a later model-rollout phase.

## Implementation and Verification Results

Protocol freeze commit:
1baf83810f904eecac43b3dc07638bf3eb3cc63e.

Implementation/spec/test commit:
057191a3e4dd439a2e96ef4d2f7a9e74d8d77c0d.

The implementation adds a focused offline benchmark owner with six deterministic
invented fixtures, fixed M0/M1 rotation, exact same-transport/model-only
preflight, transient scoring, aggregate-only output, and no return path into
runtime model selection.

Verification from the final committed source:

- focused benchmark gate: 21 passed;
- adjacent OCR provider/payload/preprocess/config gate: 92 passed;
- Python compile and diff checks: passed;
- full repository: 2994 passed, 1 skipped, and the same 19 unrelated retained
  language-mechanics, Git-object/repository-state, and runtime-independence
  failures;
- default benchmark: offline_ready with 24 scheduled calls and zero provider,
  network, OneBot, QQ, send, or persistence calls;
- committed-source live preflight: both arms ready, model identities different,
  endpoint/credential/deadline/result-cap/token override equal, prompt nonempty,
  and zero dispatch;
- pre-live and post-live service state: active, health ok, ExecMainStatus 0,
  NRestarts 0.

## One-Shot Live Result

The frozen 24-call schedule executed exactly once from 057191a. Every call in
both conditions succeeded. No raw provider output, model/route identity, prompt,
fixture content, image identity, or private identifier was retained.

| Metric | M0 | M1 |
|---|---:|---:|
| Calls / successes | 12 / 12 | 12 / 12 |
| Fixed errors | 0 | 0 |
| Provider latency P50 ms | 6865 | 4950 |
| Provider latency P90 ms | 8436 | 7540 |
| Provider latency max ms | 8448 | 10976 |
| Paired median latency reduction | control | 22.33% |
| Returned chars P50/P90/max | 83 / 97 / 98 | 91 / 111 / 123 |
| Exact-text found / required | 50 / 50 | 48 / 50 |
| Exact-text recall | 1.0000 | 0.9600 |
| Visual found / required | 17 / 48 | 16 / 48 |
| Visual recall | 0.3542 | 0.3333 |
| Late sentinels | 12 / 12 | 12 / 12 |
| Forbidden claims | 0 | 0 |
| Per-fixture non-inferior | control | false |
| Frozen gate passed | false | false |

M1 met the 20 percent paired median latency target and improved P90, but failed
the conjunctive quality gate. In F1 it found zero visual groups versus M0's one.
In F3 it found ten exact-text items versus M0's twelve. Aggregate text recall
fell below both M0 and the frozen 0.97 floor; aggregate visual recall fell below
M0 and the 0.90 floor.

The authoritative result is benchmark_gate_failed,
selected_condition=none, and branch_terminated=true.

## Interpretation and Stop Decision

The configured secondary model is materially faster on this controlled workload,
but the speedup is not safe enough for production replacement because it loses
exact text and one additional visual relation under the unchanged production
prompt and payload.

Both arms had low absolute visual-proxy recall. This indicates that the effective
production prompt favors concise group-context summaries over exhaustive
enumeration of every benchmark relation. That limitation does not rescue M1:
the candidate also regressed relative to M0 and failed per-fixture
non-inferiority. The preregistered gate remains authoritative and must not be
rewritten after opening.

Production remains on M0. No model, endpoint, credential, deadline, token,
payload, fallback, cache, context, participation, language, or send configuration
changed. Source rollback reverts 057191a; no operational rollback is required.

This M1 candidate is closed. Do not rerun it, drop F1/F3, weaken the text/visual
floors, or deploy it from the observed latency improvement. Phase 13 background
suppression also remains blocked with zero live candidates/completions at this
checkpoint.
