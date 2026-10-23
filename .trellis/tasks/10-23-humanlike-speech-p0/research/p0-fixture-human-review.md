# P0: speech-intent fixture and human annotation handoff

## Final checkpoint (2026-10-24)

P0 delivered and user review confirmed. The user approved replacing the initial
fictional corpus with their supplied de-identified real cases and accepted the
labels. Only has_point consistency and JSON syntax/format were repaired; semantic
text and action choices were retained. This amendment supersedes the pending
review/source restrictions described in the historical sections below for this
specific supplied corpus. No group-wide endorsement or factual correctness claim
is inferred. P1 is a separate next stage; no runtime behavior has changed.

## Initial goal, hypothesis and scope

Prepare the human evaluation baseline for content-first speech from the approved
`30772bd9d433df306dce5523313c8b6b0a09fe24` plan. The hypothesis to test in later
phases is that choosing a point before delivery improves participation and
naturalness. P0 does not test that hypothesis or claim a behavior improvement.

This stage prepares anonymized real-record inputs (owner-directed switch 2026-10-24) and pending human labels only. Human review
is required by design section 6 before starting P1. Software delivery is distinct
from passing this review gate.

## Baseline and experimental conditions

- Starting HEAD: `30772bd9d433df306dce5523313c8b6b0a09fe24`; the design's historical
  reference is `109c780`. Existing working-tree edits are preserved and excluded.
- Shape reference: `tests/fixtures/group_turn_understanding.json`, unchanged.
- New corpus: 32 anonymized excerpts from real local records across the prescribed 12 families, 2–3 each.
  Eight families have three cases; four have two. Eight cases have synthetic real
  mention metadata; two contain anonymized real image observations.
- Gold: all 32 cases unannotated. No model- or agent-generated semantic gold,
  scores, acceptance decisions, or claimed measured improvements.
- No behavioral treatment, provider experiment, live traffic or replay yet.

## Changes and decisions

- `tests/fixtures/group_speech_intent.json`: existing envelope and prescribed case
  fields, anonymized real excerpts, explicit pending annotation notice.
- `tests/fixtures/group_speech_intent.md`: field schema, annotation instructions,
  and full case catalog for user/group-member review.
- `tests/test_speech_intent_fixture.py`: 33 structural/coverage checks, written
  before the fixture. Tests allow later partial or complete human annotation.
- Pending scalar labels use JSON null; pending example lists use empty arrays.
  This is the storage representation for the plan's placeholders, not a new gold
  decision. Explicit false/unknown/none are distinct from pending values.
- The corpus has 32 rather than the minimum 24 cases to also support the design's
  later 32-situation review. The per-family 2–3 requirement is preserved.
- No new dependency, runtime loader, semantic classifier or replay engine in P0.
  Schema assertions use standard-library types and pytest. A structural pass
  must never authorize human review acceptance.

## Privacy, safety, observability and rollback

All input text and image observations are authored fiction; no private chat,
production account IDs, downloaded images, URLs or API calls were used. Research
records contain only aggregate counts and paths, not fixture dialogue or prompts.
Runtime modules, switches, logging, storage and delivery are unchanged by P0.
No service restart or deployment is performed. Rollback reverts the isolated P0
commit; no data migration or configuration rollback is needed. User edits that
predated this task are excluded from the commit.

## Verification

- Red: `./venv/bin/python -m pytest tests/test_speech_intent_fixture.py -q
  --tb=short` before creating the fixture: 33 failures from missing fixture.
  Local evidence: `/tmp/qq-hermes-speech-p0-red.log`.
- Green: same targeted suite after authoring: 33 passed.
- Compilation: `./venv/bin/python -m py_compile bridge.py qq_hermes_bridge/*.py
  qq_hermes_bridge/search/*.py qq_hermes_bridge/search/providers/*.py`: passed.
- Full suite uses the implementation plan's explicit GROUP_IDS invocation;
  original log and JUnit retained for same-run failure classification against
  `tests/fixtures/frozen_research_failures.json`. Completed: 5290 passed,
  18 failed, 1 skipped in 613.21 seconds. All 18 failures exactly match the
  frozen inventory; unexpected failures and collection errors are both zero.
  Same-run accounting matches. This result applies to the initial P0 fixture,
  before the subsequent user annotation review. Evidence: local
  `/tmp/qq-hermes-speech-p0-full.log`, `/tmp/qq-hermes-speech-p0-full.xml`,
  `/tmp/qq-hermes-speech-p0-manifest.json`, and
  `/tmp/qq-hermes-speech-p0-full-result.json`.
