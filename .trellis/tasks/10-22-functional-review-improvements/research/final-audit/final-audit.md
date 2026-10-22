# Final audit: verified functional review improvements

Completed locally on 2026-10-23 under the user's instruction to implement the
whole phased plan. The concrete goal is reliable existing memory, search and
image acquisition; research gates and broader feature work stay out of scope.
No deployment, restart, real provider request, QQ send or commit was performed.

## Plan-to-evidence matrix

| Stage | Result | Regression evidence |
|---|---|---|
| 0 | Current product tests aligned; frozen research unchanged | 125 passed for each of two target configurations |
| 1A / M10 | Bounded provenance retains original and recent corrections | 267 passed; separate 10-22-fix-long-correction-chain-memory-projection task |
| 1B / H2 | Bounded reason-aware recovery with leases, backoff, fair scanning, deletion and restart | 336 passed; old/new repository read/write compatibility |
| 2A / M7 | Real worker lifetime owns global/group capacity through timeout/cancel and final completion | 459 passed |
| 2B / M8, M1 | Shared bounded query; request-owned pending terminal cleanup; no cache/summary placeholders | 157 passed |
| 3A / H1 | Optional assist throughout construction/readiness/orchestration/admin/native wiring | 170 passed |
| 3B / M11 | Assist candidate budget reaches actual AnySearch payload and clipping | 122 passed |
| 4A / M4 | Direct transcript renderer contract and actual rollout compiler aligned | 115 passed |
| 4B / M6 | Shared UTC+8 chat dates and night/day calculations | 53 passed |
| 4C / M13 | Existing single wrapup slot recovers empty/invalid answers within original budgets | 114 passed |
| 5A / M2 | One opaque-file refresh for applicable 302/307, no Location follow, shared deadline | 153 passed |
| 5B | Bounded missing-MIME signatures; native NumPy confidence; bounded ellipsis | 158 passed |
| 6A | Precise profile identity; no empty OR branches; stable legacy admin IDs | 105 passed |
| 6B | One inflight owner; unified send errors; obsolete config and duplicate policy cleanup | 202 passed |
| 6C | Production/research boundaries; one pure transcript-history extraction | 179 passed |

Stage counts overlap and are not a combined test total. Each phase directory
contains its independent rationale, scope, command/results, limits and rollback
patch. Phase 5B and 6A additionally retain isolated subset patches.

## Complete-suite evidence and remaining failures

Original verification: 4915 passed, 41 failed, 1 skipped. After every product
change, complete tests returned 5098 passed, 33 failed, 1 skipped, no errors
in 598.78 seconds. This run collected before the final test-contract alignment.
Of those failures, 18 are the original frozen language-mechanics/factorial
research failures; 14 are original stale product-contract tests; one is an old
compression test mock missing the new request identity keyword.

After test-only alignment, all 14 affected modules pass (125 cases) with each
of TARGET_GROUP_ID=101 and TARGET_GROUP_ID=975688631, GROUP_IDS=101,202.
No product implementation changed after the complete run. Subtracting successful
reruns leaves exactly the same 18 frozen failures from the original inventory.
The original 9 environment-dependent profile failures also pass. Do not present
these results as a second all-green complete run. No unexplained new product
failure remains in this verification scope.

Frozen failures are locked-source/implementation-state expectations, missing
historical artifacts and selection-input provenance. Their exact test names
remain in suite-comparison.json. Restoring historical research evidence is a
separate task; no gate, hash, receipt or negative result was rewritten here.

Complete command:

```bash
GROUP_IDS=101,202 TARGET_GROUP_ID=975688631 ./venv/bin/python -m pytest tests -q --tb=short --junitxml=/tmp/qq-hermes-functional-improvements-final.xml > /tmp/qq-hermes-functional-improvements-final.log 2>&1
```

Targeted command (repeat with TARGET_GROUP_ID=975688631 and a separate XML path):

```bash
GROUP_IDS=101,202 TARGET_GROUP_ID=101 ./venv/bin/python -m pytest tests/test_at_name_resolution.py tests/test_profiles.py tests/test_mentioned_profiles.py tests/test_keyword_profiles.py tests/test_group_isolation_review.py tests/test_group_config.py tests/test_multi_group.py tests/test_bridge_session_rhythm.py tests/test_feedback_learning_repository.py tests/test_commands_module.py tests/test_quota_optimization.py tests/test_shared_message_improvements.py tests/test_runtime_independence.py tests/test_reply_compression.py -q --tb=short --junitxml=/tmp/qq-hermes-contract-alignment.xml
```

Raw logs/XML stay in /tmp; content-safe counts, classifications and exact test
identities persist in suite-comparison.json. All fixtures are invented and
providers mocked. Original report, validation probes and full failure inventory
remain under docs/research/2026-10-22-functional-review-validation/.

## Safety, compatibility and scope

Group-local storage/retrieval/deletion, credential protection, public-URL/SSRF
validation, total cost/time bounds and existing private/proactive switches are
retained. No new model, search strategy, OCR threshold or historical-data consent.
Direct rollout uses the direct transcript compiler; no proactive transcript
expansion. The two-real-provider-call naturalness/fallback contract is unchanged.
Legacy global monkeypatch and bridge:app stay supported. No DB migration.

Unconfirmed LOW claims (including wrong-image mapping, OCR queue harm, utility
research semantics, reinforcement arithmetic, protocol differences) remain as
classified in the root plan; they were not turned into speculative fixes.
No branch/worktree deletion or broad research cleanup. No production failure
rate, latency gain or remote credential validity is claimed from local tests.

## Quality and rollback

Python compilation passed. Scoped git diff --check over 73 affected paths and
whitespace checks for every added patch line passed. Backend specs now describe
the resulting owners, limits, renderer/readiness contracts and failure behavior.

16 main patches (documentation, phase 0, phases 6C back through 1B and separate
1A) were reverse-checked AND applied in reverse order to a disposable copy of
current files. Every step passed; rollback-chain.json records order and SHA256.
No reversal was applied to this working tree. Apply only with current-hunk
review and later phases undone first. Subset patches are alternative evidence,
not additional steps in the aggregate rollback chain.

The repository already had extensive user-owned dirty work. Patches are relative
to stage-entry snapshots rather than HEAD, preserving earlier changes. There is
no commit/rollback commit ID; the exact rollback artifacts and digests are the
reviewable checkpoint. Original negative evidence remains untouched.

Local implementation and verification are complete. Any deployment or live
measurement is a subsequent, separately scoped action.
