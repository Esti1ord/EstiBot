# Search Runtime v2 final audit

- Audited runtime base revision: `584e882a2f1b4f246a41205cede596ecf2d9ba18`
- Previous immutable rollback revision: `cc78b72755b199530534f4d6a5be1a767eb90be6`
- Audited runtime source state: base committed; final terminology fix pending commit
- Report delta scope: fixed v2-readiness terminology, documentation, tests, and
  Trellis completion metadata
- Overall technical gates: pending final commit/revision canary

## Offline quality gates

- Full regression: 981 passed
- Strict evaluator: 64/64 categories, 15/15 dimensions at 1.0
- Evaluator failures: 0
- Basic-equivalent median/p95: 1/2
- Focused architecture, release and canary tests: 53 passed
- Compile, shell syntax, diff and Trellis validation: pass
- Static executable legacy remnants: 0
- Residual obsolete bytecode caches: 0
- Privacy scan failures: 0

## Live structural gate on audited base revision

- Aggregate checks: 20/20 passed
- Provider requests: 8
- Basic-equivalent attempts: 5
- Canonical roles directly exercised: 3/3
- Forced fallback: pass
- Trusted live cache hit: pass
- Replay usable and qualified/sufficient: 3/3
- Replay median/p95 attempts: 1/1
- Thread leaks: 0
- Unbounded runs: 0
- Model, OneBot, QQ, generation and shadow requests: 0

## Deployed service

- Restart: pass
- Service active and public health OK: yes
- Runtime mode: v2
- Ready roles: 3/3
- Ready required credentials: 2/2
- Duplicate active definitions: 0
- Group selector/canary storage: absent

## Previous-artifact rollback

- Manifest and immutable revision verification: pass
- Tracked-only artifact materialization: pass
- Previous service healthy: yes
- Current v2 restored in `finally`: yes
- Restart count per completed drill: 2
- Residual drill drop-ins: 0
- Residual manager overrides: 0
- Residual disposable runtime copies: 0
- Temporary artifact residue: 0
- Previous immutable artifact integrity: pass

## Static classification

Current production search execution contains only the typed v2 runtime.
Remaining legacy terms are confined to these allowlisted classes:

- previous-release rollback metadata and its allowlisted non-secret contract;
- negative architecture assertions in tests and current documentation;
- immutable historical plans, phase reports and archived Trellis evidence;
- external API version paths and unrelated compatibility concepts;
- the evaluator's fixed v2-only readiness dimension, which can produce only
  `selected_v2` or `v2_unavailable` and cannot select another engine.

README, current backend specs, operations guidance and development notes describe
the final typed v2 architecture: primary first, conditional assist, loopback
fallback, provider-level cache/circuit boundaries, concise natural Chinese,
qualified-evidence anti-refusal, and content-safe passive output.

The audit sent no model, OneBot or QQ traffic. The independent final check ran
exactly one bounded live gate against the committed runtime base. The checker
then replaced the last selector-era wording in one metrics help string and its
test/spec wording; this does not change routing or provider behavior. The final
report revision must be updated and one bounded committed-artifact canary rerun
after the main session commits this audit delta.
