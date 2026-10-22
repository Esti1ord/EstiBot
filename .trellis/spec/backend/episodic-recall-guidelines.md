# Direct episodic recall

## Full-archive native history tools (2026-10-14)

Native `search_history` now searches all available local archive messages, not
only admitted episode turns. `query_history` reads messages, chronological
neighbors, direct replies and coverage; long bodies use offset/find continuation.
They share `history_query.HistoryTools`, the current group's reader keyer and
existing global model-recall switch. Date and ISO-time filters use Asia/Shanghai,
including inclusive date-only end boundaries. Empty keywords allow browsing;
sender, mention, type, direction, forward author, reply, dates and literal
AND/OR/exclusion/phrase conditions are combined before pagination.

`history_excluded_turn_keys` rereads existing turn/episode/item/tombstone
eligibility as an exclusion overlay: never-admitted messages can be read, while
previously disabled/deleted originals cannot resurface. Stable account identity,
sharer-vs-reported-author separation, source deletion and QQ recall also apply to
warm-session read/context/reply operations. Invalid cursor/arguments or missing
history return explicit status, not invented absence or reconstructed evidence.
Existing `recall_events` and `read_episode` keep their narrower event contracts.

## 1. Scope

Pull existing group-local episodic evidence into direct answers about prior chat.
No new provider, database, classifier, tool framework or feature flag.

## 2. Signatures

- `episodic_recall.requested(text: str) -> bool`
- `episodic_recall.retrieve_context(repository, text, *, now: float) -> str`
- Runtime `episodic_context_for_prompt(event, text) -> str`
- Direct prompt builders accept optional `episodic_context=""`.
- The legacy `commands.build_rendered_chat_prompt` wrapper must also accept and
  forward that keyword, including the empty value supplied on ordinary turns.

## 3. Contracts

The global `EPISODIC_MEMORY_PROMPT_ENABLED` controls reads in every group.
Legacy group lists and `EPISODIC_MEMORY_ALL_GROUPS=false` are ignored. Valid
group/intent checks precede service initialization; repository ownership and
frame identity still bind each lookup to the current group.
If present, the direct processing-entry frame supplies query text; mismatched
group or proactive route returns empty. Do not bias participant keys to the
asker or add unrelated recent-topic tokens. Existing repository ranking,
validated projection, lifecycle and tombstone behavior remain authoritative.

The `episodic_memory` section uses the existing untrusted generated-summary
source, high priority and 1000-character section budget in rich/fast profiles.
It is available in legacy, envelope and social_v2 renderers. Empty input omits
the section. Total budgeting may reduce it after optional context. Dated
evidence excludes storage identifiers. Passive logs must not contain recall
content. Ordinary replies continue if the memory owner fails.

## 4. Validation and errors

Disabled/invalid group/ordinary chat -> no read, unchanged prompt.
Missing/empty -> limited no-match status, not a claim that the event never occurred.
Ambiguous -> ask for a distinguishing clue, never merge competing stories.
Unavailable -> acknowledge unavailable recall only when relevant; no forced refusal.
Deleted/disabled -> excluded by repository on the next lookup, without a cache.

## 5. Cases

Good: asking who decided a past plan retrieves any relevant participant's event.
Base: an ordinary greeting leaves the prompt unchanged.
Bad: every turn injects old events, or an unsuccessful lookup stops generation.

## 6. Tests

`tests/test_episodic_recall.py` uses invented temporary stores for evidence,
dates, isolation, disabled episodes, ambiguity and request detection.
`tests/test_episodic_recall_runtime.py` covers scope, frame precedence, failures,
one lookup in direct assembly, all renderers, untrusted markers and empty rollback.
Exercise runtime `build_prompt` with each of legacy/envelope/social_v2, not only
canonical service builders. Compare legacy wrapper output to the canonical
builder with both empty and non-empty episodic context.
Keep existing memory repository/projection/reconciliation and prompt tests passing.

## 7. Wrong versus correct

Wrong: initialize the private service before checking the global switch and valid group, or
claim the feature is useful merely because the prompt switch is on.
Correct: check the global switch and group identity first, reuse one local retrieval, and separately verify
learning/projection availability and a generated answer backed by its evidence.

## Native recalled-event original reading

### Scope and signatures

`retrieve_context(..., register_episode=None)` optionally assigns a session-local
handle to selected events. Default rendering remains identifier-free.
`MemoryTools.execute({action: read_episode, episode: eN, offset: 0,
text_offset: 0})` reads currently eligible originals; native tool schema/runtime
scope checks precede every call. `history_sources(..., episode_key="")` adds a
parameterized event filter before LIMIT and chronological event ordering.

