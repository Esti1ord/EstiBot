# Background Facts Guidelines

## Assertion-query relevance (2026-11-19)

`query_assertions()` reuses `lexical_tokens()` but excludes single Han characters
from a multi-character query unless that character is an explicit standalone
term. A hotel query must not match an unrelated school solely on one character.
Contiguous bigrams, Latin terms, explicit single-character names and empty-query
browsing remain usable. Subject/predicate/date filters, participant hints,
source exclusion and deletion keep their existing semantics. Do not change the
shared tokenizer or add a second index/model for this fix. Tests use invented
same-character/different-entity cases plus phrase, standalone-name and deletion
regressions in `test_memory_assertions.py`.

## Frame query bounds (2026-10-22)

After direct/proactive frame source selection and the empty-text fallback, clip
retrieval text to the shared MAX_QUERY_CHARS before tokenization and contract
construction. The event compatibility path uses that same limit. Oversized
messages must not discard the whole background bundle.

## Thread ownership and bounded shutdown (2026-10-22)

The background-fact extraction timeout is a wait deadline, not proof that the
executor callable stopped. `BackgroundFactCoordinator` retains each active
batch in both global and per-group admission counts until its real executor
future completes. A timed-out batch keeps same-group ownership; different groups
can still run within the existing global cap. Copy the caller's context when
submitting to the existing default executor.

One completion callback owns the actual result/exception and reservation release.
Wrapper cancellation does not cancel that future or create a second same-group
worker. After completion, queued work can resume through the existing owner.
Learning stats distinguish fixed `phase=wait` from `phase=completion`; timeout
must not hide a later success or error. Exceptions and source content never
enter passive observations.

Shutdown stops admission, waits only its bounded grace period, then revokes the
cooperative commit permission and cancels wrappers. Active futures remain owned
and counted until completion even after shutdown returns. `learn_batch` checks
permission before extraction and after provider return. `store_observation`
checks it inside the write transaction and again immediately before COMMIT.
Do not claim a Python thread was killed or a still-running job released.

Legacy observation writes also honor the existing durable subject tombstones.
Publish the subject marker before enumerating legacy facts during subject
deletion, closing the race with a new claim from an in-flight extraction.
Retain per-fact tombstones, group isolation and the existing schema.

Use event-driven tests for real timeout ownership, global/per-group limits,
same-group serialization, preserved cross-group concurrency/context, observed
late exceptions, wrapper cancellation and queued continuation, bounded shutdown,
transaction-boundary cancellation and deletion during extraction. A sleep-only
probe is not the acceptance test.

## Stable request prefix (2026-10-22)

Fact extraction uses the existing `StructuredPromptText` DTO: fixed extraction
instructions in system, unchanged JSON candidate data in user, and the original
flat prompt as compatibility text. The generation adapter must preserve both
roles through primary/fallback HTTP requests. The DTO import is local to request
construction because evidence capsules import this module's credential detector.
No extra model request, warm-up, batch delay, output-schema change or persistence
owner is introduced. This exposes a stable prefix; provider cache persistence
and hit rates remain best-effort and must be measured from official-route usage.
Context recaps use the same role separation, retaining their existing instructions,
source metadata, async worker and duplicate-work behavior. Raw archives and daily
structured fact organization are separate from these temporary context recaps.

## Temporal assertion extension (2026-10-15)

The approved temporal-memory design extends this same SQLite owner to v2.
The exact v1 source is validated before an additive transactional migration;
read-only v1 access remains available for backup and legacy retrieval. Failed
migration leaves v1 intact. No original v1 observation is rewritten as a new quote.

`memory_assertions.py` owns strict atomic proposition contracts and an extensible,
typed predicate registry. `memory_assertion_repository.py` is a mixin of the
existing repository, never a second database owner. Entity identity, positive vs
negative polarity, valid time, place, asserted/derived/hypothesis nature, source
quotes, premise IDs, rules, confidence basis and recorded time remain separate.
Unknown is not false; unbounded dates do not assert eternal truth. Definitions
are extendable across topics but an existing predicate/rule ID cannot change its
meaning. Derived conclusions require earlier active premises; assumptions force
hypothesis. Repeated evidence cannot raise confidence or refresh event time.

New assertions do not inherit v1's hard 0.60/TTL prompt eligibility gate below.
Freshness decays retrieval priority only. Explicit date queries can still find
old assertions. Deletion scrubs the selected record and descendants and retains
claim-level tombstones; sharing an original message does not delete unrelated
claims. Subject deletion has a durable subject tombstone. Legacy source disable
or deletion and the episodic history exclusion overlay apply to new retrieval.

`query_facts` exposes the current group's assertions through the existing native
answer session. Legacy admin delete/disable/enable, export and whole-store backup
continue through the same owner. No additional reply-path provider call is added.

