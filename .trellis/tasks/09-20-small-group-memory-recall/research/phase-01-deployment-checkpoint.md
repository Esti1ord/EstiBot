# Phase 01 deployment and bounded acceptance

## Authorization and implementation

The user explicitly authorized sending minimal relevant new-test-group history
to the configured official DeepSeek API. This resolves the earlier reviewer
block; the runtime integration was then applied normally.

Added a small local recall adapter and direct-only runtime seam. Reused existing
scope, feature switch, repository and projection rules. Added one optional
untrusted episodic_memory section to all direct renderers, with a 1000-character
section budget. No new provider calls for retrieval, flags, confidence gate,
participant restriction or autonomous tool framework. Memory failure does not
abort ordinary generation. Search and OCR behavior are unchanged.

## Validation

184 focused tests passed across recall, repositories, learning/projection,
reconciliation, runtime integration, prompt renderers, frame integration,
background facts and reverse WebSocket handling. One existing dependency
deprecation warning was reported. Changed Python modules compile and
git diff --check passes. This is not a full-suite or independent lint claim.

An isolated git-index snapshot, excluding unrelated dirty/untracked work, also
passed 104 recall and prompt tests. This verifies that the scoped commit does
not require the unrelated recovery/transport edits just to import and exercise
its new consumer. Live deployment still includes those pre-existing edits.

A two-call official-provider smoke used a temporary invented repository and
the actual direct prompt/generation functions, with unrelated persistence and
learning disabled and no QQ sends. Same question: control lacked the invented
fact and did not answer it; treatment included the evidence and returned the
expected fact. Both returned nonempty output. Initial smoke setup stopped before
any provider call due to reading a dict config as an attribute; corrected setup
then ran the pair once. No private chats were used in the pair. This establishes
wiring and one factual-response example, not a population-level quality gain.

## Deployment

Private configuration was backed up. Episode learning, projection, reconciliation
and prompt consumption now cover only the verified new account's unique test
group. Existing deterministic extractive projection remains selected. Proactive
speech remains disabled; old groups' data were neither copied nor deleted.

Restarted qq-bot with a temporary runtime systemd override clearing ExecStartPost
to avoid its Docker restart hook. Removed that exact override after health
verification and reloaded systemd; the normal unit configuration is restored.
NapCat was not restarted. Health returned 200/ok, Hermes reported connected and
online with zero event errors, and AstrBot retained an established connection.

Reconciliation produced a healthy new-group store with one inbound turn in one
open episode and no projected items. Thus real-group retrieval has no validated
past-event material yet: normal subsequent conversation must produce dormant
episodes and valid projections. Do not claim successful real-group long-term
recall based on switch state or the invented smoke.

## Boundaries and rollback

EPISODIC_MEMORY_PROMPT_ENABLED=false disables prompt consumption. Restore the
private scope backup if needed; learned records are not automatically deleted.
Old-group memory stays isolated. Deployment still includes earlier unrelated
uncommitted transport/recovery work; this checkpoint commit deliberately stages
only the recall integration, its tests and documentation, not that WIP.

Known limitations: lexical request cues and existing lexical retrieval can miss
paraphrases; only validated dormant/closed episodes are returned. This phase adds
no raw-history search fallback, periodic idle finalizer, vector recall or new
model tool loop. Review this checkpoint before changing those variables or
starting the search/vision phases.

Implementation checkpoint: `5007f10` (scoped recall code, tests and contracts).
The immediate runtime rollback is the existing prompt switch; the code-level
rollback is reverting this implementation commit while preserving unrelated WIP.
Checkpoint awaits user review and natural-group recall evidence, not completion
of the broader memory/search/image program.