### Contracts and cases

Handles come only from this owner's recall selection. No raw storage keys,
foreign-group selectors or unrestricted archive reads. Recheck all deletion,
disabled-item and lifecycle eligibility even with cached bodies. Digest-verified
originals preserve authors/account labels, time, chronology and available local
reply links. A summary cannot fill missing originals or bind an unverified person.

Each result is bounded to 12000 characters, with at most 64 upcoming source reads
under the existing scan deadline. Long messages and events return offset and
text_offset continuation; continued fragments retain author/time. Missing,
truncated or count-limited material is explicit. Positions retain the first-read order while eligibility is reread each call;
removed records cannot shift later positions or reappear from cache. Changed
coverage is explicit; restart at zero to include additions. The existing
50000-source fuse remains; these are tool resource bounds, not reply lengths.

Good: read the discussion and its later correction before naming who decided.
Base: originals unavailable; distinguish summary from original proof. Bad: use a
cached deleted record or guess raw event keys to search another group's archive.

### Errors and tests

Unknown handle or invalid continuation returns unavailable without guessing.
Disabled global runtime settings prevent owner execution even after recall.
`test_episode_originals.py` covers chronological multiauthor originals and replies,
long-message and multi-page continuation, missing/tampered archives, same-session
cache deletion, group isolation, native tool chaining and runtime scope toggles.
No automatic second model evaluation, new archive store or provider is introduced.

## Bounded correction-chain projection

The host skeleton owns source selection for semantic, extractive and
outcome-anchored projectors. Correction and outcome source unions must fit the
existing eight-source slot contract before constructing slots. If the union is
larger, retain the original basis plus the seven newest sources, ordered
chronologically. Decision provenance follows the same rule when corrected.
These references are selected evidence, not an exhaustive correction history.

At the twelve-item limit, retain the newest corrections/outcomes before ordinary
items, then restore chronological order and consecutive refs. An old intermediate
change must not displace the latest correction or final resolution. Retained
decision slots must reference the latest matched correction; dropping older
slots does not authorize restoring the original decision as current fact.

Keep the 24-source snapshot/top-level bound, canonical skeleton revalidation,
full-snapshot secret checks, group ownership, deletion/tombstones and provider
call budgets. Do not silently widen these limits or automatically reset old
rejected projections as part of a source-selection repair. Missing intermediate
references do not imply the complete history was reconstructed.

Regression coverage must exercise eight-source boundaries, 23 corrections in a
24-turn snapshot, source-independent item overflow, final outcomes, the full
24-source budget, extracted latest-state text, exact item/source mapping and a
secret in an omitted source. Run existing memory storage, isolation, deletion,
runtime and frozen replay tests without rewriting their gates or fixtures.

## Bounded projection recovery

Projection recovery uses namespaced rows in the existing `index_state` table,
not a second queue or a schema migration. `projection:<episode_key>` stores an
exact structural-source fingerprint, projector/repair version, fixed reason,
attempt count, lease token and timestamp. `projection-scan-v1` stores the bounded
scan cursor. No original text or prompts belong in these records.

Transient source/provider/store failures allow three total attempts per source
and projector/repair version, with 60/120 second backoff. A 300 second lease
protects current PENDING work; expired leases may resume within the same budget.
Deterministic rejection requires changed source/version or an explicit reset.
Unknown historical ERROR/REJECTED rows become `legacy_unknown` without model
invocation. Secret rejection and tombstones never automatically reset. The
existing explicit ERROR/REJECTED-to-PENDING transition clears this owner's retry
metadata; current input is still validated and secret-checked before any model.

Both claims and commits recheck group ownership, source identity and lifecycle.
Commit checks the lease token, source digests and cancellation inside the SQLite
transaction. Success and completed-attempt metadata commit together. Failed
replacement preserves the prior validated projection. Existing validated legacy
revision identities remain duplicates, avoiding migration-time provider calls.

Scan pages retain their last database position even if every row is oversized
or otherwise lacks projectable sources. Each scan keeps its existing candidate
and projection caps. Delayed retries reserve the existing global pending budget;
there is at most one timer per admitted group, bounded by that global cap.
Startup recovery feeds registered groups through the same scheduling owner,
waiting for capacity. Shutdown prevents new admission and cancels retry timers.
No feature switch is enabled by adding recovery.

Keep the v1 database readable and writable by the prior repository implementation.
Validate temporary I/O recovery, restart/backoff/budget retention, source/version
changes, unknown refusals, secret protection, lease races, commit cancellation,
deletion/disable/tombstone races, group isolation, fair scanning and bounded
multi-group admission. Passive recovery counters remain aggregate-only.
