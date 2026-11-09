# PJSK full character catalog expansion

## Goal and baseline

The user tested the Miku-only release and asked to include other upstream
characters in the same approved test group. Baseline and source rollback point:
`df93736`. This is a catalog/discovery feature, not a model or participation study.

## Changes and conditions

Use the same pinned upstream tree and verify the source catalog's Git blob.
Append its remaining 346 templates: 359 total, 26 characters. Preserve the
original Miku image bytes, internal IDs, names and order. Record fixed public
character IDs01–26 and per-character action IDs in the manifest. The user
explicitly requested two-level selection, replacing the former single-ID syntax.
Preserve each original color/position/rotation and the existing font/renderer.

`/贴纸` lists numbered characters; a character ID returns one numbered action
contact sheet; character and action IDs preview; text following both IDs becomes
the literal caption. Old single-ID caption commands receive new-format guidance.
Sheets compose at most16 thumbnails on one local image and reuse the same worker,
per-user cooldown and sending path. Help remains a plain text reply without work.
No dependency, inference model, language policy or rendering limit changes.

## Boundaries and rollback

Use verified checked-in assets only; no runtime network, user path or new data
flow. Existing singleflight, per-user cooldown, recall/source guards and receipt
handling remain in place. Keep deployment scoped to the existing approved group.
No unsolicited test image is sent. Restore the baseline commit for the earlier
catalog/help or clear the independent sticker group flag to disable stickers.

## Validation and limitations

Verification covers original ID compatibility, asset Git/SHA-256 integrity,
all preview images and caption placements, all character listings, command
routing and existing report/draw/speak behavior. A contact sheet uses invented
captions for visual review. Full tests/deployment results are recorded below.
Selection uses numeric character/action IDs; other artwork
outside this pinned upstream catalog is not claimed to be included.

## Results

`venv/bin/python -m pytest -q tests/test_pjsk_stickers.py
 tests/test_fun_commands.py tests/test_fun_runtime.py tests/test_draw_command.py
 tests/test_speak_command.py`: **904 passed in 225.22 seconds**. Compilation and
`git diff --check` passed. Visual review covered a 26-character caption contact
sheet and action sheets, including the largest 16-action character. Verified all
359 source mappings/colors/layouts against the pinned catalog; original Miku
entries, fonts and notices retain all their previous fields/bytes. Resources
occupy approximately28.3 MiB, with no runtime download or new dependency.

The restarted live service reports359 templates and retains the existing single
approved test-group allowlist and daily-model switch. No QQ test broadcast.
The commit containing this record is the new source checkpoint.

Post-restart heartbeat confirms the QQ account online, reverse WebSocket
connected, no stale heartbeat and zero event errors.
