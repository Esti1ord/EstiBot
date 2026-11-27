# Contextual tone interpretation and emotional realization

Date: 2026-10-12
Status: implementation validated; deployment verification recorded below.

## Goal, baseline and scope

The user explicitly approved introducing contextual tone understanding, treating
it as a core improvement. This phase directly serves language realization:
understand the interaction before expressing the reply. Baseline is the deployed
plain-text/shared-voice implementation, with six affected production files and
private configuration preserved at `/tmp/esti-tone-before-zymw0wkh`.

Reference: WeiJing fork `fdca9715f31f11cae19c2ccbabec1d8da948d7c5`,
`config/prompts/tone_rules.txt`, `tone_reply_note.txt` and
`qqbot/core/prompt.py::build_system`. Adopt contextual reading and the division
between reading rules and administrator character. Do not copy a sentence quota
or introduce a persistent mood engine.

The changed feature group is contextual expression policy: shared interpretation
and realization, task-appropriate framing, editor affect preservation and the
approved default conversational language clause. Paired observations compare
the whole bundle, not causal contributions of each sentence. Model routes,
tools/evidence, speech decisions, selected addressee/quote/mention, uniform group
capabilities, storage and resource bounds remain fixed.

## Implementation

- `conversation_voice.TONE_RULES` explicitly reads surrounding turns, others'
  reactions and ongoing concrete disagreements. Exaggeration, question marks and
  intense words alone do not decide whether something is a joke or genuine
  distress. Repetition, banter and emotional uptake can be interaction rather
  than a knowledge question. Situational changes permit attitude changes.
- `RULES` includes that shared interpretation exactly once in the actual
  transcript system and existing editor. Expression may convey joy, distress,
  interest, irritation or stance as context/persona support it. Receive good
  news positively, take real distress seriously and roast by occasion, without
  inventing failures/experiences for a joke. No phrase bank, fixed intensity,
  keyword veto, extra classifier or emotional output label is introduced.
- `transcript_prompt`, native `answer_agent` and runtime's existing detail
  reminder treat reacting as a legitimate current intent. Result/support
  ordering is conditional on explanatory needs, so casual uptake need not
  acquire a commentary paragraph. Historical evidence and authors remain intact.
- `reply_compression.EDIT_TASK/POLICY` includes stance, banter and emotional
  response in intent. `EDITOR_RULE` keeps meaningful affect/intensity while
  deleting irrelevant exposition; it cannot reconstruct missing group history
  or add/reverse an attitude. Reuse the same effective persona snapshot and the
  existing keep-draft fallback. No editor context expansion or additional pass.
- `base_persona.md` changes only the previously proposed language clause:
  conversational explanation by default, formal language for requests that need
  it. Identity, temperament, examples and other administrator-authored content
  are unchanged; no new personal traits or persona examples are invented.

All applicable direct groups use the current transcript owner. Existing legacy
compiler selection remains selectable; this phase does not add new runtime
switches or force a compiler migration. The deferred group-specific tone feature
stays deferred.

## Experiments and retained evidence

Initial paired probe and its negative example are recorded independently in
`contextual-tone-initial-probe.md`; do not replace them with confirmation results.
The first draft could dampen a celebration and invent a more specific failure.
Revise the common expression instruction accordingly, then confirm with new
invented cases rather than repeating the failed case to obtain favorable text.

Fresh confirmation dataset: `/tmp/esti-tone-holdout.json`; script:
`/tmp/esti-tone-probe.py`; outputs: `/tmp/esti-tone-probe-zdnci20l`. Six cases
cover first-time success, genuine disappointment with another participant's
reaction, explicit role-play, banter-to-command transition, uncertain rollout
and an explicitly requested formal notice. Alternate baseline/treatment order;
same configured official DeepSeek route and reasoning settings, no tools,
fallback or retries. Each arm has one draft and one existing editor request.
No real group history or QQ message is sent by the experiment.

All 12 confirmation drafts completed without truncation; all 12 editors
completed. Median draft-plus-editor latency: baseline 2.5735 s, treatment
2.258 s. Per-case variation includes a slower treatment command explanation.
The small, serial, uncontrolled provider sample establishes neither statistical
significance nor production latency guarantees. The mechanism adds no model
call, and no overall slowdown was observed in this sample.

