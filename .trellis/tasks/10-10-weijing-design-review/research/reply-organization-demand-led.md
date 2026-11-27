# Demand-led reply organization — 2026-10-21

## Goal and hypothesis

The user requested a return to general bot design, comparison with recent
WeiJing answers, and reconsideration of the default one/two-sentence preference.
The policy variable is answer organization: preserve the information a request
needs while removing redundant branches, instead of treating sentence count as
the default objective. Existing group character files are outside this change.

The expected improvement is more complete and readable multi-part answers,
with brief casual reactions remaining brief. This is a prompt-policy update,
not a measured model-quality result or a participation experiment.

## Baseline and observations

Local default-role conversations and reply traces from the preceding two days
were inspected read-only. The retained editor trace sample contains 36 replies,
21 changed by editing, including one losing its paragraph separation. These
counts describe available traces, not all traffic, random sampling, or rates of
semantic failure. No raw messages, personal identifiers or prompts are recorded
here.

Paired topics included company/job research, equipment acquisition and options,
and a technical-service announcement. Peer answers tended to place separate
aspects in separate messages: answer, relevant explanation or concrete steps,
and uncertainty where needed. The bot sometimes compressed those aspects into
dense compound sentences or answered only at a generic level. One elliptical
follow-up had a relevant informational draft changed into an unrelated joke.
Another edit strengthened a qualified availability statement into exclusivity;
this is a semantic-preservation failure, not a reason to shorten further.

Selected factual-answer traces also had no retrieval. Differences in correctness
and evidence cannot be attributed solely to brevity, nor resolved by longer
answers. Peer claims were not independently fact-checked in this review.

The available WeiJing Python snapshot's `reply_final` instruction focuses on the
current message, body-only output and addressee. Its sample persona does include
a short-reply preference, so copying the sample would reintroduce the same
numeric target. The available upstream reply-system snapshot separates speaking
from finding information, using tools for missing information. These snapshots
do not reveal the peer bot's private live persona. The useful borrowing is
current-turn focus and separate information units; no exact live prompt or
quality guarantee is inferred. This change does not copy the peer's multiple
message delivery mechanism.

## Implementation

- `conversation_voice.py`: replace the shared brevity quota with a demand-led
  organization rule; retain direct answers, complete explicit parts, necessary
  conditions and readable paragraphs/plain-text lists. Clarify continuation of
  elliptical follow-ups and discourage forcing factual questions into jokes.
- `base_persona.md`: replace only the common length preference and add an
  invented default-role example of multi-aspect explanation and continuation.
  Existing personal traits and examples remain administrator-owned.
- `prompt_service.py`: remove numeric length defaults from the default voice
  and both search-expression contracts, including compatibility paths.
- `reply_compression.py`: keep the one-pass focus/reply editor; use question and
  draft jointly to retain intended subject matter, preserve useful paragraphs,
  and cut redundancy rather than pursue sentence counts.

No new classifier, request, tool, transcript input, truncation threshold or
delivery queue is introduced. Participation, targets, model routes, token/time
fuses, source verification, group separation and failure-to-draft behavior remain
with their existing owners. The existing direct naturalness guard already avoids
sentence/paragraph heuristics, so its proactive-only limits were left intact.
An explicit group-specific preference or user length request can still apply.

## Validation and rollback

Initial related regressions: 202 passed and eight failed on an obsolete test
assertion forbidding the new no-count instruction in custom-role generation.
That assertion caused the mocked model to fail; it was removed while retaining
the fixture's explicit short-role preference and actual generation/editor/send
checks. The rerun passed **210 tests**. These synthetic tests verify prompt
transport, role separation, multi-paragraph preservation, editorial boundaries,
cache layout and single-send behavior; they do not measure semantic quality.

The first broader run had 466 passes and one failure in a proactive test looking
for an old persona heading. Loading the phase-entry module copies reproduced
that failure before this change. The test now supplies an invented deterministic
persona and checks its actual trusted system placement, separate from user
conversation material, instead of requiring the obsolete heading and ordering.
All 43 proactive tests then passed without a production proactive change.
Final combined regression and deployment results are recorded below.
No paid model probe or synthetic QQ message is required for this change.

Phase-entry copies are held in the ignored local backup directory. No commit is
created in the already dirty working tree. Rollback should restore only this
change's instruction blocks/test assertions, preserving subsequent user edits,
then reload the bot code at idle; no database or environment rollback is needed.

## Observation gate

Review real follow-ups and same-question comparisons for requested-part coverage,
topic continuity, useful paragraphing, unnecessary expansion, and differences
between draft and sent answer. Track existing editor success, latency, output
tokens and cost without treating shorter output as the sole success metric.
Before making further evidence/retrieval changes, diagnose those separately;
neither peer answers nor longer text establish factual correctness.

## Reproduction

```bash
venv/bin/python -m pytest -q --tb=short \
  tests/test_role_policy_selection.py tests/test_prompt_service_module.py \
  tests/test_conversation_voice.py tests/test_reply_compression.py \
  tests/test_reply_focus.py tests/test_contextual_tone.py \
  tests/test_short_followup.py tests/test_direct_answer_preservation.py \
  tests/test_group_role_prompts.py tests/test_plain_text_replies.py \
  tests/test_input_optimization.py tests/test_cache_prefix_optimization.py \
  tests/test_answer_agent.py tests/test_answer_agent_budget_recovery.py \
  tests/test_transcript_prompt.py tests/test_prompt_envelope_module.py \
  tests/test_social_prompt_compiler.py tests/test_required_at_reply.py \
  tests/test_reply_actions.py tests/test_reply_mechanism.py \
  tests/test_name_participation.py tests/test_naturalness_guard_module.py \
  tests/test_proactive_speaking.py tests/test_public_evidence_followup.py \
  tests/test_search_answer_provenance.py tests/test_search_policy_module.py \
  tests/test_direct_reply_inflight.py tests/test_admin_routes.py
```

## Final validation and deployment

The combined command passed **677 tests in 58.93 seconds**. Changed Python
modules parsed successfully; selected-file whitespace checks passed. No new
external model call or synthetic QQ message was sent for validation.

Only the bot service was restarted at **11:21:54 Asia/Shanghai**, after checking
zero queued replies, active workers, direct/proactive in-flight tasks and no
active nightly organization. The new process reported healthy, connected,
online and confirmed with a fresh heartbeat and zero event errors. QQ login was
not restarted. This establishes successful loading and connectivity, not a
measured improvement in natural conversation or factual accuracy.

The exact local phase-entry rollback directory is
`backups/reply-organization-20261021-111210/`; its manifest names original
production, test and specification files. No commit was created. Default
prompt text changed, so the corresponding prefix can miss cache initially;
no ongoing billing or latency improvement is claimed.
