# Input optimization plan inspired by WeiJingBot

The 2026-10-22 official-cache follow-up implements all four approved steps:
shared platform/tool/delivery policy precedes role configuration; complete visible
delivery targets use compact ordinal ranges instead of duplicate ID/account maps;
the raw window uses 80/20 rather than 90/10 compaction while keeping its 99-event
upper bound; background extraction and context recaps carry fixed system and
variable user messages through the existing structured generation DTO. Saved
image indices, full archives, administrator persona files, model routing and
reply participation/delivery behavior are retained. The optional editor remains
disabled by default under the subsequent main-model finalization design.
See `official-cache-01-shared-prefix.md` through `official-cache-04-background.md`
under the existing WeiJing review task for independent evidence and rollback.
Retained-trace character replay is structural evidence, not measured token-cache
or invoice savings; compare official-route uncached input and cost after rollout.

Originally a design-only plan. The 2026-10-17 rollout implements stable suffix
placement, verified delivery pointers, compact historical evidence with local
expansion, the existing whole-block history window, independent background model
routing and a longer existing learning batch window. See
`docs/research/2026-10-17-quota-optimization.md` for validation and limitations.
The 2026-10-17 follow-up also restores configured-relay editing, compacts the
remaining delivery-directory metadata, consolidates shared rule owners, omits
empty current-turn directories and projects expandable current web evidence.
The editor follows the successful native answering route, including an already
used official backup, with one request and draft preservation on failure.
Independent implementation records are under the existing WeiJing review task:
`research/input-01-relay-editor.md` through `input-05-current-evidence.md`.
Actual cache, price and quality changes still require comparable production data.

The 2026-10-18 cache-prefix follow-up fixes delivery schemas independently of
candidate counts, puts editor task/voice before question/draft, moves asynchronous
rolling summaries behind reusable history, coalesces same-answer platform notes,
and applies whole-block budget eviction using the existing compaction setting.
The compiler counts coalesced transport messages and reserves two native slots.
This avoids maintaining a second delayed-summary snapshot or delaying replies.
Original storage, model routes, persona files and raw window size are unchanged.
See `research/cache-01-fixed-tools.md`, `cache-02-editor-prefix.md`, and
`cache-03-history-prefix.md` under the existing WeiJing design review task.
Holding more original history within the same transport bound can increase total
input. Measure absolute uncached tokens/cost per comparable delivered reply,
not hit ratio alone; no actual saving is claimed from synthetic prefix lengths.

## Evidence and goals

The 2026-10-14 15:15–16:15 local audit found 75 answering requests carrying
4.22 million content characters, 93.1% of measured text input characters. Their
average was 56,299 characters, approximately 44% above yesterday's 39,098.
Available provider usage records for 49 answering attempts reported 1,643,445
input tokens and 35,451 output tokens; this is a retained subset, not a complete
account bill. Character shares do not measure token/currency shares.

In the traced prompt subset, historical retrieval notes consumed 27.0% of input
characters, delivery targets 20.6%, current tool observations 15.7%, chronological
human history 11.4%, and rules/persona 10.2%. One first-round target catalog was
11,886 characters. One historical lookup took eight rounds and 305,741 input
tokens. Its defective budget tail has already been repaired; ordinary repeated
large inputs remain a distinct problem.

The desired outcome is lower uncached input and lower measured cost while
preserving attribution, answers and ordinary tool access. Token count, cache
hit rate, estimated cost, external calls and latency are separate metrics.
Smaller input that destroys a reusable prefix can cost more.

## Verified reference mechanisms

User fork: `Esti1ord/WeiJingBot`, commit
`fdca9715f31f11cae19c2ccbabec1d8da948d7c5` (2026-09-11).
Current upstream metadata: `X1ngChui/QBot`, commit
`7075c3ef03117b3b353f0f189d71d7b09d56e088` (2026-10-14).
Public source archives were inspected without running the reference bot.

1. Fork `qqbot/core/prompt.py`: constants, persona, slowly changing knowledge and
   stably ordered account records precede append-only history. The clock and
   current message come last. Its default history uses three 30-message chunks;
   an anchor moves in whole chunks instead of sliding every message.
2. Fork `qqbot/core/engine.py::_trace`: immutable tool-result digests are capped
   per call and per historical answer (defaults 1200/4000 characters), stored
   apart from chat and restored beside the supported answer. It does not replay
   every previous raw result or turn search evidence into a human utterance.
3. Fork `prompt.py::numbered`: quote references use message pointers when the
   referenced line is already visible, instead of duplicating the excerpt.
4. Upstream `crates/qbot-prompt/src/source.rs`: learned facts selected by recency
   are rendered in stable key order, so reconfirmation does not reorder the block.
5. Upstream `docs/memory.md`: raw history and older immutable episode summaries
   occupy whole ordinal batches; still older originals remain accessible by tools.
   Completed batches trigger extraction rather than individual message arrival.
6. Upstream `crates/qbot-llm/src/response.rs` distinguishes unreported cache usage
   from an explicitly reported zero hit. This distinction is already implemented
   in Esti's new accounting feature.

Do not copy the fork's old price ratio or guessed unknown-backend rates as facts.
Current official peak input prices have a different ratio, and relay prices are
route-specific. Esti retains unknown prices and explicit estimate coverage.

## Proposed sequence

### 0. Capture a real accounting baseline

