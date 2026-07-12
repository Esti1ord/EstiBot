# Search Runtime v2 Phase 3b — pure planner

`qq_hermes_bridge/search/planner.py` is the canonical intent-to-plan boundary.
It consumes one already-classified `SearchIntent` and emits a frozen
`RetrievalPlan`; it does not inspect chat history, runtime globals, provider
state/results, caches, prompts, ranking, or assessment.

Policy records only fixed, content-free `planning_facets` on `SearchIntent`.
The planner consumes those typed event/current/official/disambiguation/news and
strict date-shape facts instead of scanning the query again with classification
dictionaries. Version, score, metric-range, imprecise-date, and real event-date
semantics therefore stay at the single policy boundary.

## Variant contract

Plans contain at most four independently sanitized, case-insensitively unique
variants. Each records why it exists instead of making later code infer purpose
from position or text:

| Expansion | Purpose |
|---|---|
| Sanitized base subject | `primary` |
| Exact-date or freshness complement | `date` |
| Official schedule/original-source complement | `official` |
| Full-name disambiguation, metric methodology, or English recall | `corroboration` |
| Later assessment-driven dispute query | `conflict_resolution` |

Language and target-date metadata travel with the variant. A range stays on
`RetrievalPlan.intent.date_range`; it is not collapsed into an invented single
date. Preferred domains accept only normalized hostnames, never arbitrary user
text or URLs. IP literals/abbreviations, credentials, wildcards, single-label
hosts, and local/reserved private suffixes are rejected.

## Budget contract

`PlannerOptions` bounds compatibility inputs before they enter the typed budget:

- prompt evidence: `1..10`, default `5`;
- candidates: `10..50`, default `20`;
- total time: `0.1..60` seconds, default `8` for invalid, NaN, or infinite input;
- follow-ups: at most one.

Stable, current/live, and high-risk metric intents receive increasingly capable
but bounded provider/page limits. These are planning metadata in Phase 3b; v1
provider scheduling and execution are unchanged.

## V1 compatibility and Phase 7 removal

Canonical v2 planning never turns a date-less event into today. The temporary
`PlannerOptions.date_less_event_today_compatibility` switch is enabled only by
`search_service.build_search_plan`, preserving existing v1 query strings, order,
category, bounds, and call count. For v1 parity it also retains the historical
first-day projection used by a date range's English recall query.

Phase 7 removes the v1 `SearchPlan` projection and this option. No v2 runtime,
provider, or future orchestrator may enable it.

The generic v1-to-v2 adapter preserves every valid legacy query, its order, and
category. It copies purpose metadata only on an exact canonical query match; an
unmatched custom legacy query receives the fixed safe `primary` fallback, never
a purpose guessed from its position or words.

Opaque plan IDs are generated locally through an injectable factory. Plan and
variant contracts suppress `repr`; IDs and query content do not enter logs,
admin, metrics, prompts, or visible replies through this phase.

## Verification

```bash
./venv/bin/python -m pytest tests/test_search_planner_module.py tests/test_search_service_module.py tests/test_search_v2_contracts.py tests/test_search_policy_module.py -q
GROUP_IDS=975805598,1079839771 ./venv/bin/python -m pytest tests -q
./venv/bin/python -m qq_hermes_bridge.search_eval
./venv/bin/python -m py_compile bridge.py qq_hermes_bridge/*.py qq_hermes_bridge/search/*.py qq_hermes_bridge/search/providers/*.py
git diff --check
```
