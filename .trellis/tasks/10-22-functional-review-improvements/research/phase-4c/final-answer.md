# Phase 4C / M13: bounded final answer repair

Entry repair excluded the final normal round even when the existing one-time
wrap-up slot remained unused. Empty or structurally malformed native responses
now share the existing single repair flag and may consume that slot. Retrieval
closes during repair, successful observations and selected delivery stay in the
session, and discretionary silence remains a model decision.

114 regressions pass: empty/invalid response/invalid tool-call final-round repair,
retained evidence and delivery, exhausted wrap-up explicit failure, model silence,
shared token exhaustion, native answering, direct replies and HTTP transport.
No extra round beyond the existing max_rounds+1 cap, extra token/time budget,
model route or real-provider attempt allowance is added. If the last available
wrap-up itself is empty, it remains explicit empty_answer failure; there is no
unbounded retry. Previously accepted safe truncated text retains its existing
honest partial-result behavior. Frozen two-provider cost contract stays intact.

All local/synthetic, no deployment/commit. See verification.json and the
reverse-checked implementation.patch. Continue to image acquisition.
