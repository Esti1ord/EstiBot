# Tavily primary with AnySearch assist

## Goal

Make Tavily the main bridge-owned search source and add AnySearch as auxiliary
coverage while preserving qq-hermes independence, verified evidence handling,
and a reliable local fallback.

## What I already know

- Tavily is configured, live-verified, and currently secondary to SearXNG.
- The current typed configuration supports only primary plus one secondary.
- Direct AnySearch HTTP support exists, but `ANYSEARCH_API_KEY` is not configured.
- Anonymous AnySearch previously returned `authentication_required`.
- The historical `any-search-skill` was a Hermes prompt/tool behavior rather than
  a qq-hermes provider and is no longer part of the independent runtime path.

## Open Questions

- An operator-owned `ANYSEARCH_API_KEY` is not currently present. The current
  anonymous route returned usable evidence during structural verification; the
  authentication-required branch remains covered with a synthetic provider
  response and a one-network-call circuit assertion.

## Requirements

- Tavily is the main retrieval source.
- Auxiliary search must not override stronger Tavily evidence merely due to
  provider order.
- SearXNG remains a no-key local fallback unless explicitly removed.
- Extend the fixed two-route configuration to explicit primary, assist, and
  fallback roles while preserving existing environment-key compatibility.
- Tavily primary receives the full bounded per-query candidate request.
- AnySearch assist receives a smaller bounded candidate request and may
  supplement or survive Tavily failure, but does not replace Tavily as the main
  source.
- SearXNG fallback is called only when both primary and assist produce no usable
  evidence for that provider request.
- Queries, evidence, endpoints, keys, prompts, and response bodies remain absent
  from logs/admin/metrics.
- Partial provider failure remains usable.
- Do not silently adopt provider-returned AnySearch onboarding credentials.

## Acceptance Criteria

- [x] The selected architecture is explicitly independent of Hermes.
- [x] Tavily is invoked as the main provider for required searches.
- [x] AnySearch contributes auxiliary evidence when available and fails safely
  otherwise.
- [x] SearXNG fallback behavior is defined and tested.
- [x] Full tests, evaluator, and live structural checks pass.

## Technical Approach

Replace the fixed primary/secondary pair with explicit primary/assist/fallback
roles while retaining compatibility views. Tavily and a smaller AnySearch assist
request run under one request deadline. If neither produces usable evidence,
invoke SearXNG with the remaining deadline. All candidates still enter the same
bridge ranking and assessment pipeline.

## Decision (ADR-lite)

Use bridge-owned direct AnySearch API assistance. Do not restore the
Hermes-dependent skill path. Configure Tavily primary, AnySearch assist, and
SearXNG fallback. An operator-owned key remains optional while anonymous access
is available and can be added later without changing the route topology.

## Out of Scope

- Automatically accepting AnySearch provider-returned registration credentials.
- Sending full chat history or prompts to any search provider.
- Restoring Hermes/tool participation without explicit user confirmation.

## Research References

- [`research/anysearch-skill-vs-provider.md`](research/anysearch-skill-vs-provider.md)
  — historical skill dependency, current provider state, and options.

## Technical Notes

- Relevant archived task:
  `.trellis/tasks/archive/2026-06/06-13-enable-proactive-any-search-skill-in-bot-conversations`.
- Final local configuration: Tavily primary, AnySearch assist with an eight-result
  cap, and loopback SearXNG fallback. Anonymous AnySearch was live-available at
  verification time; an operator key can be added later without changing roles.
- Verification: 603 tests passed; all 15 offline evaluator categories and
  dimensions scored 1.0; live primary+assist returned 15 candidates (7 Tavily,
  8 AnySearch) without fallback, while a forced total miss returned 20 live
  SearXNG fallback candidates. Admin reported three configured/ready roles.
