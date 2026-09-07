# Phase 02: user-authorized direct identity rollout

## Authorization, goal and baseline

On September 7 the user authorized direct production rollout and evaluation
through actual operation, without an additional offline effect-test phase.
This supersedes Phase 01's proposed pre-release paired generation gate: it is
waived, not passed. Baseline implementation: `306fe35`; record: `e7cb228`.
The sole visible variable is the bounded self-alias/statement-ownership unit,
intended to reduce self/other attribution errors.

## Deployment conditions and design

The private registry contains exactly three authorized groups. One is enrolled
in the old Stage 0 compiler Shadow: live legacy renderer/legacy reply strategy;
the other two use current social_v2/reply_brief. Phase 01 excluded pinned paths,
so an environment switch alone would miss the first group.

Pause the old Shadow through existing experiment mode at zero percent. Keep
Stage 0, secret, enrollment, renderers, strategies, feature flags and rollback
generation. Advance config/control generation from 1 to 2 to separate this
deployment from historical comparison evidence. Do not declare that old
experiment successful or merge its observations.

Extend identity eligibility only to a typed, non-Shadow Stage 0 experiment
control plan while the configured experiment percentage is exactly zero.
Pinned Shadow, treatment, positive-percentage experiments and rollback remain
excluded. Explicit enablement and both group allowlists still apply. Both
routes use the same adapter. No OCR, search, model, participation, style,
transport or storage changes are introduced.

## Verification and live evaluation

Deployment checks: syntax, effective configuration/routing, process restart,
service and OneBot health. No new generated-output comparison, private image
replay, sealed fixture, provider probe or artificial QQ message. Maintain
invented gate regressions, but do not use unit results as dialogue evidence.
Observe natural identity failures before changing the next semantic variable.

Check the running process environment without printing secrets, its startup
path and content-safe health. Derive both routes' eligibility from that exact
configuration. Local derivation does not prove a natural live reply already
used the unit: record this limitation rather than claiming measured improvement.

## Privacy, rollback and limitations

Keep group identifiers and aliases in private configuration, not this record.
No raw chat, prompts, tokens or URLs. Preserve unrelated changes. Existing
uncommitted runtime imports load on restart: this is a workspace deployment,
not a clean release-artifact certification.

Immediate rollback: `SPEAKER_IDENTITY_PROMPT_ENABLED=false` and service restart.
Full previous deployment restoration also resets mode to shadow and config/
control generations to 1, with identity disabled. Keep rollback generation and
all renderers/strategies unchanged. No data migration/deletion. Service failure
or worsening ownership mistakes warrants disabling this unit, not silently
adding another semantic variable.

## Results and checkpoint

Implementation checkpoint: `fed0761` (`fix: enable identity grounding on paused
compiler control`). Phase 01 had 145 passing contract tests, which do not
validate this phase's new gate or establish language quality. Initial read-only
probe used nonexistent `settings.config`; corrected to `settings.policy` before
any configuration change. Effective existing policy and secret were valid.

Private configuration enabled identity for all three authorized groups and
changed only the compiler comparison mode and config/control generations as
described above. `systemctl --user restart qq-bot.service` succeeded at
2026-09-07 15:45:26 Asia/Shanghai; service state was active/running.

Checks and results:

- Before restart, parsed runtime syntax and evaluated its exact identity adapter
  with the real configuration and pure rollout resolver: all six group/route
  combinations eligible, expected renderer/strategy pairs preserved, no compiler
  Shadow enabled. No whole runtime import, send or provider generation involved.
- After restart, repeated that derivation from the actual process environment:
  three allowed groups, six eligible combinations, config/control generation 2,
  rollback generation 1, and the expected unchanged renderers/strategies.
- Authenticated local bridge health returned `ok=true`. OneBot `get_status`
  returned status ok, online true, good true. Only these safe fields were emitted.
- `./venv/bin/python -m py_compile qq_hermes_bridge/runtime.py
  tests/test_speaker_identity_runtime.py`, `git diff --check`, staged diff check
  and task context validation passed. No standalone linter/typechecker applied.
- Added six invented regression cases for direct/proactive zero-percent Stage 0
  admission, positive-percent/later-stage rejection and exact switch rollback.
  They were syntax-checked, not executed in this turn, per the user's direction
  to omit a separate test phase. No new pytest pass count is claimed.

The live service is enabled and healthy; no generated-output improvement or
observed natural reply using the new unit has yet been established. Environment
derivation proves deployment eligibility, not end-to-end language adherence.
Keep the task active for natural-flow review rather than declaring the broader
identity/ownership roadmap complete. Subsequent changes should address observed
remaining attribution failures before advancing the next semantic variable.

Only owned hunks in shared runtime/example configuration were committed; all
unrelated WIP remains untouched, and the private environment file is not staged.
