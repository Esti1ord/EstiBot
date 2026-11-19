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


## Implementation and validation

Implemented `qq_hermes_bridge/model_day_probe.py` with the CLI entry
`scripts/probe-shanghaitech-day.py`. The long-context fixture is 24,105 characters
at slot zero. All tool effects are local stubs. Persist `manifest.json`,
`results.jsonl`, `answers.jsonl`, `summary.json` and a readable `report.md`.
`summary.json` includes each model's per-case and per-hour breakdown, errors,
usage-known counts, token/cache counters and missing/unfinished coverage.

Model-order fairness tests caught an initial cancellation between workload
rotation and model rotation; the final order uses the fixed workload index plus
slot index. Each model is first once per four slots for every workload. Failed
probes are not retried. Started but uncompleted trials remain unfinished and
unsuccessful. Only completed full coverage receives complete status.

Validation: 21 dedicated offline tests passed; 51 existing network/fallback tests
passed in the prior combined 70-test run. Compilation and whitespace checks pass.
Dry-run makes zero provider calls. The CLI loads credentials only for live/plan
configuration, while report mode does not load them. A resumed run rejects changed
settings or changed transport/fixture/tool code. Unit tests use only invented
fixtures, local mocks and temporary persistence.

GLM was activated with a secure local environment backup and idle qq-bot restart.
The live status route confirms GLM primary, GPT 6.1 Sol first backup, official
DeepSeek Flash final backup, and unchanged GPT 6.1 Terra draw preparation. Online
and heartbeat checks passed. This changes inherited background text routing as
well as chat; independent image, vision and drawing prompt routes remain pinned.

### Operation

```sh
# Inspect the plan without calls.
venv/bin/python scripts/probe-shanghaitech-day.py --output-dir output/model-day-probe/2026-11-19
# Start or resume this exact one-day schedule.
venv/bin/python scripts/probe-shanghaitech-day.py --live --output-dir output/model-day-probe/2026-11-19
# Refresh the report without calls or credentials.
venv/bin/python scripts/probe-shanghaitech-day.py --report --output-dir output/model-day-probe/2026-11-19
```

The background service invocation, fixed start/end times and first-slot verification
will be added after activation. Stopping that independent service does not stop
qq-bot; resumption uses the same output directory and preserves missed evidence.


## Activation checkpoint

Implementation commit: `12e1876`. Configuration/design record: `01b341f`.

The independent user service `qq-model-day-probe-20261119.service` started at
2026-11-19 18:18:16 Asia/Shanghai and its manifest ends at 2026-11-20 18:18:16.
It runs with private file permissions, Restart=on-failure, a sixty-second restart
delay and at most three starts per hour. Its maximum uninterrupted runtime is
25 hours as a final process fuse; the script itself observes the 24-hour manifest.
This transient service survives the current conversation, not a full machine
reboot; after reboot, resume the exact CLI/output directory above. Missed slots
remain missing rather than being replayed. Use systemctl --user stop
qq-model-day-probe-20261119 to stop only the comparison.

Output directory: `output/model-day-probe/2026-11-19/`.
Readable result: `report.md`; detailed per-hour/per-case metrics: `summary.json`;
frozen schedule and protocol: `manifest.json`; attempts/results: `results.jsonl`;
private invented answers: `answers.jsonl`. All observed artifact modes were 0600.

The first attribution case reached all four models. Both successful and failed
responses were retained; service state was active/running with zero restarts.
This verifies operation only, not a reliable early ranking. qq-bot remained
healthy, online, with a fresh heartbeat after comparison startup. No benchmark
calls were sent to QQ or the live model-status ledger. Final model selection is
left to review after the full scheduled observation window.
