# Phase 01: Private Archive Test-record Cleanup

## Phase goal, hypothesis, and scope

The phase removes historical synthetic pytest inbound records from the complete
authorized private archive. The hypothesis is that the contamination can be
identified without chat-text matching by combining missing transport identity,
an impossible identifier range with a completely audited signature inventory,
and one exact test-only dynamic message-identity family.

This directly restores the integrity of real-chat evidence used by later
participation Shadow analysis. It does not change participation behavior,
language generation, prompts, sends, archive schema, or future runtime routing.

## Baseline and evidence

Read-only inspection found eight JSONL files containing candidates across active
daily archives and retained cutover/migration backups. All files parsed as JSONL.

The complete audited candidate inventory is:

- 171 inbound rows with empty `message_id`, spanning seven unique signatures;
- 464 inbound rows with positive identifiers below the valid historical QQ-number
  floor, spanning 46 unique signatures;
- 21 inbound rows from one exact synthetic command identity family;
- 656 rows total, all inbound, with zero outbound candidates.

Every unique candidate signature was manually reconciled to repository test
fixtures. A dry-run after applying the predicate in memory reported zero known
test-marker residue. Repeated timestamp clusters were used only as corroborating
evidence; timestamps and ordinary phrases are not deletion criteria.

## Baseline, variable, and conditions

- Baseline: private JSONL files contain both real chat and 656 audited synthetic
  inbound records.
- Single changed variable: removal of the exact audited synthetic record classes.
- Control/invariants: every non-candidate raw line remains byte-identical and in
  original order; outbound rows are unchanged; archive layout and permissions are
  unchanged.
- Expected result: global row count decreases by exactly 656 and every synthetic
  residual scan is zero.

## Implementation design

The one-shot cleanup operation will:

1. stop the user service and confirm it is inactive;
2. enumerate the exact JSONL set below the authorized root, including hidden
   retained backups;
3. validate absolute containment, regular/single-link files, current ownership,
   private mode, JSON object shape, and exact candidate counts/signatures;
4. render cleaned bytes only by concatenating original non-candidate raw lines;
5. create exclusive same-directory rollback links and exclusive `0600` cleaned
   temporary files, fsyncing each and its parent;
6. replace every target, validate complete counts/content/path metadata, then
   remove rollback links and fsync directories;
7. on failure, restore all original inodes before service restart;
8. restart the service and verify active/healthy state.

## Privacy, safety, observability, and rollback boundaries

- No raw chat, names, identifiers, message identities, file paths, hashes, URLs,
  prompts, or error messages enter tracked artifacts or passive logs.
- Operational output is aggregate-only: file count, before/removed/after rows,
  zero/nonzero validation counters, service state, and fixed status.
- The service is stopped before final preflight to eliminate append races.
- Same-directory hard-link rollback retains original inodes only during the
  transaction. Rollback names are removed after verified success; no persistent
  content-bearing cleanup backup remains.
- Any drift from the exact 656-row inventory aborts before replacement.
- Failure after replacement restores every original inode before restart.

## Verification plan

- Exact dry-run and per-file/global count reconciliation.
- JSON parse and public record-shape validation for every retained line.
- Proof that all removed rows are inbound and all outbound bytes remain.
- Byte-subsequence proof: each cleaned file equals the ordered concatenation of
  original kept lines.
- Zero residual scans for all three audited synthetic classes and known fixture
  markers.
- Mode, owner, type, link-count, root containment, and absence of transaction
  artifacts.
- Service inactive during mutation and active/healthy after restart.

## Known limitations

- The cleanup removes only the fully audited classes. It will not broaden to a
  new heuristic if an unknown suspicious row appears after cleanup.
- Empty result files remain as valid private `0600` JSONL files rather than being
  deleted, preserving layout and avoiding directory-level behavior changes.
- No persistent pre-cleanup copy remains after verified success, per the user's
  deletion request; rollback is available only during the transaction.

## Results and rollback point

The final stopped-service preflight passed with the exact eight-file and 656-row
inventory. Transaction result:

- files: 8;
- rows before cleanup: 1,962;
- rows removed: 656;
- rows after cleanup: 1,306;
- outbound rows removed: 0;
- residual selector candidates: 0;
- empty-but-preserved archive files: 3;
- transaction temporary/rollback artifacts: 0.

Independent post-restart verification found eight JSONL files, 1,306 rows, zero
JSON failures, zero selector residue, zero unsafe file metadata, zero transaction
artifacts, and 130 retained outbound rows. The service returned to
`active/running` with a successful health response.

Transactional rollback was available until final verification and was not
needed. After verified success the no-overwrite rollback links were deleted, so
the 656 removed private rows are intentionally not recoverable from a persistent
cleanup backup. This matches the user's explicit deletion request.

Repository record commit:
`b7f49971895dfe8a569213289af0423225c9507a`.

Repository record parent:
`9426a47bd874162b50f068c099b0aedcf03ae4af`.

Reverting the repository commit removes only the tracked spec/task record. It
does not and cannot restore the deleted private archive rows.
