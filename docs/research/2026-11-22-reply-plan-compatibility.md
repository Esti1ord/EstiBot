# Reply plan simplification — 2026-11-22

The operator requested fewer model obligations after a successful model response
was rejected for nesting a mention inside its reply plan. A vague repair request
repeated the same shape and exhausted the existing protocol repair allowance.

The runtime now requires only the plan point; source refs default to current,
action to answer, and recipient to the current initiator. Recipients may use a
simple directory key. Known delivery fields misplaced inside a plan are moved
without another model request; identical duplicates are accepted, conflicts
remain explicit errors. Existing target/source/participation validation and send
receipts remain. No persona, model route, proactive trigger or group scope changed.

Validation: 272 tests passed in 20.25 seconds across plan compatibility,
controller, social plan, repair, protocol recovery, expression, candidate/runtime,
answer-agent, reply-actions and concise-prompt suites. The new mocked runtime
regression accepts the original failure shape in two calls, with zero repairs
and exactly one correctly addressed send. No real QQ test message was sent.
`git diff --check` passed. Runtime tests used the deployment SQLite LD_PRELOAD.

Rollback: pre-edit production files and two existing tests are in
`/home/roxy/.local/state/qq-hermes-code-backups/20261122-130813-plan-compat/`.
Restore only the affected files, preserving other work, then restart qq-bot.
No commit was created. Unknown fields, ambiguous conflicts and invalid targets
still require correction; model/provider failures are not eliminated by this fix.

Deployment verification: a synthetic two-call GLM-5.3-Flash probe accepted the
new tool schema and plan, then produced a nonempty body without a repair or QQ
send. After queue, worker and inflight counts reached zero, qq-bot.service was
restarted; the service is active and its health endpoint returns `{"ok": true}`.
