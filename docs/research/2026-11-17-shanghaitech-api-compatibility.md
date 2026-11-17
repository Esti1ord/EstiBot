# ShanghaiTech DS API compatibility assessment

Date: 2026-11-17. Runtime baseline: `26c78de`; deployment record: `9bd3be5`.
Requested model: `ShanghaiTech/DeepSeek-V4.1-Flash` on the configured compatible
channel with its dedicated credential. This is an operational compatibility
check, not a model-quality benchmark or a verified identity attestation.

## Conclusion

No mandatory runtime adaptation was found. Keep the existing OpenAI-compatible
Chat Completions transport, native tool parser, explicit disabled-thinking
setting and ordered fallback chain. Do not switch endpoint formats or expand
latency limits on the strength of this small sample.

Two qualifications matter:

1. Successful inspected responses identify their model as `deepseek-pro`, rather
   than the requested catalog name. This may be a gateway alias or backend
   mapping. The probes do not establish the actual underlying weights/version.
   Route accounting correctly uses the requested model, so the differing response
   alias does not silently rename the configured route or break parsing.
2. Response time is variable. Several tiny requests timed out, including one
   repeated arithmetic case under the production 15-second total deadline.
   This is distinct from a demonstrated parameter/JSON/tool protocol rejection.
   Existing timeout fallback remains appropriate; causal attribution to provider
   queueing, compute, routing or connection behavior is not established.

## Conditions and evidence

All prompts were invented. No chat archive, real group information, image or QQ
send was involved. Credentials and endpoint values came from the ignored local
configuration and were never written into the report. Raw provider responses
and reasoning text were not retained.

The first matrix used an HTTP client with environment proxy inheritance disabled,
at most two concurrent requests, 30-second socket timeouts and a 35-second outer
cap. Ordinary output caps were 512 tokens; thinking probes used 1024. Followups
used the actual production `post_json_with_total_deadline` helper with a fresh
client, 15-second total deadline and the configured 8192-token cap for the three
text retests. Followups are separately named; they do not erase initial failures.

There were 18 generation requests plus three catalog reads. Twelve generation
requests succeeded and six timed out. This deliberately varied feature/parameter
sample, including repeat cases, is not an estimate of production failure rate.
Successful nonstreaming requests took 0.686–9.823 seconds. One successful streaming
request took 20.125 seconds, with its first data chunk at 20.104 seconds.

Aggregate evidence: [probe results](./2026-11-17-shanghaitech-api-probe-results.json).

## API formats

| Interface | Evidence | Current integration decision |
| --- | --- | --- |
| `GET /v1/models` | Requested catalog ID found | Discovery only |
| `POST /v1/chat/completions` | Text, tools, JSON and SSE succeeded | Keep this existing production format |
| `POST /v1/responses` | Initial 30-second timeout; fresh-client followup succeeded in 5.513 seconds with `object=response` | Supported in this test; migration unnecessary |
| `POST /v1/messages` | Anthropic-shaped message succeeded in 2.103 seconds | Supported in this test; migration unnecessary |

Paths above denote the conventional API suffixes, not disclosed channel URLs.
The catalog advertises all three formats. Anthropic testing supplied the
`anthropic-version: 2023-06-01` header and both same-channel Bearer and x-api-key
credentials; this does not establish which authentication header is necessary.

## Basic features

| Feature | Result |
| --- | --- |
| Chinese/system instruction | Initial timeout; production-transport retest returned the exact expected short Chinese answer in 1.153 seconds |
| Multi-turn recall and arithmetic | Initial timeout; retest correctly recalled an invented label and computed 17+25 in 4.144 seconds |
| `response_format=json_object` | Correct two-field object; 6.439 seconds |
| `response_format=json_schema`, strict schema | Correct object on this probe; 0.686 seconds; not proof of strict enforcement for every schema |
| `tools` + `tool_choice=auto` | Correct tool name and JSON arguments; tool-only response parsed despite missing content; 0.771 seconds |
| Tool-result continuation | Parsed assistant tool call plus matching `tool_call_id` and synthetic result returned the exact expected value; 0.750 seconds |
| Forced named tool | Tool call succeeded; 9.823 seconds |
| `tool_choice=none` | Text-only response, no tool call; 3.219 seconds |
| `thinking={type:enabled}` + `reasoning_effort=low` | Correct arithmetic answer and separate `reasoning_content`; 0.844 seconds |
| Explicit disabled thinking | Successful basic/JSON/tool requests carried the deployed disabled setting and no reasoning text. The dedicated arithmetic case timed out at 30 seconds and again at 15 seconds |
| Omitted thinking setting | One 15-second timeout; default behavior remains unconfirmed |
| SSE stream with usage | Standard `data:` chunks, terminal `[DONE]`, correct final text and usage; first chunk arrived only after about 20 seconds |
| Token usage | OpenAI prompt/completion/total counts and detail objects normalized correctly, including zero cache and reasoning counts |

The catalog additionally declares a 524288-token context, text/image input and
`low/high/xhigh/max` reasoning efforts. Large contexts, vision, the non-low efforts,
parallel multi-tool execution and schema enforcement under adversarial input were
not tested. Those declarations are not authorization to reroute current vision.

## Code-path review and adaptation decision

- `model_client.apply_text_thinking_override` already sends
  `thinking={type:disabled}` and removes reasoning effort when the deployment
  disables thinking. It applies to the custom channel, not only the official
  DeepSeek hostname. Retain this explicit setting; the unset default is unknown.
- `native_chat.complete` already sends the required messages, max_tokens, tools,
  auto/none tool choice and JSON-object format.
- `native_chat.parse_turn` accepts missing/null content on tool-only replies,
  validates stringified JSON arguments and preserves separate reasoning content
  in the transient session. Reasoning does not become a chat reply.
- Extra `provider_specific_fields` can be ignored; the inspected field was empty.
  No compulsory extra tool-continuation field was observed in disabled mode.
- `model_usage.normalize_usage` handles the observed usage structure. No billing
  rate is inferred from the response alias or official DeepSeek prices.
- The current native request switches after 15 seconds to the configured official
  DeepSeek backup and then GPT on eligible failure, within its existing budgets.
  A timeout does not identify an API incompatibility. No new retry loop or longer
  timeout was introduced.
- Responses and Anthropic success do not justify replacing a working native
  OpenAI tool path. Streaming is not a demonstrated latency remedy here.

## Offline validation and operational boundary

81 existing tests passed:

```bash
LD_PRELOAD="$PWD/deploy/sqlite/.runtime/libsqlite3.so.0" venv/bin/python -m pytest -q \
  tests/test_answer_agent.py tests/test_model_client_module.py \
  tests/test_model_usage.py tests/test_fallback_timeout_policy.py
```

These cover parser/tool behavior, HTTP request construction, accounting and
fallback deadlines. No production source, credential, timeout, feature switch
or route was changed during this assessment, and no restart was needed.
