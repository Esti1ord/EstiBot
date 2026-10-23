# Humanlike speech P0: fixtures and human review

## Goal and authority

Implement P0 of commit `30772bd9d433df306dce5523313c8b6b0a09fe24` as requested by the user.
This prepares the human evaluation baseline for content-first speech. It does not
establish an improvement in live behavior. Requirements are already specified in
`docs/research/2026-10-23-humanlike-speech-implementation-plan.md` section 3 and
`docs/research/2026-10-23-humanlike-speech-mechanism-design.md` section 6.

## Requirements

- Provide `tests/fixtures/group_speech_intent.json` using the existing
  `{version, provenance, annotation, cases}` envelope.
- Write 32 wholly fictional cases covering all 12 prescribed families, 2–3 per
  family; use no production conversations, IDs, images or URLs.
- Preserve the prescribed case fields and document an explicit annotation schema.
- Leave every semantic gold field for human annotation. Use JSON null for pending
  scalar labels and empty arrays for pending point examples; neither is a gold label.
- Separate `has_point` from `action` and from human ratings. No automatic semantic
  scoring, keyword classification, or claims of naturalness.
- Write structural tests first; run required compilation, full pytest and diff checks.
- Produce a standalone research record, with validation, rollback and review gate.

## Acceptance criteria

- [x] Fixture and annotation schema delivered; 32 cases / 12 families / 2–3 each.
- [x] Structural tests pass and human annotations can be added without changing tests.
- [x] Full validation reports exact failures, preserving frozen research evidence.
- [x] P0 changes separately committed, excluding pre-existing working-tree edits.
- [x] User reviewed and accepted the supplied cases and labels on 2026-10-24; no claim of group-wide consensus.

## Scope boundary and next gate

Only P0. No runtime, configuration, provider, prompt or delivery changes, deployment
or service restart. P1 starts after human review per the design's explicit phase
checkpoint. P0 software delivery and P0 human acceptance are separate statuses.

## Technical notes

Follow the existing understanding fixture envelope and invented source conventions.
The fixture schema is documented alongside the JSON and asserted by pytest using
standard-library types; no new dependency or runtime fixture loader is needed.
Review instructions must distinguish unannotated null from explicit unknown/none
and from has_point=false. Existing pending user edits are outside this commit.


## User amendment (2026-10-24)

The user supplied replacement de-identified real cases and populated labels,
confirmed review and acceptance, and explicitly authorized deriving has_point
from whether point_ok is nonempty. This supersedes the initial fictional-only
corpus requirement for this supplied dataset. The initial requirements above
record the original P0 scope. No broader archive extraction or external replay
is authorized or performed. Preserve supplied semantic content and action labels;
repair JSON punctuation and formatting. Human-flavor scores remain pending.
