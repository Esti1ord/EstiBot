# Quota optimization — 2026-10-17

Implements the measured priorities in the October 16 billing audit and the input
optimization plan. The answer model/editor remain Pro; background facts,
summaries and nightly organization use a separately configurable Flash route.
The production extraction wait changes from 150 ms to 3000 ms. It affects only
asynchronous learning; original inbound/outbound archiving remains immediate.

Nightly organization now uses short request-local identity/source bindings,
compact JSON and a full schema example. It preserves supported facts when an
inference lacks a rule/premise, counts dropped inferences, weakens assumptions to
hypotheses, and keeps strict original-quote/account/storage validation. Repeated
invalid batches shrink durably instead of paying for the same oversized input;
two identical minimum-batch failures stop that fingerprint for the current day.
Existing call reservations, cooldowns and cursors remain authoritative.

Changing current-member data follows history. Delivery catalogues point only
to fully visible numbered originals; other messages retain previews. Historical
public evidence retains full stored capsules but projects short excerpts;
`read_evidence` expands the saved local excerpt without a fresh external lookup.
`read_url` remains available for freshness/full-page needs. Context uses the
existing 90–99-message block before ten-turn compaction, including cache restore.
Character/message budgets can still evict old units; archives remain queryable.

## Measurements and limits

Synthetic fixture: 30 chronological turns, six historical public findings,
unchanged history with a different current account:

| Measurement | Before | After |
| --- | ---: | ---: |
| Transcript characters | 22,210 | 18,160 |
| Delivery catalogue characters | 5,440 | 3,144 |
| Shared-prefix characters | 1,989 | 11,133 |

These are deterministic character measurements, not token/cache/billing results.
The fixture has not been selected from private conversations. Short unnumbered
assistant bodies retain delivery previews, and character-budget eviction can
still reduce prefix reuse. One unchanged round of main answers need not show
the same savings as a tool-heavy answer.

Three invented-message live smoke checks used Flash: nightly JSON validated and
stored three assertions (1516 input/625 output tokens, no truncation); background
extraction passed schema and retained an attributed preference (141 output);
summary retained an explicit correction (14 output). The earlier four-message
nightly baseline produced 1300 output tokens and failed storage; its compact
intermediate produced 605 but still lacked a rule definition. These small
checks demonstrate transport/schema/grounding, not broad model-quality parity.
No private messages were replayed for model benchmarking.

Focused initial regression: 561 passed. Subsequent additions cover window
restore, routing, saved-evidence pagination, alias binding, safe inference
retention and durable invalid-batch suppression. Two pre-existing capacity tests
still expected the former plain-text history protocol; assertions now inspect
the current JSON author/account/excerpt fields and keep deletion checks.
Final command results and deployment are recorded in the phase records under
`.trellis/tasks/10-10-weijing-design-review/research/`.

No invoice savings are claimed. Compare full post-rollout periods on equivalent
model/activity segments: uncached input per answer, cache coverage and ratio,
purpose-level estimated cost, nightly committed assertions vs failed calls,
learning calls per inbound message, latency, and correction/attribution quality.
Keep the existing cost ledger and dated pricing assumptions. Do not sum provider
charges with estimates or compare a partial day with a full day.

Rollback copies of the pre-change production modules and environment are in the
ignored local `backups/quota-optimization-2026-10-17/` directory; these preserve
the user's uncommitted work. Clearing `AUXILIARY_MODEL` restores background
routing to the primary model, and resetting the extraction wait restores its
previous scheduling. Database additions use the existing index-state table and
require no schema downgrade. Restore modules together for a complete rollback.
