# Billing analysis — 2026-10-16

Read-only audit. No runtime, model, prompt, retention or scheduling changes.
Snapshot: approximately 23:40 CST, rolling 24 hours. Data comes from the local
usage ledger and authenticated admin usage view. Later queries use slightly
shifted windows; the table retains the original snapshot for consistency.

## Observed cost and coverage

4,528 HTTP attempts; 7,028,349 input tokens; 549,963 output tokens; 2,666,612
cached-input tokens. Token-weighted cache hit rate: 37.94%. All attempts have
usage/cache observations; no failed HTTP attempts or ledger observation errors
appear in this window.

Estimated USD total: **7.811552** across 4,527 priced attempts. One deep-vision
attempt has usage but no configured price. No attempt reports an actual monetary
charge. The USD estimates use the ledger's recorded official peak-price snapshot;
they are not verified account deductions and do not reconstruct discounts or
off-peak charges. Reported and estimated charges must not be added together.

| Purpose | Attempts | Estimated USD | Share of estimated cost |
| --- | ---: | ---: | ---: |
| Main answer agent | 199 | 3.565903 | 45.65% |
| Nightly structured memory organization | 65 | 2.464418 | 31.55% |
| Background fact extraction | 3,470 | 0.824568 | 10.56% |
| Reply editing | 170 | 0.528715 | 6.77% |
| Context summaries | 372 | 0.346352 | 4.43% |
| Ordinary image recognition | 251 | 0.081596 | 1.04% |
| Selected deep vision | 1 | Unknown | Excluded |

Uncached input costs approximately USD 5.61 (71.8%), cached input USD 0.117
(1.5%), and output USD 2.09 (26.7%). Cache savings matter materially despite the
small cached-input cost share.

## Main answer inputs

Each main answer attempt averages 20,568 input tokens and 59 output tokens.
Median input is 20,064; P95 25,798; maximum 27,409. Main-answer cache hit rate is
36.06%. Input accounts for 98.70% of this purpose's estimated cost.

These are per-attempt observations, not an exact cost-per-delivered-reply
measurement. The answer stage can select silence or use multiple rounds. The
combined main-answer/editor cost divided by the 170 editor attempts is about
USD 0.0241, useful only as a rough activity-normalized indicator.

## Nightly organization anomaly

The 65 calls occurred between 02:30 and 03:46 CST. They consumed 710,345 input
and 398,538 output tokens: approximately 10,928 input and 6,131 output per call.
This purpose contributes about 72.5% of all observed output tokens and has only
5.68% cache hits. Five calls reached the configured 16,384-output-token ceiling;
the ledger does not retain finish reasons, so actual truncation needs separate
generation/validation evidence.

Read-only per-group organization state shows four groups each reserved all
16 daily calls without marking the day complete. Of those, three have no newly
created structured assertions today; one has 17. A fifth group used one call
and completed with no new assertions; a sixth completed without a call. Overall
the structured assertion tables contain 30 active rows, 17 created today.

This supports investigating output size, schema/commit failures, repeated input
chunks and useful throughput before treating all organization spending as
productive work. It does not establish that all unsuccessful calls share one
cause. HTTP success is not structured-plan validation or persistence success.
The current process restarted after the nightly run, so its counters cannot
reconstruct that run's individual validation errors.

Structured assertions, legacy real-time facts and archived chat originals are
different stores. These counts do not imply missing raw chat history or count
the real-time extractor's stored facts.

## Route choice and optimization implications

The current primary text route is official DeepSeek V4 Pro. Main answering,
editing, real-time extraction, summaries and nightly organization all use it;
ordinary vision uses official Flash. Switching the primary therefore changes
background-task prices as well as visible answer prices.

For scale only, recomputing the measured nightly tokens/cache split at the
ledger's Flash peak snapshot gives approximately USD 0.6795 instead of USD
2.4644. For extraction + summaries + nightly organization combined, it gives
roughly USD 0.97 instead of USD 3.64, a difference around USD 2.66 per comparable
24-hour workload. This is a same-token price counterfactual, not a quality or
realized savings promise; another model may change output length and retries.

Suggested order:

1. Diagnose nightly plan/commit yield, capped outputs and repeated work.
2. Evaluate independent cheaper routes for background extraction/summaries and
   structured organization, retaining the answer model and validating quality.
3. Resume the measured input-layout plan: stable prompt prefix, compact delivery
   pointers, reduced duplicated evidence/images, then history batching. Preserve
   current quotations and relevant conversational anchors.
4. Batch the very frequent small real-time extractions if measured latency and
   recall remain acceptable. Call count alone overstates their cost importance.

Existing plan: `docs/input-optimization-plan.md`. Shortening visible answers
further has little effect on the main-answer bill given its tiny output share.
No production optimization is deployed by this audit.
