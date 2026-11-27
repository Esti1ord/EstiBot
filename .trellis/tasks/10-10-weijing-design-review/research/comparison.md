# Additional WeiJing designs: fork and current upstream

## Goal, scope and method
Research-only review requested by the user on 2026-10-10. Compare additional mechanisms with the currently running QQ Hermes, prioritizing accurate follow-ups, faithful memory and natural expression, with latency considered. Read public source and local implementation only: no production source/config changes, QQ messages, real-history provider evaluations or performance claims. Existing dirty changes and administrator persona remain intact.

## Verified reference versions
- User fork Esti1ord/WeiJingBot: fdca9715f31f11cae19c2ccbabec1d8da948d7c5, commit date 2026-09-11. Public HEAD is unchanged from the previous review.
- GitHub metadata identifies its parent/source as X1ngChui/QBot. Current upstream: 5251a88224d4cc3e4e3b0aaed6dba6aaae91d5cb, commit date 2026-10-07.
- Upstream now uses Rust crates rather than the fork's Python layout. Conclusions below distinguish previously unadopted fork mechanisms from actual newer upstream designs. A language/framework migration is not recommended.
- Local baseline includes the existing native answering session, shared voice/editor snapshot, account matching, focused replies and the latest per-answer search-status repair.

Versions were checked with git ls-remote, public repository metadata and temporary shallow clones. Reference trees: /tmp/qq-hermes-weijing-design-review-20261010 and /tmp/qq-hermes-weijing-upstream-20261010. Clones are inspection material and are not run.

## 1. Highest priority: reusable evidence beside the answer

Fork sources: qqbot/core/engine.py::_trace and _provenance; qqbot/core/prompt.py::render_history; config/prompts/credibility_rules.txt. The fork keeps bounded tool-result digests in reply_trace, separate from chat archival, and places the immutable record before the answer it supported. Success markers and actual results are distinct. The record does not become a group utterance returned by search_history.

Local sources: qq_hermes_bridge/search/provenance.py, answer_tools.py::PublicResearch, answer_agent.py::run, runtime.py::generate_direct_agent_reply, transcript_prompt.py::TranscriptTurn. Native tool observations survive within a single answering run, but the next run retains only reply prose and three fixed retrieval states. Thus it can establish that a prior turn received results without inspecting the actual support. PublicResearch builds each query from the current question and this run's public observations; an elliptical follow-up can lose the public entity/topic.

Adaptation: retain a bounded evidence capsule tied to the successfully sent answer: original public lookup topic, stable source reference, retrieved time and relevant excerpt; distinguish complete/partial/failed outcomes. Restore only capsules associated with visible relevant answers and independently preserve claim uncertainty. Reuse actual public observations to resolve follow-up public searches without exporting raw chat or model-generated invented topics. Give notes a distinct evidence role instead of teaching assistant output markers. Use existing context/storage owners first; avoid a second conversation framework.

Expected benefit: fewer unsupported retractions and less redundant retrieval. Storage itself adds no model call; extra input can cost time, while avoided searches can save time. Neither net speed nor answer correctness is established by static inspection. Gates: successful prior retrieval followed by failed recheck, stale sources requiring revalidation, unrelated simultaneous topics, changed question, and source/answer paired eviction. Preserve group separation and effective deletion.

New upstream nuance: docs/architecture.md section 5 and qbot-context/src/transcript.rs define a typed canonical run log, persisted incrementally, with one result per pending call and explicit interrupted outcomes after restart. This improves auditability within runs; it does not by itself prove that the latest upstream restores previous runs' results into a new run. The concrete cross-turn reuse design above is confirmed in the Python fork, not inferred from upstream run persistence.

## 2. High priority: locate an episode, then read its original conversation

Upstream sources: crates/qbot-tools/src/memory.rs::RecallEpisodes and ReadEpisode, crates/qbot-tools/src/search.rs::SearchHistory, crates/qbot-store/src/archive.rs::HistorySource::search, docs/memory.md. Recall returns candidate episodes; read_episode verifies ownership and fetches original lines over that episode's ordinal interval. Exact history search queries the group's archive independently of whether a line was successfully summarized. The older fork additionally returns merged neighboring-message windows for keyword matches (config/prompts/tool_search_history.txt). The latest exact-search tool itself returns matching lines, so do not attribute automatic neighboring windows to that newest code.

Local sources: memory_tools.py::MemoryTools.execute, episodic_memory_repository.py::history_sources, episodic_recall.py and episodic_memory_source_reader.py. Recall and digest-verified original reading already exist. However, native tools lack read_episode/open_event, exact search mainly returns matching lines, and history_sources admits active original turns joined to eligible episodes. A line never admitted to memory can remain archived yet outside this tool's search coverage. The current output honestly describes this limitation.

Adaptation: first expose a read-only episode-opening path using existing eligible sources and original reader. Return the relevant conversation sequence with participants, time, quote relations and neighboring context, instead of making the model compose summary claims and disconnected hits. Separately quantify unsummarized archive coverage before considering a group-authorized archive index; deletion/disabled-memory exclusions must not be bypassed. Complete grouped Boolean/quoted query parsing is a smaller optional improvement: current matches supports whitespace AND, OR and exclusions, but not the fork/upstream grouped syntax.

Expected benefit: better subject/object attribution, irony interpretation and faithful recollection. Original reading needs no extraction model; deciding to open an event can require another existing agent round. Only open it when the question needs exact attribution or detail. Gates: same words spoken by different people, a later correction, a joke mistaken for a stable fact, renamed accounts, absent summaries and deleted sources.

