# Project cleanup — 2026-10-14

The audit removed verified obsolete local artifacts without changing runtime
code, prompts, configuration, history storage or deployment behavior.

## Audit coverage

- Checked the bridge entry point, startup/status scripts, compose mounts and
  the people-sync service before classifying runtime files.
- Built an AST import inventory across the Python package, tests and scripts.
  The only package module with no static importer was `runtime.py`, which is
  loaded by the bridge entry point. No isolated source module was found.
- Checked textual references to fixtures, scripts, deployment assets and docs.
  Every fixture and script had references. An absent reference alone was not
  treated as proof that a template, design note or historical record was useless.
- Inspected all 117 auxiliary Git worktrees for uncommitted/untracked changes,
  ignored files, retained commits and stale lock ownership. No running process
  used their working directories at the time of inspection.
- Compared the signature import files with the active `jrrp_signs.json` resource.
  All quoted strings, including keys, from both import files are present in the
  active resource; neither import file has a runtime consumer. `signs.txt` is an
  incomplete JSON draft, rather than the live resource.
- Checked the largest directories and backup provenance. Size and age alone
  were not used to classify history, account state or research as disposable.

## Removed

| Category | Removed | Reason |
| --- | --- | --- |
| Completed signature import drafts | `signs.txt`, `signs_add.txt` | Already incorporated into `qq_hermes_bridge/jrrp_signs.json`; no remaining consumer |
| Expired login images | `napcat-login/qrcode.png`, `napcat-login/qq-login.png`, `napcat-login/qrcode-display.png` | Previous completed login; QQ currently online; ordinary NapCat login remains available |
| Superseded migration sketch | `.hermes/plans/bridge-module-split-minimal.md` | Describes an old bridge split and Hermes client that no longer match the implemented platform; no remaining reference |
| Clean inactive worktrees | 54 auxiliary checkouts | No uncommitted or untracked changes; removed with Git worktree commands |
| Regenerable caches | 741 files across Python and pytest cache directories | Rebuilt automatically; limited to the main checkout's source/tooling cache locations |
| Empty directories | `napcat-login`, `archives`, `.hermes/plans`, `.hermes` | Empty after verified cleanup |

Removed file contents total **80,485,529 bytes (76.8 MiB)**. This is a logical
size total, not a filesystem free-space measurement. Directory metadata,
allocated blocks, recovery copies and concurrent log growth affect disk usage.

Of the removed worktrees, 49 pointed to commits already reachable from the main
checkout. Five had commits outside that ancestry and their branches were
retained. In total 53 worktree branches remain; the one detached worktree's
commit is reachable from the main checkout. No branch or commit was deleted.
Ignored local settings and any ignored log files from these clean worktrees were
copied into the recovery directory before removal.

## Retained

- All production modules, tests, fixtures, startup scripts and deployment
  templates, including currently untracked feature implementations.
- The current base persona and private environment, with unchanged fingerprints.
- Chat archives, their indexes and supplements, group memories, account/session
  state and the running virtual environment.
- The remaining **63 worktrees**, each containing distinct unfinished changes.
- Runtime logs and receive-to-reply traces. Cumulative runtime statistics are
  also inputs to historical research gates; deleting old records would remove
  evidence. These files need a separate retention design before trimming.
- NapCat migration/configuration backups, retired-group backups and research
  checkpoints, including negative results. The large migration archive is an
  explicit deployment rollback asset and may contain historical account data.
- `report.txt`, which is a saved chat example rather than generated build output;
  existing design proposals and historical rollout/rollback documentation.

The reference inventory is a cleanup aid, not a proof that every referenced
feature remains desirable. Removing research machinery or redesigning log
retention would change the scope beyond deleting verified unused files.

## Recovery

The local recovery directory is
`/tmp/esti-project-cleanup-6xyamvtq` (directory mode `0700`). It contains:

- `manifest.json`: exact removed paths, file hashes, worktree commits/branches,
  ignored-file copies and cache counts;
- `files/`: exact copies of the six removed files and preserved ignored worktree
  settings/logs;
- `protected-before.json` and `status-before.txt`: pre-cleanup fingerprints and
  Git state for comparison with the existing shared work.

Individual files can be copied back from `files/` to their original relative
paths. A removed checkout can be reconstructed with `git worktree add PATH
BRANCH`, using its retained branch from the manifest. For the detached checkout,
use `git worktree add --detach PATH COMMIT`. Copy its ignored files back from
`files/worktree-ignored/` if needed. These are manual recovery steps; cleanup did
not introduce a background job or recurring deletion policy.

The `/tmp` recovery copies are temporary and may be removed by system cleanup.
Git-backed commits and retained branches do not depend on these copies. Python
and pytest caches need no restoration.

## Verification

- Existing regression tests: **110 passed in 4.43 seconds** across signatures,
  indexed history, history runtime integration, reverse OneBot, reply mechanism
  and uniform group permissions. One existing Starlette/httpx deprecation
  warning was reported.
- Bash syntax passed for the bridge/NapCat startup and status scripts.
- Post-test hashes matched **1,882 retained pre-existing files**, including the
  current persona and private environment. Existing tracked edits, untracked
  features and prior deletions were not reverted.
- Bridge health stayed healthy; QQ was connected and online, with no pending
  calls or reported event errors. The service start time was unchanged.
- No service/container restart, provider request or QQ test message was made.

Tests were run with bytecode writing and pytest cache creation disabled, so
verification did not immediately recreate the removed caches.
