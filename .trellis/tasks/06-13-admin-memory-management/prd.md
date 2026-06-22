# Admin Memory Management

## Goal

Add a local admin dashboard feature for manually reviewing and managing QQ Hermes robot memory and self-learning content, so the operator can remove inappropriate learned memes and add or strengthen desired prompt/memory entries without editing runtime files by hand.

## User Need

The prompt architecture is currently useful and mature. The next operational need is manual curation:

- delete or disable inappropriate robot memories;
- delete or disable inappropriate memes/rules learned through the selflearning mechanism;
- manually add prompt guidance or memory entries;
- strengthen existing memories so the robot uses them more reliably.

## Requirements

- Expose the feature only through the local/admin surface, protected by the existing admin access guard.
- Keep the admin UI dependency-free and integrated with the existing `/admin` page.
- Provide a safe JSON API for listing manageable memory/selflearning entries.
- Support deleting or disabling inappropriate entries. Prefer soft-disable when the underlying storage supports it; if the existing storage only supports physical deletion, keep the operation explicit and scoped to the selected entry.
- Support manually adding entries that can be used as prompt guidance, memory, or selflearning-style meme content, matching the existing storage model where possible.
- Support strengthening an existing entry, either by increasing an existing weight/score/reinforcement field or by recording a compatible explicit override/metadata field if the storage model supports it.
- Validate all admin mutation inputs at the API boundary.
- Do not expose secrets, provider URLs, API key env names/values, full prompts, tokens, cookies, image URLs, raw user identifiers, or unrelated chat content through the admin state/API.
- Preserve existing runtime behavior for QQ messages and selflearning outside manual admin changes.

## Acceptance Criteria

- [ ] `/admin` includes a memory/selflearning management section.
- [ ] Admin JavaScript can fetch a safe list of manageable memory/selflearning entries from an authenticated admin endpoint.
- [ ] The list includes enough operational metadata to identify an entry, such as id/key, type/source, status, short preview, and safe counters/weights if available.
- [ ] Admin API supports deleting or disabling an entry and returns a clear success/error result.
- [ ] Admin API supports adding a manual entry and returns the created entry metadata.
- [ ] Admin API supports strengthening an existing entry when supported by the storage model, or otherwise returns a safe unsupported result that the UI can display.
- [ ] Non-loopback requests require the valid bridge token for all new admin endpoints.
- [ ] Tests cover route registration/access control, safe serialization, add/delete-or-disable, and strengthen behavior.
- [ ] `./venv/bin/python -m py_compile bridge.py qq_hermes_bridge/*.py` passes.
- [ ] Focused admin tests pass.

## Technical Approach

1. Inspect existing memory and selflearning storage modules/files before designing new data shapes.
2. Add reusable admin helper functions near existing admin helpers, keeping sanitization centralized.
3. Add new FastAPI admin endpoints in `qq_hermes_bridge/runtime.py` or the existing admin route module if routes are already factored out.
4. Extend the dependency-free admin HTML/JS in `qq_hermes_bridge/admin_view.py` with a compact management panel.
5. Add focused tests in `tests/test_admin_routes.py` or a dedicated admin-memory test file.

## Out of Scope

- Public QQ commands for memory management.
- Remote unauthenticated management.
- Displaying raw full prompt bodies or unrelated raw chat logs in admin JSON.
- Rewriting the overall prompt architecture or selflearning algorithm unless a minimal adapter is needed for manual curation.
- Adding a frontend build stack.