## 3. Medium priority: one owner per prompt responsibility

Actual newer change: upstream commit 5c7c534 (2026-10-06), prompts/reply_system.md and prompts/wording.toml. Behavior/tool strategy belongs to the reply rules; message notation to the legend; argument details to each tool; personal voice to the configured persona. The integrated rule set explicitly treats visible chat as sufficient for many questions.

Local sources: transcript_prompt.py::SYSTEM/render, answer_agent.py::POLICY, conversation_voice.py::RULES, reply_compression.py::POLICY/EDIT_TASK, runtime.py::generate_direct_agent_reply. Shared conversational voice already exists and the editor sees the same configured persona. Remaining overlap includes current-focus directions, conclusion/support ordering and detail instructions repeated at several boundaries. This is a verified structural redundancy, not proof that it alone causes formal answers.

Adaptation: consolidate behavior requirements and distinguish casual uptake from an explanatory task in that owner. Keep the current question at the tail, tool details in schemas, and the administrator's persona intact. The editor's only independent duties should be focused editing and semantic/voice preservation. Do not add another persona, model call, length class or fixed sentence count.

Expected benefit: clearer pragmatic behavior and less pressure to turn every reaction into an explanatory report. Potential input reduction, with no promised latency reduction. Gates: banter, emotionally serious requests, direct correction, exact code, multi-step explanation and personality preservation.

## 4. Medium priority: stable prompt prefix and chunked history

Sources: fork qqbot/core/prompt.py::history_window/build_system/build_tail; upstream crates/qbot-prompt/src/source.rs, docs/architecture.md section 7 and docs/memory.md. Stable rules/persona precede slowly changing blocks; current time/trigger/display names sit last. Whole history batches move at once, and immutable episode recaps replace eligible older batches.

Local source: transcript_prompt.py::render. Base system/persona is stable, but current account_context (including current_sender and actual_mentions), current-member profiles and optional background precede historical turns. Changing early blocks can invalidate an otherwise reusable historical prefix. The window also slides message by message. Shared voice and original-role history are already adopted; this is a separate caching/layout improvement.

Adaptation: move genuinely per-turn account/mention/profile context near the current task while preserving self-attribution and source boundaries. Validate provider cache usage before adding chunked window bookkeeping. Reuse existing episodes for older-context summaries; no new database or wholesale segmentation strategy.

Expected benefit: potentially less repeated prompt processing and lower input cost. No extra model request. Actual gain depends on provider cache behavior, input size and group activity; collect cached/uncached input-token and latency evidence before claiming an improvement. Gates: identity correctness, current task staying last, preserved quotes, complete historical turns and bounded growth.

## 5. Lower priority: execute independent read-only tools concurrently

Newest upstream source: crates/qbot-agent/src/executor.rs::execute_turn. It joins read effects concurrently, then executes write/send effects in order and restores call-result order. Dependent calls must occur on separate model turns (prompts/reply_system.md).

Local source: answer_agent.py::run serially awaits every call in a tool-call batch. This is a real latency opportunity when the model already requested multiple independent reads; it does not mean the system should initiate additional work. PublicResearch and MemoryTools have mutable per-session state, so blindly wrapping all execute calls in gather would race source numbering and evidence bookkeeping.

Adaptation: concurrency only for independent existing reads with isolated owner state and deterministic result merging; retain shared time/cost limits. A page read depending on a newly discovered source remains sequential. Never parallelize writes/sends or duplicate no-argument web_search decisions.

Expected benefit: reduce the sum of independent read waits toward their longest wait, without increasing model call count. Service contention can offset it; measure paired multi-read latency. Gates: dependency preservation, deterministic IDs/order, one failed read retaining other results, cancellation and budget compliance.

## Already adopted or unsuitable to copy wholesale

- Native multi-turn tools, preservation of successful observations after failure, original assistant roles, account equality, shared conversational voice and question-aware image inspection are already present. They are not new work items.
- Upstream 9a65cfa/5251a88 fixes content/describer image-cache identity and a DeepSeek file-upload collision. Local vision.py sends actual image bytes as inline base64 rather than that remote upload cache, and local image observations already key on source hashes, kind, question and discriminator. Audit complete recognition-policy/content keys if pursuing image work, but do not assert the same bug is present here.
- The old fork rejects successful duplicate lookups while permitting failed retries. Latest upstream explicitly executes every call without runtime deduplication. Neither policy should be attributed to the other version; any local dedup change needs pagination/new-context semantics.
- Upstream disables reasoning after certain forced-tool turns because of measured provider capability restrictions. It does not simply disable reasoning after every first successful lookup. This is not evidence for a general latency shortcut.
- Rust/Postgres migration, timers, broader silence/participation behavior, tool-owned multi-message sending and fixed short-answer persona limits are outside this review's immediate recommendation. Keep the user's editor, detail preference, personal character and existing participation switches.

## Validation, rollback and next gate
Static review was pinned to the exact public revisions above. No models, source-provider searches, private transcripts or OneBot messages were used to evaluate proposed behavior. No implementation tests or benchmarks were run: this review changes only task documentation. There is no production rollout or runtime rollback to perform.

Suggested sequence: evidence capsules and follow-up grounding; episode opening; prompt responsibility consolidation; prefix-cache measurement and layout; independent-read concurrency. Each is a separate variable with a synthetic regression set and measured latency where relevant. Stop after a meaningful checkpoint instead of mixing all five mechanisms.
