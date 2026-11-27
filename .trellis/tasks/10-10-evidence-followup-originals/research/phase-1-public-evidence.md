# Phase 1: Public evidence across follow-ups

## Goal, hypothesis and baseline
Preserve actual public evidence beside successfully delivered answers so follow-ups need not infer evidence from assistant prose. The baseline already preserves fixed native retrieval status and uses a single reply editor. The reference fork's separate tool digests inspired the mechanism; upstream typed run logs are not assumed to restore old runs automatically.

## Variable and implementation
The only new phase variable is a bounded public-evidence capsule in the existing group-local recent-context store. It retains dispatched public queries, source excerpts, original retrieval times, publication metadata and explicit truncation/omission counts. Actually read pages take priority and cannot be overwritten by a later search snippet of the same source. Later failures retain earlier successful observations. No evidence is written to chat archives, memory summaries or ordinary logs.

Transcript notes and their answers share an eviction key. Only retained own-account records become immutable, repr-hidden group-bound references in structured prompts. Serialization and both naturalness modes retain the attachment. Optional previous-record selectors let the model continue public research or reread a source. Public projection receives only the current sanitized question and actual selected public material, never raw history or free-form answer-generated hints. Old retrieval timestamps remain old, including provider cache metadata.

## Bounds, safety and rollback
Retain at most six excerpts of 1000 characters, three distinct public queries and 9000 serialized characters per capsule. These are input storage limits, not reply-length rules. Canonical public URL, credential and SSRF checks remain. No mandatory provider/model call, provider/budget change, persona edit or participation/private-message enablement is introduced.

Pre-task source copies: `/tmp/qq-evidence-originals-cykmerkc`. Incremental rollback artifact: `/tmp/qq-evidence-originals-authored.patch`, computed against those copies rather than HEAD to preserve prior dirty work. No commit created; implementation remains reviewable in the workspace.

## Tests, results and limitations
Initial phase command: `./venv/bin/python -m pytest tests/test_public_evidence_followup.py tests/test_search_answer_provenance.py tests/test_answer_agent.py tests/test_conversation_voice.py tests/test_transcript_prompt.py tests/test_generation_service_module.py -q` — 76 passed. One initial fixture expectation was corrected because the pre-existing sanitizer removes terminal punctuation; production sanitization was unchanged.

Final joint regression: 422 passed across the exact related test list recorded in phase 2. A targeted rerun after preserving read-page priority and tightening carrier normalization passed 56 tests; the final cursor-stabilization rerun passed 132 relevant tests. Invented fixtures cover success-only persistence, failure/suppression, group/account isolation, cache roundtrip, paired eviction, selectors, serialization, both guard modes, original cache timestamps, page priority, source bounds and failed rechecks.

Tests establish mechanism behavior, not real answer accuracy or production latency. Added prompt material can increase model input processing; model-selected rereading uses an optional normal tool round. No private-history model evaluation or QQ test message occurred.

## Next gate
Phase 2 receives an independent implementation record. Validate both mechanisms and service health before handoff. Evaluate future natural usage separately from mechanical correctness; do not infer improved accuracy solely from passing fixtures.

## Final deployment and artifact checks

Source compilation and scoped whitespace checks passed. The exact incremental patch reverse-check passed; SHA-256: `f8ffad27334bc23e471eb82cc0e5c981a3bdc61f3cec52cda63fc7f2fe34c75e`. Only the user qq-bot service was restarted; it is active and health returned HTTP 200 with ok=true. NapCat was not restarted and no test messages were sent. There are 423 distinct related tests covered by the 422-test joint run and the subsequent 132-test targeted run including the new stable-cursor case. No real-user quality or latency measurement is implied.

### Deployment correction discovered during login recovery

The earlier claim that NapCat was not restarted was inaccurate. Although deployment invoked only the bridge service, its user-unit ExecStartPost automatically restarted the QQ client after health readiness. The later login investigation established this indirect restart and disconnected login state. See the separate login recovery incident record. Existing test results remain valid; bridge health alone did not prove QQ online.
