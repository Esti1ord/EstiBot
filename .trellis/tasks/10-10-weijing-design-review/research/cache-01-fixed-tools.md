# Cache 01 — stable delivery tools, 2026-10-18

## Goal, baseline and hypothesis

Reduce template changes in direct answering without changing participation or
delivery choices. The WeiJing fork `qqbot/core/tools.py` declares stable argument
shapes and resolves numbers against a per-turn context. Esti instead generated
delivery person/message enums from every snapshot. A local post-rollout audit
found tool definitions changed in all 36 comparable same-group request pairs.
This is a structural finding, not proof of the provider's internal serialization
order or a measured cache gain.

## Variable and implementation

Only the candidate-dependent schema fields change: addressee/reply strings and
mention item strings describe current-catalog keys. Candidates remain in the
existing suffix directory. `Targets.resolve` and `resolve_control` remain the
authority for snapshot membership, identity and valid delivery. No new account
source, group scope, model request or fallback is added.

Required mentions retain no silence tool. Optional name/reply candidates retain
the existing explicit addressed-to-me boolean and bounded recovery. These are
distinct stable capability variants; do not offer forbidden tools for caching.

## Validation and limitations

`tests/test_cache_prefix_optimization.py` varies target counts in all three
participation variants, checks equal schemas and rejects unknown/self handles
through the unchanged resolver. Existing action/name/required-mention tests cover
real routing and send behavior. The invented 100-target fixture shrinks control
schema serialization from 1,326 to 720 characters; candidate changes no longer
change that schema. This excludes provider tokenization and is not a bill.

No private data or provider replay is used for benchmarking. A first test run
contained an invalid fixture whose initiator was absent from its own catalog;
the fixture was corrected without changing runtime validation. The shared final
validation and deployment results are recorded in `cache-prefix-rollout.md`.

## Rollback and next gate

Pre-change modules are under `backups/cache-prefix-20261018-122716/`. Restore
this phase's schema block, preserving later edits, then restart at idle. No commit
was created in the shared dirty workspace. Assess provider-reported uncached input
and completion/delivery failures on the same model/purpose before claiming a gain.
