# Unified admission and minimal persona instructions

## Operator request and scope

The operator clarified that criticism/mockery can be part of the configured
character and must not itself fail review. They requested removal of accumulated
subjective expression constraints and a single observation/admission path for
real @, name mentions and optional ambient speech. Baseline: `71e4d04` / rollout
record `7eedd15`. This is a combined user-directed product change, not an ablation
claim about the isolated effect of one prompt variable.

The earlier candidate reviews remain preserved. Their blanket negative judgments
about mockery or message age are superseded: evaluate factual attribution,
relevance and actual duplication, not mandatory agreeableness. In the later
fixed window ending 12:41:37 there were 204 successful observations, two timeouts
and 21 candidates. Four candidate occurrences referenced real-at messages; two
of those selected the same already answered question. One older source still
belonged to an actively resumed discussion, so its age alone was not an error.

## Reply loop

- Reuse existing group/member checks, platform event deduplication, quote
  hydration, account labels, retained context and main answer controller.
- Real @ enters the common admission owner and immediately enqueues a required
  answer. It does not wait for the ShanghaiTech observer or its score. This
  keeps @ responsive during observer congestion/outage.
- Names and reply-to-bot entries use the same main model for contextual
  participation; mentioning a name is not converted into a fake platform @.
- Ordinary messages are coalesced by the observer. At the existing threshold,
  the selected original event enters the same main queue and controller.
  The main model receives actual sources, not the observer's proposed wording,
  unverified point or running note. It can speak or decline independently.
- Function tools use the existing owners and permissions. Optional entries
  choose participation before sending-action tools are exposed, as ordinary
  name entries already do. No duplicate sending implementation is introduced.
- Successful queue admission marks the existing source `reply_requested=true`.
  It remains context but is no longer a candidate; the existing cache retains
  the marker across restarts. The marker describes admission, not success.
  Errors do not cause a background retry loop. Fresh messages can invite a new
  response. Recall, group/member revocation and existing source guards apply.
- A direct invitation arriving during an observer call goes straight to the
  queue; that observation cannot compete while the reply worker is busy.

No additional per-topic classifier, independent chance gate, style score or
hard source-age veto. Ordinary generation still has the existing shared budget,
source lifetime and final model participation decision. All admitted groups use
this same arrangement with their own roles and local context.

## Prompt and output cleanup

Default persona is reduced to basic identity/character and minimal source/format
instructions. Remove accumulated example dialogues, forced question/answer
patterns and detailed situational behavior instructions. Group-specific
administrator role files remain intact.

Shared role composition and voice instructions are reduced to role precedence,
actual-source attribution and the user's general natural/brief preference.
The optional editor's instructions are also simplified, but it stays disabled;
there is no new editing call.

The live answer path no longer uses the naturalness guard to demand rewrites
for report-like prose, qualifiers, similarity to prior wording, lists, length,
serious-context teasing or acknowledging AI identity. Keep empty-output and
internal protocol/process checks, real tool receipts, source ownership,
credentials protection and output formatting. Archived legacy proactive studies
are not the runtime owner and their fixtures/results remain frozen.

## Configuration, observations and rollback

One additional switch: `ATMOSPHERE_SEND_ENABLED`, default false. With it true
and the existing observer/controller enabled, runtime status reports `unified`.
Old `PROACTIVE_ENABLED` and chance-gate switches stay disabled: they are separate
retired routes, not dependencies for this unified path.

Keep the current ShanghaiTech observer, threshold 70, 4-second coalescing,
15-second timeout, 40-message/24000-character input and concurrency 2. Direct
invitation processing does not use those delay/threshold controls. The observer
event map is bounded to the same source count and pruned against current sources.

Private observation traces record `input_profile=unified_observation_v1` and
admission disposition. Direct/ambient queue entries record `atmosphere_admission`.
No private transcripts, account IDs or credentials are included in this report.

Rollback unified speech by setting SEND_ENABLED=false and restarting; direct
routing continues and observer returns to no-send mode. Revert the scoped code
commit to restore prior generic prompts. No new database or group merge exists.

## Validation and limitations

Tests exercise the real process-event → observer admission → queue → controller
→ mocked send chain for @, name and ordinary entries, including optional silence,
mandatory real-at speech, at-during-observation priority, no duplicate admission,
no observer-note transfer, source revocation and cached admission markers.
Observer outages do not block direct invitations. Existing recall/isolation,
queue, functional-tool, role snapshot, output and controller tests are included.

Some prior tests asserted the deliberately removed style rewrites; they are
updated to verify original prose is retained. Tests that assumed the current
question was the final API message now find it among user messages, because
existing transient budget/state messages can follow it. No frozen challenge
fixture or historical score is altered.

Tested wiring is not a claim of proven naturalness. Role/source/participation
errors may still occur in model outputs; observe actual sends after deployment.
The main model, not the observer, remains responsible for the final response.

## Completed checks

**464 tests passed in 55.46 seconds** with the deployment SQLite preload:

```sh
LD_PRELOAD=/home/roxy/qq-hermes/deploy/sqlite/.runtime/libsqlite3.so.0 \
venv/bin/python -m pytest -q --tb=short \
  tests/test_atmosphere_unified.py tests/test_atmosphere_observer.py \
  tests/test_atmosphere_observer_runtime.py tests/test_atmosphere_observer_report.py \
  tests/test_concise_controller_prompt.py tests/test_conversation_voice.py \
  tests/test_group_role_prompts.py tests/test_conversation_controller_runtime.py \
  tests/test_conversation_view_runtime.py tests/test_model_output_module.py \
  tests/test_naturalness_guard_module.py tests/test_reply_compression.py \
  tests/test_contextual_tone.py tests/test_role_policy_selection.py \
  tests/test_direct_reply_inflight.py tests/test_speech_name_mention.py \
  tests/test_reply_queue_module.py tests/test_group_moderation.py \
  tests/test_functional_review_context_lifecycle.py tests/test_answer_agent.py \
  tests/test_conversation_controller.py tests/test_action_tools.py
```

Compilation and whitespace checks passed; no separate project lint/type-check
command is configured. This is relevant regression coverage, not a claim that
the entire repository's archived experimental suite passes. No synthetic QQ
message or extra real-provider replay was sent during implementation.

## Deployment checkpoint

Implementation commit: `dc70f12` (`feat(chat): unify reply admission and remove subjective style gates`).

After existing reply/draw/voice work became idle, the private production
configuration was backed up, `ATMOSPHERE_SEND_ENABLED=true` was set and
`qq-bot.service` was restarted. The deployment applies to all admitted groups;
legacy proactive/chance-gate routes remain disabled.

At 2026-11-22 13:07:50 Asia/Shanghai, the service was online in `unified` mode,
with zero connection event errors and no error/critical/traceback/unhandled-task
lines in the fresh service invocation. No new observation had completed then.
At 13:09:54, the service remained active, connected and online: four observations,
zero candidates, zero observer failures and zero connection event errors.
This confirms startup and ongoing observation, not live response naturalness;
no optional candidate had yet been admitted at this checkpoint.
