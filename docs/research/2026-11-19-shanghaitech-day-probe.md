# ShanghaiTech primary switch and 24-hour comparison (2026-11-19)

## Authorization and scope

The user requested switching primary chat to ShanghaiTech GLM and testing
candidate primary models across an entire day before selecting the most reliable.
Use the existing channel and credentials; never send private group data or QQ
messages. Keep GPT 6.1 Sol then official DeepSeek Flash as fallbacks. Drawing
refinement stays on independently configured GPT 6.1 Terra; vision and generation
routes remain unchanged. Primary failover remains 17 seconds.

A synthetic GLM stat tool call followed by a simulated tool result and response
passed in 6.238 seconds for the two requests. No real tool execution occurred.
There are no per-group primary-model overrides or direct model aliases.

## Frozen comparison design

Candidates advertised by the existing channel: ShanghaiTech/GLM-5.3-Flash,
ShanghaiTech/DeepSeek-V4.1-Flash, ShanghaiTech/Kimi-K3.1-Pro and
ShanghaiTech/Qwen3.8-Flash-Next-FP8.

Run 48 slots at 30-minute intervals over 24 hours. Each slot covers the same four
synthetic workloads for each model: source/quote attribution, exact arithmetic
and format following, long-context evidence retrieval, and native stat tool
selection plus a simulated tool-result continuation. Rotate model and workload
order across slots. No retries, no real tools and no fallback during comparison.
Use the production native_chat transport and thinking policy. Bound each HTTP
call at 45 seconds and 256 output tokens; score the actual 17-second primary
threshold separately. One in-flight call globally and a short gap limit added
load. At most 960 HTTP calls and 245,760 requested output tokens in the run;
input and cache usage are measured separately, and unknown billing is not zero.

Persist an immutable run manifest, content-free results, private invented answer
samples and an automatically updated aggregate report. Resume the same run
without retrying already-started work; count interruption and missed slots
explicitly. Keep probes out of the live model-status ledger. Stop after 24 hours,
produce a final report and do not automatically switch production models.

Compare valid-response rate, task correctness, tool selection/continuation,
17-second usable-result rate, latency percentiles, errors and token/cache usage;
also group by task and local time of day. Present a transparent ranking, not an
opaque weighted score. Partial coverage must remain visible and cannot be called
a completed full-day result. Synthetic checks do not establish naturalness or
production behavior under full real tool/context loads.

## Release record

Configuration activation, implementation commit, tests and background run paths
will be recorded as each step completes. The previous Kimi primary is the
configuration rollback; the comparison process is independent of qq-bot.
