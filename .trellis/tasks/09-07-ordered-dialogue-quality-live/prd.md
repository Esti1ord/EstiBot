# Ordered live dialogue quality improvements

## Goal and authorization

Continue the user-approved roadmap after identity deployment: current turn and
thread focus, evidence-calibrated responses, participation value, then language
realization. On September 7 the user authorized direct rollout, live evaluation
and continued implementation without pausing for approval at each checkpoint.
Preserve health checks, independent switches, commits and honest limitations.
This immediate dialogue priority supersedes the historical OCR priority; do not
change any frozen OCR/planner experiment or retroactively rewrite its results.

## Requirements

- Reuse the immutable ConversationFrame and existing prompt compilers rather
  than activate the frozen reference planner or rebuild memory/storage.
- Give direct and proactive generation an explicit current-turn anchor; separate
  exact quotations, possibly related author turns and ambient parallel chat.
- Preserve uncertainty: adjacency or same author does not prove a shared thread.
- Separate human assertions, bot history, weak recognition, guesses and evidence;
  corrections must follow evidence rather than automatic agreement.
- Reduce repeated/empty proactive contributions before polishing expression.
- Keep direct questions answerable, preserve important safety/factual content,
  and do not impose short replies when the current request needs detail.
- One independently recorded variable per phase, deployed in order. No new
  model/provider calls, private content in tracked artifacts, sealed fixtures,
  artificial QQ messages, model changes or unrelated infrastructure work.
- Preserve unrelated dirty work and never access report.txt.

## Acceptance and live evaluation

- [x] Phase 01 current-turn focus is connected to both routes and all compilers.
- [x] Phase 02 evidence discipline is connected with independent rollback.
- [x] Phase 03 low-value participation repair uses an existing decision owner.
- [x] Phase 04 realization instruction preserves explicit detail and fact boundaries.
- [x] Each deployed phase has syntax/config/health verification and a commit.
- [x] Natural-flow observations and unproven outcomes are explicitly separated.

The user waived a separate offline test phase. Add maintainable invented
regressions where code changes, but do not report unexecuted tests as passing.
Deployment/config checks are not proof of naturalness or error reduction.

## Approach and alternatives

Chosen: a pure bounded generation guidance projection from the existing frame,
optional compiler arguments and current deployment allowlists. Existing frozen
planner activation would conflate experiments; keyword-only topic clustering
would manufacture thread certainty. Keep relationship labels conservative and
use the model's existing generation to interpret the current requested answer.

Future work may retain explicit reply edges in storage, but this phase does not
change persistence. Adjacent routes must agree; missing/mismatched frames fail
back to the original prompt, and pending bot turns never become answers.

## Research references

Independent records under research/ freeze each phase before implementation.
Baseline HEAD: c263a36. Prior identity task remains open for natural observation.

## Deployment checkpoint

Four bounded implementation slices are live. Focus: 156796f; evidence: a69c505;
contribution floor: 787c929; empty-history repair: aea006a (spec b0d0b1f).
Final realization commit is recorded in the deployment checkpoint document.
The task stays in progress for real conversation review, not further speculative
variables. The broader dialogue-quality objective is not declared complete.
