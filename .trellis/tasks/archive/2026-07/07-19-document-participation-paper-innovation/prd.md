# Document Participation Innovation for a Future Paper

## Goal

Create a standalone, paper-oriented research memo that captures the current A5
social-role participation work as a candidate innovation, including its method,
distinctive properties, current evidence, defensible claims, limitations, and
the experiments still required before publication.

## Deliverable

- User-facing Chinese document:
  `docs/paper-innovation-social-role-participation.md`.
- Task-local implementation/research record describing sources, decisions,
  validation, and rollback.
- Add the paper memo to the participation-research section of `docs/README.md`.

## Required content

- Problem definition and research motivation.
- Precise candidate innovation and system topology.
- A0-A5 variable/ablation structure and role/rejection features.
- Risk asymmetry, abstention, hard/soft gate behavior, and separation from text
  generation.
- Comparison with simple heuristics, end-to-end LLM judges, and generic
  classifiers without claiming an unverified literature novelty result.
- Current fixed-threshold paired results and clustered interval limitations.
- Reproducibility, privacy, ethics, runtime/deployment boundary, and rollback.
- Claim ladder: what can be stated now and what requires larger synthetic,
  human-annotated, shadow, or online evidence.
- Paper-ready research questions, hypotheses, experiment matrix, metrics,
  statistical plan, figures/tables, contribution wording, title/abstract seeds,
  and future work.

## Acceptance criteria

- [x] The memo is detailed enough to seed a paper introduction, method,
  experiment, limitations, and artifact sections.
- [x] Every current metric and implementation claim is traceable to committed
  code or archived aggregate evidence.
- [x] Synthetic evidence is never described as human, production, causal, or
  statistically significant evidence.
- [x] The memo explicitly requires a future systematic literature review before
  any first/novel/state-of-the-art claim.
- [x] Documentation links, privacy scans, tests, and diff checks pass.
- [x] The memo and Trellis record are committed and archived.

## Out of scope

- New runtime behavior, model training, live capture, service restart, or online
  experiment.
- Editing or committing the three gitignored research drafts.
- Conducting the future systematic literature review in this task.
