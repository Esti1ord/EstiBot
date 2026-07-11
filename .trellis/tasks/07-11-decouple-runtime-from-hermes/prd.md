# Decouple Bot Runtime from Hermes

## Goal

Turn the QQ bot into a self-contained service that owns text generation, web
search, vision/OCR, context, fallback, and output safety without requiring the
Hermes CLI, Hermes sessions, Hermes skills, or files under `~/.hermes`.

## Requirements

- Introduce provider-neutral text generation interfaces and migrate all active
  direct, proactive, summary, and analysis generation paths to them.
- Keep primary/fallback OpenAI-compatible HTTP routing and group/direct model
  overrides working throughout the migration.
- Implement web search as an explicit bridge-owned orchestration flow rather
  than prompt-only Hermes skill guidance.
- Sanitize search queries so QQ identifiers, CQ codes, and unrelated group
  context are not sent to the search provider.
- Complete search before sending the one final QQ reply; timeout/failure must
  produce a final uncertainty response, clarification, or proactive silence.
- Search must run only after proactive insertion eligibility is established.
- Replace active Hermes-backed OCR primary/fallback routes with direct HTTP
  vision providers.
- Remove Hermes CLI subprocess execution, session SQLite access, session
  bootstrap/compaction, and Hermes skill dependencies after replacements are
  verified.
- Migrate Hermes-specific runtime names, admin labels, metrics, tests, and env
  keys to model/provider-neutral names. Legacy aliases may exist temporarily
  during staged migration but must not be required at completion.
- Make a git commit after each substantial, verified migration stage.

## Acceptance Criteria

- [ ] Active text generation calls provider-neutral APIs; new business logic
      contains no calls to `run_hermes*`.
- [ ] Direct and proactive factual questions can invoke a real SearchProvider
      without Hermes or a locally installed skill.
- [ ] Search results are normalized into bounded evidence and used in the final
      answer generation prompt.
- [ ] Search timeout/failure never sends an interim promise such as “I will
      search and tell you later”.
- [ ] Search tests cover required-search, no-search, privacy sanitization,
      evidence mismatch, timeout, direct reply, and proactive silence paths.
- [ ] Primary and fallback OCR work through direct HTTP model providers.
- [ ] Running the service does not execute `hermes`, read `~/.hermes`, or access
      Hermes session databases.
- [ ] The service starts and its full supported feature set works with all
      `HERMES_*` environment variables unset.
- [ ] Admin state, runtime stats, and metrics use model/provider-neutral terms.
- [ ] Full test suite and Python compilation pass after the final cleanup.
- [ ] Repository audit confirms remaining “Hermes” references are historical
      migration notes only, or the optional project/repository name if retained.

## Definition of Done

- Focused tests are added at each stage and the full suite passes at completion.
- Each major stage is committed separately with a descriptive commit message.
- Configuration examples and backend specs describe the independent runtime.
- Rollback is possible at intermediate stages through explicit compatibility
  adapters until the final removal commit.
- No credentials, prompt bodies, chat content, search queries, URLs, OCR text,
  or provider responses are added to logs or metrics.

## Technical Approach

1. Add a neutral model client/generation service around the existing direct
   OpenAI-compatible HTTP implementation. Preserve compatibility wrappers while
   moving all active callers to the neutral API.
2. Add bridge-owned search policy, provider, evidence normalization, and
   orchestration. Start with a provider interface and an AnySearch JSON-RPC
   adapter, while keeping the interface open to SearXNG or another provider.
3. Switch OCR configuration to the existing direct HTTP vision adapter and
   verify primary/fallback behavior.
4. Delete dormant Hermes CLI/session code, migrate configuration/observability
   terminology, and remove compatibility wrappers and aliases.

## Decision (ADR-lite)

**Context**: Prompting a model to invoke a Hermes skill is provider-coupled,
unobservable, difficult to test, and incompatible with the current strict HTTP
text route. The bot also has a single-final-reply contract and must control
latency and privacy.

**Decision**: The bridge owns orchestration. Models may return bounded structured
decisions, but the bridge validates queries, calls providers, injects normalized
evidence, handles timeouts, and decides whether to answer, clarify, or stay
silent. Hermes remains only as a temporary compatibility adapter and is removed
after text, search, and OCR replacements are verified.

**Consequences**: The service gains explicit provider contracts and stronger
tests at the cost of additional orchestration code and potentially two model
calls for ambiguous search decisions. Deterministic rules and caching should
keep ordinary chat on the fast path.

## Out of Scope

- Renaming the repository or Python package during the functional decoupling.
- Building a general-purpose autonomous agent framework.
- Adding durable delayed follow-up messages; each intent still produces at most
  one final outbound reply.
- Making the service independent of every external model/search vendor. The
  goal is provider pluggability and independence from Hermes.

## Technical Notes

- Text generation is already deployed with `TEXT_MODEL_TRANSPORT=http`; active
  text behavior is mostly independent but remains hidden behind Hermes names.
- Current primary and fallback OCR providers are configured as `hermes`, making
  OCR the main remaining active Hermes runtime dependency.
- `qq_hermes_bridge/vision.py` already contains a direct OpenAI-compatible
  `ModelVisionProvider` suitable for the OCR migration.
- Existing prompt-only search rules and external metric evidence gates should
  be preserved as final-answer policy, but not treated as proof that search ran.

## Implementation Stages and Commit Gates

1. Neutral model generation layer — focused and full relevant tests pass, then
   commit.
2. Independent web search orchestration — search integration and prompt tests
   pass, then commit.
3. HTTP OCR migration — OCR integration tests pass, then commit.
4. Hermes runtime removal and neutral naming — full suite, compile, config, and
   repository audit pass, then commit.

