# Search v1 Phase 0 baseline and rollback

Date: 2026-07-12

Phase 0 instruments the existing v1 path without changing its provider order,
query fan-out, ranking, assessment, cache, fetch, follow-up, prompt, or visible
reply behavior. The frozen pre-Phase-0 parity floors are:

- full regression: 603 tests;
- offline search evaluator: 15 categories.

The internal baseline records fixed primary/assist/fallback/page-fetch/follow-up
stage outcomes, final stop reason, and locally computed Tavily basic
credit-equivalent attempts. Search-backed visible replies also record a fixed
false-refusal proxy boolean when evidence is sufficient/qualified but the final
cleaned reply still contains one of the deterministic refusal patterns. These
are dispatched request attempts and a coarse operational proxy, not
authoritative provider-billed usage. All fields pass explicit JSONL and
Prometheus allowlists. Queries, URLs, evidence, endpoints, provider names,
credentials, prompts, IDs, and response bodies are excluded.

## Verification

```bash
./venv/bin/python -m py_compile bridge.py qq_hermes_bridge/*.py scripts/*.py
GROUP_IDS=975805598,1079839771 ./venv/bin/python -m pytest tests -q
./venv/bin/python -m qq_hermes_bridge.search_eval
./venv/bin/python scripts/web-search-preflight.py
git diff --check
```

The preflight command performs no search request. It reports booleans, counts,
fixed role readiness, and the effective orchestrator mode only.

The independently reviewed Phase-0 artifact currently passes 618 tests and all
15 evaluator categories. The 603/15 values above remain the frozen pre-change
parity floors rather than being rewritten as the suite grows.

Representative production rates and latency distributions require an actual
collection window after deployment. This document does not treat a single
preflight, smoke check, or the coarse false-refusal proxy as that multi-day
semantic baseline; the collection gate remains required before v2 cutover.

## Selector and canary guardrail

```dotenv
WEB_SEARCH_ORCHESTRATOR=v1
WEB_SEARCH_V2_CANARY_ENABLED=false
WEB_SEARCH_V2_CANARY_GROUP_IDS=
```

`v1` is the default and only executable engine in Phase 0. Selecting `v2`,
including through an enabled allowlisted group canary, resolves to v1 with the
fixed `v2_unavailable_fallback_v1` status. Invalid selector values resolve to v1
with `invalid_mode_fallback_v1`. No partial v2 code is called.

## Rollback

Configuration-only rollback to the established path:

```bash
sed -i 's/^WEB_SEARCH_ORCHESTRATOR=.*/WEB_SEARCH_ORCHESTRATOR=v1/' .env
sed -i 's/^WEB_SEARCH_V2_CANARY_ENABLED=.*/WEB_SEARCH_V2_CANARY_ENABLED=false/' .env
systemctl --user restart qq-hermes-bridge.service
curl -fsS http://127.0.0.1:18765/health
./venv/bin/python scripts/web-search-preflight.py
```

If Phase-0 observability itself must be removed, revert the Phase-0 commit and
restart the same service. Search behavior does not require a data migration.
