# Expression-rule retirement and generation-path audit

## Goal, baseline and evidence

The user requested removal of rules that make Esti volunteer information gaps
and an audit of analogous rules affecting speech. This directly addresses
language realization. Baseline: `ac89033`, preserving unrelated workspace edits.
The variable is bridge-owned expression guidance; models, retrieval decisions,
participation, tools, budgets and acceptance thresholds are unchanged.

Local inspection found multiple overlapping instructions encouraging explicit
ignorance, missing-evidence statements and fixed fallback jokes. The current C2
handoff also described unresolved items as expression constraints, making an
internal knowledge boundary look like material to include in the answer.
One inspected accepted plan did not request such a statement, supporting a
prompt-level cause rather than a necessary planned social action.

The inspected 2026-10-27 archive window after 14:24 contained 36 outbound messages
and three keyword matches. Two could be appropriate clarifications; one playful
answer unnecessarily prefaced otherwise substantial banter with a knowledge-gap
statement. These are diagnostic observations, not a controlled causal comparison
or a claim that every expression of uncertainty is wrong. Private examples,
identifiers, prompts and raw traces are intentionally excluded from this report.

## Changes and audit inventory

| Owner / path | Finding and disposition |
| --- | --- |
| Default base persona | Removed invitations to announce ignorance and the instruction to substitute an absurd joke for inability; retained personality, source grounding and necessary clarification. Administrator group role files were not edited. |
| Shared conversation voice | Removed volunteered missing-information commentary; the optional editor no longer has to preserve declarations of unfamiliarity. Role cognition and attribution remain. |
| Response discipline | Active evidence guidance now limits unsupported judgments without prescribing a spoken uncertainty sentence. Intent and organization guidance remain. |
| C2 expression handoff | Unresolved data still constrains factual support; it is explicitly not a list of points to mention. Plans, JSON schema, source references and accepted body handling remain intact. |
| Native answer-agent closure | Removed mandatory gap announcements from tool/context exhaustion and finalization reminders. Successful evidence, closure controls and bounded completion remain. |
| Prompt-service direct/social/legacy branches | Removed prescribed inability, missing-evidence and clarification scripts. Numerical estimates still require compatible evidence or explicit assumptions. |
| Search context rendering | Disabled/failed searches no longer prescribe one uncertainty sentence or a question. Qualified results no longer suggest a closing caveat. Conflicts/insufficiency still constrain conclusions. Both runtime and assisted consumers share this owner. Native research observations keep their own tool-data boundary. |
| Knowledge-file notices | Removed obsolete instructions to announce inability to verify. These notices are not the primary ordinary-chat input and are not claimed as the current cause. |
| Conversation-state style | Tentative stance constrains certainty rather than requiring a statement about uncertainty. This is a compatibility-path alignment. |
| Naturalness repair | Active repeated-disclaimer repair removes repetition and preserves necessary conditions, without telling the model to retain a disclaimer. Detection and thresholds unchanged. |
| Speech-consistency repair | Removes unsupported assertions without mandating replacement unknown statements; factual checks remain. Currently disabled. |
| Optional compression/editor | Updated shared voice for future opt-in; currently disabled and not a cause of present responses. |
| Focus, identity and directory | Retained reference resolution, account attribution and hidden relationship-label constraints; these protect who said what rather than require ignorance in speech. |
| Transcript and tool source wrappers | Retained timestamps, author/source IDs, returned-versus-verified status, missing previews and uncertainty metadata. Removing them would falsify available evidence. |
| Controller / internal understanding / memory / OCR | Retained unknown fields and no-body structured protocols. True platform mentions still require speech without locking topic. Optional names remain optional; no new participation rule. |
| D1/D3 and F5 candidates | Not selected in the current context-stage deployment. Frozen protocols and evaluations retained. |
| Output cleanup and platform errors | Existing source/report-prefix cleanup, source presentation and operational failure notices retained. They have separate output contracts; no new keyword filter. |
| Historical fixtures and research | Frozen negative evidence, evaluation dictionaries and thresholds remain unchanged. They are not live expression instructions. |

Other style rules can also influence speech: default-persona counterattack and
stance preferences; older social/ReplyBrief one-sentence guidance; and existing
naturalness/output-cleanup rules for report framing, AI meta text, repeated
phrases and source presentation. These were identified but not broadly removed:
role preferences require a separate style decision, compatibility length rules
are not directly injected into the current transcript path, and cleanup has
literal-text/format preservation contracts. They must not be described as proven
causes of the reported ignorance prefaces. Review these separately only when a
concrete mismatch is observed or the user chooses a broader style change.

