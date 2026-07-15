# Phase 04 — Documentation and Verification

## Goal and hypothesis

Integrate the offline research owners into the canonical project graph, record
the actual Phase-01–03 evidence, and prove that the new research lane does not
change production behavior or regress existing search, prompt, privacy, or
naturalness contracts.

## Scope

- README and codegraph ownership/data-flow updates.
- Final updates to each standalone phase record.
- Participation unit/evaluator tests.
- Compile, diff, shell, privacy/static scans, strict evaluators, and full pytest.
- Trellis validation and spec update if the offline evaluator establishes a new
  durable project contract.

No runtime hook, service restart, `.env` edit, live traffic, research capture,
or deployment change is authorized in this phase.

## Baseline and rollback

- Pre-experiment runtime baseline: `2ef0952d2f54`.
- Research planning/AGENTS baseline commit: `43645f8`.
- Private verified rollback snapshot: recorded in the task PRD.
- The live service remains on the pre-research runtime code because the new
  modules are offline-only and the service is not restarted.

## Verification matrix

- Participation contracts/evaluator targeted suite.
- Full project pytest.
- Strict search evaluator at `1.0`.
- Naturalness, feedback, guard, and rollout offline gates.
- Python compilation, shell syntax, diff whitespace, and task-context validation.
- Static scan for runtime/network/model/search/storage imports in the new lane.
- Git status review proving private drafts and runtime data remain excluded.

## Results

- Participation module/evaluator targeted suite: `39 passed`.
- Participation plus documentation/runtime privacy boundary suite: `50 passed`.
- Full project suite: `1578 passed in 51.92s`.
- Strict search evaluator: 64 cases, every required dimension `1.0`, overall
  `1.0`, median Tavily-equivalent cost `1.0`, p95 `2`, no failures.
- Chat naturalness evaluator: ordering passed and the good arm remains `1.0`.
- Naturalness guard replay: normal acceptance and failure detection `1.0`,
  neutral repair rate `0`, passed.
- Feedback learning replay: `4/4`, score `1.0`.
- Prompt rollout validate, shadow-readiness, and rollback drill pass from an
  isolated environment using the tracked group list; each reports zero network
  calls. The active service also reports valid Stage-0 shadow and rollback ready.
- Python compile, shell syntax, `git diff --check`, exact runtime-import scan,
  documentation consistency, runtime independence/privacy, and Trellis task
  validation pass.
- The user service stayed active throughout. No service restart, `.env` edit,
  runtime hook, live search/model/QQ call, or research capture occurred.

## Known limitations

- Synthetic diagnostics are not human labels or production prevalence.
- The challenger is deterministic research scaffolding, not a trained model.
- No calibration metrics are available.
- No runtime shadow or opt-in real capture has been implemented.

## Next gate

Any opt-in real-data capture, offline model fitting, calibration, or runtime
shadow phase requires a new standalone research document and explicit approval.

## Commit and rollback point

- Verified implementation and documentation commit: `1471614`.
- Research planning/AGENTS commit: `43645f8`.
- No deployment rollback is required because the service never loaded the new
  offline modules.
