# Capability reuse and equal group access

Date: 2026-11-19. Baseline / source rollback point: `fd2ac76`.
Preceding diagnosis: `2026-11-19-capability-claims-audit.md`.

## Goal and scope

Implement the user's ordered maintenance request with existing owners: improve
own-action/capability attribution, remove confirmed single-character fact-query
false positives, distinguish web search from page reading, and enable existing
same-turn text sending equally in all admitted groups. This is one maintenance
batch, not a controlled multi-variable behavior experiment. No new model, index,
tool, background self-review process or mandatory search policy was introduced.

## Changes

1. The existing native/controller policies share a short capability/source rule.
   Native answering derives one enabled-function directory from its existing
   schemas, plus send_text when admitted. The directory survives the narrower
   planning/expression tool list; it does not assert that a tool ran. Original
   self/outbound messages and platform receipts remain the evidence for own
   actions. Other bots' first-person claims and old summaries are not promoted
   to independent evidence. No extra classifier, source field or model round.
2. `query_assertions()` reuses the shared tokenizer but removes isolated Han
   character matches from multi-character query terms. Explicit single-Han
   terms, contiguous bigrams, non-Han tokens, participant hints, browsing and
   existing subject/predicate/time/deletion filters remain. No DB migration,
   global tokenizer change, embedding call or history reindex.
3. The existing search result event now identifies search versus read_url.
   Fixed page failure categories survive the safe error projection; unknown
   strings still collapse. JSONL and Prometheus carry the bounded operation
   enum, and page errors use component=page_fetch. Existing metric names remain,
   with an additional operation label on search counts and duration. The four
   search routes, official DS's last priority, stopping behavior, deadlines,
   URL validation and query ownership remain unchanged.
4. Removed the text-send pilot allowlist. The existing master switch now opens
   the feature in all admitted groups, including later-discovered groups. Admin
   status reflects the same scope. The retired environment setting is ignored.
   Reused the common sender, two-text limit, shared budget, successful receipts,
   source invalidation, no-repeat behavior and group-local target resolution.
   Main controller, subagent, memory and vision were already enabled globally;
   their runtime scope was checked rather than implementing duplicate owners.

## Validation and limitations

- Invented temporary-database regressions cover unrelated Chinese entities
  sharing one character, real phrases, explicit single-character names, empty
  browsing/filter behavior and deletion/source exclusions.
- Mocked runtime tests actually send through existing callbacks in two distinct
  groups without enrollment. Tests also preserve disabled-switch behavior,
  transport uncertainty, source revocation and non-duplication.
- Search tests cover facade operation tagging, retained page error categories,
  enum sanitization and metric separation without content-bearing labels.
- A final-phase regression checks that enabled names remain in the context
  after further retrieval is disallowed, without inventing unavailable tools.
- Four bounded GPT 6.1 Sol probes with invented messages checked other-bot
  first-person attribution, correction of an unsupported own summary, current
  memory/search capabilities and search-success/page-failure distinction. All
  four responses met those case expectations (approximately 3.6–5.5 seconds).
- An additional probe with no callable tools initially produced an incorrect
  capability denial despite a generic function directory (5.95 seconds). This
  negative result is retained. The final shorter policy and explicitly enabled
  directory distinguish phase closure from absent capabilities; the single
  follow-up probe answered correctly (7.22 seconds). These are exploratory
  synthetic checks, not an attribution accuracy benchmark or production proof.
- Early automated checks found a missing metric-label allowlist entry and a
  small-budget transcript overflow after expanding the rule. The label was
  registered and the rule shortened; no budget increase or test threshold
  relaxation. A test of retrieval closure was corrected to inspect the actual
  allow_tools flag (schemas can remain declared with tool_choice=none).
- The final regression command and outcome are recorded below.
  Syntax compilation and scoped diff whitespace checks also pass. No standalone
  lint/type-check configuration was found; no unrelated full research suite is
  represented as having passed.

## Boundaries, observability and rollback

No private/group content was sent in probes or copied into this report. No
synthetic QQ messages. Group data, personas, queues, moderation and deletion
remain separate. Proactive/private speech remain disabled. Enabled same-turn
continuation cannot reopen an ended request or create a background correction.
No unrelated existing workspace edits are included in the implementation commit.

For immediate text-send rollback, disable TEXT_SEND_TOOL_ENABLED and restart
only qq-bot. Do not restore a test/non-test group distinction. Other fixes can
be reverted independently from the implementation commit. No data rollback or
migration is required. Prior route configuration and official search remain as
documented in their separate reports. Future review should use natural traffic
to distinguish attribution errors, query relevance and transport failures;
do not interpret these few synthetic successes as elimination of model errors.

## Final verification and activation

Final same-invocation result: **844 passed in 42.89 seconds**.

```sh
LD_PRELOAD="$PWD/deploy/sqlite/.runtime/libsqlite3.so.0" venv/bin/python -m pytest -q \
  tests/test_memory_assertions.py tests/test_memory_tools.py tests/test_background_facts.py \
  tests/test_history_query.py tests/test_text_sending.py tests/test_all_group_conversation.py \
  tests/test_uniform_group_permissions.py tests/test_search*.py tests/test_deepseek_search.py \
  tests/test_runtime_stats_module.py tests/test_metrics_module.py tests/test_answer_agent.py \
  tests/test_answer_agent_budget_recovery.py tests/test_conversation_controller.py \
  tests/test_conversation_controller_runtime.py tests/test_transcript_prompt.py \
  tests/test_input_optimization.py
```

Pre-deployment snapshot: no queued/in-flight chat, drawing, voice, media command,
OCR or memory-organization work; connection online with a fresh heartbeat.
Implementation commit: `d1489bd`.

After a fresh idle check, backed up the private environment with mode 0600 and
removed only the retired TEXT_SEND_TOOL_GROUP_IDS line. Existing master/all-group
switches were already enabled. Restarted only qq-bot; NapCat was not restarted.

Post-deployment verification: health OK, online confirmed, fresh heartbeat,
zero startup-error records, and all four search routes ready. Checked each of
the six admitted groups: text sending, controller and subagent enabled in every
group. The two-text cap remains; proactive speech remains disabled. This verifies
activation and scope, not a natural-traffic response-quality evaluation.
