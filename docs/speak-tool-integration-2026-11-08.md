# Main-model voice tool integration

## Goal and baseline

Expose the existing Japanese speech capability as a tool analogous to draw,
without requiring the user to type /speak. The model decides when a spoken
response suits the current exchange. Baseline is commit `b019acd`: only explicit
/speak commands use the enrolled legacy group's independent voice queue.

This change adds one capability to that group's ordinary answer loop. It does
not change the voice model, Japanese/Chinese language pairing, TTS settings,
participation policy, private/proactive switches or enabled groups. No additional
chat-model call is needed: the answering model writes both tool arguments.

## Implementation and example

`answer_tools.enabled_tools(speak=True)` exposes `answer_agent.SPEAK_TOOL`:

```json
{"name":"speak","arguments":{"text":"こんにちは。今日もよろしくお願いします。","translation":"你好。今天也请多关照。"}}
```

This invented example follows the actual path:

1. `runtime.generate_direct_agent_reply` offers the tool only if
   `speak_tool_active(event)` passes and this is not a proactive opportunity.
2. The model calls speak with the final Japanese script and Chinese translation.
3. `submit_speak_tool` checks fields, script, output guards, enrollment and source
   epoch, then returns `queued`, `busy`, `duplicate`, `unavailable` or
   `invalid_arguments`. The call does not wait for TTS or QQ delivery.
4. `SPEAK_QUEUE` owns the background request. It shares its existing global
   running/waiting slots with /speak; no second GPU queue is created.
5. `process_speak_request` uses prepared tool arguments directly. Command jobs
   still generate a script through their existing prompt/choose_delivery path.
6. Both paths converge before synthesis, then use the existing source-guarded
   central sender. Confirmed Japanese audio is followed by Chinese translation
   quoting its actual message ID. Each confirmed send enters history separately.

The main model can finish with a short acknowledgement. Its tool result is an
admission receipt, not a successful delivery or a new factual source. The same
SEND_TOOLS handling now covers draw and speak, preserving settled plans.

## Boundaries and rollback

Original event identity binds source, group and requester. There are no target,
file-path or model override arguments. Voice remains limited to existing enrolled
legacy groups; subagents and private/proactive paths cannot call it. Main-model
tool descriptions mention suitable situations without a separate keyword gate.

Keep the existing local GPU single flight, execution/wait bounds, audio duration
and byte validation, group access/epoch/recall checks, credential protection,
actual-send transcript ownership and no retry after uncertain delivery. Shared
queue dedup persists source keys for ten minutes (maximum 1024), including busy
submissions. It is not a cross-restart exactly-once guarantee.

Runtime metrics reuse voice_synthesis, voice_output counters and speak_command;
ordinary answer tool traces identify speak calls. No extra content logging or
external service is added. Test fixtures are invented and mock TTS/QQ; no group
messages are sent by verification.

Rollback the integration commit to restore command-only voice while retaining
baseline drawing changes. Existing VOICE_OUTPUT_ENABLED=false disables all voice
immediately on configuration reload/restart. A targeted rollback should wait for
active voice/image/reply work to finish first.

## Validation and limitations

Focused regression commands and final deployment results are recorded below.
Audio engine and channel are unchanged; these tests validate routing and send
semantics, not perceptual audio quality or how often the live model chooses voice.
Natural usage is the next observation point; no frequency heuristic is added.

Validation completed: **437 passed in 22.85 seconds**:

```sh
python3 -m pytest -q tests/test_speak_tool.py tests/test_speak_command.py \
  tests/test_voice_output.py tests/test_draw_group_tools.py tests/test_answer_agent.py \
  tests/test_reply_actions.py tests/test_speech_intent.py tests/test_turn_understanding.py \
  tests/test_conversation_controller.py tests/test_conversation_voice.py tests/test_subagent.py
```

Compilation of the changed Python modules and `git diff --check` passed.
The deployment check uses local bridge health, OneBot connection, active reply
and draw owners, recent command activity, and the local TTS readiness/busy flags.
