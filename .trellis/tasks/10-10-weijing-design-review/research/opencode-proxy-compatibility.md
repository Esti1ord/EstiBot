# OpenCode proxy compatibility review — 2026-10-15

## Goal and baseline

Review the user's new OpenCode DeepSeek text route and repair concrete migration
gaps. This is a provider compatibility/operations change; persona, participation,
memory extraction semantics, tool schemas, image routing and prompt structure
remain unchanged.

The migration had already enabled a text-only thinking override and increased
the direct request deadline to 60 seconds within the existing 150-second answer
deadline. Ordinary and native transports already share that override. The
fallback route remains configured independently.

## Evidence before changes

In the initial post-switch observation window, the free text route recorded 89
HTTP successes with reported cache counts on all 89 calls. The eight direct
reply model calls succeeded; their median latency was 2.616 seconds and maximum
was 4.665 seconds. Reported input was 311,995 tokens, of which 199,040 were cached.
These are request counts, not necessarily distinct user turns.

Three of seven ordinary context-summary calls returned no readable text despite
HTTP success; the configured ordinary-text fallback recovered all three. Counts
are from the live ledger/runtime snapshot taken before this review's synthetic
tests. Test-generated operational log entries must not be confused with live
provider failures.

The relay's model catalogue explicitly reported zero input, output and cache-read
prices for the selected free model. Accounting intentionally had no configured
price for that relay, so all 89 text requests were classified as unpriced.

## Changes

1. Remove the native answer chain's requirement that the **primary** endpoint
   be official. A configured compatible primary can now use the already
   configured official fallback. Preserve the fallback switch, distinct-route
   check, official destination check, unchanged session/tool results and existing
   time/token accounting. No extra request occurs when the primary succeeds.
2. Add a precise free-route zero-price entry in private deployment configuration,
   based on catalogue metadata. Preserve all other entries and the official paid
   fallback estimate. Old observations are not rewritten. Requests with missing
   usage remain incomplete even when the configured rates are zero.

## Synthetic compatibility probes and limits

A short invented context-summary request returned readable text in 1.9 seconds,
with zero reported reasoning tokens. Two further invented summary probes, with
and without explicit `tool_choice=none`, returned readable text in approximately
1.2–1.6 seconds. Therefore the real empty-summary case was not reproduced, and
neither tool-choice policy nor output/time budgets were changed speculatively.

HTTP success is not proof of application success. The relay may add its own
coding-tool/system metadata; its reported token counts include upstream input.
The current cache normalization already handles its OpenAI-style cache details.
No guessed tokenizer or manual subtraction is introduced.

## Boundaries, tests and rollback

No test message is sent to QQ and no private chat is replayed for probes. Provider
probes use invented text only. Credentials are not changed; the private config
has a permission-restricted local backup. The fallback repair is tested with
mocked providers, including preservation of a successful prior search result.

Initial focused transport/agent/thinking/accounting regressions: **96 passed**.
Additional coverage verifies explicit free prices, preserved paid fallback cost,
unpriced historical observations and missing-usage requests. Final focused
suite: **97 passed** in 5.44 seconds. Compilation and diff checks passed.

During the review, a subsequent real failed reply trace confirmed a primary
request hitting its 60-second deadline without fallback. This corroborates the
source-condition defect independently of the synthetic recovery tests.

Only the bridge was restarted. Its actual process environment loaded the zero
price entry and retained disabled thinking. Both health endpoints succeeded;
QQ had a confirmed online heartbeat and no pending replies. Gateway service and
NapCat start times remained unchanged. The fallback failure sequence is proven
with mocks; no deliberate live failure or paid fallback probe was induced.

Rollback consists of restoring the scoped native-route condition and removing
only the new matching private price entry, then restarting the bridge. The
gateway and NapCat require no restart. No commit is made in the unrelated mixed
working tree. Further changes to summary output policy require a reproducible
failure or diagnostic evidence, rather than increasing every request budget.
