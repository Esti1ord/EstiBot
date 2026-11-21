# Answer granularity follow-up — 2026-11-21

## Evidence and hypothesis

A production category request produced 606 characters with explanations under
all categories and additional preparation advice. The previous REPLY_SCOPE_RULE
was present in both planning and final system messages. The accepted plan itself
added adjacent advice; the base persona also retained general instructions to
provide enough information and explain steps when helping. The observed provider
was the configured first fallback after the local primary failed.

Hypothesis: explicitly retain the requested information level in the plan and
final expression, while aligning the later base-persona instructions. A broad
background goal must not become a new comprehensive task. No private dialogue,
identifiers or raw production prompts are copied here.

## Changes

Update the existing shared scope rule: categories/names are labels without
unsolicited per-item examples, uses, explanations or preparation guidance.
Explicit requests for details still receive them. Propagate this to the existing
point schema description, legacy expression suffix and two base-persona bullets.
No new schema field, classifier, keyword routing, length cap or editor call.
All group-role identity files, tool execution, participation, model routes and
long-message forward handling remain unchanged.

## Verification

203 related tests passed in 15.85 seconds. Tests include actual concise planning
and final dispatch, default/custom roles, transcript compilation, controller
behavior, optional editing and long-message preservation. The planning schema
assertion verifies scope guidance reaches the actual model tool request.

A live probe used the existing answer_agent loop and real Controller with
invented group data, shared conversation policy and current base persona. It
used the configured first fallback (matching the failing production provider),
with no action tools, private history, production usage writes or QQ sends.
Four cases were attempted:
- Game asset categories: accepted label-only plan, 137-character list, no item
  explanations or trailing guide; two rounds, 29.18 seconds.
- Website material categories: label-only plan, 109-character list; two rounds,
  8.05 seconds.
- Short food recommendation: provider timeout after 45.05 seconds, no plan or
  response. Retain this failed probe; it is not semantic success.
- Explicit uses/examples: plan includes requested explanations and examples,
  156-character response covering all three items; two rounds, 8.33 seconds.

These are simplified two-stage synthetic probes, not replay of the full private
production context. They verify the requested scope behavior in those samples,
not a guarantee of all future short replies. No fixed number of categories is
imposed. Negative transport evidence remains separate from semantic assessment.

## Rollout and rollback

Compile changed modules, check diff, commit only this change and restart at an
idle point. Revert the scoped commit to restore prior prompts and schema text.
Review future real category/name answers for unsolicited subcontent and explicit
detail requests for omissions; do not silently force all lists into six items.
