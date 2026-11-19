# Measured chat deadlines and non-official vision routing

Date: 2026-11-19. Source baseline: `0793800`.

## User request and scope

Measure successful ShanghaiTech response durations, allow a small margin before
fallback, put custom GPT-6.1 first and official DeepSeek last, and select the
second-fastest previously used recognition route while avoiding official vision.
Primary chat remains ShanghaiTech Kimi. No unsolicited QQ probe, production
history replay, private-image replay, proactive/private enablement or schema
migration. Independent drawing, auxiliary memory and web-search routes retain
their existing settings.

## Data and measurement

Snapshot: 2026-11-19T09:29:39+08:00. Read the content-free usage ledger for the preceding
60 days. Reconstruct requested endpoint/model hashes from private configuration
snapshots and known deployed aliases without logging endpoint or credential
values. Use requested routes, because provider-returned model names can differ.
A successful sample requires transport `outcome=ok`, `response_state=valid` and
numeric duration. Attempts include failures, which are never assigned a fake
successful duration. Exclude `image_generation` from recognition even though
both use an image transport kind. All recorded recognition routes are mapped.

Median averages the two central values for an even sample. P95 uses the
nearest-rank method, index `ceil(0.95*n)-1`. These are successful response
latencies, not end-to-end user response times or task accuracy scores.

### ShanghaiTech direct chat

| Route | Valid / attempts | Mean s | Median s | P95 s | Max s |
| --- | ---: | ---: | ---: | ---: | ---: |
| ShanghaiTech / ShanghaiTech/DeepSeek-V4.1-Flash | 119 / 160 | 7.777 | 7.384 | 13.169 | 14.968 |
| ShanghaiTech / ShanghaiTech/GLM-5.3-Flash | 30 / 54 | 8.405 | 7.366 | 14.687 | 14.872 |
| ShanghaiTech / ShanghaiTech/Kimi-K3.1-Pro | 0 / 47 | — | — | — | — |

Select **17 seconds**: ceiling of the largest successful direct-chat P95
(14.687s) plus two seconds. This also exceeds the largest observed successful
sample (14.968s) by approximately two seconds. The old 15s deadline censors the
historical distribution: this does not establish that 95% of all requests would
finish under 17s, nor establish a successful Kimi full-chat latency. Kimi has no
successful direct records in this window; its short compatibility probes must
not be substituted for actual full-context tool conversations. Keep a bounded
opportunity for it, then use GPT rather than spend long waits on congestion.

### Auxiliary ShanghaiTech calls (separate workload)

| Route | Valid / attempts | Mean s | Median s | P95 s | Max s |
| --- | ---: | ---: | ---: | ---: | ---: |
| ShanghaiTech / ShanghaiTech/DeepSeek-V4.1-Flash | 387 / 391 | 9.595 | 4.073 | 45.246 | 86.078 |
| ShanghaiTech / ShanghaiTech/GLM-5.3-Flash | 88 / 234 | 3.25 | 2.41 | 6.95 | 26.606 |
| ShanghaiTech / ShanghaiTech/Kimi-K3.1-Pro | 505 / 591 | 20.471 | 4.817 | 89.924 | 125.387 |

These combine extraction, summaries, drawing preparation and memory organization
with different input/output sizes and existing budgets. Kimi's long tail is
visible here. Do not mix these samples into the direct-chat threshold or silently
replace their existing budgets; this release changes the foreground chat cutoff.

### Deployed recognition routes

| Route | Valid / attempts | Mean s | Median s | P95 s | Max s |
| --- | ---: | ---: | ---: | ---: | ---: |
| ShanghaiTech / ShanghaiTech/Qwen3.8-Flash-Next-FP8 | 70 / 97 | 9.455 | 7.949 | 23.396 | 25.822 |
| custom / gpt-5.6-terra | 33 / 59 | 11.703 | 11.617 | 18.553 | 19.616 |
| custom / gpt-6.1-terra | 18 / 18 | 10.238 | 9.759 | 17.81 | 17.81 |
| official / deepseek-flash | 4646 / 4957 | 2.149 | 1.879 | 4.09 | 24.762 |

