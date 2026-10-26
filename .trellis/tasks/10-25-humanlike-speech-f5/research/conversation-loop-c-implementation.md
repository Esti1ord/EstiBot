# Conversation loop C: offline social action and addressee

## Authorization, goal and frozen baseline

The user approved advancing after the B checkpoint, with C limited to offline
implementation and controlled comparison. This phase directly studies whether
fixed speech can have a more appropriate social action and recipient. It does
not study participation quality, a new role, style policy or source retrieval.

Baseline: B implementation `b6c5d809c8661f12f2f76279ec6e782c13800a3a`, documented
checkpoint `3d6e3c0`. A1 and B are not semantically accepted. B's image-inspection,
invented image-detail, archive-absence and same-name uncertainty negatives remain
unchanged; its 24 development pairs still lack human acceptance. C cannot repair
or override that evidence. No ordinary/test-group deployment is performed here.

## Hypothesis and single variable

Adding a main social action and explicit typed addressee to B's existing plan may
improve interaction appropriateness and recipient consistency, without changing
its factual conditions, participation decision, role, tools, model or language
rules. This is one joint planning-contract variable; the design cannot separate
the contribution of action labels from typed addressee structure.

C chooses one of ten actions from the design document and either a registered
person or the group. B already could select an addressee through delivery; C makes
it explicit in the plan and rejects contradictory top-level choices. No auxiliary
model, social-role classifier, auxiliary action, content-point expansion or
style-intent field is added. The existing answer loop remains the sole model loop.

## Implementation and ownership

- `conversation_social_plan.py`: subclass B for schema, atomic plan validation,
  feedback and invalidation. Original delivery parsing owns people, quote, mention
  and opt-out validation. Choosing a recipient never implicitly quotes or mentions.
- `Controller.fixed_decision`: default `None`; only the offline harness sets it.
  Speak is fixed without forging platform-at metadata or an invitation judgment.
  Silence is a zero-call host control after availability checks, forbidden for
  real at. Opportunity/name gates cannot be combined with the study seam.
- `conversation_social_study.py`: both arms freeze point, focus refs and unresolved
  fields; no real read tools, arrivals, send hooks or runtime imports.
- `scripts/evaluate-conversation-social.py`: reproducible invented-only comparison,
  frozen source/input snapshots, append-only results and blank blind review output.

A source/permission change still cancels the loop. B's shared repair allowance,
plan-before-body boundary, read invalidation, deadline and token/context budgets
remain. Invalid C fields commit neither base nor social state. Plan-level equality
cannot guarantee body-level factual preservation; human evaluation must check it.

## Pre-request freeze and conditions

Fixture: `tests/fixtures/conversation_social_development.json`, 24 newly invented
cases across 12 families, distinct from earlier A1/B material and frozen labels.
Twenty are assigned speak; four are assigned silence controls. Assignments are
experimental conditions, not human-correct participation labels. The cases cover
context-dependent emotional reactions, questions, banter, acknowledgement, factual
correction, stance, clarification, closure, quoted-recipient distinction, stable
identity, names and textual/forwarded at signals. No real group history is used.

Both arms receive exactly the same rendered A1 sources, platform metadata,
content fields, persona and delivery permissions. Only C receives social-plan
schema/policy. Fixed content describes facts and uncertainty rather than prescribing
an action. Source/input/conditions snapshots are written before the first request.

Controlled provider run: configured official primary only; same model/endpoint/
credentials for both arms, reasoning off, concurrency 2, alternating arm order,
20 seconds/request, 768 output tokens/request, no retries. Each arm retains B's
150-second/8-round/24576-token/100000-character loop fuses. Silent controls make no
requests. No fallback-route migration, real history, web/image tools or QQ sends.
The same existing minimal output guard applies to both arms, without a new style
scorer. Failures are retained; do not tune and rerun these cases as confirmation.

## Validation and results

Initial focused verification: **186 passed**, covering C, B, runtime/view, answer
and delivery. After the runner-isolation fix below, an exported staged tree passed
**189 tests** over those same suites, excluding unrelated working-tree changes. The dry-run prepared all 24 cases without reading credentials or
calling a model. Initial test-author fixture assumptions and a typed-message JSON
export bug were corrected before freezing requests; neither preflight called a
provider. No source/test changes were made during either full-suite invocation.

Commands:

```sh
./venv/bin/python scripts/evaluate-conversation-social.py --output-dir /tmp/qq-hermes-c-fixture-preflight-2
./venv/bin/python -m pytest -q tests/test_conversation_social_plan.py tests/test_conversation_social_study_runner.py tests/test_conversation_controller.py tests/test_conversation_controller_runtime.py tests/test_conversation_view_runtime.py tests/test_answer_agent.py tests/test_reply_actions.py
./venv/bin/python scripts/verify-tests.py --output-dir /tmp/qq-hermes-controller-c-verified
./venv/bin/python scripts/verify-tests.py --output-dir /tmp/qq-hermes-controller-c-final
./venv/bin/python scripts/evaluate-conversation-social.py --output-dir reports/conversation-c-development --live
```

The initial full suite retained **5857 passed, 47 failed, 1 skipped, 0 errors**
in 671.88 seconds, exit 1. Its 47 failures comprised the exact 18 frozen research
failures plus 29 new failures caused by the new runner leaving the process umask
at 077 after a test invoked it. Storage and publication tests consequently made
different file modes. A minimal ordered reproduction (runner dry-run followed by
one storage and two publication cases) reproduced all three downstream failures.

