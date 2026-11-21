# Stat last-success model card — 2026-11-21

## Requested behavior

The operator requested only the last successful text, vision and drawing model,
with no separate fallback list or other status fields. Both slash command and
native stat tool share this display in every admitted group.

## Implementation

Reuse the usage_calls SQLite ledger. Query the latest outcome=ok and
response_state=valid row for each capability, ordered by timestamp then rowid.
Text includes actual chat calls/retries/fallbacks; exclude polish, memory,
summary, worker and test purposes. Vision includes OCR and deep recognition;
drawing includes image_generation. Later failed or invalid calls do not replace
successful calls. This is provider-success history, not confirmed QQ delivery.

Persist sanitized model_name in relevant successful SQLite rows so future
configuration changes and restarts retain labels. Passive usage events remain
unchanged. Historical hash-only rows can resolve against current configuration;
unresolvable historical labels are explicitly unknown, never replaced with an
unobserved configured model. No schema migration or provider probe is needed.

Stat keeps the existing two-second off-loop bounded reader. Remove obsolete
fallback-percent log scans and old status rendering. Admin health/availability,
actual model routes, quotas and group permissions are unchanged.

## Validation

267 related tests passed in 30.32 seconds, covering both entrances/all groups,
successful fallback selection, invalid responses, auxiliary-purpose exclusion,
equal-timestamp order, historical hashes, restart persistence, safe labels,
read failures and existing model/draw behavior. Changed modules compile and
git diff --check passes. Read-only production preview returned all three known
model names in 0.002 seconds. No synthetic messages or provider calls were made.

## Rollout and rollback

Commit only stat-owned changes; preserve unrelated runtime watchdog edits.
Restart an idle bridge and verify online status. Revert the repair commit to
restore the previous display; the additive model_name field is ignored by older
readers, so no database rollback or quota reset is needed.