## Boundary and rationale

No blanket prohibition on admitting ignorance was added. No output keyword is
stripped, and legitimate uncertainty or questions can still be the full accepted
answer. Keep conditions that materially affect a conclusion; never replace
missing facts with invented certainty. The default role file change is explicitly
authorized by this request, superseding its older preserve-until-edited note.

Shared prompt owners also affect ordinary groups using them; this is not an
expansion of the new controller rollout. The controller remains at context stage
in its existing single-group scope. Private/proactive speech stays off. Group
isolation, deletion, source identity, credentials, request budgets and rollback
remain unchanged. No new classifier, model call or output postprocessor is added.
No private historical replay was sent to an external provider for this work.

## Validation and limitations

Added `tests/test_expression_rule_retirement.py`: 13 cases cover four prompt
renderers with default/custom roles, retained unresolved data, exact preservation
of normal/uncertain/clarifying accepted bodies, and disabled/failed search status.
Initial focused run: 178 passed, two phrase-contract failures. The wider run then
had 553 passed and one closure-phrase failure. Source wording was adjusted to
retain unaffected numerical, search-conflict and evidence-closure contracts;
existing tests, frozen fixtures and thresholds were not weakened.

Final related collection: **554 passed, zero failures/errors/skips**. Test wrapper
reported matching totals. All **607** source hashes match the run manifest.
Artifacts: `/tmp/qq-hermes-expression-rule-retirement-final/` contains result,
JUnit, log, manifest and source audit. This is focused regression coverage, not
a full-suite or human-naturalness acceptance claim. Model calls are mocked.

Reproduce:

```sh
CONVERSATION_CANDIDATE_STAGE= ./venv/bin/python scripts/verify-tests.py \
  --output-dir /tmp/qq-hermes-expression-rule-retirement-final \
  tests/test_expression_rule_retirement.py \
  tests/test_conversation_voice.py \
  tests/test_conversation_expression.py \
  tests/test_conversation_controller.py \
  tests/test_conversation_controller_runtime.py \
  tests/test_conversation_candidate_runtime.py \
  tests/test_conversation_state_module.py \
  tests/test_conversation_view_runtime.py \
  tests/test_prompt_service_module.py \
  tests/test_prompt_envelope_module.py \
  tests/test_transcript_prompt.py \
  tests/test_friend_group_features.py \
  tests/test_group_role_prompts.py \
  tests/test_response_discipline.py \
  tests/test_search_reply_module.py \
  tests/test_search_rules_single_owner.py \
  tests/test_search_eval_v2.py \
  tests/test_model_output_module.py \
  tests/test_reply_compression.py \
  tests/test_answer_agent.py \
  tests/test_answer_agent_budget_recovery.py \
  tests/test_speech_consistency.py \
  tests/test_speech_consistency_runtime.py \
  tests/test_required_at_reply.py \
  tests/test_persona_and_commands.py \
  tests/test_persona_service.py \
  tests/test_naturalness_guard_module.py \
  tests/test_naturalness_guard_replay.py
```

The empty candidate-stage override isolates default tests from private deployment
settings; candidate-specific tests set their own stage.


## Deployment, observation and rollback

Reloaded only `qq-bot.service` at **2026-10-27 21:43:00 Asia/Shanghai**, after
checking zero queued/active/direct/proactive work, zero platform pending calls
and no active organizer job. The unit and wrapper have no NapCat restart hook.
No private configuration was edited and no QQ test message was sent.

At 21:44:45, health was OK, service active/running, NRestarts=0 and QQ
online-confirmed with a fresh heartbeat. Safe pre/post snapshots match for the
controller context stage, existing one-group scope, 160000-character budget,
agent limits, disabled private/proactive/F5/consistency/compression paths and
active naturalness guard. Operational artifacts are ignored local files under
`reports/expression-rule-retirement-20261027/`, directory0700/files0600.
Python compilation of named modified modules and whitespace checks pass.

This starts a new observation window, not proof of improved human naturalness.
Watch future natural replies for irrelevant deficiency prefaces, forced jokes,
necessary qualifications and unsupported assertions. Do not score success by
banning all uncertainty words. A further variable requires evidence or explicit
user direction rather than more blanket negative prompt instructions.

The implementation commit containing this report is the rollback unit; locate
it with `git log -1 --format=%H -- tests/test_expression_rule_retirement.py`.
Revert only that commit and reload the idle bridge to restore prior guidance;
retain unrelated workspace changes. The parent baseline is `ac89033`.
