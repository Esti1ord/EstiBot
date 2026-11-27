# Existing history chunks and learning window

Goal: stop defeating existing ten-turn compaction with a per-message prompt
slice, then combine adjacent asynchronous learning inputs. These are independent
small changes; neither edits raw chat archives nor changes reply participation.

Baseline: recent history is already compacted in groups of ten around a
90-message target, but transcript and persisted context separately slice to 90.
The transcript now consumes/persists the existing 90–99 block (shared maximum
100), until unchanged compaction moves ten. Shared message/character bounds and
anchor-priority eviction remain; budget pressure may still shorten visible
history. Other prompt compilers retain their prior retention behavior.

The existing background extraction batch wait is configured at 3000 ms instead
of its prior 150 ms default. Existing batch-turn/character/queue bounds, ordering,
group separation, deduplication and shutdown controls remain. Archive writes
and answering never wait for this learning timer. Sparse traffic still produces
individual calls; this is not a guaranteed reduction for every group. No new
persistent extraction scheduler/cursor is introduced.

Tests verify unchanged numbered history as a new turn appends, persistence and
restore of 91 messages, then exactly ten-turn compaction at 100. Existing context
summarization and background fact tests cover queue/deletion/deduplication.
Invented Flash extraction passes canonical schema and retains the originating
speaker's preference; invented summary keeps the later correction. These small
live smoke checks do not prove quality across private traffic.

Exact pre-change production source/config copies live in ignored
`backups/quota-optimization-2026-10-17/`; base HEAD `df8b33e`, no new commit.
Reset the configured wait for a scheduling-only rollback, or restore runtime
for the window rollback. Existing recovery metadata needs no schema downgrade.
Next gate: learning calls per hundred inbound messages, time-to-usable facts,
input growth vs actual cache savings and low-traffic behavior. Do not reduce
raw archive retention or shrink the current quote to improve these metrics.