The runner now restores the previous umask in `finally`, including exception and
cancellation paths, while keeping its own artifacts private. A focused run of
runner/isolation and affected storage/publication cases passed **42 tests**. The
independent staged export then passed the **189-test** compatibility selection.
No frozen tests, gates, hashes or failure inventory were altered. The original
full-suite failure evidence remains intact. This runner-only fix did not change
social planning, model inputs, protocol repair limits or the completed provider
comparison; the frozen original provider runner is retained with its artifacts.

Final corrected full suite: **5889 passed / exact 18 frozen research failures /
1 skipped / 0 errors / 0 unexpected failures**, 5908 accounted tests, 671.455
seconds. Actual pytest exit **1** is retained; this is not an all-green suite.
All 596 source/test fingerprints and the frozen failure inventory stayed unchanged
during the invocation. Evidence is in `/tmp/qq-hermes-controller-c-final/`;
`result.json` classifies only that invocation. Compilation and scoped diff checks
pass. The final staged export was `/tmp/qq-hermes-c-final-staged-qdl96mjb`.

Runtime remained active with its original process start time. Neither C nor the
host-fixed study seam is instantiated by runtime. No service restart, configuration
change, enrollment change or deployment was performed.

### Single model development comparison

The existing configured official primary was `deepseek-flash`. All 48 arms
completed execution, with 80 actual provider requests total and no truncation.
Source/fixture hashes and prepared inputs were frozen in the local artifact
before requests. There was no transport retry, fallback or second provider run.

| Mechanical measure | B control | C candidate |
| --- | ---: | ---: |
| Completed fixed-speech cases | 20/20 | 18/20 |
| Failed fixed-speech cases | 0 | 2 |
| Zero-call host silence controls | 4 | 4 |
| Model requests | 40 | 40 |
| Output tokens | 2755 | 3399 |
| Shared protocol repairs used | 0 | 2 |
| Mean rounds per assigned speech | 2.000 | 2.000 |
| Mean elapsed seconds per assigned speech | 2.700 | 2.774 |
| Truncated requests | 0 | 0 |

The equal request count does not show equal efficiency: each failed candidate
used two plan attempts and produced no final body. C used about 23.4% more output
tokens. This small, interleaved development run is not a latency benchmark.

Both C failures remain frozen:

- One quoted-recipient example emitted an extra JSON closing brace in its first
  plan and repeated it after the sole repair. Neither malformed plan was accepted.
- One same-name example first mixed a meta explanation with its plan, violating
  B's standalone-plan boundary. Its repair changed the fixed focus refs, so it
  was rejected. Neither failure is a legitimate silence decision.

Assistant inspection, **not human scores**, also flagged a C assertion that the
budget certainly could not buy new equipment despite absent price evidence, and
an unsupported diagnosis/advice added after a resolved device issue. The B
same-name reply answered the initiator instead of carrying out the requested
confirmation with the other member. Action labels alone did not establish
naturalness, preserve all factual boundaries or ensure correct recipients.
No model/protocol adjustments or repeat provider runs were made to turn these
negatives into passes; the separate runner umask fix only isolates process state.

Artifacts: ignored `reports/conversation-c-development/` contains source/input/
conditions snapshots, exact responses, summary, a content-limited protocol audit,
blank human review, separate blind map and review instructions. The failed first
dry-run remains at `/tmp/qq-hermes-c-fixture-preflight`; the corrected zero-request
preflight is `/tmp/qq-hermes-c-fixture-preflight-2`.

## Human review and next gate

Blind review scores action appropriateness, recipient correctness, preservation
of fixed content and naturalness. The model's selected action is hidden, and the
reviewer records the action visible in the final text. Human fields remain null.
Report host silence separately from model outputs and retain both-arm failures.

Development observations are not confirmation. A fresh preregistered semantic
challenge and human evaluation remain required before any visible C rollout.
Review the C checkpoint before another variable; do not automatically enter D,
repair attribution under C, enable F5, or modify production behavior.

## Privacy, rollback and limits

Only invented fixtures go to the configured provider. No new persistent memory,
relationship inference, external search inputs, private-message admission or
proactive speech is introduced. Existing group isolation, deletion, credentials,
SSRF and cost/time owners remain unchanged. Local invented raw responses and
prompts are ignored artifacts; this committed report contains aggregate evidence
and fixture paths only.

Implementation and rollback commit: `91137a39fee942aa2c1c14243c4084f977aa10d4`.
Revert that commit to remove this offline phase. Default runtime does not use C or the fixed-decision seam, so no service
restart or configuration rollback is needed. Preserve unrelated working-tree
changes and all prior negative research evidence.


## Checkpoint decision

C is implemented and mechanically verified, but **not accepted for visible
traffic**: speech completion regressed from 20/20 to 18/20 in the development
comparison, assistant inspection found semantic risks, and human reviews remain
0/20 speech pairs (plus four unscored host controls). Stop here for review. The
next work must address protocol reliability and semantic behavior as separately
controlled variables, with fresh confirmation material; D/style work and a C
rollout are not unlocked by this checkpoint.
