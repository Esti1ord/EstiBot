# Explicit character replacement and local brevity — 2026-10-14

## Goal, hypothesis and scope

The user requested resolving conflicts between the edited base configuration and
a complete group character, and making that group's ordinary replies mostly one
or two sentences. The previous phase used semantic precedence while transmitting
both the default character's strong style/examples and the group character.
Global generation/editing instructions also rejected all sentence targets, while
the group examples demonstrated multi-paragraph replies.

Hypothesis: exclude the marked default character from complete-role inputs and
align local rules/examples with both generation and the existing editor. This is
an authorized configuration/contract repair, not a frozen behavioral Shadow
ablation. Both changes were explicitly requested together; transport tests cannot
attribute natural model quality to either change independently.

## Implementation and conditions

- Preserve the user's default character text/examples in the base file, below
  an explicit default-section Markdown heading; put only common reply rules above
  it. A complete group role is explicitly selected by the template's exact first
  nonempty heading. It receives common rules and its full local character only.
- Missing/style-only groups retain the default character. Unmarked older base
  files retain compatibility. No role-name/topic guessing, model classifier or
  new permission is introduced. Shared parsing/composition owns this behavior.
- Normalize prebundled compatibility input for legacy/envelope paths, while
  transcript/social paths use the same parser. All direct editor snapshots hold
  the effective common/role text from the generation turn.
- The requested group alone gets an everyday one/two-sentence preference. Short
  examples replace multi-paragraph teaching examples without changing biography,
  personality, knowledge state or learning rules. Detail requested explicitly or
  needed to avoid misleading the reader can expand the default.
- Shared voice/editor policy allows administrator local length defaults without
  a global hard quota. Delete optional branches instead of packing paragraphs
  into long compound sentences. No output clipping or extra model pass is added.

## Boundaries and rollback

Tools, models/endpoints, speech routing, required bare-@ replies, source identity,
group separation, credentials protection, stored history and existing total
input/time/token bounds retain their owners. Accounting is not reset; this phase
changes authorized character inputs while unrelated token optimization remains
deferred. No synthetic production provider request or chat message was sent.

Rollback only this phase's composition/normalization and voice-policy hunks, the
new common/default boundary at the top of the base file, and the local brevity
rules/examples. Preserve the user's default text beneath that boundary and all
unrelated working-tree edits. Restart the bridge after reverting source code.
There is no isolated commit: the shared workspace already contains substantial
prior authorized changes, so a whole-file Git reset would lose user work.

## Validation

Invented configuration fixtures cover exact heading selection, missing/style-only
fallback, legacy compatibility, complete default/example exclusion across all
four compilers, direct prebundled inputs, editor snapshot parity, group isolation,
mid-turn changes, guard modes, bare @ and unchanged native generation/edit/send
call counts. Mocked editor responses verify transport accepts brief ordinary
replies and preserves explicitly required detail beyond two sentences. These are
contract checks, not evidence of real-model compression quality.

```bash
venv/bin/python -m pytest -q tests/test_group_role_prompts.py tests/test_conversation_voice.py tests/test_contextual_tone.py tests/test_reply_compression.py tests/test_transcript_prompt.py tests/test_prompt_envelope_module.py tests/test_prompt_service_module.py tests/test_social_prompt_compiler.py tests/test_required_at_reply.py tests/test_account_identity.py tests/test_model_usage.py tests/test_admin_routes.py
venv/bin/python -m pytest -q tests/test_answer_agent.py tests/test_speaker_identity_runtime.py tests/test_reply_actions.py tests/test_plain_text_replies.py tests/test_persona_and_commands.py tests/test_group_role_prompts.py
venv/bin/python -m compileall -q qq_hermes_bridge/persona_prompt.py qq_hermes_bridge/prompt_service.py qq_hermes_bridge/conversation_voice.py qq_hermes_bridge/reply_compression.py tests/test_group_role_prompts.py
git diff --check
```

Results: 250 and 159 passed respectively (group-role tests repeated after the
final parser cleanup); compilation and whitespace checks passed. An earlier test
fixture double-wrapped the mock editor JSON; fixing the fixture resolved its two
failures without changing runtime behavior. Pure composition checks of current
administrator files verified effective generation/editor parity across all four
compilers, with no default-character example leakage and no provider dispatch.

Deployment occurred only with queue/worker/direct/proactive counts all zero.
The bridge was restarted once. Usage-ledger calls were 880 before and 884 after;
observation errors remained zero. These extra calls came from ordinary traffic.
Readiness briefly reported offline until the existing heartbeat arrived, then
reverse WebSocket and QQ both reported online and reply-error counts were zero.

## Limits and follow-up gate

One/two sentences is a model-followed everyday default, not a hard output promise.
Necessary detail and current explicit requests take precedence over compression.
No new model request means no added request round trip; actual latency has not
been benchmarked. Evaluate subsequent ordinary chat, emotional reactions,
unfamiliar topics, learned concepts and explicit detailed requests before adding
another mechanism. Inspect natural output for long compound sentences or
recurring lectures rather than claiming success from model self-evaluation.
