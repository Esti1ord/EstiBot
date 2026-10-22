# Functional review release: 2026-10-23

The user explicitly authorized committing the code, restarting the service and
deploying after the local final audit. This supersedes the earlier local-only
checkpoint for this release. No private/proactive switch or private configuration
was changed. No synthetic QQ message, live model call or search was sent as a
release probe; normal authorized service work resumed on startup.

## Commits and scope

- Baseline: `3bc9dd88236f890ed373e4fce3afad9e8a9a523b`. Checkpoints the
  pre-existing bridge/runtime assets, tests and backend contracts required to
  reproduce this release. Review-owned changes were reversed in a disposable
  copy for this commit; the live working files were never reversed.
- Functional fixes: `c0175f7a44fc4bb5ad239d46cf3451be0f85d964`. All review
  stages, source/test contract alignment and independent evidence.
- Deployment follow-up: `7e57c61beabfa0b1920a9ee82401ee6dc128a7ca`.
  Bounded admin-state diagnostics and late-error observation, with 56 passing
  regressions. See admin-responsiveness.md for the initial failed final check.
- This record retains initial observations and final hotfix verification separately.

The repository's prior HEAD was
`df8b33e`; it did not contain the existing working deployment's full dependency
set, so it is not the rollback baseline for this release. Existing unrelated
documents, deployment templates, agent settings and other task work remain
uncommitted and untouched. Private .env, groups, logs and local runtime data
were excluded. Four credential-shaped matches were confirmed as invented
secret-rejection/redaction fixtures; no live credential was committed.

## Preflight

All 73 audited file hashes matched before deployment. All bridge and test source
was committed; no remaining dirty/untracked code under those directories.
The preceding full and targeted tests remain as recorded in final-audit/.
An additional release set passed 66/66: boot deployment, lifecycle observations,
context lifecycle, optional assist and episodic projection recovery.

Before restart: health OK, group reply queue and workers empty, QQ connected and
online, private and proactive speech disabled. The currently installed user
unit already points at this workspace through start-bridge.sh; no unit install
or daemon-reload was necessary.

## Initial deployment and later blocking observation

Executed `systemctl --user restart qq-bot.service` successfully at approximately
00:44 Asia/Shanghai. PID changed from 3129674 to 608351 with a new invocation ID.
After more than 90 seconds: active/running, exit status 0, zero automatic restarts,
HTTP health OK, QQ reverse WebSocket connected and account online.
Reply queue/active workers/direct/proactive inflight counts were all zero.
Private and proactive speech remained disabled.

Search v2 reports available, primary/assist/fallback locally ready and page fetch
ready. This is configuration/readiness evidence, not a remote authentication or
provider-result test. Prompt rollout stayed disabled and its policy validity
changed from false to true with the renderer contract repair.

Projection recovery coordinator is enabled and processing the normal startup
backlog; its error counter was zero in the health snapshot. The older 14
legacy_unknown records remain explicitly classified; no unsafe retry of unknown
rejections was introduced. This snapshot does not establish a recovery-success
rate or model-answer quality.

The first invocation passed these checks, but a later admin/state request and
then health requests timed out. The route synchronously built storage diagnostics
on the event loop. The exact slow subcall was not established. The release was
held, the route moved to the existing bounded admin worker owner, and 56 related
regressions passed before a second restart. Initial positive and negative
evidence is retained; final verification is recorded separately below.

Startup journal inspection persisted only fixed counts/statuses, not raw journal
messages or chat content. An automatic approval review rejected attaching gdb
because of production pause/memory risks; no debugger or process-memory
inspection was performed. Diagnosis and repair used source, logs and
event-controlled synthetic regressions instead.

## Evidence and rollback

`deployment.json`, `post-restart-health.json`, `startup-log-summary.json` and
`smoke-verification.json` retain content-safe checks. Original review, baseline
failures and phase rollback patches are unchanged; 18 historical frozen research
failures remain documented.

Code rollback baseline is `3bc9dd8`; review `git diff 3bc9dd8 c0175f7 --
qq_hermes_bridge/ .env.example` before reverting only those source changes.
Preserve any later user edits first. The actual private .env and data stores were
not migrated; old/new recovery metadata read/write compatibility was tested.
After any rollback, compile, restart the same unit and repeat health/QQ checks.
Do not reset the repository or discard unrelated dirty work. No rollback was
needed or performed for this healthy release.


## Final hotfix deployment verification

The first blocked process did not finish graceful shutdown within the installed
90-second stop timeout. Systemd terminated it and completed the requested
restart; no manual debugger attach or signal bypass was used. This failed first
invocation remains recorded in restart-lifecycle-summary.json and deployment.json.

Final code: `7e57c61`, on top of baseline `3bc9dd8` and functional fixes
`c0175f7`. New PID 676013 / new invocation is active/running with zero automatic
restarts. At 150, 162, 174 and 186 seconds uptime, concurrent health and admin
queries returned HTTP 200; health took at most 51ms and admin at most 79ms.
QQ remained connected/online, reply queues empty, private/proactive disabled.
Current-invocation startup log has zero tracebacks and ERROR/CRITICAL lines.

Full observations are in sustained-health.json, final-verification.json,
hotfix-startup-log-summary.json and deployed-source-hashes.json. The 56 hotfix
regressions supplement the earlier 66 release smoke tests; counts overlap and
are not a new complete-suite total. Initial failed checks are preserved.

The original 73-file audit describes the pre-release snapshot. The only product
change after it is runtime admin responsiveness plus its new regression file.
The final source manifest captures those differences; later record/spec edits
do not change running code. No source/test changes remain uncommitted.

The deployment is now accepted as healthy within these observed local checks.
Longer-term recovery success and answer quality require natural traffic.
