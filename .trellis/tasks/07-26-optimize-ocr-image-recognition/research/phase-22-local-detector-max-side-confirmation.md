# Phase 22: Local OCR Detector Max-Side Confirmation

## Phase Goal

Confirm whether changing only RapidOCR detector max-side from the deployed 1024
pixels to 1600 pixels improves local visible-text recall for small text, dense
layouts and long screenshots while every treatment call remains inside the
existing 1200 ms direct fast-path budget. If and only if the preregistered gate
passes, deploy that single private configuration change with 1024 as immediate
rollback.

This phase does not change semantic provider/model/prompt/payload/deadline,
preprocessing, angle classification, local confidence or result limits,
scheduler capacity, direct wait, cache/context logic, participation, language or
sends.

## Evidence Gap and Goal Alignment

The first real Phase-20 candidate completed local OCR well inside the direct
budget but returned no text, while its semantic continuation completed only
after the Phase-21 six-second grace boundary. That observation does not identify
the image contents and cannot prove a detector-resolution miss. It does establish
that extending semantic wait is not the closest useful variable for this failure
shape: the direct path needs a better chance of producing a local signal inside
the unchanged 1200 ms budget.

The local owner has exposed `OCR_LOCAL_DET_MAX_SIDE=1024` since Phase 4, but the
value has never received a controlled comparison. Phase 19 changed only
`use_angle_cls` and explicitly froze detector side at 1024. Git and local-session
review found no prior max-side ablation. This phase therefore tests one previously
unmeasured local recall variable and remains directly aligned with OCR latency,
capture and reliability.

## Baseline, Treatment and Single Variable

- L0 is the exact deployed local configuration with detector max-side 1024.
- L1 is byte-identical except detector max-side is 1600.

Both arms keep the same installed RapidOCR and ONNX model files,
`use_angle_cls=true`, `min_confidence=0.50`, `max_lines=64`,
`max_result_chars=800`, prepared PNG bytes, font owners, fixture dimensions,
warmup method, engine lifetime, alternating schedule, clock and scoring.

The benchmark must construct independent engines from the two frozen configs.
It must not read `.env`, runtime configuration, chat logs, archives, real images,
private identifiers or provider state. It cannot return or mutate a production
configuration decision.

## Disjoint Deterministic Fixture Bank

Implement six invented PNG fixture families that do not reuse Phase-19 marker
text, hashes, dimensions or rotation conditions:

1. an easy landscape control with moderate mixed Latin/CJK text;
2. a high-resolution small-label panel;
3. a dense two-column screenshot layout;
4. a tall long-screenshot layout;
5. a wide status-board layout;
6. a square compact-grid layout.

Each family has fixed invented markers and bounded dimensions. Render each image
once, verify a committed SHA-256 for every PNG before constructing either engine,
then pass the exact same bytes to both arms. Run three repeats per arm for 36
total measured calls after one warmup per arm. Alternate arm order for every
fixture/repeat pair.

Scoring normalizes whitespace and case and counts only expected invented marker
presence. Output contains aggregate arm/family call counts, status counts, token
and full-recall counts, latency summaries and frozen gate booleans. It never
emits fixture text, OCR output, image bytes, paths, exact timestamps, dependency
paths or private identifiers.

## Frozen Confirmation Gate

L1 is selected only when all conditions are true:

- both warmups return a valid local result without owner failure;
- all 18 L1 calls return `status=ok`;
- L1 token recall is at least 0.95;
- L1 full-recall rate is at least 0.833333;
- L1 has zero full-recall regression on the easy landscape control;
- L1 strictly improves full recall on at least two of the four
  resolution-sensitive F2...F5 families;
- L1 full-recall rate improves over L0 by at least 0.15 absolute;
- L1 median latency is at most 450 ms;
- L1 P90 latency is at most 900 ms;
- L1 maximum latency is strictly below 1200 ms;
- L1 median latency overhead versus L0 is at most 300 ms;
- fixture, schedule, schema, call-count and privacy validation all pass exactly.

A failed gate selects none, preserves the complete aggregate result and closes
this max-side branch. Do not rerun with edited fixtures, thresholds, treatment
values or schedules. A pass authorizes only a separate private configuration
change from 1024 to 1600; it does not authorize direct-wait expansion, semantic
suppression or any other OCR variable.

## Implementation and Rollout Boundary

Add one focused offline benchmark module under `qq_hermes_bridge/` and mechanical
tests under `tests/`. Default CLI execution performs only invented local OCR and
aggregate JSON output. It imports no runtime, provider, media fetch, network,
OneBot, archive, database, outbound or process-control owner.

Before the unique installed-engine confirmation, compile the package and pass
focused benchmark tests plus adjacent local OCR, preprocessing, bridge OCR,
configuration and admin regressions. Commit the implementation first, then run
the confirmation exactly once from that committed source.

If the gate passes:

- change only private `OCR_LOCAL_DET_MAX_SIDE` from 1024 to 1600;
- restart the existing user service and verify active state, successful main
  status, zero automatic restarts and healthy endpoint;
- verify safe admin state reports detector max-side 1600, dependency available,
  initialized and prewarmed;
- run one invented in-memory local-only smoke below 1200 ms;
- drill rollback by restoring 1024, restarting and checking health/admin, then
  restore 1600 and repeat health/admin checks.

Tracked `.env.example` and README defaults remain 1024. No new runtime branch,
flag, provider call, task, wait, retry, prompt/context mutation or send action is
added.

## Privacy, Safety and Rollback

- All fixture images and markers are deterministic and invented.
- No runtime log, chat archive, group file, real image or private identifier is
  read.
- OCR text exists only transiently for invented-marker scoring and never enters
  output or the research record.
- Engine/config/init/inference failures map to fixed aggregate error codes without
  exception, content or path echo.
- Fixture hash drift fails before engine construction, warmup or OCR calls.
- Operational rollback is the single private value 1600 to 1024 followed by the
  same service restart and health/admin checks.

## Tests and Known Limitations

Tests must pin fixture determinism and hashes, exact 36-call alternating schedule,
the single changed config field, scoring, every frozen gate, fixed CLI exits,
aggregate privacy and forbidden imports/actions. Existing local OCR,
preprocessing, bridge OCR, configuration and admin tests must remain green.

Known limitations:

- Invented clean layouts cannot cover blur, compression, handwriting, occlusion,
  unusual fonts or every real long screenshot.
- A larger detector input may improve text detection without improving semantic
  scene understanding.
- One machine and one installed model set cannot establish cross-hardware latency.
- A negative result closes this treatment value; it is not permission to try a
  ladder of larger sides inside the same phase.

## Stop Rule and Next Gate

Commit this protocol before implementing or running the treatment. The unique
confirmation result, whether positive or negative, must be retained. Do not tune
or rerun after opening it. After implementation, confirmation, deployment or
negative retention, rollback verification and research recording, stop this
variable at the checkpoint and return to the nearest remaining OCR behavior gap.

Protocol commit: `4f74af0`.
