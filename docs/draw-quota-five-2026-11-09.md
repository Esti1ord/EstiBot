# Five drawings per account — 2026-11-09

User requested immediate reduction from ten to five successful drawings per
account, shared across all groups. Daily reset remains 08:00 Asia/Shanghai.
Both command and tool retain the same account quota owner and content review.
Successful-image suffixes now show e.g. (4/5). Failed reviews/generation do not
charge; explicit resends reuse the original charge.

Existing usage is preserved. An account with four successful images can generate
one more; an account with five or more cannot generate until the next refresh.
Ledger loading now validates nonnegative integer counts independently of the
current admission limit, so historical counts of six to ten do not corrupt the
store or reset allowance. No live ledger editing or historical backfill.

Regression coverage includes old counts 4/5/7/10, another account in the same
ledger, restart, 08:00 refresh, invalid counts, cross-group competition, receipts,
resends and shared command/tool quota. Provider and QQ calls are mocked.

Deploy at idle and verify service health. Rollback code baseline: `86069d9`;
retain the usage ledger on rollback. This is a quota-only change; existing
review, timeouts and model routes remain in effect.

Validation: 147 tests passed in 16.95 seconds (quota, review, command, group
tools and answer agent); compileall and git diff --check passed. Deployment
evidence: logs/draw-quota-five-deployment-2026-11-09.json.
