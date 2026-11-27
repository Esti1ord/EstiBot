# Cache 03 — reusable history under rotating summaries, 2026-10-18

## Goal, baseline and hypothesis

Prevent changes outside original history from invalidating that history's prefix,
and avoid unnecessary per-turn movement under transport-message pressure. The
WeiJing fork uses stable original lines, immutable notes and chunked eviction.
Its successor also keeps rendered learned records in stable key order.

The prior local audit sampled 40 post-rollout first requests and 36 comparable
same-group pairs: 11 changed older-summary text and five changed its presence.
Sixteen contexts contained 127 transport messages despite at most 16,620 content
characters. Thus the 128-message limit can bind before the 48,000-character
budget. These are retained trace samples, not all traffic or token estimates.

## Variables, design and implementation

These three compiler mechanisms are independently exercised by tests:

1. Move the rotating asynchronous older-summary aggregate behind history, ahead
   of current identity/background/quotes and the final current task. This directly
   preserves the chronological prefix when summarization finishes. A delayed
   second snapshot or waiting for summary completion would add state/latency;
   neither is introduced. Raw-window compaction and immediate archive writes
   retain their existing asynchronous behavior.
2. Coalesce only adjacent same-role entries with the same historical-answer key.
   Sending/retrieval headings stay explicit. Default assistant bodies remain
   separate from user-role platform notes. A custom role's reported user history
   can share its message with those notes. Separate human turns never merge.
3. Count actual coalesced messages, reserve two native directory slots, and evict
   ambient history in blocks using the existing runtime compaction setting.
   Recent/requester/self anchors remain last-resort single whole-turn evictions.
   Source indices, evidence capsules, attribution and local expansion survive.

No raw archive rewrite, new summary request, memory table, mutable transcript
cache, group boundary or raw-window enlargement is introduced. Recall/deletion
continue through existing owners with no additional retained copy to invalidate.

## Invented fixed-fixture results and limitations

The same 100-turn fixture alternates human and bot lines; bot lines carry both
sending and retrieval notes. Character budget is fixed at 48,000.

| Measurement | Before | After |
| --- | ---: | ---: |
| Default transport messages | 127 | 123 |
| Default original turns retained | 62 | 80 |
| Custom transport messages | 127 | 103 |
| Custom original turns retained | 62 | 100 |
| Default content characters | 7,288 | 8,682 |
| Custom content characters | 8,247 | 11,905 |

Under an independent 30-turn fixture where only the summary changes, shared
compatibility-text prefix grows 2,659 to 5,344 characters (default), and 2,471 to
5,531 (custom). No model was called. This is a structural demonstration, not
evidence of improved real cache hits or cheaper equivalent answers. Retaining
more original history increases input in the pressure fixture; net cost must be
measured rather than inferred from the hit ratio.

Tests cover summary-only updates, notes/roles, append stability after eviction,
configurable block size, paired eviction, native directory room, current task,
quotes, required-mention anchors, source lookup and unchanged stored history.
Shared checks and deployment are in `cache-prefix-rollout.md`.

## Rollback and next gate

Entry copies of transcript compiler and runtime are in
`backups/cache-prefix-20261018-122716/`, with a reproducible invented-fixture
measurement script and results. Restore only changed blocks at idle. No commit
was created and there is no data migration. Collect same-route/purpose real
uncached tokens, total input, delivered answers, failure/round counts, latency
and cost; verify older summaries do not displace quoted follow-up referents.