The user explicitly confirmed daily processing of every group's original archive
with the currently configured model API. `MemoryOrganizationReader` reads that
archive without modifying it; `MemoryOrganizationCoordinator` runs at 02:30
Asia/Shanghai and catches up on startup. Atomic cursors and reserved call budgets
survive restarts. Empty inputs skip providers; failed batches keep their cursor;
cancelled work cannot commit. Its global switch follows background learning by
default and can be independently disabled. There are no group/topic allowlists.

Original archives and derived memory are separate owners: assertion deletion,
decay and processing progress never delete, shorten or overwrite archive files.
Raw-history tools remain independent. Fact and episodic identity keys differ:
group-local aliases in existing `index_state` bind original turns and account
labels; source roots use episodic keys for the deletion overlay, and QQ fact
queries use the fact keyer. Unresolvable legacy identity is not invented.

Nightly HTTP requests carry accounting purpose `memory_organization`, JSON-object
response mode, 16384 output tokens and a separate bounded request deadline. The explicit output override
avoids the standard transport's 4096-token cap truncating structured JSON.
Admin usage labels it separately; `/admin/state.memory_organization` exposes only
fixed state, schedule and aggregate counts, including read, provider and
validation/commit failure stages. Standard text requests keep their default format.

For the measured `GLM-5.3-Flash` route, `TEXT_MODEL_THINKING_DISABLED=true`
uses `reasoning_effort=none` and omits `thinking` in both native and text clients.
The channel accepted the previous `thinking: disabled` but still consumed the
small response budget on reasoning alone. Do not generalize this model-specific
adaptation to unmeasured names, raise budgets, or change routing for this fix.
The organization prompt explicitly describes temporal field consistency:
unknown/timeless have null endpoints, instant uses identical endpoints, interval
has at least one known endpoint. Preserve approximate dates in description;
never accept guessed concrete dates solely to make an invalid batch pass.

Quota recovery uses request-local short source/account/known-assertion aliases
and compact JSON. Restore original IDs before canonical transaction validation;
never repair invented accounts or quotes. Missing-rule/premise inferences and
their dependents are counted and removed while supported assertions survive.
If no proposed assertion survives, retain the cursor and fail. An assumption
weakens derived to hypothesis (score at most .75), never strengthens it.
Validation failures durably halve the read batch using existing `index_state`;
two identical failures at minimum batch size suppress that fingerprint for the
day. Preserve daily call reservations, cooldowns, cancellation and delete checks.
Next-day/changed-format processing may retry; archives are never changed.

`AUXILIARY_MODEL` optionally routes only background extraction, context summaries
and nightly organization. Empty inherits primary. Model-only inherits the same
transport/key; alternate transport requires explicit provider/URL/key-env.
Configured auxiliary failures do not escalate to another paid route, and no
failure notice may become a stored summary. Main answers/editor keep their
existing routes. API monitor exposes the effective auxiliary route separately.
The production extraction batch window can use the existing 3000 ms setting;
archive writes and replies do not wait for it. Sparse chat still requires calls.

Tests: `tests/test_memory_assertions.py` plus legacy facts, model usage, native
answers, admin, archive-history and uniform group capability suites.

## Scenario: Group-Isolated Automatic Background Facts

### 1. Scope / Trigger

Use this contract whenever code learns durable facts from group chat, retrieves learned or existing-owner background evidence, changes the per-group fact database, exposes fact administration, or adds fact context to a prompt.

The owner is a modular-monolith subsystem. It must not add a serial remote call to the reply path or move participation, social-action, language, OCR, search, model-routing, or send decisions into the background layer.

### 2. Signatures

- Contracts: `FactLearningCandidate`, `FactObservation`, `ConfidenceScoredFact`, `BackgroundQuery`, `BackgroundEvidenceBundle`.
- Repository: `BackgroundFactRepository(groups/<group_id>)` owns `background_facts.sqlite3` schema v1.
- Extraction: `SemanticFactExtractor.extract(tuple[FactLearningCandidate, ...]) -> ExtractionResult`.
- Service: `learn_batch(...) -> LearnBatchResult`, `retrieve(...) -> BackgroundEvidenceBundle`.
- Adapter: `query_from_conversation_frame(frame, opaque_key=..., max_facts=..., max_chars=...) -> BackgroundQuery`.
- Runtime: `schedule_background_fact_learning(event, text) -> str` and `background_fact_context_for_prompt(event, current_text, route=..., frame=None) -> str`.
- Admin routes: list, action, delete-subject, rebuild-index, export, backup, and reset under `/admin/background-facts`.

### 3. Contracts

Environment keys are:

- `BACKGROUND_FACT_LEARNING_ENABLED`
- `BACKGROUND_FACT_RETRIEVAL_SHADOW_ENABLED`
- `BACKGROUND_FACT_PROMPT_ENABLED`
- `BACKGROUND_FACT_ALLOWED_GROUP_IDS`
- bounded candidate, queue, batch-window, extraction-timeout, retrieval-count, retrieval-character, and shutdown-timeout keys documented in `.env.example`.

Global switches apply uniformly to every connected group. Legacy group lists
and `BACKGROUND_FACT_ALL_GROUPS=false` are ignored, including in coordinator
admission. All switches default false. Learning is asynchronous and best-effort. Retrieval is local and deterministic. Prompt consumption reads the same bundle as retrieval Shadow.

