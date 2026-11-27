# Model-owned memory for all joined groups

## Scope and baseline

The user ended search work and explicitly authorized completing memory and
enabling it in every joined group. This supersedes the earlier OCR research
priority for this change. No Trellis skill/task workflow was used.

Previously only explicitly listed groups learned/recalled episodes; prompt
recall required a history-keyword match and made one local summary query.
The new consumer lets the configured direct model decide whether to retrieve,
which tool/query to use, whether to refine it, and which evidence to retain.
It follows the WeiJing pattern of event recall plus original-history search,
implemented against this project's existing stores rather than importing a
second memory database. This is a JSON action loop, not native function calling.

## Runtime

- `recall_events`: existing event ranking, dates, ambiguity and deletion rules.
- `search_history`: original inbound text from the current group's archive,
  verified against eligible memory turn digests. Supports whitespace AND,
  `OR`, `-exclude`, optional days, UTC inclusive after/before dates, and historical display-name filtering.
- `answer.sources`: model-selected evidence, with query retries and errors as
  observations. Ordinary conversation can finish without any store access.
- Eight model decisions / 35 seconds total; six-second model/tool deadlines.
  Tool timeout ends retrieval, retaining acquired evidence, rather than starting
  competing reads on a still-running thread. Final generation remains separate.
- Memory and web planning execute independently in parallel. Retrieved private
  history is never passed to the web planner. It only goes to the configured
  private-memory planner and the normal reply model as untrusted evidence.
- Prompt memory allowance is 6,000 characters, up from 1,000. Model-owned empty
  results do not trigger a second keyword-based lookup.

## All-group behavior

`EPISODIC_MEMORY_ALL_GROUPS=true` is explicit consent for learning, reconciliation,
projection and recall in all current and future joined groups. It is checked in
both runtime settings and all three background coordinators, not simulated by
copying today's group IDs into a frozen list. Existing feature switches remain
independent. `EPISODIC_MEMORY_MODEL_RECALL_ENABLED=true` enables the new planner.
The separate fact-memory owner and coordinator also support
`BACKGROUND_FACT_ALL_GROUPS=true`; its existing learning and prompt switches
remain independent. Unlike extractive event projection, fact learning can send
candidate group messages to the configured provider for extraction.
On restart the existing reconciliation queue scans known groups' saved archives;
new messages continue learning and scheduling recovery. Missing or never archived
history cannot be recovered from QQ by this feature.

Private messages and proactive replies stay disabled. No per-group white list is
introduced. Group stores and tool owners remain isolated; the model cannot supply
a group ID, filename, URL or SQL expression.

## Deletion, privacy and attribution

History queries select only active v2 source turns from open/dormant/closed
episodes. Disabled/deleted/superseded episodes and deleted participants cannot
resurface through original-text fallback. An episode with a deleted/disabled
summary item is excluded from raw fallback because paraphrases may span several
turns; ordinary summary retrieval remains item-granular. Eligibility is rechecked
on each query, including queries served from the turn-local archive cache.

Authentication secrets are excluded. Raw messages, queries, prompts, display
names and identifiers are not added to metrics or this document. Speaker aliases
are stable only within one retrieval turn; historical display names are evidence,
not verified unique identities. Current explicit corrections outrank old records.
The admin memory state exposes configuration, aggregate queues and counters only.

## Coverage and limitations

This is not an unlimited or perfect autobiographical memory. Original-history
search examines up to 10,000 recent eligible turns within the requested period,
with a four-second scan budget and the existing 64 MiB archive-reader ceiling.
It returns up to 16 matching messages / about 9,000 characters per tool call,
then selected evidence is bounded separately for the prompt. All outputs say that
they cover indexed, verified records rather than all historical chat. Missing,
corrupt, unsupported or over-budget archives are not silently called complete.
Queries may narrow time, speaker or terms; no external embedding service or
cross-group profile merger is introduced. Event summaries still use the existing
extractive projector; no new model call is needed for passive learning.

## Verification and deployment record

Synthetic tests cover Boolean queries, all/future-group scope, open/raw and
summary recall, archive validation, restarts, deletion with a warm cache, model
refinement, duplicate/foreign tool rejection, failure retention, and runtime
prompt integration. Tests and live probes use invented temporary stores only;
no QQ test messages or real private-history replay are authorized by this work.

Live configured-model probe: history question selected `search_history` and
returned the expected invented evidence in 1,575 ms; casual conversation selected
no tool and completed in 709 ms. These are two smoke cases, not a retrieval-quality
benchmark. An initial broad suite had two unrelated HTTP-send mock failures
because local configuration enabled reverse WebSocket; the explicit HTTP test
mode is used for the legacy send tests, with separate reverse-WS coverage.

Final focused regression: **466 passed**, with one dependency deprecation
warning. Coverage includes the actual direct reply path through final prompt
construction and a mocked send, plus old/new/future group admission for both
memory layers. Test-only HTTP mode avoids the previously observed mock mismatch;
reverse-WebSocket tests also passed.

Production read-only baseline: four known groups and four healthy event stores,
1,355 episodes, 4,786 turns and 70 projected items (aggregate counts only).
These counts describe storage, not successful retrieval quality.

**Initial deployment was pending explicit approval (now resolved).** See
`memory-rollout-and-napcat-send-diagnosis.md` for the subsequent user approval,
deployment and live checks. The initial attempted private configuration
update was rejected before execution by auto-review because enabling all-group
fact extraction and recall may send group messages/history to the configured
DeepSeek destination. No bridge reload or NapCat restart was performed for this
change. The proposed configuration also raises local episode candidate capacity
from 1,200 to 4,000 characters; it has not been applied. The user must explicitly
authorize provider processing for all current and future joined groups before
applying these flags. Implementation completion is not deployment completion.

## Rollback

Set `EPISODIC_MEMORY_MODEL_RECALL_ENABLED=false` to restore local keyword recall.
Set `EPISODIC_MEMORY_ALL_GROUPS=false` to restore the retained explicit memory
scope, and set `BACKGROUND_FACT_ALL_GROUPS=false` for the separate fact layer. Set the existing prompt switch false to stop consuming memory, and the
learning/reconciliation/projection switches false to stop background processing.
No rollback deletes data. Reload only the bridge, temporarily clearing its
`ExecStartPost` so NapCat is not restarted. Preserve the existing user worktree;
do not roll back unrelated model, OCR, archive-recovery or reverse-WS work.
