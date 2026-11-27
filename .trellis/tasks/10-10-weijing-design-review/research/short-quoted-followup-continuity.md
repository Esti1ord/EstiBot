# Short quoted follow-up continuity and positive examples (2026-10-16)

## Goal and evidence

The user approved several recent default-role replies as positive examples and
identified a final quoted question mark that incorrectly opened another topic.
The reviewed local trace contained the correct quote, author attribution and
explicit continuation note in the actual model request. Both the initial draft
and edited reply nevertheless treated the message as a summons and introduced
a bystander's recruitment image. This was a generation-level interpretation
failure, not missing quote hydration or an editor-created topic change.

No original private transcript, account identifiers or links are reproduced here.

## Baseline and scope

Baseline: generic current-message/context priority, bare-@ fallback guidance and
three existing default-persona examples. The approved treatment makes the
quoted conversational referent explicit for short challenges, and adds positive
default-role demonstrations of brief banter and continuity. These are aligned
prompt changes, not an isolated quantitative ablation; no causal accuracy or
naturalness gain is claimed from this small check.

Participation, delivery validation, models, tools, history storage, OCR and
administrator identity/personality settings remain unchanged. The existing
single editor is retained; no new classifier, mandatory round or punctuation
veto is introduced.

## Changes

- `base_persona.md`: append examples 4–6 below the default-role header. Adapt
  user-approved exchanges with anonymous speakers, retain brief irony/self-mockery,
  omit unsupported familiarity and misplaced attribution, and include a quoted
  short challenge with an unrelated bystander message. Examples are demonstrations,
  not real member facts; default-role composition keeps them out of full custom
  characters. Preserve all preceding administrator text.
- `reply_actions.CONTEXT_POLICY`: interpret a short challenge through its quote
  or identifiable preceding exchange; respond to that point rather than greet
  again or offer competing topics. Do not automatically apologize or concede an
  error. Explicit topic changes still override continuity.
- `transcript_prompt.py`: put a concise quotation/short-follow-up reminder next
  to the current turn, in both role branches.
- `tests/test_short_followup.py`: invented quoted-challenge + distracting-picture
  fixtures across four compilers and both role branches, through generation/send;
  verify relevant history, quotation, shared policy and default-example separation
  reach the actual model request without a new mandatory model round.
- `tests/test_name_participation.py`: isolate the existing optional-provider-error
  test from machine-specific fallback configuration; no runtime fallback change.

## Verification and limits

```
venv/bin/python -m pytest tests/test_short_followup.py tests/test_transcript_prompt.py tests/test_required_at_reply.py tests/test_name_participation.py tests/test_contextual_tone.py tests/test_group_role_prompts.py tests/test_role_policy_selection.py -q
# 132 passed
venv/bin/python -m pytest tests/test_answer_agent.py tests/test_answer_agent_budget_recovery.py tests/test_reply_actions.py tests/test_reply_mechanism.py tests/test_reply_compression.py tests/test_dialogue_memory_context_repair.py tests/test_persona_and_commands.py -q
# 166 passed (298 total across the two focused runs)
git diff --check
venv/bin/python -m py_compile qq_hermes_bridge/reply_actions.py qq_hermes_bridge/transcript_prompt.py tests/test_short_followup.py tests/test_name_participation.py
```

Synthetic no-send smoke against the current configured primary model:

- Default quoted challenge: one request; responded to the immediately preceding
  teasing remark, without introducing the distracting recruitment topic. Some
  pronoun phrasing was imperfect; do not interpret this as general quality proof.
- Explicit switch to the image's job openings: one request; followed the new
  question and identified the two supplied positions.
- Minimal independent-character challenge: one request; returned only question
  punctuation. This is retained as a negative result; transport/role separation
  tests do not prove that custom characters interpret all short challenges well.

The first smoke attempt used the previous local proxy address with the now-current
model configuration and returned HTTP errors. It was not a model-behavior result;
the corrected run used the current primary URL. No QQ messages or tools were
executed and no private history was sent in smoke requests.

## Deployment and rollback

Restart only the bridge after checking no active or queued replies, then verify
health and a fresh confirmed-online heartbeat. Do not restart NapCat or alter
model configuration. Work remains uncommitted in an already dirty workspace.
Deployed by restarting only the bridge at 2026-10-16 10:44 CST, after active
work cleared and an empty-queue recheck passed. Health succeeded and a fresh
heartbeat confirmed QQ online after reconnect.
Pre-change copies of the three production files were saved under `/tmp` with
the `esti-*-before-20261016` prefix. Roll back only this change: remove appended
examples 4–6, the added short-follow-up paragraph and final-turn reminder;
preserve all administrator edits and earlier participation fixes.

Observe genuine quoted short follow-ups before adding further variables. The
independent-character negative smoke and default pronoun imprecision remain
limitations, not reasons to force a canned response or keep rerunning a sample
until it looks positive.
