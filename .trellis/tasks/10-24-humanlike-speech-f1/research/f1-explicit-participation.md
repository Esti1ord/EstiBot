# F1: standalone participation after an opportunity point

## Goal, authority and baseline

The user requested implementation of the repair plan added in 831bd73:
docs/research/2026-10-24-humanlike-speech-fix-plan.md. F1 restores an explicit
participation boundary between point acceptance and body generation. Baseline
code is 4e57870, with the incident rollback and report retained through 831bd73.
This phase changes only answer_agent.py behavior plus its protocol tests.

Hypothesis: requiring the model to explicitly choose participation can prevent
automatic progression from a plausible point to an unsolicited reply. Mechanical
verification establishes the required decision boundary, not semantic quality.
The incident cohort and its failure evidence must remain unchanged.

## Scope, variable and implementation

Only opportunity=True with an active SpeechIntent and no real-@ obligation
requires the new standalone decision. Existing default-off speech switches and
scope own runtime availability; no additional feature switch or probability
change is introduced. Both ordinary opportunities and name-reviewed candidates
use this boundary. Real @ bypasses the new participation round.

After understanding and an accepted positive point, the next request advertises
only choose_delivery and skip_reply. A sole nontruncated control call with no
body is required. Choose_delivery({}) uses the existing ordinary-send contract;
skip_reply({}) returns successful silence. This does not require invitation or
change addressed_to_me semantics. In particular, group-addressed opportunities
can choose speech without inventing bot addressing. Explicit addressed_to_me=true
still cannot contradict the model's understood addressee.

Rejected mixed body/tool requests do not execute retrieval or accept a partial
draft. One existing participation repair is allowed within shared round/token/
deadline budgets. The final request cannot bypass the decision; accepting a
decision in the already-used single wrap-up slot does not allocate another slot.
Empty-result repair also asks for the pending decision rather than plain body.

No-point proposals keep their existing immediate successful-silence behavior.
Revised understanding, revised points and successful new reads invalidate the
previous participation decision. The next positive point requires a fresh choice;
choosing silence after such revision is permitted even if an earlier draft had
selected speech. Existing delivery-target immutability otherwise remains intact.
Opportunity participation traces use action=speak/silence, not a fictitious
addressed_to_me value. No new passive content or private identifiers are logged.

## Compatibility and boundaries

- Reuses the existing choose_delivery/skip_reply schema and parser; overrides
  request-local tool descriptions only during the new pending decision stage.
- Disabled speech-intent and non-opportunity paths preserve legacy request
  construction, controls, response handling and observation fields.
- Real @ still must speak without a new decision round; no-point repairs and
  existing failure handling remain unchanged.
- No persona/model/memory/probability/rate-limit/schema/fixture-label changes.
- No F2 withdrawal state, F3 freshness check or F4 consistency pass is introduced.
  These remain independent later phases; F1 alone cannot solve the entire incident.

## Test-first evidence and validation

New tests in test_speech_intent_agent.py initially produced 9 failures and 33
passes against the baseline. They require a standalone decision, reject mixed
body/retrieval/truncated decisions, respect silence, enforce bounded exhaustion
and empty repair, and cover no-point and point-revision behavior.

Existing opportunity/name/probe model mocks were updated to submit the newly
required decision before body generation; assertions retain real entry/queue/
send, lottery, scope, source-revocation and probe-on/off guarantees. No frozen
research inventory or user-reviewed corpus was changed.

Focused integration: 103 passed in 10.04 seconds. Further read-invalidation and
truncated-budget tests brought the answer-loop module to 44 passed in 0.29 seconds.
An offline comparison loaded the saved pre-F1 answer_agent module and compared
serialized model requests, tool schemas, observation events and Answer results
under a fixed clock for four unaffected cases: disabled real @, disabled legacy
candidate, intent-enabled real @ and intent-enabled non-opportunity candidate.
All four serialized results were byte-identical. Providers and tool IO were mocked.

Python compilation and git diff --check pass. Full regression runs through
scripts/verify-tests.py into /tmp/qq-hermes-speech-f1-full/, retaining invocation,
source fingerprints, JUnit, actual exit code and exact frozen-failure accounting.
Full regression completed in 631.341 seconds: 5653 passed, 18 failed, 1 skipped,
0 errors. All 18 failures exactly match the frozen research inventory; there
are no unexpected failures. The actual pytest exit code remains 1, and all
5672 reported tests are accounted for. All 581 source fingerprints still match
the run manifest. The runner used synthetic group IDs and mocked providers.
These mechanical results do not establish live human acceptance or quantify
the reduction in inappropriate participation.

Reproduce with:

```bash
./venv/bin/python scripts/verify-tests.py --output-dir /tmp/qq-hermes-speech-f1-full
./venv/bin/python -m py_compile bridge.py qq_hermes_bridge/*.py qq_hermes_bridge/search/*.py qq_hermes_bridge/search/providers/*.py
git diff --check
```

## Privacy, rollback and next checkpoint

Only invented test data is used. No incident replay, provider call, group message,
live switch change or service restart is part of F1. The experiment stays off;
the incident directory and old criteria remain untouched. Revert this phase's
owning commit to restore 831bd73 behavior, or retain the disabled speech switches.

F1 is a separate implementation/checkpoint for review under AGENTS.md. F2-F4
remain outstanding. F5 additionally requires the user's confirmation of the
documented duration assumptions and a new review cohort; F1 completion does not
authorize an automatic restart of the failed trial or imply P6 completion.

The implementation and this record are committed together under
`fix(speech): require standalone participation after opportunity intent`.
The exact pre-phase rollback anchor is 831bd73d2616a36a483757621bff9975840186d9;
revert only the F1 commit, preserving unrelated workspace changes.
