# Admin direct HTTP state research

## Existing data flow

`qq_hermes_bridge/runtime.py::build_admin_state()` builds a content-safe payload, `/admin/state` serializes it, and the dependency-free JavaScript in `qq_hermes_bridge/admin_view.py` renders it. This is the correct boundary for the change; no new frontend package is needed.

## Existing reusable runtime contracts

- `text_model_http_only()` identifies strict HTTP mode.
- `primary_text_http_config_for_group()` resolves the primary/group HTTP route.
- `direct_text_http_config_for_group()` resolves the direct-reply route, including inherited primary configuration.
- `fallback_text_http_config()` resolves the fallback HTTP route.
- Each helper returns `None` unless the provider supports direct HTTP and both a base URL and API-key environment-variable name are configured.
- The actual HTTP client resolves the secret with `os.getenv(api_key_env)`, so admin readiness should additionally require a non-empty value in that environment variable.

## Design decision

Expose low-cardinality booleans and a fixed transport label, not configuration strings. This keeps the admin page operationally useful while preserving the existing rule that provider URLs, API-key env names/values, prompts, and content never enter `/admin/state`.

No active network probe is added. A five-second polling admin page should not generate provider traffic or turn transient provider latency into admin-page latency. The status means "runtime configuration is ready to attempt an HTTP request", not "the provider has just passed a health check".

## UI decision

The model panel will show `Direct HTTP API` prominently, report primary/fallback/direct readiness, and display CLI fallback as disabled in strict mode. Hermes session fields are conditionally omitted when strict HTTP is active because they are not applicable. OCR remains a separate panel with explicit independent-routing wording.

## Compatibility

Keep existing `model_routing.primary`, `selected_group`, `fallback`, `direct_strong`, and internal `hermes_errors` keys. Only add safe fields and change user-facing labels.
