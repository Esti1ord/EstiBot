# Live-search failure analysis

## Reproduced scenario

A user asks for the current event matchup, explicitly requests a search, and
then follows with an elliptical question equivalent to “what about today?”. The
bot fails to provide the matchup in both turns.

## Confirmed failure modes

1. **Event schedules are not classified as strongly time-sensitive.**
   The volatile markers cover scores and results but omit schedule, matchup,
   final, semifinal, and equivalent phrases. An explicit final-match query can
   therefore produce only the original query, without date, official schedule,
   or English-event expansions.

2. **Elliptical follow-ups lose the preceding search subject.**
   Search receives only the current queued text. A phrase such as “what about
   today?” becomes a standalone query and loses the event identity. The model
   sees conversation context only after bridge-owned search has completed, so it
   cannot repair retrieval.

3. **Candidates are truncated before bridge ranking.**
   The local SearXNG instance returns roughly 20–30 candidates for the reproduced
   topic, but the provider adapter keeps only the configured final result count
   before unified ranking. Recall and final prompt result limits currently share
   one setting.

4. **Missing structured publication dates are amplified into insufficiency.**
   The enabled engines usually omit a structured publication field. The
   freshness gate accepts a full calendar date, but common month-day text cannot
   reliably count as recent evidence.

5. **Assessment evaluates the collection, not answer-slot coverage.**
   Generic evidence can become sufficient at a low relevance threshold, while
   time-sensitive evidence is reduced to a binary recent-item requirement. There
   is no middle state for a strong current answer that should carry a short
   qualification.

6. **Engine coverage is narrow.**
   Local SearXNG currently keeps only Naver and Yandex. Health does not guarantee
   strong recall for Chinese esports, official event pages, or live schedules.

## Structural live-test summary

Without printing query text, URLs, or evidence content, the same event topic was
tested with base Chinese, date-pinned English, and official-site-shaped variants:

- each returned about 19–29 candidates;
- the date-pinned English variant had substantially more result shapes matching
  both the event and final/schedule intent;
- almost no candidates contained a structured publication date;
- no engine was reported unresponsive.

The primary bottleneck is therefore false scarcity created by query planning,
early truncation, date parsing, and answer gating—not total search unavailability.

## Feasible approaches

### A. Tiered trustworthy answers (selected)

- Add event/schedule intent and date, official, and bounded English expansions.
- Keep a short-lived, sanitized last-search subject scoped to the same group and
  user for clearly elliptical follow-ups.
- Separate provider candidate recall from final prompt evidence count.
- Recognize month-day evidence when the query year/current date makes year
  completion unambiguous and safe.
- Add a usable-with-qualification evidence tier for non-high-risk current facts.
- Expand SearXNG engines only after per-engine live health verification and keep
  partial-failure degradation.

This reduces false refusals while retaining strict gates for conflicts and
high-risk exact values.

### B. Lower the existing threshold only

Small change, but it does not solve follow-up resolution, single-query recall,
early truncation, or engine coverage and may promote stale evidence.

### C. Model-generated plans and model-only evidence arbitration

More flexible language understanding, but adds latency, cost, and variability and
widens the context boundary. It is not the preferred core path for an independent
qq-hermes runtime.

## Decision

Use approach A. For a date-matched, highly relevant, non-conflicting event result,
give the current best answer and add at most one natural qualification when the
source is not authoritative. Preserve strict refusal or conflict behavior for
high-risk exact values and materially conflicting sources.

