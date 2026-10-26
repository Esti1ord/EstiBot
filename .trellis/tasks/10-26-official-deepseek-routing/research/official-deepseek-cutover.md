# Official DeepSeek text cutover

## Goal, baseline and scope

On 2026-10-26 the user requested removal of the unstable OpenCode free model in
favor of official DeepSeek. The user subsequently clarified that GPT must remain
the deep-image inspection model. This is a provider routing change, with no new
participation, prompt, memory-retrieval or factuality variable.

Baseline: OpenCode free Flash primary; official Flash text fallback; background
memory and summaries inherit primary. Ordinary image recognition uses official
Flash, while model-selected deep inspection uses GPT. There are no configured
direct, per-group or auxiliary text overrides.

## Implementation and decisions

- Promote the complete existing official `deepseek-flash` destination to primary,
  including its credential reference and source label. Clear conflicting primary
  URL/key aliases and remove the unused gateway credential from the bot environment.
- Disable the identical Flash text fallback instead of adding duplicate requests.
  Keep existing budgets, repair behavior and background deferred retries.
- Stop and disable `opencode2api.service` after the bot successfully restarts with
  official routing. Retain historical proxy records, fixtures and deployment assets.
- Preserve ordinary vision and GPT deep inspection. A temporary on-disk change
  to the deep-image route was restored before any restart could apply it; the live
  GPT route was unchanged. Configuration and process environment agree afterward.
- Update configuration examples and current operator documentation. No application
  runtime source was changed by this task. Existing unrelated working changes are
  preserved; generic transport support is not removed or hardcoded to a provider.

## Verification

Existing synthetic regression suites:

```bash
./venv/bin/python -m pytest tests/test_text_transport_http.py tests/test_text_thinking_override.py tests/test_answer_agent.py tests/test_deepseek_text_policy.py tests/test_config_utils_module.py tests/test_quota_optimization.py tests/test_memory_organization_runtime.py -q
./venv/bin/python -m pytest tests/test_config_utils_module.py tests/test_vision_review.py tests/test_vision_module.py -q
```

Results: 86 passed in 9.35 seconds; 60 passed in 2.30 seconds respectively.
The configuration tests overlap; these are not 146 unique tests. The second run
checks the updated example. No full-suite or language-quality claim is made.

Bounded official client probes, with invented inputs and `endpoint_test` usage:

| Probe | Result | Seconds |
| --- | --- | ---: |
| Plain completion | expected synthetic answer | 0.98 |
| Native tool call | expected tool and arguments | 1.08 |
| Tool-result continuation | expected synthetic answer | 0.84 |
| Synthetic image transcription | expected generated text | 0.71 |

The vision probe confirms existing official vision compatibility; it does not
authorize replacing GPT or measure comparative image quality. No real group
history/images, search calls or QQ test messages were used in these probes.

Before the bot restart, reply queues, active reply workers and in-flight counters
were zero and nightly organization was inactive. Afterward, application health
passed, OneBot reconnected, and live admin routes confirmed official Flash text
and ordinary vision plus enabled GPT deep inspection. OpenCode is inactive,
disabled and has no service process. Private messages, legacy proactive speech
and the four rolled-back speech-experiment switches remain disabled.

## Safety, rollback and limitations

Changed private environment fields have mode-0600 rollback snapshots in ignored,
mode-0700 directories. Credentials, identifiers, private endpoints, prompts and
responses are excluded from this record. Restore only changed routing fields if
necessary, not an entire old environment. Re-enabling OpenCode is not automatic
recovery under the user's current choice. Historical implementation reference:
`d3be0a2`; this configuration change does not reverse the F5 rollback.

The ordinary and native text routes now depend on official Flash availability;
the disabled same-route backup provides no independent outage redundancy. The
probes establish current connectivity, not sustained reliability or human quality.
The existing canonical routing and error-handling specs already cover this change;
no new runtime contract is introduced.

No next experimental variable is introduced. Any later provider change should
retain GPT inspection unless the user explicitly changes that preference.
