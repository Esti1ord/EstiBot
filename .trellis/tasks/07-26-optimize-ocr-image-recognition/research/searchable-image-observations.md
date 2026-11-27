# Searchable image recognition memory

## Authorization, goal and baseline

The user explicitly requested that recognized image results become memory and
delegated reasonable cache/capacity choices. This directly improves future recall
of visual evidence. Baseline is `ab7534c` with the separate model-owned deep-vision
implementation pending. This phase's variable is persistence and on-demand recall
of already-produced image observations; no extra vision calls or image replays.

## Implementation

`image_memory.py` stores private per-group observations beside episodic storage,
without altering its strict schema or raw archive. Basic results and descriptions,
including delayed semantic completion, enter once per source/index. Deep batches
remain separate question-scoped observations linked to every selected original
image message. Snapshot actual quoted-source bindings, not requester identity.
Keys are group-scoped HMAC episode-turn keys; no transport locations or raw images.

`search_images` joins the existing model-owned memory tool loop. The model decides
whether and what to recall. Results are dated, speaker-separated machine evidence,
not confirmed fact or the uploader's statement. Current eligible episode sources
are checked afresh: deleted/disabled/missing sources cannot be recalled. An image
whose source has not yet entered episodic memory is not immediately retrievable.
No backfill or private historical-image replay is performed.

## Limits, privacy, lifecycle and rollback

Default 90 days / 10000 entries / 32 MiB logical UTF-8 content per group; oldest
entries are pruned transactionally on writes. Body 6000 chars; deep question 1200;
full question hash prevents truncation collisions. Duplicate writes retain original
creation time. Reads filter expiry even for inactive groups. Up to eight matching
observations / 8000 chars per search, subject to existing final evidence budgets.

Recognition caches remain in-memory, one-hour lifetime, increased to 2048 entries
each on rollout; deep cache keys include group, selected references, question and
provider policy. Persistent image memory is not a disk image cache and does not
promise automatic avoidance of every recognition call after restart.

Files/directories are private, SQL parameterized and IO off event loop. Credentials
are rejected, URLs redacted, no content logs. Source deletion immediately suppresses
recall but does not physically delete observation rows until retention/cap pruning;
SQLite free pages mean the logical byte cap is not an exact file-size cap. Disable
`IMAGE_MEMORY_ENABLED` to stop writes and reads; preserve data unless separately
authorized to remove it. No changes to private/proactive reply policies.

## Validation and limits

Invented fixtures cover restart, duplicate updates, expiry, entry/byte/character
caps, private modes, symlink refusal, credential/URL exclusion, source isolation,
fresh deletion eligibility, multi-source deep provenance, model tool selection,
quoted image ownership, successful-only writes and default capacity parsing.
Related OCR/memory/prompt tests run without private writes or QQ sends.

Semantic recognition and recall are fallible. Searches are literal AND/OR/minus
queries, not embedding similarity; model query reformulation supplies flexibility.
Only up to 50000 currently eligible source turns are considered per query. This
phase does not elevate image statements into administrator cognition or automatic
long-term facts. Validation/deployment and exact rollback points are recorded below.

## Verified deployment (2026-09-22)

Related suite **415 passed in 37.62s**. Added runtime tests prove original local
and delayed semantic results are both remembered without a second provider call;
storage failures produce fixed status only and do not fail replies. Compilation
and patch whitespace checks passed. Temporary stores only; no test observations
were inserted into live group memories.

The bridge-only reload reports image memory enabled, 90-day retention and 10000
entries per group; existing all-group episodic recall remains enabled. Service is
healthy and transport online, with NapCat start unchanged and proactive disabled.
An immediate bounded log check contained no new image-memory or review events,
so this rollout does not claim observed natural-traffic recall success yet.

This extends already-performed recognition only. Existing background OCR group
scope is unchanged; other groups' directly requested successful recognition can
be remembered under the same all-group memory policy. It does not recognize every
unrequested image in every group or replay historical images automatically.

No Git commit yet because of overlapping pre-existing work; deployment baseline
and exact initial blobs are recorded in `model-owned-deep-vision.md`. The memory
tool owner's pre-task blob is `d04a132aa572a48e7fe76eaf59cfefbc0db50b53`.
Disable `IMAGE_MEMORY_ENABLED` and reload only the bridge for immediate rollback.
