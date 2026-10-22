# Phase 3A / H1: optional assist construction

Goal: an absent/unready optional AnySearch route must not remove the primary
search and public-page tools. Entry stack construction required all three routes;
the existing integration test explicitly expected whitespace assist credentials
to disable the stack. That expectation now checks an available stack without assist.

Primary Tavily credentials and the existing local SearXNG fallback remain required.
Only construct authenticated assist when its config and nonempty key are ready.
Validate identity uniqueness over the routes actually built. Orchestrator creation
accepts no assist and derives its auth gate from current credential readiness.
Admin readiness rechecks credentials without retaining values; health stays unknown
until observed responses. Preflight does not treat an empty authenticated credential
identity as ready. Explicit fallback credentials must also be present if configured.

170 targeted tests pass: absent/missing/blank/disabled/invalid endpoint/empty identity/
full assist matrix, real mocked primary native search, public-page tool, existing
orchestrator fallback, current readiness after revocation/rotation, required routes,
identity collision, SSRF/page fetching, admin safety and native model inputs. No
native fallback strategy, query rewriting, budget or private/proactive switch change.
All providers mocked; no external request, deployment or commit. A newly supplied
key for an unbuilt assist takes effect on stack reconstruction/config reload.

See verification.json and stage-entry-relative implementation.patch (reverse check
passed). Next independent item: make the existing assist candidate setting effective.