Use the new ledger over comparable activity periods. Record cache coverage,
uncached input per request and per delivered answer, cost by purpose/route,
rounds, failures and latency. Include the fixed budget recovery in the baseline.
Measure representative casual replies, exact-history questions, web follow-ups,
image questions and detailed explanations. No synthetic QQ messages or paid
model probes are required merely to gather a baseline.

### 1. Stabilize the prefix without removing information

Suggested layout:

```text
fixed behavior rules + tool definitions + administrator persona
    -> slowly changing group background in stable order
    -> immutable older recaps
    -> chronological history / compact immutable source notes
    -> this turn's identity, mentions, delivery pointers and selected memories
    -> current media, quoted material and tool observations
    -> clock + current message + current reply requirement
```

Today `transcript_prompt.render` places current account context, sender profiles
and selected background before history; some system instructions also vary with
the trigger. Move these changing blocks into the current-task suffix. Maintain
source boundaries and chronological role messages, preserve the true self ID,
and keep the actual current question at the tail.

Do not move authority-bearing system rules into an untrusted user block. Preserve
mandatory real-@ replies, discretionary name/reply candidates and the existing
tool-free budget closure. Keep tool schemas/order stable where the same tools
are available; do not reintroduce forbidden silence tools just for cache hits.
This first change should preserve the complete information set, enabling a clean
comparison of uncached tokens and cost before any compression is introduced.

### 2. Replace the large duplicate target catalog with concise pointers

Use the existing validated `reply_actions.Targets` mappings. Describe each
account once; describe each visible message with a short handle, author handle
and required relation. Resolve quotations through the corresponding transcript
line. Keep a preview only when its content is genuinely absent from the visible
history. Do not restrict the model to replying to the initiator or only the last
few lines. If a selectable older message is not visible, provide a local lookup
path before asking it to decide, rather than making it guess from a handle.

Expected measurable gain: reduce the roughly 12k-character example catalog
without removing identity or delivery choices. Check same-name accounts, bare @,
@all plus @self, self mentions, quoted authors and alternate reply recipients.

### 3. Compact historical evidence while retaining local expansion

Continue storing the existing evidence capsule at its current fidelity. Change
only its default prompt projection to an immutable compact digest: retrieval
status, original topic, source title/reference, retrieval time and the relevant
supported finding. Avoid repeating six verbose source objects for every retained
historical answer.

Add local expansion of a selected `previous/source` record using the existing
capsule owner. Today's `read_url(previous, source)` selects a URL and fetches the
page again; it is not a free read of the saved excerpt. Reuse saved material
locally when it answers the question, while retaining the external read for a
freshness check or missing information. The answering model chooses expansion,
fresh searches and completion; no topic veto or sufficiency score is introduced.

Validate previous successful search plus current failed recheck, elliptical
follow-ups, changed topics, stale material, corrections and paired deletion.
Avoid a separate summarization-model request for every answer: first use a
structured projection from captured observations or the existing answering run.

### 4. Move history in chunks and reuse immutable older recaps

After prefix and duplicate-input changes are measured, reuse context/archive
message IDs as the window anchor. Admit messages incrementally and evict a whole
old block only when the window fills. Do not merely increase retention under the
current sliding window. Keep current/quoted content and recent requester/self
anchors under pressure; the current question may never be evicted.

Reuse existing episode/context summaries for older completed blocks. Never
re-summarize the same prefix on each reply. Originals remain queryable through
`search_history`, `query_history` and episode-opening tools. Preserve explicit
coverage/uncertainty when a line has no eligible summary. Recalls and corrections
invalidate affected projections even if doing so loses a cache hit.

The fork's 30-message chunk is a reference, not a required Esti setting. Measure
the tradeoff between cache stability, retained relevant context and input growth
before choosing the local block size.

### 5. Batch background learning independently of immediate archiving

Keep every inbound/outbound archive write immediate. Reuse the per-group learning
queue; flush on batch size or bounded age instead of starting an extraction for
almost every spaced message after the current 0.15-second wait. For the first
change, test a longer existing batch window before introducing persistent
batch/cursor scheduling. Upstream completed-batch extraction is a useful later
design if that simple change proves insufficient.

Replies never wait for the learning batch; exact recent recall reads the archive
even before extraction finishes. Preserve correction ordering, group separation,
deduplication, deletion and shutdown behavior. Compare extraction calls per
hundred incoming messages and time-to-usable facts, including low-traffic groups.

### 6. Consolidate current tool observations and overlapping prompt rules

After the dominant fixed costs are reduced, remove duplicated strategy/focus
instructions across system, agent and editor owners. Preserve the user-owned
persona and the editor's semantic/voice-preservation duties. Keep structured
findings and source pointers in current observations, with selected result
expansion available locally. Preserve assistant/tool-call pairs and required
DeepSeek reasoning carry-over; do not blindly delete native session entries.

Keep needed detailed answers and the automatic editor. The measured editor
input is secondary; fixed output lengths or removing editing would target a
small cost while compromising an explicitly requested behavior.

## Validation and rollout

Implement one numbered change at a time, with its own reversible snapshot and
focused synthetic regression set. Compare equivalent route/model/activity
segments, not incomplete days against full days. Track uncached input, estimate
coverage and measured cost as well as total tokens and hit ratio. No percentage
saving is promised before these measurements.

Existing real-@ mandatory replies, all-group capabilities, source attribution,
historical tool access, necessary detail, administrator persona and bounded
time/request spending remain requirements. No new group permissions, output
length classes, relevance keyword gates or additional hidden model passes are
part of this plan. Return to the last snapshot if savings accompany attribution,
follow-up grounding or task-completeness regressions.
