# Native offline-history recovery

## Goal and baseline

The user reported that messages during a QQ login outage were absent from the
bridge's raw archive and asked whether they could be read back locally. The
baseline only archives pushed live events and successful outbound sends. It has
no native-history import path. Preserve this owner's data and reply behavior.

## Findings and implementation

The mounted native QQ message databases have encrypted/custom headers, not plain
SQLite. The installed NapCat exposes `get_group_msg_history` via native QQ APIs;
a read-only probe across six registered groups returned offline-window records
in three groups and a source error in one. Reading old QQ history can use local
cache and native synchronization; this is not proof of complete server retention.

Add a manual, existing-admin-protected recovery endpoint using the authenticated
reverse OneBot transport. No new public HTTP/WS server, plugin or persistent
debug adapter is required. Group work is reserved before awaiting. Read pages
from newest back toward the supplied timezone-aware start; short IDs are not
sequence numbers, so timestamp ties use real QQ sequence when available. Page,
RPC and total-time fuses preserve partial success with explicit coverage.

The archive owner adds `archive_history`, requiring original timestamps, sender
and IDs and reusing its in-process writer lock, message dedup and supplements.
Actual bot-authored old messages use outbound direction at original time. Signed
OneBot IDs are preserved. Original archive rows are not rewritten; daily factual
organization remains separate. History exclusions are checked before each write.
Warm disposable history indexes afterward. Never replay message handlers or
invoke models, OCR, learning or sends as part of recovery.

## Verification, limits and rollback

Invented tests cover time/author/direction, signed IDs, repeat import dedup,
pagination overlap, exclusions, partial RPC failure, group/private contamination,
stalls and page limits, invalid original timestamps/IDs, existing admin access,
index updates and explicit no-event/no-model invocation. Initial focused run:
134 passed in 12.01 seconds. Final tests and operational results follow below.

The broader archive/history/admin/assertion/transport/reply run passed 199 tests
in 14.78 seconds. After adding the equal-timestamp real-sequence cursor test,
the targeted recovery suite passed 14 tests. Initial live recovery appended 78
original records, skipped 139 duplicates, and preserved all ten existing archive
file prefixes byte-for-byte. One group returned a native source error; another
stalled before the requested start. A content-free native direction probe then
showed that `reverse_order=false` reads newer messages (99 newer, zero older),
while `true` reads older messages (99 older, zero newer). Recovery now explicitly
sets `reverse_order=true`; regression fakes assert this required parameter.
Good partial records from the first run are retained and deduplicated on retry.

Final regression run passed **200 tests in 15.32 seconds**; the sole warning is
the existing Starlette/httpx test-client deprecation. `git diff --check` passed.
The corrected live run appended 18 more records, for **96 recovered originals**
total. Five registry groups reached the requested starting boundary; the source
error group's account is no longer joined, confirmed through native group-list
membership without recording identities. All ten pre-existing JSONL/TXT/details
prefixes remain byte-identical. The bridge was reloaded without restarting
NapCat; its container start timestamp stayed unchanged and QQ remained online.

Of the new records, 81 fall in the bounded outage window. `query_history` can
read 79; the remaining two are present in the raw/index owners but intentionally
hidden by the existing known-recall overlay. This is verified by indexed recall
membership, not inferred as data loss. Recovery never makes them queryable again.
Other recovered records cover the adjacent bridge-delivery gaps in the same
requested window. There were zero archive-invalid/error counters during import.
Final runtime status is running/connected/online with zero pending replies.

The scoped source snapshot, private content-free import counts and archive prefix
digest inventory are retained under the local `logs/backups/history-recovery-*`
operator directory. They are not committed runtime data. Source changes here
add an on-demand recovery capability; no automatic catch-up schedule was enabled.

No automatic recovery loop was introduced. Interface coverage can still omit
messages that never synced to QQ; source errors do not authorize fabricated
records or summaries as replacements. Existing hidden/persona/group behavior is
unchanged. Disable access by removing the new admin route and restoring scoped
source; the additive original records need no schema rollback and remain readable
by older history tools. No commit was created in the already-dirty workspace.
