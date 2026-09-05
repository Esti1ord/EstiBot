# Background Facts Guidelines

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

The allowlist is always intersected with the canonical active group registry. All switches default false. Learning is asynchronous and best-effort. Retrieval is local and deterministic. Prompt consumption reads the same bundle as retrieval Shadow.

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
| Empty allowlist or disabled switch | No service/store initialization; return disabled/empty control behavior |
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