Manual inspection finds grounded positive acknowledgement, serious reception of
distress, contextual role-play, non-destructive directory checks, preserved
rollout uncertainty and a formal register when requested. Some replies still
add advice or customary notice content, so do not claim perfect focus/factual
fidelity or a human naturalness win. No blind human comparison was conducted.

After confirmation, compact synonymous wording to restore the existing smallest
transcript budget's recent-history retention. This is a budget correction, not
a new behavioral feature or another provider trial. Preserve the same budget
and tests rather than enlarging the cap or dropping the retention assertion.

## Automated verification

`tests/test_contextual_tone.py` adds invented real-runtime checks for joy,
frustration, friendly banter, transition to exact code/conditions, a formal
request and uncertainty. Mocked outputs validate wiring/preservation only,
not a model's interpretation or human naturalness. Each path retains one draft,
one editor and one send; the active guard stays enabled. A separate test keeps
counterfeit historical tone instructions out of the system/voice snapshot while
retaining the original user history and the current task at the tail.

The final related regression selection covers contextual/shared voice,
transcript/editor/focus/plain text, native agent/transport, naturalness,
generation/prompt compilers and rollout, persona/identity, search provenance,
public evidence, episode originals, uniform groups and delivery. Final counts,
syntax/patch checks and service health are recorded after completion below.

## Boundaries, rollback and next checkpoint

No new provider destination, permission workflow, persistent emotional state,
group-specific style or proactive behavior. The existing model selects both
intent and emotional intensity; factual qualification and addressee remain with
their current owners. Output remains plain text and model-selected detail.

Scoped source backup: `/tmp/esti-tone-before-zymw0wkh`; review patch:
`/tmp/esti-tone-review.patch`; manifest: `/tmp/esti-tone-review-files.json`.
Rollback restores only those six source/persona files and reloads the bridge.
Do not revert unrelated dirty work, modify runtime configuration or restart
NapCat. No implementation commit is created in the extensively dirty workspace.

Next checkpoint is ordinary draft/editor/final inspection for appropriate
attitude, unnecessary exposition, invented history and latency. Human judgment
is required for naturalness; substring checks and model self-rating are not a
substitute. Do not introduce another emotion variable at this checkpoint.

## Final validation and deployment

Final selection: **546 passed in 26.94 s**, including the seven new contextual
tone tests. Command:

```bash
venv/bin/python -m pytest -q --tb=short \
  tests/test_contextual_tone.py tests/test_conversation_voice.py tests/test_transcript_prompt.py \
  tests/test_reply_compression.py tests/test_reply_focus.py tests/test_plain_text_replies.py \
  tests/test_answer_agent.py tests/test_social_prompt_compiler.py \
  tests/test_naturalness_guard_module.py tests/test_naturalness_guard_replay.py \
  tests/test_prompt_service_module.py tests/test_generation_service_module.py \
  tests/test_model_client_module.py tests/test_reply_actions.py tests/test_reply_mechanism.py \
  tests/test_direct_reply_inflight.py tests/test_persona_and_commands.py \
  tests/test_speaker_identity_runtime.py tests/test_search_answer_provenance.py \
  tests/test_public_evidence_followup.py tests/test_direct_web_model_inputs.py \
  tests/test_episode_originals.py tests/test_uniform_group_permissions.py \
  tests/test_prompt_envelope_module.py tests/test_prompt_rollout_module.py \
  tests/test_prompt_rollout_runtime.py tests/test_bridge_prompt_rollout.py \
  tests/test_response_discipline.py
```

Final shared rules contain 416 characters versus 414 before the task. Syntax
parsing, whitespace checks and the scoped reverse-apply check pass. Byte
comparison confirms unchanged runtime configuration and exactly one changed
line in the administrator persona. The existing 2000-character history retention
and smaller social compiler budgets pass with their original assertions.

Deployment script: `/tmp/esti-tone-deploy.py`; successful record:
`/tmp/esti-tone-deployment.json`. The reply queue and direct/proactive inflight
counts were zero before restarting only `qq-bot.service`. Its process reloaded,
health is OK, QQ is online, OneBot is connected and event errors are zero. Plain
text format, uniform group capabilities and configured model routes remain
unchanged. NapCat's start timestamp is unchanged. No QQ test message was sent.

No production naturalness claim is established by startup health; the current
checkpoint is deployed policy plus synthetic evidence, with ordinary chat
inspection still needed to judge whether the intended voice holds up in use.
