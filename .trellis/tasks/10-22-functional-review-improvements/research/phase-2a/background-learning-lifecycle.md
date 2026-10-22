# Stage 2A: background learning thread lifecycle

## Goal, baseline and hypothesis

Implement confirmed M7 from the root functional review plan. This directly
improves memory reliability and bounded spending. The full plan remains active;
Stage 2B and later stages are not claimed complete by this checkpoint.

Baseline behavior used `wait_for(to_thread(learn_batch))`. On timeout, the
callable kept running but the coordinator could finish and admit another batch.
Global accounting was released when candidates left the queue; per-group
admission also ignored the active batch. Timeout results did not expose the final
outcome. Wrapper cancellation could not prevent later writes.

Hypothesis: let the actual executor future own completion and reservations, and
carry existing cooperative cancellation to the real database transaction. This
preserves same-group serialization without suppressing cross-group concurrency.

## Implementation and frozen conditions

- Reuse the default executor, explicitly preserving the caller's context.
  `asyncio.wait` bounds initial waiting without cancelling its future. No second
  extraction, retry, custom thread pool or scheduling framework is introduced.
- Keep each active batch counted globally and per group. One completion callback
  observes its final result/exception and releases resources. Cancelled wrappers
  cannot start another same-group job while the original callable remains active.
- Preserve queued continuation after external wrapper cancellation. Different
  groups still run concurrently within existing caps.
- Shutdown stops admission and uses the existing finite grace period. It revokes
  commit permission and cancels wrappers after that period. Unfinished futures
  remain visible and counted; shutdown does not pretend their threads stopped.
- `learn_batch(..., commit_allowed=None)` checks before extraction and after the
  provider returns. The existing repository's `store_observation` checks inside
  the transaction, including immediately before commit. Earlier committed work
  is not falsely described as rolled back with a later cancellation.
- Stats distinguish fixed `phase=wait` and `phase=completion`, allowing a soft
  timeout followed by a real success/error. Callback ownership avoids duplicate
  final-error and cancellation counters.

Testing deletion during extraction exposed a related real write-boundary gap:
legacy fact writes honored only claim tombstones, not the existing durable
subject tombstones used by the newer assertions owner. They now check both.
Subject deletion publishes that same marker before enumerating old claims, so
an in-flight new claim cannot escape the deletion snapshot. No new table or
deletion owner is added.

Provider/model/prompt contracts, group storage, schemas, queue capacities,
batch sizes, natural-language output and reply routing remain unchanged.

## Evidence and commands

The two admission regressions were run against the actual stage-entry service
loaded in memory. Both failed as expected: after timeout, `pending_count` was
zero while the controlled callable was still blocked. No working file was
rolled back for this baseline control. The fixed tests use thread/async events
to coordinate deadlines and completion rather than infer completion from sleeps.

```bash
GROUP_IDS=101,202 TARGET_GROUP_ID=101 ./venv/bin/python -m pytest tests/test_background_fact_lifecycle.py tests/test_background_facts.py tests/test_memory_assertions.py tests/test_episodic_memory_*.py tests/test_episodic_projection_recovery.py tests/test_episodic_recall*.py tests/test_episode_originals.py tests/test_runtime_stats_module.py tests/test_memory_all_groups.py tests/test_memory_pipeline.py tests/test_all_group_admission.py tests/test_uniform_group_permissions.py tests/test_admin_routes.py -q --tb=short --junitxml=/tmp/qq-hermes-stage-2a-memory.xml
```

Result: **459 passed**, including ten dedicated lifecycle cases and the existing
memory, projection recovery, frozen replay, deletion, admin, group and statistics
coverage. Python compilation and scoped whitespace checks also passed.

Dedicated cases prove global/per-group capacity retention after timeout;
same-group peak concurrency one with queued progress; caller-context preservation;
observed late error exactly once with subsequent progress; cancelled-wrapper
ownership and continuation; bounded shutdown with no late write; rollback at the
actual commit boundary; subject deletion blocking a distinct new claim; preserved
cross-group concurrency; and content-safe wait/completion phase enums.

## Privacy, safety, rollback and limits

All provider calls are mocks and persistence uses temporary stores. No live
model/search/OneBot/QQ request, deployment, restart or production data change was
performed. Evidence contains no real group/user identity, original message,
prompt, URL or credential.

`implementation.patch` is relative to stage-entry file snapshots, preserving all
preexisting edits and Stage 1B's changes. Its hash and entry hashes are recorded
in `verification.json`. Use `git apply --reverse --check` before reverse-applying
that patch; if later changes conflict, revert only these hunks. Do not reset the
mixed workspace. There is no database migration to undo.

Python threads cannot be forcibly stopped safely. An uncooperative provider can
continue until its existing transport deadline, but its group/capacity stay
owned and revoked commit permission prevents its late writes. Already committed
observations remain committed. This is offline correctness evidence, not a claim
of measured production latency or a full-suite pass for all remaining stages.

Next: Stage 2B, bound long query projections and bind pending cleanup to request
identity across success, failure, suppression, cancellation and send errors.
