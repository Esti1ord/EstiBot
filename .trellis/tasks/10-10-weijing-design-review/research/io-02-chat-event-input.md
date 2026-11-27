# Input/output redesign 02: source chat events, single-message delivery

## Goal, authorization and hypothesis

On 2026-10-21 the user continued the approved input/output redesign, then
explicitly required each answer to remain one QQ message. The previously
proposed message-batch phase was cancelled before implementation. This phase
advances to unified chronological chat inputs. It does not implement a batch
tool, transport splitting, output-planning model pass or episode-recap change.

The hypothesis is that consistent source roles, recorded times and shared
identity/message keys reduce historical-self imitation, attribution errors and
unnecessary identity translation. Tests establish structural properties, not
model judgment, naturalness or answer accuracy.

## Baseline and variable

The baseline is deployed phase 01: main-model finalization, optional editor
disabled, zero presentation character cap, existing models, tools and budgets.
Default history previously used assistant roles for self posts and user roles
for other posts, with platform notes as separate messages. Existing group-role
history had different representation. Temporary delivery handles also differed
from the stable account labels and original message IDs used in history tools.

This phase's variable is source-event representation and its required metadata
plumbing. Participation rules, group persona, model routes, tool rounds, source
retrieval and final single-message transport remain fixed. Real outer mentions
still require a response; discretionary invitations remain model decisions.

## Implementation

- Both own and other historical posts are numbered JSON arrays in user-role
  input. Six fixed columns are declared once: message ID, recorded time, stable
  account label, display name, self flag, text. Only the current model/tool run
  uses actual assistant/tool roles. Source text cannot forge event metadata.
- Author attribution uses the platform account, not display-name similarity.
  Self history is context, not a demonstration of the current character's voice
  or knowledge. Required current-message context remains last.
- Coalesce sending/retrieval notes with their own event; never join neighboring
  authors. Existing whole-event/block eviction and stable-prefix placement stay
  intact. Clip text before JSON serialization so metadata does not consume the
  existing source allowance and truncated events remain parseable.
- Record valid inbound platform time and successful outbound local confirmation
  time. Preserve time, source IDs and existing sending annotation on cache
  reload. Unknown old times remain unknown; displayed times use UTC+08:00.
  Existing local archive rows are neither migrated nor rewritten.
- The delivery directory reuses stable account labels and original message IDs.
  Legacy short selectors still resolve only against the current immutable group
  snapshot. Reject unknown/self/duplicate resolved mentions, including aliases
  of the same account. Keep tool schemas independent of each target snapshot.
- State the one-QQ-message requirement in existing generation policy. Paragraphs
  remain within the same body. The existing native output/send path is retained.

The initial JSON-object draft was replaced before deployment with fixed-column
arrays to avoid repeating property names on each event. No production traffic
ran on the intermediate draft. No administrator persona file is edited.

## Validation

All fixtures are invented; models, network retrieval and QQ sends are mocked.
No paid probes, synthetic group messages or historical replay to a provider.

New tests cover source-role consistency in default/custom personas, same-name
distinct authors, forged metadata remaining text, known/missing/invalid times,
timezone equivalence, intact and clipped source text, real temporary cache
save/reload, canonical/legacy selectors, snapshot restrictions and alias
deduplication. An integration test carries a canonical quote/mention plus a
two-paragraph body through one answering request and exactly one QQ send.

During test synchronization the first focused run exposed a stale mention
pointer still using temporary handles; it was fixed to the shared account
namespace. Older test expectations for separate assistant bodies/notes were
updated to assert the event body, self flag and attached source notes instead.
Budget-pressure tests use explicitly smaller transport budgets now that notes
no longer consume separate API slots. The original source-body assertions and
whole-block eviction checks remain.

Intermediate focused verification: 164 passed in 12.30 seconds. Intermediate
expanded verification: 845 passed in 69.89 seconds. Final fixed-array expanded
verification: **845 passed in 69.34 seconds**. Counts overlap, not additive.
The expanded suite covers transcript/input/cache, identity/roles, native tools,
delivery, required mentions/discretionary participation, short follow-ups,
search provenance, output/trace, finalization, HTTP budgets, admin and proactive
regressions. Reproduce from the repository root:

