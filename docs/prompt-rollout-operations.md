# Prompt rollout operations

The rollout is inert unless `PROMPT_ROLLOUT_ENABLED=true` and a group is present
in both the normal allowed-group configuration and `PROMPT_ROLLOUT_GROUPS`.
Deployment remains an operator action: repository tooling does not edit `.env`,
restart the service, enroll a real group, or send model/search/QQ traffic.

## Topology

```text
disabled / invalid / unenrolled -> current configured behavior
enrolled rollback               -> pinned legacy control
shadow                          -> control live + social_v2 metadata-only compile
experiment                      -> one sticky live variant
stable                          -> social_v2 treatment
```

Feature stages advance only `0 -> 1 -> 2 -> 3 -> 4`: compiler, group style,
session rhythm, user style, then feedback apply. A global/per-group layer disable
still wins over the stage. Enrollment outside the normal allowed-group set, or a
stage override for an unenrolled group, invalidates the whole rollout config.
Control and rollback also pin the legacy reply strategy and generation, rather
than inheriting the current treatment strategy.

## Offline commands

```bash
./venv/bin/python -m qq_hermes_bridge.prompt_rollout_canary validate
./venv/bin/python -m qq_hermes_bridge.prompt_rollout_canary shadow-readiness
./venv/bin/python -m qq_hermes_bridge.prompt_rollout_canary next-stage 1 2
./venv/bin/python -m qq_hermes_bridge.prompt_rollout_canary simulate 10 10000
./venv/bin/python -m qq_hermes_bridge.prompt_rollout_canary release-gate path/to/aggregate.json
./venv/bin/python -m qq_hermes_bridge.prompt_rollout_canary rollback-drill
./venv/bin/python -m qq_hermes_bridge.prompt_rollout_blind_ab path/to/blind-judgments.json
```

After independently reviewing a real aggregate artifact, the operator must add
`--approve-live` or `--approve-human`; an evidence-kind string by itself cannot
produce a passing decision. Synthetic artifacts remain insufficient even with an
approval flag.

These commands read process environment only; they do not load `.env`. Output is
aggregate-only and reports `network_calls: 0`. `rollback-drill` uses the explicitly
configured deployment renderer, reply strategy, generation, and enrollment; it
fails closed when those pinned values are absent.

## Release decision

Thresholds are tracked in `docs/prompt-rollout-release-gates.md`. The repository
synthetic fixture is useful only for schema and mutation testing and always yields
`insufficient_evidence`. Promotion requires an approved aggregate artifact plus
all rollback/reset/migration drills. Rollback is immediate by selecting mode
`rollback` for an explicitly enrolled and normally allowed group. It does not
change any unregistered group; disabling rollout is the global emergency action
that restores the current configured path.
