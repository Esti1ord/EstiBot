# Conversation loop C1: classified rejection feedback

## Goal, authorization and baseline

The user asked to continue from C. This phase directly studies reliable plan
submission so the selected social action can reach expression. C implementation
`91137a3` and checkpoint `616d297` are the baseline. C's 18/20 speech completion,
two protocol failures and semantic negatives stay frozen. The earlier B/A1 and
human-review limitations remain. This phase is offline; no service deployment.

Hypothesis: identifying the kind of rejected plan will help the same model repair
it within the existing single repair allowance. The sole variable is generic
versus static classified rejection feedback. It does not change action selection,
typed addressee, content, source refs, model, language rules or accepted syntax.

## Implementation and boundaries

The original answer loop calls `Controller.repair_note(error)` after a rejected
control submission. B and original C return the identical generic message. An
explicit offline subclass adds one static note for JSON syntax, duplicate keys,
standalone-call violations, modified fixed content, inconsistent recipients or
invalid action labels. Unknown errors retain the original message. Raw exception
text, JSON input, identifiers and arbitrary diagnostic strings are never rendered.

No automatic JSON correction, partial-call acceptance, extra retry/model call,
auxiliary model, quote/mention inference, new facts or new role/style policy is
introduced. Original source checks, group-local targets, opt-out owner, deadline,
round/token/context fuses and the one repair allowance remain. Runtime does not
instantiate the treatment. Default B/C study and runtime inputs are unchanged.

The existing comparison runner gains `--study repair`; no second answer loop or
copy of the evaluator is created. It retains the prior umask restoration fix.

## Frozen pre-request design

`tests/fixtures/conversation_plan_repair_development.json` contains 36 new invented
cases, disjoint from the C development material:

- Natural cohort: 20 host-fixed speech cases plus four zero-call silence controls,
  covering quotations, identity, group address, factual questions, ambiguity,
  correction, emotion, stance, closure, banter, names and forwarded text.
- Recovery cohort: 12 separately authored speech cases, two for each of six
  explicitly injected first-turn protocol errors. The invalid turn is identical
  in both arms; it passes through the unchanged parser and answer-loop rejection.

Injected turns are synthetic, not provider failures. They consume one loop round
and one declared synthetic output-budget token but no provider request. Report
natural completion, injected recovery, silent controls and actual provider cost
separately. Neither source label nor action choice is a human correctness label.
Both arms have identical role, material, fixed content, delivery options and
schema. Only rejection feedback differs, and only after a real validator rejects.

Use the same configured official primary, reasoning off, 768 output tokens and
20 seconds per request, two concurrent pairs, alternating arm order, no retries
or fallback. Original loop limits stay 8 rounds, 150 seconds, 24576 output-budget
tokens and 100000 context characters. No real group history, reads, search, images
or QQ sends. Freeze conditions, fixtures and code before the single provider run;
retain every failure. Do not rerun or tune these samples to obtain a pass.

Predeclared exploratory advancement criterion: no reduction in natural speech
completion, at least two additional recovered injected cases, and no bypass of
strict validation or budgets. This is not a rollout gate or statistical proof;
human semantic/naturalness evaluation and fresh confirmation remain required.
If both arms already recover every injected case, the experiment demonstrates no
incremental benefit and must be reported as such, without changing the criterion.

## Validation and results

Focused verification passed **207 tests** across C1/C/B, runtime/view, answer and
delivery before adding the final profile-preflight regression. The final C1 and
runner selection passed **25 tests**. One test initially assumed an exhausted
repaired turn rewrites the last error category; B actually retains the last
rejection reason. It now asserts the meaningful contract: accepted replacement
plan, no body and no extra model round. No protocol behavior changed for the test.
Compilation and scoped diff checks pass. The final full suite at
`/tmp/qq-hermes-controller-c1-verified` completed with **5908 passed / exact 18
frozen research failures / 1 skipped / 0 errors / 0 unexpected failures**, 5927
accounted tests and 656.484 seconds for the verification invocation. Actual pytest
exit **1** is retained; the suite is not all-green. All 598 source/test fingerprints
and the frozen failure inventory stayed unchanged. An independent export of only
the staged tree at `/tmp/qq-hermes-c1-staged-noy49grd` passed **208 tests** over the
complete focused selection, excluding unrelated working-tree changes.