```bash
./venv/bin/python -m pytest -q \
  tests/test_chat_event_input.py tests/test_main_model_finalization.py \
  tests/test_direct_answer_budget.py tests/test_config_utils_module.py \
  tests/test_model_client_module.py tests/test_text_transport_http.py \
  tests/test_direct_answer_preservation.py tests/test_answer_context_capacity.py \
  tests/test_answer_agent.py tests/test_answer_agent_budget_recovery.py \
  tests/test_reply_actions.py tests/test_reply_compression.py tests/test_reply_focus.py \
  tests/test_plain_text_replies.py tests/test_reply_output.py tests/test_reply_trace.py \
  tests/test_direct_reply_inflight.py tests/test_reply_mechanism.py \
  tests/test_required_at_reply.py tests/test_name_participation.py \
  tests/test_name_trigger_boundaries.py tests/test_short_followup.py \
  tests/test_public_evidence_followup.py tests/test_search_answer_provenance.py \
  tests/test_search_reply_module.py tests/test_conversation_voice.py \
  tests/test_transcript_prompt.py tests/test_input_optimization.py \
  tests/test_cache_prefix_optimization.py tests/test_admin_routes.py \
  tests/test_proactive_speaking.py tests/test_prompt_service_module.py \
  tests/test_prompt_envelope_module.py tests/test_quota_optimization.py \
  tests/test_context_summarization.py tests/test_account_identity.py \
  tests/test_speaker_identity_runtime.py tests/test_role_policy_selection.py \
  tests/test_group_role_prompts.py tests/test_bot_reply_context.py
```

Pure offline overhead comparison against the phase-entry transcript module,
using a 48,000-character budget, fixed short invented bodies, one self post
per three events with sending/retrieval notes and known current timestamps:

| Source events | Old API messages | New API messages | Old input chars | New input chars | Old/new retained events |
| --- | --- | --- | --- | --- | --- |
| 20 | 28 | 22 | 3,697 | 5,050 | 20 / 20 |
| 60 | 82 | 62 | 6,625 | 10,182 | 60 / 60 |
| 100 | 123 | 102 | 8,826 | 15,218 | 90 / 100 |

This comparison counts message contents, not provider tokens, cached tokens or
money. It excludes native target/support directories. More retained history and
explicit metadata can increase spend; fewer API slots do not establish savings.
Actual cache/usage and semantic quality require natural-traffic observation.

## Boundaries and rollback

Group isolation, deletion, credentials protection, existing time/token/cost
bounds, public URL validation and private/proactive switches remain. No change
to provider selection, environment settings, local archive owner or persona.
The history compiler changes cached prefixes once at deployment; normal stable
prefix behavior after that is covered by regression tests.

Phase-entry copies of 20 existing files and their verified SHA-256 manifest are
at `backups/chat-event-input-20261021-122341/`. No commit was made in the already
dirty worktree. Rollback selectively restores this phase's source/spec/test
blocks from that directory, preserving phase 01 and later user edits, then
restarts only the idle bridge. Do not restore the whole environment or archive.

## Runtime verification and next gate

Scoped `git diff --check` passed, and all 20 phase-entry backup checksums
matched. Before deployment, pending RPCs, queued replies, active workers and
direct/proactive inflight counts were zero. Only `qq-bot.service` restarted at
12:44:32 local time on 2026-10-21. Health returned `ok`; at 12:45:21, the QQ
connection was online and heartbeat-confirmed with a fresh heartbeat. Queues
were idle, direct generation/send/command errors were zero, and trace-store
errors were zero. Before/after model routing, native answering and delivery
configuration compared equal. The phase-01 editor-off/no-character-cap state
was preserved.

Generic model-error counters were nonzero. A read-only, content-free ledger
aggregation since restart attributed all six observed primary HTTP failures to
existing background fact extraction, each followed by a successful fallback.
No direct-answer/editor call had occurred in this interval. This previously
documented background-route issue was not changed or described as a direct
reply regression. No live answer-quality result is claimed.

The next independent candidate is chronological episode recap placement and
newly arrived messages after tool rounds. It remains deferred at this checkpoint.
First observe real conversations for attribution, follow-up continuity and
single-message delivery, using existing traces/accounting without extra model
replay. Structural passing tests cannot substitute for that observation.
