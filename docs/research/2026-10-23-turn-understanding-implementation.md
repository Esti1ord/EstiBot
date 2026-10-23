# Request-local group turn understanding: implementation checkpoint

Date: 2026-10-23. Baseline: `109c780`. Status: implementation and offline
protocol verification; production activation and model-quality gates pending.

This phase directly addresses attribution errors in group conversation: who
speaks, whom they address, which entity a proposition evaluates, what it compares
against, and whom the bot ultimately replies to. The approved design is
[`2026-10-23-weijing-group-understanding-proposal.md`](2026-10-23-weijing-group-understanding-proposal.md).
No Trellis task/skill ceremony was reintroduced.

## Goal, hypothesis and fixed conditions

Hypothesis: making an explicit, source-grounded interpretation available before
participation and response generation can reduce subject/reference confusion,
especially when an omitted subject refers to an image entity. This remains a
hypothesis until paired model outputs receive semantic review.

The single runtime variable is an optional understanding stage inside the existing
native answering conversation. Models, administrator role, candidate admission,
history window, image provider, memory extraction, web-search policy, delivery
ownership and one-QQ-message behavior remain fixed. No historical private
conversation was replayed or sent to a provider for this phase.

The control is `DIRECT_TURN_UNDERSTANDING_ENABLED=false`. The treatment requires
that switch plus existing native answering and reply actions. Both mandatory
outer-@ replies and existing optional name/quote candidates use the treatment;
the stage does not create any new candidates.

## Implementation

- `qq_hermes_bridge/turn_understanding.py` defines a short tool contract and one
  request-local proposal. Fields are current anchor, speech act, original
  addressee, propositions (subject/relation/object/polarity), source evidence and
  unresolved items. Entity kinds are person, image entity, external, group and
  unknown. The platform speaker and current message are injected, never supplied
  by the model. Original messages are retained.
- Source validation reuses the existing delivery snapshot and stable account
  labels. Message aliases normalize to original message IDs. Image entity refs
  must have matching image evidence and use the existing directory, including
  dynamically registered shared images. Successful tool dispatches expose `oN`
  observation refs; returned failures remain explicitly failures. A valid ref
  proves source membership, not recognition success or semantic correctness.
- `answer_agent.run` exposes relevant existing group/image reads before
  participation, then requires a standalone `submit_turn_understanding` and a
  subsequent native model turn. Premature body, delivery, silence, legacy finish
  or mixed submission batches execute no retrieval and send no body. After a
  valid submission, optional participation still requires its existing explicit
  choice. Real @ still requires speech. Interpretations can be revised without
  changing an already-selected delivery.
- A malformed submission shares the existing completion repair allowance. All
  stages use the same native deadline, token/context budgets, read-count fuse
  and round limit, including its one existing wrap-up slot. Submission and its
  tool result must fit context together. Internal submissions are distinct from
  the existing retrieval-call count; model rounds and output tokens include them.
- Native transport and decoded proposal validation use a 16,000-character bound
  for this structured tool. Other tool limits are unchanged. This avoids silently
  rejecting a legal multi-proposition interpretation at the old 6,000-character
  native boundary. Fields and entity/evidence counts are also bounded.
- Runtime reuses the existing group recall epoch as a whole-snapshot validity
  signal, even when tracing is disabled. A recall while awaiting a model or read
  invalidates this run before more actions. This conservatively stops the run
  even when another message in that group was recalled; it creates no new
  tombstone store. Optional protocol failures and invalidated runs stay local;
  ordinary required-@ provider/protocol failures retain visible failure handling.
- `.env.example` documents the default-off switch; admin state reports only
  configured/effective activation and fixed request-local/shared-budget flags.
  Shared prompt wording now defers read order to the current stage contract.
  The previous optional-participation path is retained when disabled.

## Privacy, cost, observability and rollback

No proposal is written to facts, profiles, source history or a new database.
Only the accepted final body enters the existing send/history path. Existing
explicitly enabled private traces can record the interpretation; passive logs
and admin configuration do not contain it. No credentials, production
identifiers, chat, prompts, observations, URLs or private images are included in
this record or its fixtures.

