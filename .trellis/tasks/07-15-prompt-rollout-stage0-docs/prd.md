# Prompt Rollout Stage 0 Deployment and Project Documentation

## Objective

Record and verify the authorized live deployment of the completed prompt stack,
enable metadata-only stage 0 shadow for the current default target group, and
update the repository's public architecture and operations documentation so it
matches the implemented Phase 0–10 system.

## Live deployment scope

1. Restart the user systemd bridge service once with rollout disabled and verify
   health, queue state, new admin rollout schema, and exact disabled configuration.
2. Add a private local rollout configuration with a dedicated random HMAC secret,
   one current default target group, `mode=shadow`, `stage=0`, pinned legacy live
   control, and social_v2 metadata-only treatment composition.
3. Run offline validate, shadow-readiness, and rollback drill before restart.
4. Restart and verify health, valid/enrolled counts, rollback readiness, zero
   learned/session/user/feedback feature flags, and a side-effect-free synthetic
   current-plan preview using the live legacy control.
5. Do not send synthetic QQ/OneBot/model/search traffic. Observe only naturally
   occurring aggregate rollout counters.
6. Do not advance beyond stage 0 in this task.

## Documentation scope

1. Update `README.md` architecture, directory tree, prompt pipeline, learning
   lifetimes, naturalness guard, feedback/admin controls, rollout stages, service
   deployment, validation commands, and documentation links.
2. Create canonical `docs/codegraph.md` showing module ownership and direct/
   proactive/search/style/admin/rollout data flow, trust boundaries, persistence,
   external calls, shared resolvers, and rollback paths.
3. Update rollout operations, release gates, implementation audit, prompt plan,
   and relevant architecture/spec documentation with the real stage 0 deployment
   state and exact limits.
4. Add a short documentation index if needed so major architecture/search/prompt/
   operations documents are discoverable.
5. Document that the live service uses stage 0 legacy control and metadata-only
   social_v2 shadow; no claim of improvement or human acceptance is allowed yet.
6. Never include actual group IDs, HMAC secret, credentials, endpoints, queries,
   prompts, replies, chat content, database paths, or private runtime values.
7. Preserve the three unrelated untracked user research documents unchanged.

## Verification

- Markdown/codegraph content matches current module names and rollout behavior.
- README and docs contain no old hash/random style-selector claim.
- Documentation states shadow uses one search/model/send path and no shadow model.
- Live admin state is content-safe and reports valid stage 0 shadow/rollback ready.
- Naturally occurring observations, if any, show only aggregate fixed fields.
- Full suite, strict search evaluator, prompt rollout focused tests, compile, shell,
  diff, link/path/static privacy scans, and service health pass after doc changes.

## Rollback

Set `PROMPT_ROLLOUT_ENABLED=false` in the private local environment and restart
the same user service. This task must document but not exercise later stages.

## Verification status (2026-07-15)

- [x] User systemd service restarted first with rollout disabled, then with valid
  stage 0 shadow configuration for one allowed/enrolled default target group.
- [x] Health, queue state, admin rollout schema, rollback readiness, and synthetic
  current-plan preview verified: legacy live control, stage 0, all four adaptive
  layers off, side-effect-free and content-hidden.
- [x] Offline validate, shadow-readiness, and rollback drill passed with zero
  network calls before activation.
- [x] Final anonymous live snapshot recorded 23 shadow successes, 0 shadow
  failures, 22 direct accepts, 1 retry, 0 direct failures, no false-refusal/
  privacy/safety/artifact/transport failures, and smaller treatment prompts in
  all 23 comparisons. Release gate correctly remains `insufficient_evidence`.
- [x] README, canonical CodeGraph, docs index, rollout operations/gates, audit,
  main plan, architecture/spec references, and documentation consistency tests
  updated without identifiers, secrets, content, or private paths.
- [x] Documentation/rollout/admin focused tests passed (`113 passed`); full suite
  passed (`1539 passed`); search, chat naturalness, guard, and feedback evaluators
  passed; compile, shell, diff, Trellis, links, and privacy scans passed.
