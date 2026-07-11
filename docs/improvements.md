# Deferred Project Improvements

These items were identified during the OCR and configuration review and are
intentionally deferred until the model-routing configuration work is complete.

## Runtime decomposition

`qq_hermes_bridge/runtime.py` currently combines environment-backed runtime
state, provider orchestration, queues, caching, routes, and administration.
Move these responsibilities into focused modules and an explicit application
context while preserving the `bridge.py` monkeypatch compatibility contract.

## Reproducible dependencies

Add a tracked Python dependency manifest and lockfile, plus documented clean
environment installation and test commands. The selected tool and dependency
upgrade policy should be decided before introducing these files.
