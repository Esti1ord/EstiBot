# Outer address versus content referents

## Goal and baseline

The user identified a test-group incident where a member presented a sentence to
Esti for a reaction, but Esti brought itself into the sentence's subject matter.
The requested meaning of address is who the current sender is communicating
with, independently of whom the content discusses. This phase directly improves
semantic interpretation before language realization. Baseline: `73aa47d`.

The implemented field is `addressed_to_me`, not `address_to_esti`. Preserve its
name, boolean type and validation to avoid breaking existing callers. Clarify
its meaning rather than adding a new decision stage or content-topic classifier.

## Local evidence and attribution

Inspected the user's specified interaction in local archive and reply trace.
It was an ordinary text message with a real platform mention, not an expanded
OneBot forwarded-message object. Thus structural forward metadata could not by
itself identify the copied sentence's original speaker or referents.

The native controller completed two model rounds. Its first accepted plan already
selected banter involving the bot's own identity; the final body carried this
self-association into the response. Because a real mention required speech, this
turn did not require or supply `addressed_to_me`. The evidence does not support
blaming a false boolean or a failed parser. The gap was a model interpretation
that conflated outer address with topical/personal relevance, plus pronoun rules
that did not explicitly scope quoted language separately from the bot's narration.

The user clarified that the sender was presenting material, not necessarily
asserting a personal belief or making the bot its referent. No original quotation
author is inferred. No private names, IDs, raw sentences, prompts or trace payloads
are copied into this report or test fixtures. No historical replay was sent to an
external model for validation.

## Single variable and implementation

Only address/quotation semantics in existing guidance change:

- `reply_actions.ADDRESS_DESCRIPTION` owns the identical optional-control schema
  description for native and controller paths. The boolean describes the outer
  sender's communication target, not topic or original quoted addressee.
- Shared `CONTEXT_POLICY` defines this distinction before planning. It already
  survives legacy-policy removal by the controller and is injected once, avoiding
  a second parallel rule owner or a final-output-only repair.
- Legacy `turn_understanding` keeps `addressed_to` as the outer address and keeps
  proposition subject/object/attribution tied to the material itself.
- Native delivery policy, social-plan guidance and C2 handoff scope delivery-based
  pronouns to the bot's own narration; quoted pronouns retain their own relations.

Showing the bot material can be addressed communication. The material can still
be about unrelated people. Conversely, mentioning the bot inside a story need
not address the bot. Copied material does not automatically establish the current
sender's views or experience. Personal reference remains appropriate when the
current request or content relationship supports it; this is not a ban on jokes,
self-reference, opinions or choosing a different topic after a real mention.

## Invariants, privacy and rollback

No additional schema field, forced classification, model call, fixed response,
output keyword filter, participant gate or retrieval change. True platform @
still requires speech without locking content or addressee; names stay optional.
The original single-group controller scope, private/proactive switches, source
identity, source deletion, shared budgets and role definitions remain unchanged.
Shared native guidance also affects other groups using that owner; this does not
enroll them in the new controller. Existing unrelated workspace edits are excluded.

Rollback is the independent implementation commit containing this report, found
with `git log -1 --format=%H -- tests/test_address_semantics.py`; revert only this
commit and reload the idle bridge. No private configuration migration is needed.

## Verification

Added six invented tests: controller required/optional requests crossed with
answer/banter, shared schema definitions, and legacy outer-bot address with
external proposition subjects/objects. They verify two-round controller delivery,
no new tool/provider calls, exact accepted-body preservation, unchanged quoted
text, required-speech controls, and one shared context-policy injection per round.
They do not assert that a model actually understands unseen quotations correctly.

Initial focused collection: **202 passed**. Final collection: **408 passed**, zero
failures/errors/skips. All **610** source/test hashes match the final manifest.
Named Python compilation and whitespace checks pass. No full-suite, live semantic
replay or human-quality acceptance claim is made.

Artifacts: `/tmp/qq-address-semantics-release/` contains the same-run manifest,
result, JUnit, log and source audit. Reproduce:

```sh
CONVERSATION_CANDIDATE_STAGE= ./venv/bin/python scripts/verify-tests.py \
  --output-dir /tmp/qq-address-semantics-release \
  tests/test_address_semantics.py \
  tests/test_conversation_controller.py \
  tests/test_conversation_controller_runtime.py \
  tests/test_conversation_social_plan.py \
  tests/test_conversation_expression.py \
  tests/test_conversation_candidate_runtime.py \
  tests/test_turn_understanding.py \
  tests/test_turn_understanding_replay.py \
  tests/test_reply_actions.py \
  tests/test_transcript_prompt.py \
  tests/test_prompt_service_module.py \
  tests/test_prompt_envelope_module.py \
  tests/test_speech_name_mention.py \
  tests/test_required_at_reply.py \
  tests/test_expression_rule_retirement.py \
  tests/test_reply_focus.py
```

## Deployment

Reloaded only `qq-bot.service` at **2026-10-28 11:46:52 Asia/Shanghai**, after
confirming zero queued/active/direct/proactive tasks and platform pending calls,
with no active organizer job. The unit has no NapCat restart hooks. At 11:48:00,
health was OK, service active/running, NRestarts=0 and QQ online-confirmed with a
fresh heartbeat. Safe pre/post snapshots match for scope, stage, budget, agent
limits and all inspected speech/editor/privacy switches. No QQ test message,
external model replay or private configuration edit was made.

Operational snapshots are ignored local files in
`reports/address-semantics-20261028/`, directory0700/files0600. This starts a new
observation window and confirms service readiness, not behavioral acceptance.

## Next observation checkpoint

Observe future natural quoted-material interactions for three distinct judgments:
outer communication target, content's own referents, and the bot's chosen reply
act. Include actual personal requests as a counterexample so the change does not
suppress appropriate self-reference. A plain pasted sentence may leave original
attribution ambiguous; do not invent identities or require a canned disclaimer.
The current evidence establishes the prompt/protocol correction, not a measured
semantic success rate. Stop before adding a new representation or model variable.
