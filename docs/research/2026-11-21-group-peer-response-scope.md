# Group-peer response scope — 2026-11-21

## Goal and evidence

The operator requested that serious practical questions retain the normal
peer-chat scope instead of automatically becoming comprehensive answers. Recent
production evidence showed recommendation and focused follow-up answers expanding
into cooking procedures. No private dialogue is copied into this record.

The broad organization rule explicitly contrasted casual reactions with enough
information to act on a solution. Also, the active concise compiler replaces this
broad rule; changing only it would not reliably affect native answering.

## Implementation

Introduce one shared REPLY_SCOPE_RULE and compose it into existing organization
and concise conversation policies. Recommendations end at the choice and relevant
reason; focused follow-ups answer the point asked. Seriousness alone does not
request a tutorial. Contextually requested operations and explicitly requested
detail remain supported. A short invented example illustrates scope, not a
cooking-specific dispatch rule. Align the legacy expression suffix accordingly.

No added model/classifier/editor, hard length budget, group-role rewrite, model
routing change, participation change, tool change or delivery threshold change.
The 200-character forwarding behavior still preserves explicitly long answers.
Fix one stale test that expected plain text although delivery now wraps a forward
node; assert the full original body and reply envelope inside that node.

## Validation and limits

Tests assert the shared policy reaches both planning and final native requests
for default/custom roles and existing generation/editor paths. Related suites
cover role selection, source preservation, conversation controllers, optional
editing, text tools and long-message forwarding.

Primary-route text probes returned network_error before response, so semantic
checks used the configured fallback route without changing production routing.
All probe inputs were invented, no QQ messages were sent, and no production
usage ledger was written. These are short-policy model probes, not full-context
live group replay or evidence of primary-model behavior.

Preserve mixed results: initial guidance shortened recommendations from 149 to
69 characters and a follow-up from 85 to 56, but both still added methods.
After explicit stopping guidance these became 48 and 37; with a short scope
example the final samples were 28 and 33. They avoid long tutorials but still
include brief method hints. This is improvement, not guaranteed compliance.
An intermediate explicit step-by-step case retained a complete 685-character
answer; a non-food recommendation stayed conversational at 78 characters.
These selected small samples do not establish a population-level success rate.

Final related regression run: 299 passed in 28.35 seconds. Changed modules
compile and git diff --check passes.

## Rollout and rollback

Deploy the scoped commit after related tests and idle checks. Revert that commit
and restart an idle service to restore the prior wording. Do not reset daily
quotas or alter unrelated dirty working-tree changes. Observe future natural
traffic for unsolicited procedures, recommendations that over-expand, and loss
of explicitly requested details before considering additional changes.
