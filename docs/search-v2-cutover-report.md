# Search v2 default cutover report

- Base committed revision before cutover commit: `cc78b72755b199530534f4d6a5be1a767eb90be6`
- Tested state: working tree with cutover changes
- Overall implementation evidence: pass

## Deployment state

- Production selector: v2
- Canary disabled: yes
- Service active and public health OK: yes
- Search roles ready: 3/3
- External credentials ready: 2/2
- Duplicate credential definitions: 0

## Rollback drills

- Startup selector v2 -> v1 -> v2: pass
- Provider requests during startup selector drill: 0
- Model or QQ requests during startup selector drill: 0
- Previous tracked artifact materialized from immutable revision: pass
- Artifact excludes local, secret and runtime paths: pass
- Previous artifact plus non-secret config selected healthy v1: pass
- Current deployment restored healthy v2: pass
- Final canary disabled after restoration: yes

## Quality evidence

- Final focused release/config/canary/runtime/metrics tests: 129 passed
- Full regression before the final metrics allowlist correction: 1192 passed
- Strict evaluator: 64/64 categories, overall 1.0
- Phase 6c bounded live provider and replay canary remains valid
- Cutover service-only structural check: pass with zero provider requests
- Compile, shell syntax, diff and report privacy scans: pass

The drill did not send model, OneBot or QQ traffic, and did not perform shadow
search. This report contains only a revision, fixed status names, booleans and
bounded counts. A clean committed-artifact rerun is required immediately after
the cutover commit; its result replaces the tested-state line above.

## Independent review

- Review status before committed-artifact rerun: pending
- Remaining committed-artifact gates: 1
- Defect classes fixed during review: 6
- Immutable source artifact clean after drill: yes
- Disposable runtime copies remaining: 0
- Service drop-ins remaining: 0
- Manager selector overrides remaining: 0
- Final service mode after both rollback drills: v2
