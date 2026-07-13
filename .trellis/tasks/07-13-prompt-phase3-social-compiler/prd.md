# Phase 3: Compact Social Prompt Compiler

## Objective

Replace the rule-heavy production prompt with a compact branch-specific social
compiler built on the Phase 1 envelope and Phase 2 `ReplyBrief`, while preserving
factuality, search, privacy, persona, direct/proactive, and rollback contracts.

## Requirements

1. Add a `social_v2` compiler/renderer that produces:
   - one concise stable Esti identity plus hard-invariant system policy;
   - one short positive instruction derived from the typed `ReplyBrief`;
   - only the bounded current/quoted/recent context needed for the turn;
   - bounded media/search evidence only when applicable;
   - a compact style card placeholder for Phase 4+;
   - one minimal sendable-output contract.
2. Add a tracked base persona so stable identity does not depend on a one-line
   runtime fallback or private group files. Per-group persona remains trusted
   administrator preference below current task/facts.
3. Remove duplicated negative guidance across global rules, response strategy,
   persona instruction, natural-search rules, and good/bad examples in social_v2.
4. Move mechanical constraints out of model prose where deterministic code owns
   them: final length cap, CQ cleanup, artifact stripping, trace limits, ordinary
   formatting, and repetition checks.
5. Render only turn-relevant factual/search policy:
   - no-search casual turns contain no search failure, source-list, metric, or
     evidence-report policy;
   - searched turns include the bounded evidence contract needed for that result;
   - uncertain/insufficient turns include one natural uncertainty instruction;
   - high-risk metric gates appear only for matching fact modes/turns.
6. Default to zero good/bad examples. A matched approved example mechanism may be
   typed but remains empty/off unless a test proves it is needed; no raw learned
   messages are allowed.
7. Direct and proactive use one stable identity, brief renderer, style-card
   contract, trust boundary, and branch selector. Proactive keeps exactly one
   trusted `<SILENT>` and all existing pre-model silence behavior.
8. `PROMPT_RENDERER=social_v2` becomes the production default only after all
   gates pass. `legacy` and Phase 1 `envelope` remain explicit rollback/comparison
   paths for the rollout window.
9. Prompt/admin/runtime diagnostics remain metadata-only and distinguish compiler
   version/profile without prompt content.
10. Do not implement learned style storage or user/session profiles (Phase 4+).

## Quantitative gates

- Representative no-search casual direct prompts are at most 70% of legacy
  character count without losing current message, quote, recent focus, identity,
  brief, persona, and output semantics.
- Search-backed/high-risk prompts are smaller than legacy while preserving every
  applicable evidence/factuality requirement.
- Duplicate-policy detector finds no repeated social/search/output rules inside
  social_v2.
- No-search casual prompts exclude report/source/search-failure/metric-policy
  branches and built-in good/bad examples.
- Naturalness baseline ordering stays valid with good=1.0; prompt structural tests
  demonstrate lower AI/report scaffolding exposure.
- All prompt/model/runtime/direct/proactive/search tests, strict search evaluator,
  and full suite pass.

## Required tests

- Exact system/user shape and precedence for direct/proactive branch families.
- Casual question, banter, comfort, clarification, technical answer, searched
  answer, insufficient evidence, high-risk metric, proactive speech/silence.
- Prompt-size comparison, duplicate-policy scan, excluded-branch assertions, and
  no source/priority/instruction scaffolding.
- Hard invariants, persona/current-task precedence, all untrusted injection cases,
  total/section budgets, truncation, structured fallback, and rollback renderers.
- Output cleanup/caps remain deterministic and absent from social prose.
- Admin composition metadata and `.env.example` document compiler selection.

## Rollback

`PROMPT_RENDERER=legacy` restores the pre-envelope prompt; `envelope` restores the
Phase 1 compatibility envelope. No data migration is involved.