Image misses can still incur the existing image-provider cost. Understanding
consumes a model round; some paths need further image/participation rounds.
There is no zero-cost or fixed-one-extra-request claim. Existing group scope,
memory switches, destination rules, private/proactive switches and web/SSRF
owners are unchanged.

Rollback: leave/set `DIRECT_TURN_UNDERSTANDING_ENABLED=false` and use the existing
service restart procedure when changing deployed configuration. It restores the
existing native participation/body flow and needs no data migration. This phase
has not edited deployed environment settings or restarted the service. The
implementation commit is `fbb49ed` (`feat: add source-grounded group turn
understanding`), based on `109c780`. Unrelated workspace changes are preserved,
including concurrent service-watchdog work, which was excluded from this commit.

## Verification and results

Commands use the checkout's `venv/bin/python`, with shared pytest persistence
switches disabled and explicit temporary owners for persistence tests.

1. `venv/bin/python -m py_compile qq_hermes_bridge/answer_agent.py
   qq_hermes_bridge/turn_understanding.py qq_hermes_bridge/runtime.py`: passed.
2. First native/participation/delivery/budget/required-@/repair group: **149 passed**.
3. Expanded native/trace/shared-message/continuity/mention group: **171 passed**.
4. Broader transcript/focus/finalization group: **282 passed**. This was followed
   by additional recall/truncation cases and a full-suite run; see final results
   below. These groups overlap and must not be added together.
5. Follow-up understanding/repair/budget/participation/required-@ group after
   invalidating superseded partial drafts: **119 passed**. This includes two
   recovery cases added after full-suite collection began.
6. An initial pathless `pytest -q` collected ignored backup copies and stopped
   with 27 duplicate-module collection errors. No backups were changed or
   deleted. The actual full suite is `venv/bin/python -m pytest -q tests`;
   result: **5209 passed, 18 failed, 1 skipped**, in **612.04 seconds**. All 18
   failures exactly match `tests/fixtures/frozen_research_failures.json` after
   normalizing node paths: **0 unexpected failures, 0 missing known failures**.
   Its collection preceded the final two recovery tests; the subsequent
   119-passing focused run verifies those additions and the corresponding
   partial-draft/failed-request invalidation fixes. The full suite is not claimed
   to be all green, and frozen research evidence was not edited.
7. `git diff --check`: passed; new module/test/fixture/record have no trailing
   whitespace. Fixture JSON parses and contains exactly 32 distinct cases.

`tests/test_turn_understanding.py` covers source membership, same-session order,
unknown preservation, mixed-call refusal, one bounded repair, no premature
participation/body, mandatory @, optional local failure, dynamic image numbering,
revocation during reads/model calls, shared rounds/tokens/context, native argument
bounds, disabled rollback, send-once and final-body-only history.

`tests/fixtures/group_turn_understanding.json` freezes **32 authored fictional
cases**, including **four critical image/comparison anchors**. It also covers
self-evaluation, reverse/negated/conditional comparison, reporting, same-name
accounts, renames, quoted pronouns, forwarded authors, bare @, unknown subjects,
missing images, changed topics and source instructions as data. Image observations
are invented inputs; the fixture does not assess OCR/vision-provider accuracy.

Mocked model outputs establish wiring and invariants only. No paired production
model run, human semantic score, latency comparison or cost estimate has been
reported as complete. The new flow is not yet demonstrated to reduce real
attribution errors.

## Next gate

Before visible activation, run old/new flows on the same frozen 32 cases with
the same answering model, role and budgets. Preserve outputs and request usage
for human review; do not use model self-scoring as proof. Require all four
critical image cases to avoid confusing evaluator with evaluated subject,
nonregression on explicit invitations/real @, fewer overall semantic errors,
unknowns preserved rather than guessed, and passing isolation/deletion/send/cost
tests. Record actual calls, tokens and latency; do not relax the gate after seeing
results. Only then introduce a separately reversible visible rollout and stop at
that behavioral checkpoint for review.

Frozen fixture SHA-256:
`8ca751d621edf5c59152410d05944e6a01162b7893a5a9dcb04b99c40cf60be8`.
