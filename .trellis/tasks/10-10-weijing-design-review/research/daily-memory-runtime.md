# Daily temporal-memory runtime

## Goal, baseline and authorization

Connect the prepared assertion owner to daily model organization, preserve raw
archives as an independent owner, and make inference/retrieval operational without
adding a serial provider call to ordinary replies. This completes the runtime
part of the approved temporal-memory design; it is not a participation/persona
experiment or the deferred main-answer token optimization.

Baseline: the dirty working tree after the local-only implementation recorded in
`temporal-assertions-and-daily-organization.md` (191 tests). The user subsequently
explicitly confirmed all-group nightly original-history processing with the
configured model API, then emphasized that retained originals and extracted facts
are different data. The earlier automatic-review rejection remains in that
previous record; the authorization blocker is now resolved.

No new task/skill ceremony or unrelated rollback of existing edits was performed.

## Implementation and design decisions

- A single async coordinator runs daily at 02:30 Asia/Shanghai, with startup
  catch-up and dynamic discovery of registered groups. Groups remain isolated.
- Read chronological archive batches (64 records, with an input-character fuse)
  and changed legacy facts with separate durable cursors. Original files are read
  only. Processing progress, assertion decay and assertion deletion do not prune
  or overwrite original records.
- The model chooses useful facts, custom predicates, assumptions and inferences;
  empty output is valid. No topic or group veto/classifier was introduced.
- Atomic plans/cursors reject stale input and recheck history exclusions. Provider
  failures keep the last successful cursor and use a retry cooldown. Daily paid
  call reservations persist before remote work so restarting cannot reset costs.
  Work remaining at a resource bound is retained for a later occurrence.
- Shutdown cancels the worker and checks its stop condition before committing;
  an already-started HTTP call remains bounded by its own request timeout.
- A discovered identity mismatch was corrected: fact keys and episodic keys use
  different HMAC namespaces. Original roots now use the history keyer; aliases
  in existing `index_state` map legacy roots/account labels. QQ and context-label
  fact queries resolve to the appropriate fact subject. Missing message IDs use
  stable per-record source anchors rather than collapsing to one empty ID.
- Retain full evidence in the DB, but send compact known-proposition references
  and source views to daily planning. This prevents repeated evidence/root arrays
  from growing each subsequent request. The raw archive remains complete.
- Use the configured group text route with purpose `memory_organization`, a
  separate deadline and explicit 16384-token structured output budget. The prior
  standard 4096-token cap was audited and bypassed via an explicit transport
  parameter for this job. Existing direct-answer defaults remain unchanged.
- Actual cache/cost observations use the existing ledger; the dashboard labels
  these calls as daily facts/inference. Admin state exposes aggregate job health.
- A real invented smoke exposed non-JSON output despite prompt instructions.
  Nightly requests now explicitly request JSON-object response mode, followed by
  the same strict schema/evidence checks. Ordinary text transport remains in its
  existing response mode. Fixed read/provider/validation-commit error counters
  distinguish failures without retaining exception strings or model content.

## Boundaries and rollback

Global feature configuration is uniform for all groups. Existing credentials,
history-deletion overlays, group isolation and resource bounds remain. This job
does not send QQ messages, modify personas, change proactive speech, or delete
archive files. Disabling `MEMORY_ORGANIZATION_ENABLED` and restarting stops future
nightly work while retaining raw archives and learned memory.

Before deployment, use SQLite's consistent backup for each existing fact store.
The additive v1-to-v2 migration preserves all existing observations and validates
both schema versions transactionally. No automatic downgrade or destructive
database recreation is allowed. Preserve only scoped source changes for rollback;
the working tree contains extensive earlier unrelated modifications. No commit
has been created.

## Verification and results

Invented fixtures cover schedule/catch-up, empty input without model work,
restart-persistent budgets, failed-batch checkpoints, partial success and resume,
provider cancellation, new-group discovery/isolation, original-file preservation,
raw-history readability after fact deletion, differing identity namespaces,
QQ/context-label lookup, no-message-ID anchors, request output override, lifespan
shutdown, and real ledger cache/cost categorization using a mocked transport.

The first broader run passed 351 tests and exposed an older history error-message
wording mismatch. The date-format error now names the format explicitly; no query
behavior changed. The next consolidated run passed **352 tests in 23.07 seconds**.
Final targeted, live-smoke and production results are recorded below.

Preflight confirmed four existing v1 fact databases, a running/online bridge and
zero pending reply work. No raw runtime text, identities, provider credentials or
model output is copied into this document.

The final combined regression run passed **392 tests in 26.29 seconds**, including
model-client transport, actual request JSON mode/output budget, and the prior
memory/history/reply coverage. `git diff --check` passed. Two invented live
requests timed out at the 90-second deadline; another returned in 4.8 seconds but
failed JSON parsing before the response-mode fix. These negative observations
are retained; successful authentication/connectivity is not completion evidence.

Production backups used SQLite consistent copies for all four pre-existing
databases, with integrity checks. A scoped source snapshot and private preflight
observation-key inventory were retained before deployment. The bridge service
was restarted on 2026-10-15, without restarting NapCat or sending a QQ test
message. Initial health reported running/connected/online and an enabled active
daily worker at the configured 02:30 schedule. The first migrated store preserved
every preflight observation; other stores migrate lazily as their group is read.
Final aggregate migration and first-batch results follow below.

All four pre-existing stores were subsequently initialized to v2. Every store
passed `PRAGMA integrity_check`, and the complete preflight observation-key set
remained present (21,511 observations total before deployment). The live worker
successfully validated and committed an empty model plan for its first small
batch, while subsequent nonempty batches encountered provider deadlines without
advancing failed cursors. Nonempty assertion/inference persistence is still being
checked; empty-plan success is not evidence of semantic inference quality.

A final invented format-control request used the same prompt/route/budget with
JSON mode disabled; it also timed out at 90 seconds. Concurrent legacy extraction
requests were timing out as well. There is therefore no evidence that JSON mode
causes the provider deadlines, and the JSON mode fix is retained. No repeated
smoke retries, larger timeout, provider/model change or QQ test message was added.
At the last health check the live worker had reserved six calls, committed one
empty complete batch and counted four provider failures, with the next request
still active. No nonempty assertion was yet persisted. Failed cursors remain
unchanged, and durable budgets/cooldowns govern subsequent background retries.
Runtime and QQ connection remained running/connected/online. Semantic live
validation of nonempty assertions/inferences remains limited by these provider
failures; the 392 passing tests use invented local/mocked inference fixtures.

Rollback assets: consistent database copies named
`background_facts.pre-temporal-20261015-114551.sqlite3` alongside the four original
stores, plus the private scoped source snapshot under
`logs/backups/temporal-deploy-20261015-114551`. They are local operator assets, not
committed research data. No commit was created in the extensively dirty workspace.
The earlier 11:36 backups are retained. A schema-v1 backup is only usable with its
matching old source; do not open a v2 store writable from old code.

## Limitations and next observations

Semantic correctness still depends on the model; scores are not calibrated truth
probabilities. The scheduler is not an automated theorem prover. Inferences use
provided premises and explicit rule assumptions; external verification can still
be performed through the existing answer-time web tools. Unknown/unresolvable
legacy identity is preserved by the old owner rather than invented. First-time
backfill is incremental and may span daily occurrences under the cost fuse.

Observe natural inference quality, correction behavior and the separate daily
usage purpose before tuning costs or the unrelated main-answer input plan.
