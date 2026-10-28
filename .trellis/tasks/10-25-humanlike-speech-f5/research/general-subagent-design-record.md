# General subagent design checkpoint

## Goal and scope

The user requested a design report for model-selected delegation throughout
Esti, explicitly extending beyond history retrieval. Baseline: `b2af499`.
This checkpoint produces a user-facing design only. No runtime implementation,
model call, configuration change, deployment or group message is authorized by
this document itself or performed in this checkpoint.

The canonical review artifact is
[Esti subagent design](../../../../docs/esti-subagent-design.md), written in the
user's conversation language for review. This record provides technical provenance
without duplicating the proposal or turning it into an implemented code contract.

## Code evidence and design choices

Read the native answer loop, runtime tool assembly, native model adapter,
request-local public evidence owner, old memory recall loop and memory organizer.
The existing answer loop's normal tool wait is capped at 22 seconds, tools execute
serially, and source numbers/cursors are bound to their owning sessions. Some read
tools enrich archives or persist image observations through existing owners.
These are concrete integration constraints, not claims of an existing generic
subagent implementation.

The proposal selects one request-scoped executor, model-chosen tasks and tools,
minimal source-aware context, host-bound evidence references, shared budget
reservation, partial results, cancellation and a single main-model speech owner.
Initial validation covers investigation, long-material reading and analysis.
Parallelism, multimodal integration, alternate worker models and background
writers are independent later variables. No new framework or permanent agent
personas are prerequisites.

## Limits and validation

All proposed budget values, task samples and evaluation thresholds are design
recommendations to freeze before experiments; no quality/performance evidence
exists yet. The report distinguishes mocked protocol validation from human
assessment, includes ordinary-chat/quotation regressions and does not equate
source membership with factual truth.

Document validation checks JSON examples, Markdown fence pairing, internal file
references, scope labels, the runtime baseline and staged whitespace. No pytest
or live model probe is needed for this documentation-only change. Private chat,
credentials, group identifiers, original prompts and URLs were not included.

## Rollback and next gate

The commit containing this record is an independent documentation checkpoint;
locate it with `git log -1 --format=%H -- docs/esti-subagent-design.md`.
Unrelated existing workspace changes remain outside the commit. Runtime remains
unchanged. Next work, after design review, is a default-off single-worker executor
and shared ledger with synthetic protocol tests; implementation phases must each
have their own records and later evidence before visible rollout.
