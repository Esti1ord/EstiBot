# AIHub cross-model latency correlation (2026-11-19)

## Scope and authorization

The user authorized reading the AIHub log page in their already logged-in local
Firefox. Read only invocation metadata and exported the same-day channel-filtered
log table through its normal UI. No credentials, private prompts, outputs, raw
account identifiers or upstream addresses are included here. No model settings,
channel configuration, deadlines or production code changed in this follow-up.

## Exact record correlation

The initially cited non-streaming request with 44,598 input / 87 output tokens
and a 10-second complete duration was another account's invocation of
**ShanghaiTech/GLM-5.3-Flash**, not Kimi. It used the same ShanghaiTech channel.
Its cache-read count was 44,160. It is a valid fast request, but not a same-model
control for the bot's current ShanghaiTech/Kimi-K3.1-Pro route.

The bot's cited request with 364 input / 15 output / 320 cached-input tokens
finished at 17:46:59 local time. AIHub recorded 48 seconds; the local ledger
recorded 47.848547 seconds, HTTP 200, background_fact_extraction. Thus this slow
request is visible on the relay itself and is not forty seconds of additional
bot-side processing after receipt. Both systems agree within displayed precision.

The relay also recorded tiny synthetic non-streaming Kimi probes with 22 input /
8 output tokens at 47 and 101 seconds. The previous client probes stopped waiting
at 45 seconds. Their eventual relay completions show that client cancellation
cannot be assumed to stop upstream generation or charges. The original tests
used tiny invented inputs, not private messages.

## Same-channel snapshot

The channel export contained 9,098 same-day entries at the time of inspection.
The table uses relay rows labelled consumption as successful/billed entries,
not an independent validation of output quality. Latencies are the relay's
rounded whole seconds; percentiles use nearest rank. Samples have different
purposes, prompts, budgets and accounts, so this is observational, not a randomized
model-quality or parameter experiment.

| Model | Entries | Consumption | Error rows | Success median | Success p90 | Success <=17 s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GLM-5.3-Flash | 8,242 | 7,852 | 390 | 10 s | 30 s | 5,859 (74.6%) |
| Kimi-K3.1-Pro | 760 | 647 | 113 | 58 s | 141 s | 132 (20.4%) |
| Qwen3.8-Flash-Next-FP8 | 95 | 95 | 0 | 9 s | 27 s | 75 (78.9%) |
| DeepSeek-V4.1-Flash | 1 | 1 | 0 | 1 s | 1 s | 1 |

The single DeepSeek entry cannot support a latency recommendation. Kimi's error
rows comprised 77 HTTP 504 and 36 HTTP 500 records. Error proportions are 14.9%
for Kimi and 4.7% for GLM in this snapshot.

Kimi account split:

- Bot account: 604 entries, 547 consumption, 57 errors; median successful latency
  59 seconds; 87 successes within ten seconds and 264 above sixty seconds.
- Other account: 156 entries, 100 consumption, 56 errors; median successful latency
  49 seconds; 10 successes within ten seconds and 45 above sixty seconds.

An earlier Kimi-only export had 747 entries; later snapshot growth explains its
slightly different counts and medians. Do not mix denominators across snapshots.

## Interpretation and limits

The apparent fast-versus-slow contradiction used different models. The bot's
48-second measurement is corroborated by relay logs, and another account also
experiences slow Kimi responses. Prior transport traces place the local wait after
request transmission and before response headers. Together these observations
point to the Kimi relay/upstream service path, not a bot-specific parser delay,
TLS handshake failure, or a universal slowness across ShanghaiTech models.

The UI does not establish whether internal queueing, upstream inference, retries
or buffering dominate. Do not claim those internal causes are proven, or that
request parameters can never affect latency. Non-streaming 0 t/s is a rounded
throughput display (15/48 is about 0.31), not evidence that zero output tokens
were generated. Both model names and full-call durations must be matched before
future comparisons.

Keep the current production configuration during diagnosis. If the user wants
to keep ShanghaiTech as primary, GLM is the better-supported latency candidate
for a subsequent small tools/protocol check. Simply increasing the Kimi deadline
would retain substantial waits; increasing it is not justified by the fast GLM
example. The independent Terra drawing refinement route remains unchanged.

## Records and rollback

This follow-up changes documentation only. The earlier diagnostic classifier
fix is commit `0a80f8b` (activation record `d99e558`); it prevents nonblocking TLS
wait context from being mistaken for a handshake error and does not change
routing. The private CSV exports remain in the user's local downloads; this
report contains only relevant aggregated metrics. Browser filters were restored
to the original account view after inspection.
