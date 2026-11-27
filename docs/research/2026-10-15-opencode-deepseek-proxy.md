# OpenCode DeepSeek proxy deployment and answer-budget repair

## Goal and scope

The user requested deploying opencode2api and using its DeepSeek model as Esti's
current text model. This explicitly authorizes the provider/model change. The
selected public release is v1.4.0 and the discovered model is
`deepseek-v4.1-flash-free`. Its release archive digest was verified before use.
Private routing configuration, credentials and rollback copies remain outside
tracked documentation.

The previous primary text route used official DeepSeek. Only the primary text
route and its direct request timeout were changed. Image routes, group isolation,
private/proactive switches, prompts, tools, memory storage and answering-agent
budgets retain their previous configuration.

## Observed compatibility issue and repair

The relay supports ordinary Chat Completions and native function calls through
the existing clients. However, some automatic small-budget requests used their
whole completion budget for reasoning and returned no answer. A successful HTTP
status alone therefore did not establish application success.

`TEXT_MODEL_THINKING_DISABLED` is an explicit, default-off text-provider option.
When enabled, both ordinary generation and native tool transports send
`thinking.type=disabled` and remove conflicting `reasoning_effort`. This preserves
the answer budget on compatible providers. Its shared helper does not change
image/OCR calls. Without the option, previous endpoint-scoped reasoning behavior
is preserved. The deployment enables the option for its compatible text routes;
it is not intended for providers that reject the DeepSeek thinking field.

## Validation

- The gateway discovered the selected free model and became ready.
- Existing ordinary text and native `finish_turn` clients completed synthetic
  requests successfully, approximately 2.9 and 1.6 seconds respectively.
- The restarted bot's actual process environment resolved to the selected model,
  local gateway and independent credential reference. A synthetic request using
  those resolved values returned the expected answer in approximately 1.5 seconds.
- A small-budget JSON request with thinking disabled returned the expected parsed
  object in approximately 1.7 seconds, with zero reported reasoning tokens.
- Focused override, existing DeepSeek policy and HTTP transport tests: 32 passed.
  Coverage includes both transports, official and relay routes, default behavior,
  and explicit override of conflicting reasoning settings.
- Python compilation, shell syntax checks and `git diff --check` passed.
- Both user services were active and both health endpoints returned HTTP 200.

Tests used invented messages; no test message was sent to QQ. Provider smoke tests
do not prove end-to-end QQ delivery or long-term model quality/availability.

## Limitations and rollback

The anonymous free channel has no availability guarantee. The first generation
attempt timed out at 45 seconds; a second took approximately 43 seconds. Later
requests were faster. Both gateway and direct model timeouts are now 60 seconds,
within the existing answering-agent total deadline.

At the initial migration checkpoint, native answering-agent fallback only
operated between official DeepSeek endpoints. The subsequent compatibility
review removed the requirement on the primary endpoint: a compatible relay can
now fail over to the configured official route with its session/tool results
preserved. The existing generic text fallback remains configured separately.
The follow-up also configures the selected free route's verified zero prices;
paid fallback costs and previously unpriced observations remain separate.
See the standalone [compatibility review](../../.trellis/tasks/10-10-weijing-design-review/research/opencode-proxy-compatibility.md).

The gateway runs as a user service with a loopback listener, authentication,
management disabled and request-body logging disabled. The previous private bot
configuration is backed up in the deployment directory, with a local operations
document containing exact restore instructions. Restoring that configuration and
restarting the bot restores the previous route; the thinking override defaults to
off when absent. No source commit was created because this working tree already
contained unrelated user changes.
