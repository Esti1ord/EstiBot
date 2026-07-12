# Improve Search Quality and Natural Replies

## Goal

Make bridge-owned web search more comprehensive, fresh, and accurate while
keeping final QQ replies conversational. Search rigor belongs in the hidden
orchestration layer; ordinary users should receive a direct human-sounding
answer rather than a report full of citations and source labels.

## Requirements

- Replace the single-query search request with a bounded structured SearchPlan.
- Generate complementary queries for current events, official sources, metrics,
  ambiguous entities, and multilingual coverage without leaking group context.
- Keep a deterministic fast path for obvious no-search and simple-search cases;
  model-assisted planning, if introduced, must be bounded and safely validated.
- Execute plan queries concurrently under one overall time budget, coalesce
  duplicate requests, and deduplicate normalized evidence.
- Support multiple provider implementations and route/fan out by task type.
- Rank evidence using relevance, freshness, source authority, independence, and
  content completeness rather than provider order alone.
- Add safe bounded page fetching for top candidates, with SSRF protection,
  content limits, redirect checks, and prompt-injection boundaries.
- Build claim/evidence verification, contradiction detection, and at most one
  bounded targeted follow-up search for evidence gaps.
- Preserve the one-final-reply contract. Direct failure yields a natural
  uncertainty answer or clarification; proactive failure remains silent.
- Keep final replies natural: lead with the answer, avoid source inventories,
  avoid `[S1]`-style prose, and mention evidence conversationally only where it
  materially improves trust.
- High-risk numbers, disputed claims, and explicit source requests must retain
  traceability without turning the reply into an academic report.
- Never log prompts, search plans/queries, chat content, URLs, page text,
  evidence, credentials, or final response bodies.
- Make a commit after every substantial verified stage.
- Provide an optional, reproducible local SearXNG deployment so real search does
  not depend on changing anonymous AnySearch policy or an untrusted public instance.

## Natural Reply Contract

- Ordinary answer: one to three short conversational paragraphs, normally no
  visible bibliography.
- Do not say generic AI phrases such as “根据搜索结果”“综合以上资料”“以下是详细分析”.
- Do not expose internal evidence IDs, ranking scores, provider names, planning
  steps, or verification machinery.
- Prefer natural attribution: “官方刚更新的说明里写的是……” or “几家媒体目前的说法一致……”.
- If one link is genuinely useful, append it naturally; do not dump all URLs.
- For exact current values, briefly include the as-of time or scope in normal
  prose.
- When evidence conflicts, explain the disagreement plainly and avoid false
  certainty.
- When evidence is insufficient, say what cannot yet be confirmed instead of
  padding the answer with caveats or citations.

## Acceptance Criteria

- [x] SearchPlan supports one to four sanitized complementary queries and a
      bounded overall execution policy.
- [x] Query expansion improves official/current/metric/ambiguous/multilingual
      recall without sending private identifiers or prompt context.
- [x] Multiple query results are merged deterministically, URL-deduplicated,
      and bounded before prompt injection.
- [x] At least two independent provider routes are supported or a provider
      ensemble is structurally ready with a verified secondary implementation.
- [x] Evidence ranking explicitly accounts for relevance, freshness, authority,
      source independence, and completeness.
- [x] Top-page fetching is SSRF-safe, bounded, and does not execute or obey page
      instructions.
- [x] High-risk claims require adequate evidence; contradiction and evidence-gap
      behavior are tested.
- [x] Direct and proactive latency/failure contracts remain intact.
- [x] Search-backed replies pass natural-language style tests and do not expose
      internal citation IDs or source dumps by default.
- [x] Explicit source requests and high-risk facts remain traceable.
- [x] Logs, metrics, and admin state remain content-safe and low-cardinality.
- [x] Full tests, Python compilation, and repository audits pass.
- [x] Official local SearXNG starts on loopback with JSON output enabled, passes
      a content-safe real smoke test, and no generated secret enters git.
- [x] Admin readiness reflects known runtime `authentication_required` state
      without exposing endpoints, queries, responses, or credentials.

## Implementation Stages and Commit Gates

1. Structured multi-query planning and natural-answer prompt/output contract.
2. Multi-provider aggregation, deduplication, and freshness/authority ranking.
3. Safe page fetching, claim verification, contradiction detection, and one
   bounded follow-up search.
4. Natural attribution/citation policy, offline evaluation set, quality metrics,
   final documentation, and end-to-end audit.
5. Optional local SearXNG runtime fallback, runtime provider health, and a real
   structure-only deployment smoke test.

## Out of Scope

- A general autonomous browsing agent.
- Unbounded recursive searching or background follow-up messages.
- Exposing chain-of-thought, provider internals, or evidence-ranking scores to QQ.
- Renaming the repository or metrics namespace.
