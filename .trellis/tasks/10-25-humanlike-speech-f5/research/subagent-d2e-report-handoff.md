# D2e: report-first worker handoff (preregistered 2026-10-28)

## Goal, baseline and single repair variable

A worker should keep long intermediate materials in its own context and hand a
source-bound report to the parent. D1 instead puts raw evidence inside preview
and section=report. Above 6000 encoded characters it drops even a short report.
Change only that projection: summary/findings/questions and an evidence catalog
in the report; original payloads remain available through section=evidence.
Keep Task.data full for internal diagnostics, and preserve sticky whole-task
invalidation, JSON pagination, limits, references and worker execution unchanged.

## Paired deterministic validation

Use the identical completed Task with a short conditional finding and a long
Unicode/escaped source. Old full-data preview exceeds 6000 and hides the report;
new preview must include the full finding and its conditions below 6000. Long
reports still paginate without losing conditions. Reassemble report and each
evidence independently; deletion must erase both. Reproduce with a real mocked
worker and parent loop, not just a static serializer.

## Integrated release-candidate validation

After regression checks, freeze one new 72-pair direct/available-worker run using
the original D2 corpus and unchanged human/resource gates. Candidate includes
the unpromoted D2c enrolled workflow plus this handoff repair. This is whole-feature
release validation versus direct, not a causal estimate for the policy alone;
the handoff variable's causal test is the identical-task deterministic comparison.
D2c's failed diagnostic remains failed and its gated Stage 2 is never reopened.
D2d's four completed requested workers justify testing the integrated working
path, not an autonomous-selection or quality pass. No task wording changes.

Use existing official model/settings, role, tools, budgets, balanced independent
execution/display orders, frozen imported sources and started markers. Do not
rerun paid/interrupted arms. At most 144 arms / 1584 attempts, two concurrent pairs.
Export all 72 blind pairs with null human fields; require real worker use and the
original quality/naturalness/cost/P95/deadline gates before production. Unknown
prices remain unverified. No automatic deployment or synthetic human labels.

## Safety, rollback and limits

No runtime import, QQ sending, cross-group access, memory writes, private/proactive
speech or model changes. No prompt/source content in tracked records. Feature
remains off in private configuration. Runtime rollback is SUBAGENT_ENABLED=false;
no data migration. This reused development corpus is not an unseen holdout and
fixed text evidence does not prove live web quality. An integrated failure must
be retained and investigated, not relabeled as readiness.

## Results and follow-up

Pending. Prepare test-group-only rollout steps while human review is pending.

### Integrated result (retained, not promoted)

144 arms / 521 real model attempts; both arms: 69 speak, one silence, two failures.
Zero autonomous delegate attempts/workers. No deadline or ledger violations; all
usage known, end-of-run source audit matched. Direct/candidate P95 9.737/10.039s
(ratio 1.031); median estimated costs 0.00130755/0.001802058 USD (ratio 1.378).
These resource ratios do not establish worker benefit because no worker ran.
Human fields remain null; this packet cannot pass worker quality by preference.
The deterministic long-source/short-report repair passes 149 regressions.

Artifacts: `reports/subagent-d2e-handoff-20261028`; freeze
`fc42bf9817cfd80810a23f251fb5681bc315b5fb88695ccb16e5f1cc7a01c0fc`.
A private snapshot preserves exact frozen sources before further diagnostics.

Implementation checkpoint: `f00f141` (consolidated final candidate). Earlier
intermediate experiment code is retained in each run's private frozen-source
snapshot; this commit does not relabel those runs as the final version. Behavior
rollback: keep `SUBAGENT_ENABLED=false`; code rollback is a selective revert of
`f00f141`, preserving unrelated work. No database migration.
