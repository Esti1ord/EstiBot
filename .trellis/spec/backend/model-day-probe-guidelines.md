# Independent day model comparison

## Scope

The user authorized a synthetic 24-hour ShanghaiTech comparison. This standalone
process never imports runtime, reads group history, dispatches real tools, sends
QQ messages, uses fallback, or updates production model selection.

## Entry points

`python scripts/probe-shanghaitech-day.py --output-dir <directory>` is dry-run.
`--live` runs/resumes; `--report` refreshes artifacts without loading credentials.
Implementation is `model_day_probe.fixture/trial/run/report/main`.

## Contracts

- Default: four fixed catalog model IDs, 48 half-hour slots, four workloads,
  one global request at a time, two-second gap, 45-second request timeout,
  256 output tokens, at most 960 requests. CLI caps rounds at 48 and timeout at
  60 seconds and disallows intervals below 1800 seconds.
- Reuse native_chat.complete and production thinking configuration. Tool schemas
  come from action_tools; only exact stat selection with empty arguments gets a
  local invented tool result. Never execute an actual action tool.
- Evaluate exact source attribution, arithmetic/JSON, a 24,105-character synthetic
  context, tool selection and tool-result continuation. Correctness and the actual
  17-second per-request production threshold are separate from transport success.
- Counterbalance each workload's first model across slots. Rotate workloads too;
  avoid using slot plus rotated offset (those cancel out for a fixed workload).
- Manifest freezes settings, route hashes, code/transport/schema hash and run times.
  One directory lock prevents duplicate runs; reserve before HTTP, never retry
  started work after restart, skip elapsed slots rather than catch up. Unfinished
  reservations count as unsuccessful, and missing coverage stays visible.
- Disable the model_usage ledger in this dedicated process. Record no URLs, key
  names/values or provider error bodies. Answers contain only bounded output from
  invented fixtures in a private separate artifact, never passive production logs.
- Report status is running, complete or incomplete. Latency percentiles are over
  successful calls only and must accompany failure rates. Rank transparently by
  timely correct result, correctness, valid-call rate and successful p95; no
  automatic production change or human-naturalness claim.
- Stop at the manifest end time. Atomic report writes permit read-only inspection;
  report mode never makes provider calls. Private artifacts use umask 0077.

## Validation matrix

Wrong JSON/value/truncation/unexpected tool -> task failure, even on HTTP success.
Slow correct answer -> correctness pass, 17-second pass false.
Network/HTTP failure -> one recorded failed attempt, no retry/fallback.
Bad stat arguments -> no simulated continuation. Interrupted reserved trial ->
no redispatch on resume. Old slot -> absent coverage, no burst of catch-up calls.
Changed frozen config -> reject resume. Empty ledger -> no success claim.

## Examples

Good: compare four models on the same invented workload and keep all failures.
Base: dry-run prints the plan with zero HTTP calls and no output directory.
Bad: infer reliability from only successful calls, retry failures until green,
use real group material, or let probes update /stat.

## Tests

`tests/test_model_day_probe.py` covers bounded fixtures, balanced ordering,
strict grading, schema/tool continuity, safe diagnostics, latency separation,
hour bins, missing/unfinished trials, resume/no-retry, torn-tail recovery,
config freeze, disabled production ledger, dry-run and no-credential report mode.
Existing network and three-model fallback suites verify the reused transport.

## Wrong versus correct

Wrong: extend a finished run or shift missed tests into another time bucket.
Correct: preserve the original schedule, report incomplete coverage, and use a
new output directory for a separately authorized comparison.


## Catalog rename (2026-11-19 evening)

The authenticated channel catalog now advertises GLM-5.3-Flash,
DeepSeek-V4.1-Flash, Kimi-K3.1-Pro and Qwen3.8-Flash-Next-FP8 without a
ShanghaiTech/ prefix. Use those exact request IDs. Preserve the earlier prefixed
run as incomplete; its manifest and result rows are frozen. A new output directory
and a new 24-hour schedule separate the new IDs and route hashes from old data.
The existing dry-run test checks the advertised default IDs. Production primary
chat and primary vision configuration must be updated together; GPT drawing and
fallback IDs are unrelated and retain their names.
