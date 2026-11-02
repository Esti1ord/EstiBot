# D18: concise instructions in the enrolled conversation loop

Date: 2026-11-02. Baseline: `d6a3dd6` plus the existing unrelated workspace
changes recorded in D17. The user requested a prompt audit, removal of redundant
restrictions, and the simplest useful instructions. This directly addresses the
current reply-generation behavior. No new research variable beyond prompt prose
and its scoped assembly is introduced.

## Scope and hypothesis

Repeated voice, answer organization, context, evidence and tool handbooks were
stacked in the same request. Several prescribed avoiding questions, suggestions,
summaries and detailed explanations regardless of role. Consolidating them may
reduce competing instructions. This is a hypothesis, not a measured improvement
in naturalness or factual accuracy.

Only the existing enrolled controller receives the concise common/delegation
policies. Administrator role/base configuration is preserved. Ordinary groups,
private/proactive switches, scope, model routing, budgets, tools and schemas are
unchanged. The source view and expression handoff retain their existing scope.
Inactive editor/language-stage instructions and ordinary-group legacy policies
are intentionally retained for compatibility.

## Implementation and decisions

- Keep one short common instruction for current context, role, attribution,
  factual conditions, model-owned tools and final output. Remove repeated style
  prohibitions and detailed case lists. Unknown fields do not become a mandatory
  spoken checklist; no output word filter is added.
- Preserve real platform at as a speech obligation without imposing topic or
  addressee. Keep the existing separate ordinary/name-candidate reminders and
  admission behavior. Quoted speakers remain distinct from the current sender.
- Shorten the controller protocol, view legend and post-plan handoff. Planning,
  reading, one return to reading, replanning and body validation are unchanged.
- Preserve model-owned delegation and its four useful categories: multi-source
  investigation, long reading, group-history timelines and independent analysis.
  Worker-local references, parent judgment and shared spending remain explicit.
- Replace only a complete recognized compiler prefix after controller admission.
  Ordered optional blocks are matched before the base/role boundary; the suffix
  is preserved exactly. Unknown prefixes remain intact. This avoids changing
  source selection during compilation or global replacements in role text.
- The offline subagent workflow runner now references the actual concise policy
  for treatment removal and manifest accounting. Frozen source validation still
  rejects historical artifacts under changed source; no old results are revised.

## Instruction size

Measured character counts use the same synthetic composition with typed focus,
evidence, bundled role and delegation enabled. Counts exclude administrator role
text, sources, catalogs, schemas and per-turn reminders; these are not whole
request token or latency measurements.

| Host instructions | Before | After | Reduction |
| --- | ---: | ---: | ---: |
| System instructions, default role | 7291 | 1321 | 81.9% |
| System instructions, complete custom role | 6728 | 1321 | 80.4% |
| Information view legend | 400 | 203 | 49.3% |
| Expression handoff | 281 | 112 | 60.1% |

The local aggregate measurement is `/tmp/esti-concise-prompts-metrics.json`.

## Validation and limitations

Initial scoped verification: 112 passed. Expanded verification initially found
640 passed and four failures: three assertions required the former handoff
wording, and one exposed the offline workflow runner's stale policy reference.
The wording assertion and actual workflow reference were corrected; these
failures are retained in `/tmp/esti-concise-prompts-regression-02/`.

Final affected-module verification: **644 passed, 0 failed, 0 errors, 0 skipped**,
exit code 0, totals matched, in `/tmp/esti-concise-prompts-regression-03/`.
The exact command and selected test paths are in `manifest.json`; reproduction
uses `./venv/bin/python scripts/verify-tests.py --output-dir NEW_DIRECTORY`
followed by those paths. The verifier writes source hashes, JUnit and result
counts. New tests cover actual model request composition, role literals that
duplicate host policies, idempotence, unknown prefixes, source preservation and
real-at tool exposure. Existing tests cover group fallback, optional silence,
name candidates, budgets, attribution, replanning and actual worker execution.

No private chat replay, paid provider comparison or diagnostic QQ message is
used. Scripted outputs verify wiring, not model comprehension. D8/D15 attribution
and unsupported-expansion negatives remain relevant. D17's full-suite baseline
has 18 frozen failures and one skip; this change does not claim those are fixed.

## Deployment, rollback and next observation

Deployment uses the existing authorized test-group rollout and shared-service
restart, after idle, source-manifest and configuration checks. No configuration
or storage migrations are required. Rollback is the inverse of this change's
explicit file patch, checked before application, followed by the same restart;
do not reset the workspace or include unrelated watchdog/configuration changes.

Next observe spontaneous replies for attribution, factual consistency, tone and
protocol completion. Mechanical success is not permission to expand groups or
restore proactive speech. Implementation and health results follow below.

Preflight passed: service/QQ healthy, all reply counters idle, controller scope
and stage unchanged, configuration digest and tested Python source manifest
matched, budgets unchanged. Before this manual rollout the service already had
one automatic restart, with an exit-code failure and recovery at 23:08:47 local
time. A bounded journal check found no watchdog/timeout/traceback marker in that
window. This existing observation is retained; its cause is not established by
the prompt change and must not be described as a clean pre-rollout uptime period.

Implementation commit: **`d95a90d`**. The inverse runtime patch passed
`git apply --reverse --check` and is saved as
`/tmp/esti-concise-prompts-rollout-20261102/rollback.patch`.

The authorized shared service restarted at **23:39:03 CST**, loading the tested
workspace. Final short check at **23:41:10 CST**, 127 seconds after the restart
request: health OK, service active/running, QQ connected/online with a fresh
heartbeat, no automatic restart, availability recording with zero errors.
The enrolled controller remains at the context stage with one eligible group;
the outside-group negative check remains ineligible. Private messages and both
proactive entry points remain off. Model/worker budgets, private configuration
digest and all tested Python source hashes match the preflight snapshot.

568 post-restart journal entries contained one startup completion and zero
ERROR/CRITICAL severity, Traceback, watchdog-timeout or automatic-restart
markers. Count severity markers explicitly: lowercase `error_count` fields in
ordinary status logging are not ERROR records. This is a short health check,
not long-term reliability or naturalness acceptance. No diagnostic QQ message
or additional provider trial was sent. Safe snapshots are in
`/tmp/esti-concise-prompts-rollout-20261102/`.
