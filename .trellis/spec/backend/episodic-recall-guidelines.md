# Direct episodic recall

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

The existing `EPISODIC_MEMORY_PROMPT_ENABLED` and intersected episode group
allowlist control reads. Scope/intent checks precede service initialization.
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

Disabled/out-of-scope/ordinary chat -> no read, unchanged prompt.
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

Wrong: initialize the private service before checking enabled group scope, or
claim the feature is useful merely because the prompt switch is on.
Correct: check scope first, reuse one local retrieval, and separately verify
learning/projection availability and a generated answer backed by its evidence.
