# D3: model-owned delegation controlled test rollout (2026-10-28)

## Goal and authorization

Enable the D2i model-owned delegation policy in the existing authorized test
group. The user explicitly instructed deployment after verification. This is a
limited operational trial, not a declaration that the original quality/resource
release gates passed. Do not expand enrollment or enable private/proactive speech.

## Baseline and single variable

Candidate code: `bd99ec8`; worker repair: `f00f141`. Before deployment,
SUBAGENT_ENABLED and SUBAGENT_GROUP_IDS were absent from both the private .env
and running process, yielding disabled / zero enrolled groups. The only changed
configuration is enabling this capability for one existing test group. Models
choose whether to delegate and the task, selected context and available tools.
No forced invocation, keyword dispatch, new provider or broader permissions.

## Verification and existing work

D2i: 167 tests passed across 11 modules in `/tmp/subagent-d2i-checkpoint`.
Immediately before deployment all 623 source hashes still match that manifest.
The shared runtime's existing uncommitted watchdog integration was reviewed;
its runtime modification predates the already running service's start time.
Its additional 14 tests pass in `/tmp/subagent-d3-watchdog`. Preserve these
unrelated files and do not include them in the deployment documentation commit.

## Limits and unresolved evidence

One worker/request, three worker rounds, 6144 worker output tokens, 45 seconds;
shared request ceilings remain 11 attempts and 24 tool calls. Parent settings
remain eight rounds and a 150-second deadline. Workers cannot send QQ messages,
write memories, execute code or access other groups. Parent owns final speech.
Deletion/source validity, SSRF checks and existing cost/time bounds remain.

Earlier zero-autonomous-selection studies, D2c failures and the aborted D2g run
remain frozen. D2f exceeded original resource gates (P95 latency 2.055x and
median estimated cost 3.211x); D2g's 47/48 completion only establishes improved
worker protocol reliability. Human fields remain unfilled. D2i has no new paid
model-selection study. This trial cannot establish answer quality or beneficial
autonomous selection until natural requests are observed and reviewed.

## Deployment, observation and rollback

Back up private configuration with mode 0600 outside Git. Modify only the two
SUBAGENT keys, checking duplicates and preservation of all other configuration.
Restart `qq-bot.service`; verify health, enrollment, other-group exclusion,
unchanged routing/budgets and disabled proactive speech via local admin state.
Do not send diagnostic QQ messages. Observe natural requests and content-safe
worker/parent status, latency and budget summaries.

Rollback: restore the two keys to absent (or set SUBAGENT_ENABLED=false) and
restart the same service. Verify disabled/healthy state. There is no database
migration or persistent task queue. Preserve subsequent unrelated config edits;
do not blindly restore the whole backup. Broader rollout needs separate review
of real answer quality, autonomy and resource use; no automatic group expansion.

## Actual deployment result

Completed at 2026-10-28 21:42 CST. Private configuration backup:
`/tmp/subagent-d3-rollback-sv2h11yv/env.before` (0600 in a 0700 directory).
Only the two previously absent SUBAGENT keys were added; parsed values for all
other settings are unchanged. The service restarted at 21:41:35 CST.

Post-restart `/health` is healthy; local admin state confirms enabled=true,
scope_group_count=1, authorized test-group eligible=true, a non-enrolled group
eligible=false. Running process environment confirms the exact single-group
enrollment. Private-message exclusion is covered by the unchanged runtime
regression tests. Model routing, direct-answer budgets, subagent limits and
safety summaries match the pre-restart state; proactive remains false.
QQ reverse connection is enabled and connected; service is active with zero
automatic restarts. Safe local snapshots: `/tmp/subagent-d3-before.json` and
`/tmp/subagent-d3-after.json`. No synthetic QQ message or model call was sent.
The post-restart journal check found startup completion and zero ERROR,
CRITICAL or Traceback lines in 332 lines; no subagent task had yet been recorded.

Actual autonomous use, answer quality and resource benefit remain unverified
in natural traffic at this checkpoint. The next step is observation of naturally
arriving requests and human review, not another behavior variable or enrollment
expansion. Rollback code baseline remains `bd99ec8` with enrollment disabled.
