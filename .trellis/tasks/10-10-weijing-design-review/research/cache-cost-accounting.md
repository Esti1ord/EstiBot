# Cache and cost accounting implementation, 2026-10-14

## Goal and scope

Implement the user's requested cache-hit and billing observability; separately
research WeiJing-inspired input optimization. This phase adds observation only,
without altering prompts, limits, tools, persona, triggers or learning cadence.

## Baseline and design

Native traces retained prompt/completion counts but dropped cache information.
Plain text and vision clients discarded provider usage. Runtime character counts
could diagnose input size but could not establish cache discounts or fees.

`model_usage.py` now normalizes DeepSeek and compatible usage, estimates at
explicit endpoint/served-model rates, retains unknown coverage, and stores one
content-free SQLite ledger row per actual HTTP attempt. Observation occurs at
`openai_compat.post_json_with_total_deadline`; the optional synchronous text-client
path has its own single observation. Normalization in response parsing does not
record again. Config labels distinguish answering/editor, summaries/extraction,
ordinary OCR/deep vision, and primary/fallback attempts.

Reported cost and currency remain distinct from estimates. Official DeepSeek
estimates use the 2026-10-14 verified peak-price upper bound, explicitly labelled;
unknown relay rates are never guessed. Served-model usage takes precedence over
a requested alias. Invalid cache splits cannot create discounts. Reasoning is an
output subset. Prices used at the event time remain attached to each ledger row.

## Surfaces and boundaries

The existing admin page adds a manually loaded usage panel and the authenticated
`/admin/model-usage?hours=` endpoint. Reports include coverage, purpose/route
breakdowns, currency-separated cost components and cache hit rate with a known
denominator. Runtime stats use a strict model-usage sanitizer; Prometheus labels
remain fixed and low-cardinality, without route hashes.

No raw chat, prompts, images, credentials, URLs or responses enter the ledger.
It is project-wide accounting with no group identifiers. Existing generation
and deletion semantics are unaffected. No extra provider request or QQ message
is introduced. Ledger/observer failures fail open. Shared pytest config disables
production persistence; dedicated accounting tests use temporary ledgers.

Rollback: set `MODEL_USAGE_ENABLED=false` and restart the service. Existing rows
remain local; no other feature switch changes. The implementation is an
uncommitted workspace change layered over existing user work; no broad reset,
staging, commit or persona rewrite was performed.

## Validation and limits

Tests cover both cache formats, inferred misses, explicit zero versus unknown,
invalid splits/types, exact route pricing, served-model aliases, distinct currency
totals, cost coverage, persistence/restart, concurrent inserts, time filtering,
native/plain/synchronous/vision attempts, bad HTTP usage, cancellation, content-safe
metrics/stats and fail-open storage errors. Existing text, OCR, admin, reply and
budget regression suites are included in verification.

Initial broader verification: 373 tests passed. After additional served-model,
invalid-field and admin-access cases, focused verification: 115 tests passed.
Final related regression verification: **418 passed** (accounting, text clients,
vision/OCR, admin access, runtime stats/metrics, reply actions/budget recovery,
mandatory @, public-evidence continuity and account identity). Search evaluation:
64 cases, overall 1.0, no failures. Package-wide Python compilation, generated
admin JavaScript syntax and `git diff --check` passed.

The full repository suite was attempted, then interrupted after known failures:
1819 passed, 33 failed, 1 skipped in 299.56 seconds. Failures involved prior history
tool text assertions, old profile/group-permission/session contracts and frozen
language-mechanics fixture/lock expectations. A first-failure rerun identified
the old formatted-author assertion against the newer structured history result.
No changes to those features/tests were made to make this accounting change pass;
the full suite is explicitly not reported as green.

The bridge service was restarted after an idle-queue check. `/health` returned
`ok=true`, the authenticated usage endpoint returned `enabled=true` with zero
observation errors, and the generated admin page contained the usage panel.
The first check had no recorded requests yet; no provider/QQ test request was
sent to manufacture live evidence.

Follow-up natural-traffic check observed 5 real requests: 2648 reported input
tokens, 528 output tokens, 5 cache-known calls and 53.02% known-input cache hits.
All five requests had estimates and observation errors remained zero. This is a
small operational wiring check, not an answering-cost baseline or savings claim.
Service finalcheck returned OK=4/WARN=0/FAIL=0, with QQ online and reverse WebSocket
connected.

Local invented benchmark: 200 requests produced exactly 200 ledger rows; record
latency median 1.838 ms, p95 2.260 ms on this machine. This is local observation
overhead, not provider latency or a promise for another disk. Python compilation
and generated admin JavaScript syntax checks passed.

Older cache information cannot be reconstructed from omitted logs. Provider
usage/reporting is incomplete for some errors; unknown requests may have been
billed. Snapshot prices can change; off-peak/holiday discounts and account grants
are not reconstructed. Configured relays require their actual rates. Reported
and estimated totals cannot be summed as one invoice.

## Reference review and next gate

Public fork source and current upstream source were reviewed without executing
either bot. Verified versions and exact source mechanisms are in
`docs/input-optimization-plan.md`. The plan is separate from this implementation.
The next proposed change is stable prompt-prefix ordering with identical
information, evaluated using real cache coverage, uncached input and cost.
Only subsequent independent stages reduce target duplication, evidence payloads,
history sliding and background extraction frequency.
