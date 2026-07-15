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

## Current production state (2026-07-15)

The user systemd service is active and healthy. Prompt rollout is enabled with a
valid Stage 0 shadow configuration for exactly one group already inside the
normal allowed-group boundary:

```text
mode                 shadow
stage                0 (compiler only)
live                 pinned legacy control
shadow candidate     social_v2 metadata only
group style          off by rollout stage
session rhythm       off by rollout stage
user style           off by rollout stage
feedback apply       off by rollout stage
rollback readiness   true
release gate         insufficient_evidence
```

The final anonymous read-only snapshot captured during this review contains 23
successful direct shadow compositions and zero shadow failures. The live legacy
control recorded 22 direct accepts, one retry, and zero direct failures;
false-refusal, privacy, safety, artifact, and transport outcomes remain zero.
Candidate prompt delta is 22 `much_smaller` and one `smaller`. This is a
deployment smoke signal only; it is not a meaningful quality sample and does not
authorize Stage 1, live treatment, A/B, or a release-gate pass.

No synthetic QQ/OneBot/model/search request was sent to obtain this evidence.

## Private Stage 0 configuration shape

The private deployment environment owns the actual enrollment, generation
values, and dedicated HMAC material. Tracked files document names and invariants
only:

```dotenv
PROMPT_ROLLOUT_ENABLED=true
PROMPT_ROLLOUT_MODE=shadow
PROMPT_ROLLOUT_GROUPS=<one already-allowed group>
PROMPT_ROLLOUT_STAGE=0
PROMPT_ROLLOUT_STAGE_BY_GROUP=
PROMPT_ROLLOUT_PERCENT=0
PROMPT_ROLLOUT_ASSIGNMENT_SCOPE=group
PROMPT_ROLLOUT_HMAC_SECRET=<private random value>
PROMPT_ROLLOUT_GENERATION=<positive pinned generation>
PROMPT_ROLLOUT_CONTROL_RENDERER=legacy
PROMPT_ROLLOUT_TREATMENT_RENDERER=social_v2
PROMPT_ROLLOUT_ROLLBACK_RENDERER=legacy
PROMPT_ROLLOUT_CONTROL_REPLY_STRATEGY=legacy
PROMPT_ROLLOUT_TREATMENT_REPLY_STRATEGY=reply_brief
PROMPT_ROLLOUT_ROLLBACK_REPLY_STRATEGY=legacy
PROMPT_ROLLOUT_CONTROL_GENERATION=<positive pinned generation>
PROMPT_ROLLOUT_ROLLBACK_GENERATION=<positive pinned generation>
```

Pinned positive generations change only as an explicit configuration/rebucketing
event.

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

Run the commands inside the same private environment that the service will
receive. Stage 0 preflight requires `validate`, `shadow-readiness`, and
`rollback-drill` before restart.

## systemd deployment and inspection

The live bridge is managed by the user unit `qq-hermes-bridge.service`, which
starts the repository through `start-bridge.sh`. Deployment remains manual:

1. Validate the private environment offline.
2. Restart the user service once.
3. Confirm service active/healthy state.
4. Read authenticated `/admin/state` and verify only aggregate rollout fields:
   enabled/valid, shadow, stage 0, enrollment count, rollback readiness, zero
   Stage 1–4 feature flags, and content/assignment/secret hiding.
5. Use synthetic preview only to inspect the current plan; it must select the
   live legacy control and remain side-effect-free.
6. Observe naturally occurring counters. Do not send test traffic.

Admin inspection must not return or copy enrollment identifiers, assignment
material, candidate prompt content, dynamic messages, or private configuration.

## Release decision

Thresholds are tracked in `docs/prompt-rollout-release-gates.md`. The repository
synthetic fixture is useful only for schema and mutation testing and always yields
`insufficient_evidence`. Promotion requires an approved aggregate artifact plus
all rollback/reset/migration drills. Rollback is immediate by selecting mode
`rollback` for an explicitly enrolled and normally allowed group. It does not
change any unregistered group; disabling rollout is the global emergency action
that restores the current configured path.

### Emergency rollback

1. Set `PROMPT_ROLLOUT_ENABLED=false` in the private deployment environment.
2. Restart `qq-hermes-bridge.service` once.
3. Confirm health and that admin reports rollout disabled/current behavior.

Do not print or copy the private deployment environment into an incident report.

### Stage advancement

This deployment is authorized for Stage 0 only. Stage 1 may be considered only
after a separately approved review of meaningful aggregate shadow evidence and
the tracked release gates. Transitions must be exactly one step; Stage 2–4 cannot
be enabled directly from Stage 0.
