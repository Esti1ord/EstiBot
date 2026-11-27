# Boolean role policy and all-group everyday brevity — 2026-10-14

## Goal, baseline and authorization

The user requested programmatic selection between independent character prompts
and the default Esti generation rules. While implementation was underway, the
user extended the everyday one/two-sentence preference to general use across
all groups. This supersedes the earlier local-only preference, retaining detail
when the current request requires it. These are explicitly authorized production
configuration changes, not a frozen participation/language Shadow experiment.

The previous phase excluded marked default-character text from local persona
composition, but the final answer agent still appended a common block containing
default generation/length instructions. Historical assistant utterances remained
voice examples. Editing largely preserved draft style and could treat unsolicited
draft sections as requested content. Earlier checks verified persona transport,
not exclusive policy selection at final dispatch or real-model output quality.

## Implementation and decisions

- `persona_prompt.has_custom_role` uses the existing administrator full-role
  heading as an explicit boolean selector. Missing/empty and style-only group
  files select default. No group-name/topic classifier, manual switch or new
  model request is added. `PersonaParts`, `PromptRequest` and immutable
  `VoiceContext` expose the same property.
- Final `answer_agent.run` receives the boolean from the original voice snapshot.
  Common evidence/tool rules apply to both branches; custom generation excludes
  default generation policy. The custom branch uses neutral character-following
  instructions that distinguish account nicknames from character identity.
- Transcript, social, envelope and legacy direct rendering select custom rules
  without default style examples, learned style cards or generic reply-brief
  presentation. Preserve routing metadata, original current task, sources, tools,
  mandatory @ behavior and existing overall request bounds.
- Custom transcript bot history is explicitly labeled reported history in user
  data, rather than assistant demonstrations of the present character. Keep its
  text, chronology, source indices, linked sending/retrieval notes and eviction
  units. Default transcripts retain their previous roles. Stored archives and
  recent-context originals are not rewritten.
- Legacy native generation, which has no structured compiler messages, promotes
  the immutable custom configuration into a trusted initial system message.
  This closes an actual integration gap found by extending native tests to all
  four compilers.
- Custom editing selects common evidence/JSON transport plus custom editing
  instructions. It can remove unsolicited structure and correct inherited
  default-character expression instead of preserving draft character drift.
  Default editing retains its policy branch with the newly authorized general
  brevity preference. Both use the same single existing editor request.
- `conversation_voice.EVERYDAY_BREVITY_RULE` owns ordinary one/two-sentence
  behavior for both branches and the editor. Base rules and older direct/search
  presentation now align with it. Explicit detailed requests, necessary caveats,
  full code and literal quotations may expand it. No mechanical sentence clipping,
  output token reduction or hard quota is introduced.

## Boundaries and rollback

No private/proactive speech is enabled. Tools remain uniformly available with
their existing credentials, group separation, source attribution, SSRF and
time/cost owners. Models/endpoints, raw stored history and the usage ledger remain
under their existing owners. This changes authorized model inputs; unrelated input
optimization is still deferred. No synthetic production provider request or chat
message is sent by validation.

Rollback only this phase's boolean dispatch, custom policy/history presentation,
legacy system promotion and global-brevity edits; retain previous role composition
and the user's character text. Restart the bridge after reverting code. No isolated
commit was created because the shared working tree contains substantial prior
authorized edits; whole-file Git resets would discard unrelated user work.

## Validation and limitations

```bash
venv/bin/python -m pytest -q tests/test_role_policy_selection.py tests/test_group_role_prompts.py tests/test_conversation_voice.py tests/test_contextual_tone.py tests/test_reply_compression.py tests/test_transcript_prompt.py tests/test_prompt_service_module.py tests/test_prompt_envelope_module.py tests/test_social_prompt_compiler.py tests/test_answer_agent.py tests/test_required_at_reply.py tests/test_account_identity.py tests/test_model_usage.py tests/test_admin_routes.py tests/test_reply_actions.py tests/test_public_evidence_followup.py tests/test_plain_text_replies.py tests/test_speaker_identity_runtime.py tests/test_persona_and_commands.py --tb=short
venv/bin/python -m compileall -q qq_hermes_bridge/persona_prompt.py qq_hermes_bridge/conversation_voice.py qq_hermes_bridge/answer_agent.py qq_hermes_bridge/reply_compression.py qq_hermes_bridge/prompt_service.py qq_hermes_bridge/transcript_prompt.py qq_hermes_bridge/runtime.py tests/test_role_policy_selection.py tests/test_group_role_prompts.py
git diff --check
```

Final results: 411 passed; compilation and whitespace checks passed. Tests use
invented data and cover both booleans, final policy dispatch, all four compilers,
bare @, unchanged native two-call generation/edit/send transport, snapshot
consistency, group isolation, reported-history provenance, source continuity and
preservation of explicitly required detail beyond two sentences. Editor tests
check the outcome as well as text so swallowed mock assertions cannot masquerade
as successful editing. Earlier fixture duplicate keys/callback signatures were
corrected; the new legacy test exposed and fixed a missing system promotion/import.

Pure checks of current administrator files verify custom selection, exclusion
of default style policies and retention of local brevity across all four
compilers. Ordinary configured groups select default. Both branches carry the
all-group everyday brevity instruction. These checks make no provider calls.

Deployment begins only with queue, worker, direct and proactive pending counts
all zero. Usage baseline was 972 requests, with zero observation errors. Final
readiness and ledger continuity were confirmed after restart: reverse WebSocket
connected, QQ online, zero reply errors; usage remained 972 requests with zero
observation errors. The ledger was not reset.

Prompt/transport checks do not establish real-model naturalness or perfect
one/two-sentence compliance. Follow subsequent ordinary chat and explicit detailed
requests; check whether identity drift, unnecessary criticism/advice and verbose
follow-ups recur before adding another mechanism. There is no extra provider
round trip; actual latency and token savings have not been benchmarked.
