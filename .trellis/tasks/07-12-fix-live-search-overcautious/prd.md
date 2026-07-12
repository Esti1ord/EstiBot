# Fix over-conservative live search

## Goal

Fix false refusals for strongly time-sensitive questions such as event schedules
and same-day matchups. The bridge must retrieve broadly, resolve safe elliptical
follow-ups, and give the best current answer in natural conversational language
with proportionate uncertainty. Search remains owned by qq-hermes and independent
of Hermes.

## Requirements

- Treat schedule, matchup, final, and equivalent event language as time-sensitive.
- Generate bounded date, official, and useful English complementary queries.
- Resolve clearly elliptical search follow-ups from a short-lived sanitized
  subject scoped to the same group and user; never send full chat history.
- Separate provider candidate recall limits from final prompt evidence limits.
- Improve freshness inference for month-day text when year completion is safe.
- Add a tiered evidence outcome that permits a qualified answer for strong,
  non-high-risk current evidence.
- Preserve strict gates for high-risk exact values and material conflicts.
- Expand local engine coverage only through per-engine live verification; one bad
  engine must not break partial success.
- Keep user-visible replies short, natural, and free of provider names, internal
  evidence labels, ranking details, or source inventories.
- Never log or expose search queries, evidence, URLs, prompts, response bodies, or
  credentials.

## Acceptance Criteria

- [x] A current event-final matchup request produces multiple complementary,
  privacy-safe queries.
- [x] A same-user short-interval elliptical follow-up retains the prior event
  subject and applies the current date.
- [x] At least ten provider candidates can enter unified ranking while the final
  prompt evidence remains bounded.
- [x] Safe month-day text can contribute to freshness assessment.
- [x] Highly relevant, date-matched, non-conflicting event evidence is not forced
  into refusal solely because an official link or structured timestamp is absent.
- [x] Material conflicts and high-risk exact numbers still cannot produce an
  unsupported definitive conclusion.
- [x] Replies remain concise conversational prose without internal artifacts.
- [x] Regression tests cover the supplied two-turn failure scenario.
- [x] Full tests, offline search-quality evaluation, live local-search smoke, and
  a fresh bridge orchestration check pass.

## Definition of Done

- Tests added or updated at unit and integration boundaries.
- Python compilation, full pytest suite, offline evaluator, and diff checks pass.
- Real local search and service health are verified with content-safe summaries.
- Runtime behavior and documentation are updated where behavior changes.
- Changes are committed and the Trellis task is archived.

## Technical Approach

Use deterministic recall enhancement, short-lived scoped subject inheritance,
candidate-depth separation, safer date inference, and tiered evidence handling.
See `research/live-search-failure-analysis.md`.

## Decision (ADR-lite)

**Context**: Binary evidence gating and narrow recall create false no-result
answers even when the provider has relevant current candidates.

**Decision**: Use tiered trustworthy answers rather than globally lowering
thresholds. Non-high-risk event questions may use strong date-matched evidence
with one natural qualification. High-risk and conflicting cases remain strict.

**Consequences**: The bot answers more useful current questions while preserving
clear safety boundaries. New confidence state, follow-up state, metrics, and
regression coverage are required.

## Out of Scope

- Reintroducing or strengthening Hermes involvement.
- Sending complete group history to a search provider.
- Adopting provider-returned credentials.
- Making a paid-key external service mandatory.
- Making a model the sole search decision-maker.

## Research References

- [`research/live-search-failure-analysis.md`](research/live-search-failure-analysis.md)
  — reproduced failure chain, structural live-test findings, and approach choice.

## Technical Notes

- Primary modules: `search_service.py`, `search_provider.py`, `runtime.py`,
  `reply_queue.py`, local SearXNG settings, and their tests.
- Current provider adapters truncate before unified ranking.
- Current freshness assessment requires a recent parseable date, while enabled
  engines mostly omit structured dates.
- Nineteen additional local SearXNG engines were tested across general and
  current-event query shapes; none met the stable non-empty/non-unresponsive
  inclusion bar. Naver and Yandex remain selected and are now verified
  independently by the strict smoke command.
- Final verification: 586 tests passed; the offline evaluator scored all 15
  categories and dimensions at 1.0; three fresh two-turn live replays plus the
  final independent replay inherited the subject and returned qualified or
  sufficient evidence without transport errors.
