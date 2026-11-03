# D20 — Authorized custom-provider text fallback

## Goal and baseline

On 2026-11-03 the user authorized a text backup using the existing custom image
provider's endpoint and credentials, with model selection delegated to the agent.
The baseline is `be14a5f` (storage repair implementation `ec4e9e0`). The primary
provider had repeated HTTP 503 responses. Text fallback was disabled; native
answer dispatch additionally restricted fallback to the official primary vendor.

## Decision and implementation

Select the provider's `gpt-6.1-sol` alias as the backup. Its advertised alias is
not proof of the upstream model identity. Official model documentation fetch
returned HTTP 403; no official price or comparative-quality claim is made.
The provider model listing and small synthetic transport checks establish local
availability and compatibility only, not long-term naturalness or reliability.

Keep the primary model. Enable the existing text fallback switch; reuse the
existing image credential by environment reference. Remove the native-only
vendor restriction and report compatible configuration in the admin API.
Do not add routers, retries, model-selected endpoints or new prompt rules.
The user subsequently specified HTTP 503 as the failover signal. Enable
`MODEL_FALLBACK_503_ONLY=true`: actual integer HTTP 503 is required, not timeout,
other HTTP errors, empty output or protocol-validation failure. Native parent and
worker calls remain on the backup for the current answer after that signal; new
answers start from the primary. No global breaker, timer or probe loop is added.
The option defaults to false for compatibility with other deployments. Session/
tool evidence, source lifetime, time/token/attempt budgets and final-send ownership
remain under their existing owners.

## Privacy, deployment and rollback

The user's explicit authorization permits this existing supplier as text backup.
Preserve group separation, effective deletion, private/proactive switches and
controller enrollment. Synthetic checks contain no real chat data and send no
QQ messages. Endpoint and credentials stay only in private configuration; no
secrets or provider response bodies are recorded here. Supplier pricing is
unverified and must not be reported as free.

The existing fallback switch is the immediate rollback. Private configuration
has a permission-restricted local backup; code can be reverted independently.
Unrelated watchdog and other workspace changes are preserved outside this commit.

## Checks and limitations

Synthetic candidate smoke: four calls succeeded. Short Chinese response 4084 ms;
quoted-message interpretation 4740 ms; tool invocation 3302 ms; tool-result answer
3707 ms. The quoted remark was interpreted as a forwarded sentence, and the
arithmetic result matched the supplied tool result. These are compatibility
examples, not a naturalness benchmark or provider comparison.

Targeted automated regressions: 270 passed, zero failures/errors/skips, exit 0.
The retained invocation covers the 503 policy, native answer loop, HTTP text
transport, admin routes/status, configuration, subagent runtime/budgets,
controller runtime, failure notices and context isolation. A final whitespace
cleanup and equivalent local-expression split also passed compile and diff
checks. This is targeted evidence, not a full-suite pass. Earlier pre-503 and
intermediate checks passed 197 and 269 tests respectively.

Private configuration now selects the tested backup, enables fallback and the
503-only policy, and references the existing image-provider credential. No
primary/image settings or speech switches changed. Rollout verification follows
in the deployment record; no synthetic QQ messages are sent.
Implementation commit: `bfa5763`.
Next checkpoint: observe actual failover outcomes and costs; no proactive speech,
model comparison campaign or additional routing variable is authorized by this
configuration change alone.

## Deployment verification

Restarted the existing service at 17:11:29 CST on 2026-11-03 after confirming no
queued/inflight replies. Four read-only samples from 17:11:59 to 17:12:45 showed
healthy HTTP/admin endpoints, online QQ connection, fresh heartbeat and zero
automatic restarts. Runtime reports `gpt-6.1-sol`, fallback enabled, trigger
`http_503`, and native fallback support. The single enrolled context-stage group
and non-enrolled controller exclusion remain intact; private messages and both
proactive switches remain disabled.

Private-file comparison confirms only the authorized fallback settings changed.
No startup traceback, watchdog timeout or automatic-restart marker was observed.
There were no natural model calls during this short window, so production 503
failover has not yet been observed. Live evidence is the four synthetic supplier
calls; actual 503 handoff/pinning and budget behavior are covered by mocked tests.
The rollback switch is `MODEL_FALLBACK_ENABLED=false` followed by a service
restart; the preceding private configuration is also retained locally with mode
0600. Do not restore unrelated workspace changes when rolling back this change.
