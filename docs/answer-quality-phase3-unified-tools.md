# Answer quality phase 3: continuous answer/tool conversation

2026-10-09. Baseline: independent web, memory and image planners return compressed
observations to a final model that cannot continue tools. Hypothesis: native tools
in the answering session let the model resolve gaps rather than guessing.

New native transport retains assistant tool calls, tool observations, and transient
DeepSeek reasoning required by thinking-mode continuation. Only visible content can
become a reply. The answering model decides whether to search, read, recall events,
query original history, query image observations, or inspect selected current/quoted
images. No keyword or sufficiency gate selects topics/completion. Successful evidence
survives later errors; one final answer request is reserved. Format repair uses the
same session, without restarting tools. Limits: 8 model rounds, 24 tool dispatches,
24576 completion tokens, 150 seconds; all configurable round/time ceilings are bounded.

Public web_search accepts no free-form arguments. A public-only model projection
receives the sanitized current question and earlier public observations, never the
answer session, recalled history, profiles, image results or generated private hints.
It chooses the next query. read_url takes a source number already obtained publicly.
This costs an extra small model call per search, and means a public-only researcher
cannot exploit a private historical hint. This is an explicit privacy tradeoff,
not a hidden topical veto. Memory keeps its existing consent/switches/repository,
deleted-source checks and group scope. Vision keeps approved refs, caching/scheduler,
source attribution and persistence ownership. Private/proactive speech stays disabled.
No query, prompt, argument, reasoning, evidence or provider response enters new logs.

Validation: 87 initial focused tests passed, plus a dedicated native memory-owner
case. Synthetic chain covers search→page→history→answer, malformed arguments/group
injection, tool failure, guard repair retaining sources, honest partial output,
provider transport, and a mocked production entry sending once. Existing memory and
vision tests passed. One real configured-provider smoke with an invented offline
lookup tool completed in 2 rounds, 1 tool call, 535 tokens, 3.62 seconds; final answer
computed the correct equilibrium from the observation. No archive replay/QQ send.

Toggle `DIRECT_ANSWER_AGENT_ENABLED=false` restores independent planners. Exact
working-tree integration delta: `answer-quality-phase3-integration.patch`, reversible
after later phase patches are reversed. Runtime baseline includes previously deployed
uncommitted memory/vision work; those unrelated edits remain unstaged. New modules
and authored entry changes are separately committed. Page offset support and larger
context are completed in phase 4 before deployment. Real-traffic accuracy still
requires observing subsequent user interactions, not synthetic self-evaluation.