Production direct and proactive queue workers attach the exact immutable
`ConversationFrame` built at processing entry to their private prompt event.
Retrieval derives group, prompt/current text, the current participant key, and
bounded recent topic terms from that snapshot. The event/current-text fallback
exists only for compatibility callers and frame-construction failure; it must
not replace a valid frame. Planner thread/reference fields remain excluded until
their independent Phase-2 gate is frozen and authorized.

Observations and facts are retained until explicit deletion/reset/group removal. Age changes freshness and eligibility but does not delete history. A fact may enter a bundle only when lifecycle is `eligible`, freshness is not `expired`, and locally recomputed finite confidence is at least `0.60`. A provider score is never the final confidence.

Passive stats may contain only fixed status/route enums, booleans, bounded counts, and bounded latency. Never include group/user IDs, hashes, claims, text, prompts, model output, provider/model identity, paths, URLs, or exception strings.

### 4. Validation & Error Matrix

| Condition | Required result |
|---|---|
| Invalid group or disabled global switch | No service/store initialization; return disabled/empty control behavior |
| Command, duplicate, bot echo, invalid or credential-bearing turn | Do not persist; return a fixed filtered status |
| Queue full | Drop learning work with `busy`; never delay the reply |
| Provider error, malformed output, timeout, storage error | Fixed content-safe outcome; no retry in v1; current route continues |
| Confidence `0.599999` | Excluded |
| Confidence `0.60` with eligible lifecycle and active freshness | Eligible |
| Nonfinite/string confidence | Rejected |
| Contradicted, superseded, disabled, deleted, expired or tombstoned fact | Retained when applicable but excluded from bundles |
| Cross-group query or admin target outside active groups | Reject/fail closed; never open another group's store |
| Valid frame group differs from the prompt event group | Emit a fixed retrieval error and return empty; do not query either group |
| Missing/corrupt store during retrieval | Empty/error bundle; existing prompt path continues |
| Empty consumer result | Do not create a background prompt section or placeholder |
| Total prompt budgeting reduces the background body budget to zero | Record metadata-only truncation diagnostics, but omit the title, source, priority, instruction, and body scaffolding |

### 5. Good / Base / Bad Cases

- Good: two independent members support a recurring group fact; local confidence reaches the threshold; a later directly relevant query retrieves it with provenance and a bounded character cost.
- Good: direct and proactive workers pass the same entry `ConversationFrame` through prompt compilation; later event mutation cannot change the background query.
- Base: one third-party claim is retained as a candidate below 0.60 and has zero prompt influence.
- Bad: rebuild a production query from a mutable event after coalescing, infer a quoted participant from placeholder text, or let provider output containing an API key, extra JSON fields, or a conflicting old location reach a prompt consumer.

### 6. Tests Required

- Exact boundary tests for 0.599999, 0.60, nonfinite, string, lifecycle, and freshness.
- Schema, permission, transaction, idempotency, contradiction, correction, tombstone, backup/reset, corruption, and group-isolation tests.
- Strict extractor tests for duplicate keys, wrappers, extra fields, enums, source/subject separation, and credentials before writes.
- Coordinator tests for disabled, filtered, busy, provider error, storage error, timeout, cancellation, shutdown queue cleanup, and unchanged OneBot route result.
- Frame-query tests prove exact-frame validation, frozen prompt text precedence, current-speaker keying, bounded recent-topic projection, group-mismatch failure, and direct/proactive identity-preserving propagation.
- Runtime-stat and Prometheus tests proving unsafe content/identifiers cannot render.
- Legacy, envelope, and social-v2 prompt tests proving untrusted marking, budgets, conflict precedence, no empty section when disabled, and no section scaffolding when total budgeting reduces the background body to zero.
- Frozen invented replay covering stable facts, relationships, recurring context, callback, stale facts, contradiction, credentials, and cross-group isolation.
- Authenticated admin tests for every lifecycle operation and strict request models.

### 7. Wrong vs Correct

#### Wrong

```python
sections.append(PromptSection(key="background_facts", body=background_context, ...))
```

This renders a header and `（无）` even when the consumer is disabled, changing control prompt bytes and total-budget behavior.

#### Correct

```python
if background_context.strip():
    sections.append(PromptSection(key="background_facts", body=background_context, ...))
```

The prompt topology changes only when the independent consumer gate produced a non-empty eligible bundle.

During rendering, a later total-budget override of zero is equivalent to omission
for prompt text even though content-safe diagnostics retain the section key and
zero rendered-character count.

#### Wrong frame source

```python
query = BackgroundQuery(group_id=event["group_id"], text=current_text)
```

#### Correct frame source

```python
query = query_from_conversation_frame(
    conversation_frame,
    opaque_key=service.opaque_key,
    max_facts=settings.retrieval_max_facts,
    max_chars=settings.retrieval_max_chars,
)
```

The compatibility event path is allowed only when no valid entry frame exists.