Qwen is the second-fastest after official DeepSeek by successful median and mean,
and therefore remains ordinary/deep primary. Replace its official fallback with
custom **GPT-6.1-Terra**. This removes official DeepSeek from both recognition
slots. Qwen's failures and GPT's smaller sample remain material limitations;
GPT history mainly contains selected deep-image work, while Qwen mainly contains
ordinary recognition. This is not a paired recognition-quality comparison.

## Bounded live checks

Use invented data only, never group history. One approximately 40,789-token
synthetic context with a single tool schema, thinking disabled and 256 output
tokens; fixed 45s deadline per model. GPT alone receives one tool-result followup.
Then use the same invented receipt and four exact typed fields for each selected
vision route, 512 output tokens and fixed 30s deadline. No retries or budget
extensions to obtain a success; failed results are retained.

| Probe | Result | Seconds |
| --- | --- | ---: |
| Kimi, synthetic long tool input | Timeout | 45.047 |
| GPT-6.1-Sol, same long tool input | Valid tool call | 3.495 |
| GPT-6.1-Sol, tool result continuation | Correct returned quantity | 3.569 |
| ShanghaiTech Qwen, invented receipt | 4/4 correct fields | 2.064 |
| GPT-6.1-Terra, same receipt | 4/4 correct fields | 2.709 |

Small probes establish current compatibility, not sustained latency guarantees.
No extra official DeepSeek probe was needed: recent natural calls and the
read-only balance check already confirmed availability.

## Implementation and configuration

- `DIRECT_PRIMARY_TIMEOUT_SECONDS=17`.
- VICE becomes custom `gpt-6.1-sol`; SECOND_FALLBACK becomes official
  `deepseek-flash`. Swap model/provider/endpoint/key references together, preserving
  the original secret values and independent drawing/search references.
- `MODEL_FALLBACK_503_ONLY=false` selects the existing general failure/empty
  policy, so status/quota failures can move to the next configured provider.
  The restricted policy remains available without changing its eligibility.
- `generate_direct_agent_reply.complete` now advances the request-local fallback
  index under both policies. Preserve the first empty-answer prompt repair,
  tool-result messages and new-request reset. Child-worker failures follow the
  same shared route behavior already used by the restricted policy.
- Keep 150s total native session, 60s individual backup cap, token accounting,
  attempt limits and congestion gate. A final backup is still bounded by the
  remaining request time/tokens; it does not receive a fresh session budget.
- Qwen remains primary recognition. `VICE_IMAGE_MODEL=gpt-6.1-terra` points to the
  existing custom GPT channel/key; automatic vision fallback stays enabled.
- Deep vision reserves `min(20s, fallback.timeout, remaining/2)` for backup,
  replacing the 6s allowance measured specifically for official Flash. This
  accommodates Terra's observed 17.81s P95 without increasing the original tool
  deadline or primary 20s cap. Reuse the same prepared images and question.
- Passive logging remains content-free. No credential values or private provider
  endpoints are included in this report. Existing unrelated watchdog edits are
  excluded from the scoped commit.

## Verification and activation

The targeted routing/network/congestion/vision/status/editor/subagent/answer
suite passed **364 tests in 44.43s**, with the project SQLite library preloaded.
The preceding run exposed one old subagent assertion that expected broad-mode
continuations to return to the primary; it now checks the intended backup
pinning while preserving the exact attempt/token accounting assertions.
Changed Python files parse successfully and `git diff --check` passes.

Implementation commit: `27edcc0`. Activated after an idle check and a mode-0600
private environment backup, restarting only qq-bot. NapCat stayed online.

Live admin verification confirmed primary Kimi, first backup GPT-6.1-Sol, final
backup official Flash, 17s primary cutoff and the broad failure/empty policy.
Ordinary/deep vision both resolve to Qwen, vision backup to GPT-6.1-Terra.
Drawing remains image-2.6-flare; the independently configured official search
source remains ready. Health HTTP 200, confirmed online, fresh heartbeat and
zero startup error records. The changed endpoint/key references were validated
in memory before writing configuration. No QQ test message was sent.

## Rollback

Restore only changed VICE/SECOND_FALLBACK/VICE_IMAGE route fields, primary cutoff
and fallback-policy flag from the private pre-deployment backup, then restart
qq-bot while idle. Revert this scoped source commit if the prior routing-index or
vision reserve behavior is required. Do not overwrite unrelated environment
changes or restart NapCat. The raw historical negative observations remain intact.
