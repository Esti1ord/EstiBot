# Phase 2: Read originals of recalled episodes

## Goal, hypothesis and baseline
Let the answering model distinguish an event summary from the original speakers, sequence, reply targets and later corrections. Baseline phase-1 behavior is frozen conceptually; this phase adds optional original reading after the existing recall owner has selected an eligible episode. It does not broaden historical consent to arbitrary archive search.

## Variable and implementation
Recall registers session-local event handles. The native read_episode tool accepts only such a handle and optional continuation positions. It never accepts raw storage keys, group selectors, paths or guessed archive identifiers. The repository's parameterized episode filter executes before LIMIT and preserves existing turn status, episode lifecycle, disabled/deleted-item and group ownership rules. Each read rechecks eligibility, including reads whose bodies are cached.

The existing digest-verified archive reader loads up to 64 upcoming sources per page under its existing four-second scan bound. Output preserves UTC time, canonical account labels, historical display names, message chronology, direction, relation and local reply references. Missing/tampered originals are marked, not reconstructed from summaries. Tool results have a 12000-character resource bound; message and event continuations disclose both positions and retain attribution. The repository's existing 50000-source fuse remains explicit. Continuation positions retain the first-read key ordering. Eligibility is still fetched anew; removed turns become unavailable positions and newly added turns require restarting at zero. This prevents earlier deletions from shifting a cursor past an unread correction.

## Safety, observability and rollback
No new database, archive writer, credentials, group scope, private-message route, proactive speech, editor call or mandatory model call. Memory switches/scope are rechecked at runtime on every native invocation. Existing credential suppression and filesystem/digest checks remain. Research records contain aggregate evidence only. Same incremental patch and baseline as phase 1 provide rollback without discarding earlier dirty work; no commit has been created.

## Validation
Phase-specific suite (episode originals, memory tools, recall, recall runtime, repository and projection): 86 passed. Early runs exposed invented fixture errors (new-topic assignment for an existing event, candidate/source text bounds, projection source bound, lifecycle timestamp and test-only output parsing); these were corrected to model actual contracts without relaxing production limits.

Joint command:
```sh
./venv/bin/python -m pytest tests/test_public_evidence_followup.py tests/test_episode_originals.py tests/test_search_answer_provenance.py tests/test_conversation_voice.py tests/test_reply_compression.py tests/test_reply_focus.py tests/test_transcript_prompt.py tests/test_generation_service_module.py tests/test_account_identity.py tests/test_memory_tools.py tests/test_dialogue_memory_context_repair.py tests/test_answer_agent.py tests/test_direct_answer_budget.py tests/test_direct_answer_preservation.py tests/test_direct_reply_inflight.py tests/test_bot_reply_context.py tests/test_context.py tests/test_context_summarization.py tests/test_bridge_session_rhythm.py tests/test_proactive_speaking.py tests/test_inbound_auth.py tests/test_text_transport_http.py tests/test_episodic_recall.py tests/test_episodic_recall_runtime.py tests/test_episodic_memory_repository.py tests/test_episodic_memory_projection.py -q
```
Result: 422 passed in 37.06 seconds. Latest targeted rerun after cursor stabilization: 132 passed (57 answer/capsule/original tests plus existing memory, recall, repository and projection tests). Invented archives cover multiauthor correction chronology and replies, all deletion/disable paths after cache fill, unknown/foreign handles, long-message exact continuation, multiple pages, missing archive/bad digest, native recall-to-read chaining, actual runtime memory scope changes after recall, and deletion before the continuation position without skipping the next original message.

## Limitations and next gate
These fixtures do not establish human-rated answer quality. Optional original reading adds a local scan and a normal tool/model round; no measured production latency claim is made. Existing archive availability, scan limits and native answer budgets remain practical limits. Legacy retrieval policy is unchanged; the new read tool is wired into the native answer route. Natural live observations can assess usefulness without sending synthetic QQ messages or replaying private histories to a model.

Deployment and final rollback/compile checks are recorded below after completion.

## Final deployment and artifact checks

Source compilation and scoped whitespace checks passed. The exact incremental patch reverse-check passed; SHA-256: `f8ffad27334bc23e471eb82cc0e5c981a3bdc61f3cec52cda63fc7f2fe34c75e`. Only the user qq-bot service was restarted; it is active and health returned HTTP 200 with ok=true. NapCat was not restarted and no test messages were sent. There are 423 distinct related tests covered by the 422-test joint run and the subsequent 132-test targeted run including the new stable-cursor case. No real-user quality or latency measurement is implied.

### Deployment correction discovered during login recovery

The earlier claim that NapCat was not restarted was inaccurate. Although deployment invoked only the bridge service, its user-unit ExecStartPost automatically restarted the QQ client after health readiness. The later login investigation established this indirect restart and disconnected login state. See the separate login recovery incident record. Existing test results remain valid; bridge health alone did not prove QQ online.