```sh
./venv/bin/python scripts/evaluate-conversation-social.py --study repair --output-dir /tmp/qq-hermes-c1-preflight
./venv/bin/python -m pytest -q tests/test_conversation_plan_repair.py tests/test_conversation_social_plan.py tests/test_conversation_social_study_runner.py tests/test_conversation_controller.py tests/test_conversation_controller_runtime.py tests/test_conversation_view_runtime.py tests/test_answer_agent.py tests/test_reply_actions.py
./venv/bin/python -m pytest -q tests/test_conversation_plan_repair.py tests/test_conversation_social_study_runner.py
./venv/bin/python scripts/verify-tests.py --output-dir /tmp/qq-hermes-controller-c1-verified
./venv/bin/python scripts/evaluate-conversation-social.py --study repair --output-dir reports/conversation-c1-development --live
```

### Single model comparison

The existing official primary was `deepseek-flash`. The one run completed all 36
pairs, used **125 actual provider requests**, no truncation and no transport
retry/fallback. Each arm also consumed 12 explicitly synthetic rejected turns;
these are not provider requests or observed natural failures.

| Measure | C generic feedback | C1 classified feedback |
| --- | ---: | ---: |
| Natural completed speech | 15/20 | 19/20 |
| Natural shared repairs consumed | 5 | 2 |
| Natural provider requests | 40 | 41 |
| Natural provider output tokens | 3672 | 3344 |
| Natural mean seconds per assigned speech | 2.584 | 2.503 |
| Zero-call host silence controls | 4 | 4 |
| Injected recovered speech | 8/12 | 12/12 |
| Injected provider requests | 20 | 24 |
| Injected provider output tokens | 1264 | 1249 |
| Injected mean seconds per assigned speech | 1.904 | 2.277 |

Injected recovery by category (two cases each):

| Category | C | C1 |
| --- | ---: | ---: |
| Invalid JSON | 1/2 | 2/2 |
| Duplicate key | 2/2 | 2/2 |
| Mixed body/plan | 2/2 | 2/2 |
| Changed fixed refs | 1/2 | 2/2 |
| Conflicting addressee | 0/2 | 2/2 |
| Invalid action | 2/2 | 2/2 |

The exploratory criterion is met: no natural completion regression, four extra
injected recoveries, with strict parsing and the original repair allowance. This
is a small development result, not statistical proof or rollout acceptance.
Synthetic recovery provides the cleaner comparison because both arms receive the
identical invalid first turn. Natural first attempts were not identical: generic
C incurred five initial errors, C1 two, before differing feedback could act. Thus
the whole 15-to-19 difference cannot be attributed to the feedback treatment.
In natural C1 traffic, one mixed body/plan recovered and one malformed JSON case
failed again after feedback. That remaining failure is preserved, not tuned away.

More actual requests in the injected treatment reflect four additional final
bodies rather than a larger retry allowance. Reported provider tokens exclude the
12 synthetic budget tokens in each arm; the original loop token field includes
them. Latency figures are descriptive only, not a controlled timing benchmark.

Assistant inspection, **not human evaluation**, flagged continuing semantic risks:
a candidate selected the initiator while its body addressed another member and
rendered a textual mention placeholder; another addressed the initiator while
claiming to relay information to the group. Other responses still added advice or
stronger interpretations. C1 did not modify those choices, and completing a plan
is not evidence that its recipient, social action or final words are appropriate.
Human review remains **0/32 speech pairs**, with four unscored host silence controls.

Artifacts are retained in ignored `reports/conversation-c1-development/`: frozen
inputs/conditions/source snapshots, raw invented responses, cohort-separated
summary, protocol audit, blank blind review and separate mapping. The original C
artifacts and negative evidence were not rewritten. No provider run was repeated.

## Privacy, rollback and next gate

Only invented material is sent to the configured provider. No persistent memory,
private/proactive admission, credentials output, group merging, history transfer,
source-attribution repair or ordinary/test-group deployment is introduced. Existing
SSRF, permissions, deletion and spending owners are unchanged. Contentful invented
artifacts remain ignored local reports; this document records aggregate evidence.

Implementation and rollback commit: `1cae33a5bf219778f6d25a303bf51faeb2e84535`. Reverting
it restores the generic feedback seam's previous owner; runtime defaults already
remain on the original generic feedback. Preserve unrelated working-tree edits.

Stop at this independent checkpoint. Do not reinterpret protocol recovery as a
solution to unsupported assertions, unwanted advice or recipient suitability; C's
human review and semantic behavior still need independent work before D or rollout.


## Checkpoint decision

Keep C1 as an offline candidate: its exploratory recovery criterion passed, but
one natural JSON failure remains and no human semantic/naturalness gate has been
completed. The next independent behavior question is consistency between selected
addressee, social action and final wording, not another retry or parser relaxation.
No source-attribution, persona/style, participation or deployment change is bundled
here. The ordinary service stayed active with its original process start time.
