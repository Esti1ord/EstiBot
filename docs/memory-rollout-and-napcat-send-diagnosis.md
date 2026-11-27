# Memory rollout and NapCat private-send diagnosis — 2026-09-21

The user explicitly approved sending necessary messages and relevant history
from all current and future joined groups to the configured DeepSeek for memory
processing. This resolves the previous deployment approval block recorded in
`model-owned-memory.md`.

## Memory rollout

Enabled all-group episodic learning, archive reconciliation, extractive event
projection, model-owned recall and prompt consumption. Also enabled the separate
all-group fact-memory scope. Existing group isolation and deletion semantics
remain unchanged. Private replies and proactive group speech remain disabled.

The bridge was reloaded using a temporary service override that clears
`ExecStartPost`; each temporary override was removed afterward. NapCat container
start time was checked unchanged. Live admin state confirms both memory layers
use all-group scope, model recall is enabled, and OneBot is connected/online.

Live recovery exposed an existing archive compatibility defect: the exact
`messages.pre-daily.jsonl` file retained by completed monthly-to-daily migration
was rejected as an invalid daily filename, stopping one group's reconciliation.
The inventory now skips this known backup, reading canonical daily files only.
The backup is preserved, not deleted or imported twice; unknown JSONL filenames
still fail validation. Two invented-archive tests cover both cases.

The configured 4,000-character event candidate capacity also exceeded the
contract's old 1,200-character hard limit. The contract ceiling now matches the
already supported configuration range; default policies retain their explicit
1,200-character limit. Two tests cover exactly 4,000 characters, overflow and
default-policy behavior. This does not change summary/query/output limits.

Existing historical backfill runs asynchronously with persisted checkpoints;
One migrated group's snapshot also failed because full open-question/commitment
text (valid up to 800 characters) was passed into a field limited to 80-character
lexical terms. The repository now extracts bounded, deduplicated lexical terms
for segmentation without changing stored item text. A regression covers long,
overlapping unresolved items. Live recovery after deployment reported zero
errors; historical processing remained active in the background.

Existing historical backfill runs asynchronously with persisted checkpoints;
enabling memory is not a claim that every old message has been learned or that
all archived material is eligible. Never-archived messages, rejected candidates
and deleted memory are not recovered by bypassing their boundaries.

## NapCat diagnosis

The reported QQ kernel error is `1006514`, reported as a network-connection
exception during `NodeIKernelMsgService/sendMsg`. Container logs tie the incident
to AstrBot's private reminder at 08:30 local time, with three failed attempts in
roughly 2.4 seconds. It is not a DeepSeek request error or the group bot's newly
enabled memory path. An informational send log precedes the failure and is not
proof of successful delivery.

Current OneBot state is online/connected. Logs do not distinguish a transient QQ
kernel/server error from recipient relationship or account sending restrictions;
the numeric code alone does not establish any of these causes. No automatic
private-message test, reminder modification, friend operation, relogin or NapCat
restart was performed. Checking whether the new account can manually message
the recipient in the official QQ client is the next discriminating diagnostic.

The user subsequently reported restored group sending after manually logging
NapCat in again, plus a different built-in-plugin exception. Read-only inspection
confirmed an API mismatch: the current manager calls `plugin_onmessage(context,
event)`, while the installed built-in declares six positional arguments and
reads the fourth as `event`. Its initialization function also uses the old API.
This plugin only implements the `#napcat` version command; the manager catches
its exception independently. No plugin was disabled or patched during diagnosis.

## Verification / rollback

The earlier full related suite passed 466 tests; the archive fix's focused suite
passed 68 tests. After the snapshot fix the final expanded suite passed **471
tests**, including the new regression cases, with one dependency deprecation
warning.
No production chat text, identifiers, prompts or credentials are recorded here.

Roll back model recall or all-group scope using the switches documented in
`model-owned-memory.md`. Rolling back the backup skip would again block recovery
for a migrated archive, without deleting its data. Preserve unrelated worktree
changes; no broad git reset or forced checkout is appropriate.
