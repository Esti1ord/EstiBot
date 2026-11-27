# Shared-message context continuity and free semantic enrichment

Date: 2026-10-11. This is the user-authorized implementation of the five ordered
recommendations following the NapCat shared-message reader. No Trellis task or
commit workflow was resumed.

## Goal and baseline

Baseline: shared messages were readable through a native tool, but even received
short inline forwards required a model/tool/model sequence. Expanded remote
bodies stayed in one answer session. Ordinary archives retained only format
markers. Mention fallback often exposed bare account numbers, forwarded images
did not surface cached descriptions, and expressions/card layout lost semantics.
Reference: the user's WeiJing fork at commit fdca9715f31f11cae19c2ccbabec1d8da948d7c5.

## Ordered changes

1. Received forwards render directly with node author/time labels and nested
   boundaries. The native catalog provides complete short bodies, preserving the
   final addressed task. Long/missing bodies retain continuation tools.
2. Successfully fetched nodes update the source's existing context snapshot.
   Received text enriches the existing archive through fingerprint-bound daily
   supplements; historical search and episode reads overlay eligible verified
   originals. No original row or source digest is rewritten.
3. Forward mentions/authors reuse group names and account labels while remaining
   reported record identities. Self mentions remain quoted self references,
   never live triggers. Same-name accounts keep distinct reported labels.
4. Forward images expose cached machine descriptions with uncertainty labels.
   Stable content MD5 preserves cache reuse across expiring links. Sticker image
   references are explicitly opt-in; no automatic extra recognition is added.
5. Named expressions/sticker summaries/filenames/game outcomes retain semantics.
   Cards prefer meaningful metadata, Markdown preserves public link targets, and
   non-text metadata cannot create live name triggers.

## Storage, spending and rollback

Group isolation, source eligibility/deletion, credentials filtering, page SSRF
checks, private-message/proactive switches and bounded tool spending remain.
Recall is rechecked for both supplemental and already-inline archived bodies.
Daily `.shared` supplements reuse the archive owner and safe append implementation;
ordinary `.jsonl` inventory/reconciliation remains unchanged. Received text is
persisted separately from machine observations and transient tool numbering.

There are no added model calls or automatic platform/page/vision fetches. Inline
rendering is local; remote expansion remains model-directed. Cumulative parser
bounds are shared between preview/read/snapshot owners. Supplements support the
full 200,000-character parser bound, independently of normal archive row limits.
Persistence is nonfatal; source lookup and reads have 2-second/64 MiB fuses.
The catalog has a shared 16,000-character budget. No final reply quota is added.

A scoped before-change backup is retained locally. No commit was created and
pre-existing worktree changes were preserved. Disablement of existing memory
reads prevents retrieval; a code rollback must restore the scoped source backup.
The bridge alone was restarted after validation; NapCat login was untouched.

## Validation

Invented-data coverage checks one-round inline answering, long-record continuation,
quoted-source ownership, remote-to-inline reuse after context reload, persistence
fingerprints/group binding, archive replay, warm-cache recall/deletion, late
corrections beyond ordinary archive limits, cached-image reuse, same-name labels,
sticker handoff, metadata trigger exclusion and parser fallbacks.

One official configured-model probe uses the same invented three-author-line
correction scenario as the baseline: correct final place and correcting author,
1 round, 0 tools, 0 RPC, 1.28 seconds. The preceding baseline probe took 2 rounds
and 2.39 seconds. These are single probes, not an aggregate latency benchmark.
No synthetic QQ messages were sent and no raw runtime content is recorded here.

Affected regression: 460 passed in 25.56 seconds, with one existing
Starlette/httpx deprecation warning. A final recall-during-persistence case was
added, followed by the focused shared-message suite: 53 passed in 2.55 seconds.
Compilation and diff-whitespace checks passed. Two older tests were brought into
alignment with already-existing reverse-WebSocket transport and stable account
labels; no unrelated production transport/identity behavior was changed.

## Limits and follow-up

Long records still need model-directed reads. Expired handles can fail honestly.
Parsed supplements do not imply independent factual verification or verified
forward author identities. Historical enrichment covers actually received/read
content, not an eager replay of all previous group forwards. Optional deeper
image reading may add latency when the model chooses it. Evaluate subsequent
real chat for tool rounds, missed corrections and attribution before adding
more retrieval behavior.

## Deployment verification

The bridge service is active and healthy. Reverse OneBot is connected/online,
with zero pending calls and event errors at verification. The first 30-second
probe saw connection restored before the online heartbeat flag; a subsequent
probe confirmed both the bridge flag and NapCat native status online/good.
The container start time stayed unchanged and no login action was performed.
