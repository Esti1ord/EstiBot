# Stage E: Fixed No-Send Replay

## Goal and hypothesis

Verify that treatment retrieval improves relevant background recall without increasing false retrieval, stale assertion, latency, or prompt budget.

## Frozen data

`tests/fixtures/background_facts_replay_v1.json` is invented-only and covers a stable preference, alias/relationship, recurring group context, topic callback, expired location, contradictory location claims, cross-group isolation, and credential detection.

## Conditions and metrics

Control contains no retrieved learned facts. Treatment uses the unchanged local repository query. Metrics are relevant count, control/treatment recall, false retrieval count, nearest-rank p95, maximum selected facts, and maximum rendered characters.

## Result

The frozen six-case gate passes in automated tests: treatment recall is 1.0, false retrieval is zero, maximum facts is at most eight, rendered content is at most 1,200 characters, and local p95 is at most 25 ms in the test environment.

## Limitations

This is deterministic invented evidence, not human judgment or real-group prevalence. It supports implementation correctness and safe rollout sequencing, not a claim of production conversational improvement by itself.

## Commit and rollback point

The replay fixture and evaluator are frozen in implementation commit `e76e3c9145b7442c43b0036e018fd6d3d4ebae76`; the initial standalone research record is frozen at `e6e9f8b4a5710a9ee6f29b6812f3264c9f46f243`. The replay is offline and has no production behavior to roll back.

## Next gate

Visible consumption remains a separate switch and must preserve current-message/quote/recent-context priority.
