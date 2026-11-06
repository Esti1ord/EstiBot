# Five-second group-aware draw preparation

Date: 2026-11-06. Baseline: `cdf297f` (acknowledgment/free prompt), deployment
record `57d34c5`. The user approved contextual drawing but explicitly retained
five seconds and requested a simple implementation.

## Goal, scope and design

Reuse the existing DeepSeek Flash refinement route. Supply up to 20 recent
same-group messages, current request, requester, mentions and verified quote with
existing stable account labels. The model either returns a prompt directly or
chooses one existing read-only tool (`query_facts`, `search_history`,
`query_history`) and then returns the prompt. No additional planner/model,
keyword-based routing, mandatory query, multi-round agent, new memory store,
image editing, web access or waiting queue.

`draw_context.py` owns bounded rendering and tool selection/argument boundaries.
`image_generation.Client.refine` accepts source context and an optional bound
lookup callback, using the existing native response parser for tool calls.
`runtime.prepare_draw_prompt` owns the five-second deadline and group-bound
repository callback. Quote resolution, off-loop local work, tools and model calls
all consume that deadline, after the acknowledgment. Images retain 90 seconds;
the overall task remains 145 seconds.

## Attribution, lifecycle and privacy

Request author, mentioned people, quote author and historical speakers remain
separate. Existing account labels survive renames and distinguish same-name
members. Original records are evidence of what was said, not proof of every
claim; the model is instructed to distinguish self-descriptions, third-party
comments and jokes. Final output is a visual prompt, not raw history. Unknown
appearance can be rendered creatively rather than asserted as verified fact.

Only the originating group's existing sources are accessible. Memory switches,
repository deletion filters, source epochs, credential omission, bounded bytes,
no-paid-image-retry and outbound owner remain. Local I/O uses one BoundedWork
slot retained until actual completion, even after caller timeout. A failed or
unfinished preparation produces a notice, not an image made from unresolved
shorthand. No real chat material was used in the external smoke tests below.

## Verification and supplier finding

Invented/mocked tests cover snapshot bounds, author/mention/quote identity,
cross-group exclusion, secrets, real tool-response parsing, optional lookup,
argument scope rejection, shared timeout, source revocation, memory switches,
group-bound repositories and off-loop I/O, acknowledgment and existing delivery.

Live text-only smoke, no image/QQ sends:
- Direct prompt: successful, 1.678 seconds, zero lookups.
- Initial lookup scenario: failed in 1.643 seconds before executing a lookup.
- One diagnostic call confirmed the supplier returned two tool calls despite
  `parallel_tool_calls=false` (1.253 seconds). This failure is retained here.
- Fix: execute only the first call; return explicit "not executed" results for
  additional calls so the protocol remains valid without additional work.
- After the fix: successful prompt in 2.955 seconds, one `query_facts` lookup;
  the generated prompt included the invented reference detail. This measures the
  actual provider with a synthetic local callback, not production database latency
  or long-term reference accuracy.

Content-free smoke summaries are below the ignored directory
`output/imagegen/draw-context-smoke-2026-11-06/`. No image generation was needed.

## Rollback and follow-up

The implementation commit is the one introducing this report. Revert it to
restore command/quote-only refinement, or disable `DRAW_ENABLED` for full feature
rollback. Do not change the frozen five-second limit based on this one smoke.
Observe actual same-group context relevance, preparation failures and completed
image requests before adding more tools or another variable.

Final regression: 169 passed in 12.23 seconds. Command:

```sh
LD_PRELOAD="$PWD/deploy/sqlite/.runtime/libsqlite3.so.0" ./venv/bin/python -m pytest -q \
  tests/test_draw_context.py tests/test_draw_command.py tests/test_handlers_module.py \
  tests/test_outbound_module.py tests/test_speak_command.py tests/test_stat_command.py \
  tests/test_model_usage.py tests/test_blocking_work.py
```

Changed Python files pass compileall; diff whitespace checks pass.

## Deployment checkpoint

Implementation: `e0e7687`. Deployed at 2026-11-06 13:35:51 CST after confirming
no queued/active reply, active image, retained image or pending transport call.
Post-restart admin state is healthy: draw enabled/idle, waiting=0; QQ connected
and confirmed online with a fresh heartbeat, zero event errors/pending calls.
Service is active with NRestarts=0. Startup completed without traceback/ERROR
lines in the rollout journal window. No synthetic QQ message/image was sent.
Real-group relevance, local-query latency and creative output quality remain
observational follow-ups; the five-second limit is unchanged.
