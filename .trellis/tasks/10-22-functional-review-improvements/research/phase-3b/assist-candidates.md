# Phase 3B / M11: effective assist candidate budget

Entry AnySearch normalization used candidate_results for every role, leaving
assist_candidate_results unused despite documented operator behavior. Use the
assist-specific setting only when this provider's route equals configured assist;
standalone/legacy primary AnySearch retains its existing candidate limit.

Three cases (1/8/20) verify the effective normalized count, actual MCP payload and
response clipping. 122 tests pass including provider safety/authentication, route
cache normalization, optional stack, preflight and primary integration. No extra
calls, ranking changes, schema/config migration or new settings. All requests use
MockTransport. No deployment/commit. See verification.json and implementation.patch;
reverse check passes. Revert this patch before older overlapping patches if needed.
