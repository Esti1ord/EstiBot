# Search v2 default cutover and rollback

Search Runtime v2 is the production default. The old allowlisted canary remains
disabled. A structurally unavailable v2 stack fails closed before dispatch; the
temporary explicit v1 selector remains only for emergency rollback until legacy
removal.

## Two rollback levels

The startup-flag rollback sets `WEB_SEARCH_ORCHESTRATOR=v1` and restarts the
current service. It changes selection before any search call, but still runs the
current code artifact.

The previous-artifact rollback uses `deploy/search-release/previous-v1.json`.
Its full immutable Git revision is reconstructed with `git archive`, so the
release directory contains repository-tracked files only. The associated
`v1-rollback.env` is an allowlisted, non-secret selector contract. The drill
loads the live deployment environment into the service process without copying
`.env` into the artifact. It starts the previous service from a disposable
runtime copy so logs and bytecode cannot mutate the immutable source artifact,
verifies healthy v1, then restores and verifies the current v2 service in a
`finally` path before deleting that runtime copy.

```bash
./venv/bin/python scripts/search-release.py verify
./venv/bin/python scripts/search-release.py materialize
./venv/bin/python scripts/search-release.py drill
```

The commands print fixed booleans and bounded counts only. They do not perform a
search, contact a model or OneBot, send QQ traffic, or print configuration,
paths, identifiers, provider responses, endpoints, or credentials. The drill
finishes only after v2 is healthy again with canary disabled.

The release artifact excludes `.env`, local deployment secrets, caches, logs,
group data, bytecode, Git metadata, and all other runtime state. Search cache,
circuit and subject state are process-local, so neither rollback path needs a
state migration.
