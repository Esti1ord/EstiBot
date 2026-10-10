# Shared conversational voice with administrator-owned persona

## Goal, conditions and baseline

2026-10-10 implementation follows the separate conversational-voice research.
The user approved improving speech behavior and asked to define persona content
personally. This phase varies only the shared direct-language voice contract and
its existing-editor input. Participation, tool selection, model/route, evidence,
account mapping and editor count remain fixed. Baseline code: `3384ad5`, containing
the deployed account-attribution implementation `2d36ec7`.

The existing base/group persona files remain unchanged. The user's asynchronous
persona-definition question is pending; implementing the technical propagation
does not depend on inventing personal traits. `docs/esti-persona-settings.md`
identifies existing editable sources and their behavior. New private persona
content must be supplied by the user, not generated as established fact.

## Implementation and decisions

- `conversation_voice.RULES` provides concrete speech behavior for both direct
  transcript generation and the existing editor: conversational equality,
  ordinary speech, context-aware joking versus real concern, no compulsory
  slang/catchphrase/self-branding and preservation of facts and necessary detail.
  Explicit administrator persona/current requests can require formal expression.
- `VoiceContext` contains immutable/repr-hidden configured base persona and the
  group preference actually retained in generation. It is built from the same
  request, never inferred from chat, profiles or summaries. The existing 1000-char
  optional preference bound is shared, and evicted preferences are omitted.
- `StructuredPromptText` carries the optional snapshot through both guard modes,
  copying and serialization. Legacy/proactive paths retain no voice snapshot.
- `reply_compression.compress(..., voice=...)` adds optional voice data to its
  existing question/draft JSON. Shared speech/editor instructions preserve
  character and banter stance while deleting unrelated branches. This remains
  one system/user request, tools off, reasoning off and the existing output format.
- Runtime passes that snapshot, not freshly reread settings after generation.
  Existing input-size statistics count the extra configured text without logging
  it. No new persona storage, platform-ID binding, provider call, timeout or
  target reply length is introduced.

Voice data guides expression only. It cannot add facts, relationships, experiences,
opinions or jokes absent from the accepted draft. Personality choices, preferences
and relationships remain administrator-owned. Style doesn't validate biography.

## Verification

Initial focused matrix: **69 passed in 2.46 seconds**. Expanded final behavior
matrix: **404 passed in 38.72 seconds**:

```bash
./venv/bin/python -m pytest -q tests/test_conversation_voice.py tests/test_reply_compression.py tests/test_reply_focus.py tests/test_transcript_prompt.py tests/test_generation_service_module.py tests/test_account_identity.py tests/test_memory_tools.py tests/test_image_memory_search.py tests/test_dialogue_memory_context_repair.py tests/test_answer_agent.py tests/test_direct_answer_budget.py tests/test_direct_answer_preservation.py tests/test_direct_reply_inflight.py tests/test_admin_routes.py tests/test_bridge_prompt_rollout.py tests/test_prompt_rollout_runtime.py tests/test_text_transport_http.py tests/test_inbound_auth.py tests/test_proactive_module.py tests/test_proactive_speaking.py tests/test_proactive_contribution.py
```

New tests exercise actual generation/editor boundaries, shared rules, retention
parity, immutable/repr-hidden data, copy/pickle, hostile strings as JSON data,
one-call transport, invalid-type no-dispatch fallback, per-group separation and
file changes during generation under both naturalness-guard modes. Existing full
detail, focus, identity, deadline/cancellation/fallback and transport tests pass.
Named changed modules, test and evaluator compile; diff checks pass. This is a
related regression matrix, not a claim that the entire dirty repository is green.

## One-shot invented provider comparison

`evaluate_voice.py --live` explicitly enables six invented cases, alternating
baseline/treatment order. Both arms use the same existing tracked generic base
persona; no new production character is invented. The baseline uses source from
`3384ad5`. The configured official direct provider generates one draft and the
already-existing editor edits once: 12 generation and 12 editor evaluation calls,
no tools/retries/regeneration or QQ messages. The measurement generation deadline
is 30 seconds; the editor uses the existing eight-second deadline.

Content-safe `generation-editor-report.json` preserves all results. Manual
inspection found more conversational wording in the banter, quoted-author and
condition cases. Both arms already had some natural speech; the change isn't
universally better, and emotional reassurance still contains speculative causes.
No blind human review or model self-rating was used to certify naturalness.

Both arms retained the required arithmetic result, temperature/denial meaning,
quoted ownership and exact complete command. Narrow automated checks pass on
all twelve final outputs, but most check literal presence and do not establish
naturalness. One baseline editor result was rejected; existing fallback retained
the draft. Keep this negative result rather than rerunning for a cleaner report.

Baseline total generation-plus-edit time median: 3.071 seconds, range 1.428–3.844.
Treatment total median: 2.617 seconds, range 1.506–4.562. Baseline editor median:
0.884 seconds; treatment editor median: 1.092 seconds (about +0.208). The complete
command treatment took 1.382 seconds longer than baseline. Six single pairs do
not establish production percentiles, equivalent latency or a general speedup.
Runtime call count/deadline are unchanged; extra input tokens can still cost time.

## Boundaries, rollback and next checkpoint

Only existing configured persona is added to the same approved editor route.
No raw platform-ID metadata, profiles, actual histories or new cross-group
context enters the editor. Repr and normal logs exclude persona content. Existing
endpoint restriction, safe-output acceptance, accepted-draft failure fallback,
private-message/proactive disablement and effective memory deletion remain.

The exact authored delta is computed against saved pre-task worktree files,
including the already-dirty runtime, and reverse-checked before selective staging.
Commit/deployment/health and rollback details will be appended once available.
No unrelated changes are staged. Any visible reload is bridge-only at idle, with
the NapCat post hook suppressed temporarily and restored after restart.

The next review is the user's chosen persona and normal conversation behavior.
Do not add another stylistic variable, forced catchphrase, personality-generation
call or length cap. These tests do not prove preservation of as-yet-unsupplied
specific character traits. A new user persona requires its own factual/voice
review; do not copy private content into this research record.

Final shared-budget/type check: **47 passed in 2.18 seconds** after the last
constant/type cleanup; no further behavior change or provider rerun occurred.

## Deployed checkpoint

Implementation commit: `d05fb93`. Final import-only verification: seven voice
boundary tests pass in 0.87 seconds. Context validation, compilation and staged
whitespace checks pass. The exact runtime import delta was placed on a tracked
import line so existing uncommitted image/memory imports remain outside this
commit. All 67 pre-existing dirty paths remain; no unrelated code was staged.

Idle bridge-only reload completed. Service/health/reverse-WebSocket checks pass;
NapCat start time is unchanged, the temporary service override is removed and
its original post hook restored. Environment, agent/editor settings and existing
8-second editor timeout are unchanged. Private/proactive speech remain disabled.
No QQ test message was sent. Safe checks are in `deployment-report.json`.

Exact authored rollback patch: `/tmp/qq-hermes-conversational-voice-authored.patch`.
Its reverse application was checked against the worktree and index application
against the prior committed baseline. First reverse-check that delta against
current code, then reverse only this phase and use the same idle bridge-only reload.
Do not reset the runtime or include unrelated files. The code/spec/doc/test delta
is also reconstructible from `d05fb93^..d05fb93` restricted to this phase's files.
Rollback patch SHA-256: `f2cf6d3e4b411fa66f6529265c7fabf5b87131301f98997ad023cad07afb87b7`.

Engineering and the user-owned editing handoff are complete. No new personal
traits have been defined or installed by this phase. The user's next persona text
will be a separate explicit content decision; current configuration is retained.
