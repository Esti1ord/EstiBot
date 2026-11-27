# Model-owned candidate participation and QQ delivery

## Goal and authorization

The user approved changing existing name, @self and reply-to-self candidates
from obligatory replies into model-selected speech or silence, followed by
independent semantic addressee, QQ quote and @ selection. The user explicitly
rejected a waiting state. This work directly reduces unwanted interruptions and
recipient mistakes; it does not enable proactive/private speech. Implementation
proceeded inline under the user's standing preference against task ceremony.

## Baseline and source comparison

Baseline is the local workspace immediately before this phase, including prior
native search, reply editing, identity mapping and rich-message improvements.
The existing WeiJing fork at `fdca9715f31f11cae19c2ccbabec1d8da948d7c5`
uses deterministic @/nickname/quoted-bot admission and fixed quote plus initiator
@ in `qqbot/core/trigger.py` and `qqbot/core/engine.py`. Its stable initiator and
trigger identity, current-message anchoring and literal-text/control separation
are borrowed. It does not already implement the autonomous choices added here.

Esti previously treated a trigger as mandatory generation, empty output as an
error, and successful ordinary/searched direct replies as quoted messages.
Research Shadow observers remain unchanged; they do not control this rollout.

## Design and implementation

- New `reply_actions.py` owns immutable, group-local selection catalogs,
  structured completion validation, ID resolution and escaped CQ rendering.
- Runtime captures targets at enqueue. Existing same-sender coalescing carries
  the incoming snapshot along with the updated trigger. Later arrivals cannot
  replace the trigger/initiator or silently add recipients to that snapshot.
- The same native answering session first interprets participation and then
  selects tools or completes. No classifier, speech score, random probability,
  exclusion-word list or waiting queue is added.
- Final JSON and optional `finish_turn` contain the same six fields. JSON mode
  makes direct plain answers obey the envelope without an extra formatting
  round. Thinking and automatic tool choice stay enabled. Retrieval is omitted
  from the reserved final request while completion remains available.
- Silence is an explicit success. It creates no pending/final bot history,
  failure notice, reply cooldown, editor call or new search subject. Existing
  human-message archiving/learning and background research are unaffected.
- Newly triggered direct OCR is deferred until image selection. Cached results
  are supplied without new recognition. Primary/local fallback is still usable
  when deep review is disabled, and forwarded images are not reassigned to an
  outer author in image memory.
- Body guard repairs preserve chosen recipients and delivery mode. The existing
  editor receives the fixed addressee, edits only text, and retains the accepted
  draft on failure. Ordinary and searched results use the same renderer.
- Successful history stores the platform send ID and existing account-label
  attribution for the chosen addressee, supporting subsequent quotes and
  same-name distinctions.

## Boundaries and observability

Only the existing permitted groups/candidates are eligible. Catalogs use outer
platform identity facts and existing group labels; forwarded authors are not
selectable merely because a shared record includes their ID. The model cannot
invent IDs, @self/@all or CQ controls. Rendering escapes literal body controls.
No group scope, credential protection, deletion, SSRF or request-cost/time fuse
is relaxed. Provider and malformed outputs remain failures, distinct from
deliberate silence. There is no QQ test message or synthetic archive replay.

Admin exposes configured/active flags, the two states and absence of a separate
classifier. Content-free action/round/tool summaries and the existing direct
result/turn trace distinguish successful silence from failures and sends.
Catalogs and delivery dataclasses hide their contents in repr.

## Verification and retained negative evidence

1. Initial terminal-tool-only mode: six invented official-provider cases all
   produced the expected decisions, but two needed a format repair, resulting
   in only four one-request completions. This is retained as a latency defect,
   not reported as a one-round success.
2. A forced-tool experiment was rejected with `http_status` for all six cases.
   The provider's documented thinking-mode contract disallows required/named
   tool selection. No production activation used this experiment. The approach
   was removed rather than disabling reasoning or adding another classifier.
3. Final JSON mode: the same six invented cases all produced the expected
   decisions in one request with zero retrieval calls. They cover direct name,
   third-person mention toward another participant, contextual invitation,
   contextual discussion, explicit @ and specified quote-plus-@ delivery.
   Observed model-session durations were 1.07–2.23 seconds. These exclude the
   existing editor, real history volume, QQ transport and provider retrieval;
   they are not a population latency estimate or a controlled quality study.
4. A separate invented tool-chain check uses real configured model requests and
   mocked search/image observations, with zero real retrieval/QQ sends. Its
   search and image cases both passed: each used one retrieval call and two
   model requests (tool selection plus final answer), taking 2.14 and 1.66
   seconds respectively. No participation classifier or format repair was used.
5. Broad affected regression: 271 tests passed in 18.40 seconds. Coverage
   includes native answering, reply queues/inflight ordering, ordinary/searched
   delivery, rich messages, editing, vision tools, reverse WS and stats. One
   pre-existing Starlette/httpx deprecation warning remains.

Commands:

```text
./venv/bin/python -m pytest -q tests/test_reply_actions.py tests/test_answer_agent.py tests/test_vision_review.py tests/test_direct_reply_inflight.py tests/test_direct_answer_preservation.py tests/test_shared_messages_runtime.py tests/test_shared_message_improvements.py tests/test_reply_compression.py tests/test_search_answer_provenance.py tests/test_onebot_reverse_ws_runtime.py tests/test_reply_queue_module.py tests/test_runtime_stats_module.py
./venv/bin/python -m py_compile qq_hermes_bridge/reply_actions.py qq_hermes_bridge/answer_agent.py qq_hermes_bridge/native_chat.py qq_hermes_bridge/runtime.py qq_hermes_bridge/reply_queue.py qq_hermes_bridge/reply_compression.py
git diff --check
```

## Rollback and follow-up

The standalone action switch defaults off in the public example. Deployment
enables it with the already-enabled native answering mode. Set
`DIRECT_REPLY_ACTIONS_ENABLED=false` and restart only the bridge to restore the
baseline. NapCat does not need a restart or login change.

Pre-change copies are under `/tmp/esti-reply-actions-before-ulhp_hwp`; the scoped
review artifact is `/tmp/esti-reply-actions-review.patch`. No new commit was
created because the workspace contains substantial prior user-directed edits;
neither blanket staging nor restoring other work is part of this phase.

Natural group traffic should next be checked for unwanted name-trigger replies,
missed direct requests, wrong recipients, unnecessary quote/@ behavior and actual
end-to-end latency. Mechanical tests and eight small invented model scenarios
do not establish those rates. Do not expand proactive eligibility as a shortcut.

## Deployment result

Enabled the action flag with native answering already enabled, then restarted
only `qq-bot.service` after checking there were no queued or in-flight replies.
The service is active and health succeeds. Admin confirms the action mode is
active with exactly the two approved states. OneBot is connected and online,
with zero pending RPCs and event errors. NapCat's start time is unchanged;
proactive speech and private messages remain disabled. Compilation and
`git diff --check` passed. No real QQ test message was sent, so actual group
participation accuracy and total response latency remain to be observed.
