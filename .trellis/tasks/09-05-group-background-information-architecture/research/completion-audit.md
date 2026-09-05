# Completion Audit

## Scope

This audit checks the frozen PRD requirements, acceptance criteria, definition
of done, canonical code graph, automated verification, and effective production
state. Intent or unchecked documentation is not treated as evidence.

## Requirement evidence

| Requirement | Result | Authoritative evidence |
|---|---|---|
| Background owner and data-flow map | Proven | `current-background-information-owner-map.md` and `docs/codegraph.md` trace ingress, frame, extraction, storage, retrieval, prompt, administration, observability, and rollback owners. |
| Typed provenance and lifecycle contracts | Proven | `background_facts_contracts.py` defines exact kinds, polarity, lifecycle, certainty, source, authority, freshness, observation, scored fact, query, evidence, and bundle contracts; boundary tests reject malformed and nonfinite values. |
| Broad automatic learning | Proven | Accepted non-command group turns schedule a bounded asynchronous candidate regardless of whether the bot replies; self, command, duplicate/invalid, and credential-bearing traffic is filtered. Runtime tests prove the OneBot route result is unchanged. |
| Strict secret rejection | Proven | Prescreen, extractor parsing, and service persistence boundaries reject authentication credentials. Invented credential fixtures produce zero proposals or writes. |
| Group-isolated durable storage | Proven | One private schema-v1 SQLite database is owned beneath each group directory with WAL, transactions, exact schema validation, idempotency, index state, permissions, backup, reset, and corruption failure behavior. Cross-group tests cannot retrieve another store. |
| Long-term retention and history | Proven | Observations and facts have no age-based deletion job. Superseded, contradicted, disabled, expired, and deleted lifecycle states remain distinguishable; only explicit fact/subject/reset/group removal changes retained state. |
| Locally recomputed 0.60 use gate | Proven | Provider certainty is only an observation signal. Repository recomputation keeps one third-party claim below the threshold; `0.599999`, nonfinite, wrong lifecycle, expiry, contradiction, supersession, disablement, deletion, and tombstones are excluded. Exactly `0.60` is eligible when all other gates pass. |
| Existing-owner adapter seam | Proven | `background_facts_adapters.py` accepts already-loaded persona, people, knowledge, recent, summary, style-availability, and archive-index-availability values without reading or rewriting their stores. Merge tests preserve one bounded bundle and group isolation. Raw archives remain the raw-history owner and are not copied into the fact database. |
| Immutable retrieval query | Proven | `query_from_conversation_frame()` derives direct/proactive text, current participant, and bounded recent-topic terms from the exact entry `ConversationFrame`. Queue workers propagate that same object. Tests prove later event mutation cannot change the query and a frame/event group mismatch performs no store query. Planner thread/reference output remains excluded until its independent gate is frozen, as required. |
| Local bounded retrieval and replay | Proven | Repository retrieval is deterministic and local, filters all eligibility states before ranking, and enforces fact/character caps. The frozen six-case invented replay reports treatment recall `1.0`, zero false retrieval, at most eight facts, at most 1,200 characters, and p95 within 25 ms in the test environment. |
| One typed prompt evidence path | Proven | Retrieval Shadow and visible consumption share the same `BackgroundEvidenceBundle`; only the consumer switch renders it. Legacy, envelope, and social-v2 treat it as bounded untrusted old-summary context with current-message conflict precedence. Empty or zero-budget output has no section scaffolding. |
| No serial reply-path model call | Proven | Extraction runs only through the bounded background coordinator. Retrieval is SQLite/local lexical work. Direct/proactive reply generation and sending retain their existing call counts and routes. |
| Content-safe observability | Proven | Runtime-stat sanitizers and Prometheus exporters accept fixed enums, counts, booleans, and latency only. Tests reject content, identifiers, query/fact text, paths, provider identity, and exception strings. |
| Authenticated administration | Proven | Local/token-authenticated routes cover list, enable, disable, fact delete, subject delete, rebuild, private export, backup, and reset using strict request models. Tests verify actual lifecycle transitions and tombstones, not only response shapes. |
| Independent switches and rollback | Proven | Learning, retrieval Shadow, and prompt consumption have separate default-false flags and an allowlist intersected with the active registry. Disabling prompt consumption restores the prior prompt topology without migration; disabling learning/retrieval leaves retained stores inert. |

## Verification evidence

- Python compilation passed for the compatibility entry point and package.
- The expanded focused suite passed `267` tests across facts, frame propagation,
  direct/proactive processing, prompts, administration, stats, and metrics.
- `git diff --check` passed.
- The full suite reached `3295 passed, 1 skipped, 19 failed`. The failures are
  outside this task: pre-existing language-mechanics frozen-state/artifact drift,
  one missing historical loose Git object, and an unrelated untracked OCR
  benchmark importing `subprocess`. No background-fact test failed.

## Production evidence

The user service is active and its health endpoint returns success after the
final deployment. Content-safe administration reports all three independent
switches active for the complete three-group registry, zero queued candidates,
two healthy lazy stores, one store awaiting its first eligible turn, four
retained facts, and one fact currently eligible for relevant prompt use. No
identifiers or fact text are recorded here.

## Completion judgment

The implementation and documentation satisfy the frozen architecture and PRD.
The user approved the Git plan, and it was executed without push or amendment.
The implementation rollback point is
`e76e3c9145b7442c43b0036e018fd6d3d4ebae76`; the initial standalone research
record is `e6e9f8b4a5710a9ee6f29b6812f3264c9f46f243`. The follow-up SHA annotations
are intentionally recorded in a later bookkeeping commit so neither frozen
commit is rewritten.
