# Stage 1B: bounded projection recovery

## Goal and baseline

Implement verified H2 from the root validation/implementation plan. This directly
improves memory availability, the user's first priority. The full improvement
goal remains active after this checkpoint; the next independent stage is 2A.

Stage 1A already repaired bounded correction-chain selection. At entry, the
projection scheduler still excluded ERROR, REJECTED and PENDING records, making
temporary failures and interrupted work terminal. Initial repository-state
transitions already allowed explicit ERROR/REJECTED-to-PENDING reset.

The working tree contains unrelated uncommitted changes. Stage-entry snapshots
were saved before editing any Stage 1B owner. The accompanying patch is relative
to those snapshots, not to the repository's mixed HEAD diff.

## Hypothesis, variable and implementation

Hypothesis: retaining bounded attempt identity and retry eligibility in the
existing group repository can restore transient failures without rerunning
deterministic refusals or losing group/deletion/cost boundaries.

The sole behavior variable is automatic bounded recovery:

- Reuse `index_state`, with one namespaced record per episode and one scan
  cursor. Fingerprints hash exact structural source metadata (including digest
  and candidate version); records contain no source text or prompts.
- Fixed transient reasons allow three total attempts with 60/120-second
  backoff. PENDING/running leases expire after 300 seconds; restart retains
  attempt counts. Deterministic failures require changed input/projector repair
  identity or the existing explicit PENDING reset operation.
- Historical unknown failures are classified `legacy_unknown` without invoking
  a provider. No broad reset of historical rejections occurs. Secret rejection
  and tombstones never reopen automatically.
- Claims atomically compare current group/source/lifecycle eligibility. Commits
  also compare lease token, exact source fingerprint and active keys. Cancellation
  is checked at entry and immediately before transaction commit. Success and
  completed-attempt metadata commit in the same transaction.
- Failed replacement retains the prior validated projection. Unchanged legacy
  validated revisions remain duplicates, avoiding a migration-time model burst.
- Pages retain the last scanned database key even when all source sets in a page
  are oversized. Source reads materialize at most 513 structural turns, sufficient
  to detect the existing 512-turn limit. Candidate/provider caps are unchanged.
- Startup recovery covers the registered groups without requiring reconciliation
  to discover new data first. Delayed retries and active jobs share the existing
  global capacity. One capped timer per admitted group uses the existing owner;
  startup waits rather than dropping groups when capacity is occupied.

No provider/model/prompt switch was changed or enabled. Stage 2A thread-lifetime
changes and other plan variables are outside this patch.

## Privacy, observability and compatibility

Group repositories, archive verification, full selected-snapshot secret checks,
deletion, disabled lifecycle and tombstones remain authoritative. A lease is not
permission to revive deleted material. No real chat, source identifiers, prompts,
URLs or credentials are included in these evidence documents.

Batch/coordinator observability adds only recovered, budget-exhausted and
legacy-unknown aggregate counters. Existing attempted/error/rejected counters
remain. Per-attempt fixed reasons and counts are available in private repository
metadata; passive output never includes the episode key, fingerprint or token.

The schema stays v1. A temporary-store rollback control loaded the actual
stage-entry repository implementation: old reads, old writes and current reads
after those writes all passed with recovery metadata present. See
`rollback-compatibility.json`. No compatibility migration or downgrade is needed.

## Verification

```bash
GROUP_IDS=101,202 TARGET_GROUP_ID=101 ./venv/bin/python -m pytest tests/test_episodic_memory_*.py tests/test_episodic_projection_recovery.py tests/test_episodic_recall*.py tests/test_episode_originals.py tests/test_runtime_stats_module.py -q --tb=short --junitxml=/tmp/qq-hermes-stage-1b-memory.xml
```

Result: **336 passed**. This includes 27 dedicated recovery cases, the new
startup integration case, existing repository/reconciliation/runtime/recall
tests, frozen projection replays and statistics sanitization.

Specific evidence includes temporary provider failure then successful recovery;
persisted exponential backoff and three-attempt exhaustion across restart;
deterministic refusal reopened only by changed projector/source version;
legacy source upgrade through the existing reconciliation owner; unknown old
failures without model calls; secret refusal after projector change; expired
lease replacement without stale overwrite; digest change with identical source
keys; commit-time cancellation; deletion/disable/tombstone protection and races;
two services sharing one atomic provider lease; old validated revisions without
reprojection; fair scanning past rejected and oversized records; automatic
timer retry and shutdown cleanup; and two groups recovering under capacity one.

Python compilation and scoped `git diff --check` passed for all changed owners
and tests. No separately configured lint/type-check tool exists for these files.
All persistence uses temporary stores; all provider calls are mocked. No live
provider, model, search, OneBot or QQ call, deployment or restart was performed.

## Rollback and follow-up

`implementation.patch` captures only this stage's product/test deltas, including
the new recovery test file. `verification.json` records entry hashes, patch hash
and final aggregate results. Check with `git apply --reverse --check` before
reversing the patch; resolve only the stage's hunks if later edits conflict.
Do not reset the mixed worktree or commit unrelated preexisting edits.

The automatic approval reviewer rejected an attempted removal of the timer cap.
The final implementation retains that cap and shares the existing global capacity
between delayed and active work; this safer alternative passed the capacity-one
multi-group test. No rejected patch was applied through another mechanism.

Unknown historical failures remain explicitly unknown, not reconstructed history.
An explicit reset must still revalidate sources and secrets. A process crash
cannot reveal how many calls an older implementation made before it persisted
attempt metadata; the new budget bounds subsequent recovery attempts. Finite
provider deadlines, existing global/group limits and effective deletion remain.
Production usefulness is not inferred from these offline correctness tests.

Next: Stage 2A, retain background-learning ownership and resource accounting
until underlying threads actually finish, then Stage 2B and the remaining plan.
