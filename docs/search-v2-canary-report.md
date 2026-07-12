# Search v2 canary report

- Tested at: 2026-07-12T23:08:29+08:00
- Committed revision: 95afe133b625dd51673a25341a27cba5345f4230
- Tested state: working-tree-with-uncommitted-changes
- Tool version: 2
- Overall: pass

## Aggregate checks

- Provider requests: 8
- Basic-equivalent attempts: 5

| Stage | Status | Error | Requests | Results | Cost |
|---|---|---|---:|---:|---:|
| evaluator | pass | none | 0 | 0 | 0 |
| selector | pass | none | 0 | 0 | 0 |
| cache | pass | none | 0 | 1 | 0 |
| auth_circuit | pass | none | 0 | 0 | 0 |
| rollback | pass | none | 0 | 0 | 0 |
| environment | pass | none | 0 | 0 | 0 |
| preflight | pass | none | 0 | 0 | 0 |
| primary | pass | none | 1 | 8 | 1 |
| assist | pass | none | 1 | 8 | 0 |
| fallback | pass | none | 1 | 3 | 0 |
| forced_fallback | pass | none | 1 | 5 | 0 |
| live_cache | pass | none | 2 | 8 | 1 |
| replay_run | pass | none | 1 | 5 | 1 |
| replay_run | pass | none | 1 | 5 | 1 |
| replay_run | pass | none | 1 | 5 | 1 |
| replay | pass | none | 3 | 0 | 0 |
| service_restart | pass | none | 0 | 0 | 0 |
| service_health | pass | none | 0 | 0 | 0 |
| service_preflight | pass | none | 0 | 0 | 0 |
| service_admin | pass | none | 0 | 0 | 0 |

## Reliability and deployed state

- Preflight roles ready: 3/3
- Preflight credentials ready: 2/2
- Duplicate active credential definitions: 0
- Replay qualified or sufficient: 3/3
- Replay usable: 3/3
- Replay basic-attempt median/p95: 1/1
- Provider thread leaks: 0
- Unbounded replay runs: 0
- Offline cache provider calls / trusted hit: 1/yes
- Live cache network dispatches / trusted hit: 1/yes
- Authentication drill provider/pre-cooldown/half-open calls: 3/0/1
- Authentication drill final circuit open: yes
- Forced fallback primary/assist/local calls: 2/1/1
- Local fallback route validated: yes
- Service active and healthy: yes
- Phase 6c final v1 selection: yes
- Final canary disabled: yes
- Final roles ready: 3/3

## Rollback

Startup selection was exercised without provider dispatch: explicit v2, explicit v1, and unavailable-v2 fallback.
This Phase 6c canary deliberately finished on v1 before default cutover. The
current v2 deployment and artifact rollback evidence is recorded separately in
`search-v2-cutover-report.md`.

## Safety

The canary made no model, OneBot, QQ, generation, or shadow requests. This report contains aggregate fixed fields only.