- `git diff --check`: passed before full-suite completion; final staged check
  will also include the newly created files.
- Spec review (`trellis-check` / `trellis-update-spec`): existing backend quality
  contracts apply. P0 adds a single corpus-specific annotation schema, documented
  with its fixture; no new shared backend/runtime contract requires spec changes.

## Limitations and next gate

Human point correctness, silence quality, missed obligations and naturalness are
unmeasured. Partial labels cannot enter accuracy denominators. Human-flavor scores
remain pending until reviewers see an identified candidate reply. The structural
suite neither labels semantic truth nor detects every conceivable source leak;
anonymized provenance is based on source review; no real nicknames or identifiers remain.

Next action is user/group-member review of the case list and completion of gold.
Do not start P1 or enable new behavior on the strength of structural tests alone.
Resolve any disagreements with the user; do not infer semantic gold from a case
family or from the current runtime's behavior.

## Commit and rollback anchor

The P0 implementation commit is the commit containing this record, independently
revertible from the starting HEAD above. Resolve its exact hash with:
`git log -1 --format=%H -- tests/fixtures/group_speech_intent.json`.
The handoff reports that hash after committing. P0 human acceptance remains pending.


## Incoming annotation review (2026-10-24)

The user reports completion and requests review. The working copy now replaces
all 32 fictional scenarios with material declared to be anonymized real records;
its metadata still describes the labels as model-generated drafts. The initial
staged fixture remains the authored fictional baseline. Confirmation of human
endorsement and the changed corpus source has been requested; neither is inferred
from populated fields alone. No real-source content is copied into this record.

Mechanical repairs only: an unescaped pair of ASCII quotes, one non-JSON comma,
and trailing whitespace. Semantic labels and source texts are preserved.

Review results:

- All 32 cases have populated understanding/action/point-decision fields.
- 14 speak / 18 silence; 15 with a point / 17 without a point.
- All eight actual-at cases choose speak. All human-flavor ratings remain null.
- Structural run: 29 passed / 4 failed. The four cases with has_point=false but
  nonempty point_ok are incorrect-information-3, interleaved-topics-3,
  ellipsis-2 and bot-mentioned-1. Do not weaken checks to accept this ambiguity.
- Semantic issues for human review include a reversed comparison in
  incorrect-information-3; conflicting positive/negative examples in
  incorrect-information-2; absent contextual evidence in ellipsis-2 and
  image-related-1; and an unresolved antecedent in old-bot-quote-1.
- Several point_ok entries describe response style or source interpretation
  rather than the proposed message's content. Review these before treating the
  corpus as the later point-formation evaluation baseline.

P0 acceptance and P1 implementation remain pending resolution of these findings.
No new behavior or live experiment is enabled. Do not commit the real-source
working fixture as fictional data, or silently replace the user's labels.


## Confirmed resolution (2026-10-24)

The user explicitly confirmed human review and the replacement corpus, then
requested has_point be set according to whether point_ok is nonempty, plus valid
JSON punctuation. Four false values became true; no action or point text was
changed. Final distribution: 19 with points, 13 without; 14 speak, 18 silence;
five cases have a point but choose silence. All eight actual_at-marked cases
choose speak, without independently re-auditing the original platform events.

The final targeted suite passes all 33 tests (0.07 seconds). JSON round-trip
serialization and diff whitespace checks pass. The earlier full-suite result
remains evidence for the initial P0 delivery, not a new full run of the updated
labels. No runtime/test-code changes followed that full run; only the fixture,
annotation guide and task records changed, so targeted validation covers the
amendment. Previously reported semantic concerns are retained for subsequent
review, not silently repaired or turned into a structural test failure.

Metadata now truthfully identifies model-assisted, user-reviewed labels and the
user-supplied real-source corpus. This is local validation only: no model calls,
archive reads, external replay, deployment or new sending behavior. The user
provided this corpus and authorized its use; the authorization is not extended
to unrelated history. Only P0 files are included in the isolated local commit.
