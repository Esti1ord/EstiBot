# Paper Innovation Memo Record — 2026-07-19

## Objective

Create a standalone, paper-oriented record of the current A5 social-role
participation research without upgrading the strength of its evidence. The
deliverable is `docs/paper-innovation-social-role-participation.md`.

## Sources used

- Committed A5 implementation and study code.
- Backend participation evaluation and privacy specifications.
- The archived Phase-06 independent social-role challenge record.
- The audited Chinese main-delta report.
- The canonical participation codegraph and documentation index.
- A local gitignored long-form participation protocol was consulted for future
  study design. It was not edited, staged, committed, or made a required tracked
  dependency of the memo.

## Framing decision

The memo defines the candidate innovation as a combination, not a claim that any
single feature is independently novel:

1. selective speak/silence control for multiparty chat;
2. an immediate conversational social-role intermediate variable;
3. explicit agent self-occupancy and recent-rejection state;
4. risk-asymmetric utility plus hard abstention gates;
5. separation of participation, social action, and language realization;
6. cumulative A0-A5 ablation with fixed-threshold paired evaluation;
7. group/session clustered statistics and privacy-minimized state.

The memo repeatedly states that a systematic literature review is required
before using first, novel, or state-of-the-art language.

## Content added

The user-facing memo contains 27 sections covering:

- motivation and one-sentence innovation framing;
- method components and system topology;
- A0-A5 ablation structure;
- exact current role resolver and A5 utility/hard-gate behavior;
- conceptual comparison baselines;
- interpretability, ablation, abstention, decoupling, privacy, fail-closed, and
  rollback characteristics;
- fixed-threshold study design, held-out metrics, clustered intervals, and the
  correct narrow interpretation;
- a five-level evidence/claim ladder;
- research questions and preregistration hypotheses;
- future baseline, ablation, split, metric, and statistical plans;
- failure taxonomy, ethics, runtime boundary, contribution wording, title and
  abstract seeds, figures/tables, artifact plan, validity threats, literature
  review checklist, future phases, forbidden claims, and material index.

`docs/README.md` now links the memo from the participation-research section and
corrects the feature-snapshot description from A0-A4 to A0-A5.

## Metric verification

The fixed-threshold role study was rerun from the current working tree with the
tracked schema-v2 fixture and assignment manifest.

Verified held-out values:

- A4 precision/recall/F0.5/coverage/high-risk false speak:
  `0.8333 / 1.0 / 0.862 / 0.4 / 0.1667`;
- A5 precision/recall/F0.5/coverage/high-risk false speak:
  `1.0 / 1.0 / 1.0 / 0.3333 / 0.0`;
- paired precision/recall/coverage/high-risk deltas:
  `+0.1667 / 0.0 / -0.0667 / -0.1667`;
- group-cluster precision interval: `[0.0, 0.3333]`;
- session-cluster precision interval: `[0.0, 0.4]`;
- group/session high-risk intervals: `[-0.5, 0.0]`;
- external calls: zero;
- probability calibration available: false;
- held-out gate: passed.

The memo states that the improvement is driven by one corrected held-out error,
the intervals include zero, and the result is not human, production, causal,
cross-group, or statistically significant evidence.

## Validation

- Trellis context validation: passed with five implementation and four check
  entries.
- Documentation consistency tests: `6 passed`.
- Focused participation module/study/evaluator tests: `68 passed in 21.37s`.
- Fixed-threshold role-study CLI: passed with 30 cases and zero external calls.
- Markdown local-link scan: passed.
- `git diff --check`: passed.
- Privacy scan for URLs, local absolute paths, known identifiers, provider-key
  names, and credential terms: no findings in the user-facing memo.
- Overclaim scan confirmed that strong claims occur only as prohibited language,
  future conditional claims, or explicit negations.
- User-facing memo size before commit: 1,017 lines; SHA-256
  `a44f43135fdaebf3304c4594ab0c7c15e8e1ccff63fcd1e5f98ad207dafc3450`.
- No runtime, configuration, service, model, search, OCR, OneBot, QQ, or database
  action was performed.
- The three gitignored research drafts remain ignored and unmodified.
- An unrelated untracked `report.txt` was left untouched and excluded from all
  staging plans.

## Rollback

Revert the documentation commit to remove the memo and restore the previous docs
index. No runtime restart or data migration is required.
