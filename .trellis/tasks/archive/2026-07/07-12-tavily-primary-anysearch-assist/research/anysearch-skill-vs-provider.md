# AnySearch skill versus bridge-owned provider

## Repository finding

The archived task
`.trellis/tasks/archive/2026-06/06-13-enable-proactive-any-search-skill-in-bot-conversations`
documents the former `any-search-skill` behavior. It did not implement a search
backend in qq-hermes. Instead, direct/proactive prompts instructed the Hermes
runtime to invoke an externally available skill.

That design depended on Hermes CLI/model tool execution and allowed the model to
decide and execute search. It predates the current bridge-owned SearchPlan,
provider ensemble, evidence ranking, sufficiency assessment, safe page fetching,
natural reply policy, and content-safe observability.

## Current state

- Tavily is configured and verified.
- Local SearXNG is configured and verified.
- The bridge has a direct AnySearch HTTP provider, but no operator-owned
  `ANYSEARCH_API_KEY` is currently configured.
- Anonymous AnySearch previously returned `authentication_required`.
- No current filesystem skill named `any-search-skill` is installed in the
  qq-hermes/Codex skill paths.

## Options

### A. Bridge-owned AnySearch API assist (recommended)

Use Tavily as the primary provider, direct AnySearch HTTP as an auxiliary route,
and SearXNG as a fallback. Extend the two-route configuration into an ordered
multi-route policy and keep all evidence inside bridge-owned ranking/gates.

Requires an operator-owned AnySearch API key. Without one, the auxiliary route
will remain authentication-required and cannot contribute evidence.

### B. Restore Hermes any-search-skill

Reintroduce model/Hermes skill invocation through prompts. This conflicts with
the established goal of removing Hermes participation, bypasses bridge-owned
search verification, and depends on external runtime state not present in the
current repository.

### C. Tavily primary with SearXNG assist only

Can be implemented immediately with current credentials, but does not satisfy the
explicit AnySearch request.

## Recommendation

Choose A and configure a valid `ANYSEARCH_API_KEY`. Do not restore the old Hermes
skill path.

