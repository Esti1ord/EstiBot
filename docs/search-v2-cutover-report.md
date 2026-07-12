# Search v2 default cutover report

- Base committed revision before cutover commit: `cc78b72755b199530534f4d6a5be1a767eb90be6`
- Final audited revision: `2bd9a96f7cee6865b19342996ea35e5370b6f5da`
- Live canary code revision: `05c2712e36a0d3791a3c1643c6b1d50594685a2a`
- Tested state: committed
- Overall implementation and independent review evidence: pass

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

- Final focused release/config/canary/runtime/metrics tests: 236 passed
- Full regression: 1193 passed
- Strict evaluator: 64/64 categories, overall 1.0
- Committed-artifact bounded live provider and replay canary: pass
- Cutover service-only structural check: pass with zero provider requests
- Compile, shell syntax, diff and report privacy scans: pass

The drill did not send model, OneBot or QQ traffic, and did not perform shadow
search. The final audited revision differs from the live-canary code revision
only by the committed aggregate canary report. This report contains only
revisions, fixed status names, booleans and bounded counts.

## Independent review

- Review status: pass
- Remaining committed-artifact gates: 0
- Defect classes fixed during review: 6
- Immutable source artifact clean after drill: yes
- Disposable runtime copies remaining: 0
- Service drop-ins remaining: 0
- Manager selector overrides remaining: 0
- Final service mode after both rollback drills: v2
