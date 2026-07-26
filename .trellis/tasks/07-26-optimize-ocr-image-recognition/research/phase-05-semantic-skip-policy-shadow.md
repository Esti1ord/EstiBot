# Phase 05: Semantic Dispatch Avoidance Policy Shadow

## Phase Goal

Measure whether a conservative local-text sufficiency policy can identify direct
image requests whose semantic VLM call could later be omitted, without changing
provider dispatch, prompt content, context mutation, reply generation, or send.

## Goal Alignment

Phase 4 made visible text available inside the direct wait, but every uncached
eligible image still dispatches the slower semantic provider. This phase targets
the remaining latency/failure/cost path directly while retaining the provider as
the control. It does not change participation or reply language.

## Baseline

- Phase-4 production is active, healthy, and locally prewarmed.
- The controlled direct local signal completed in 132 ms inside the 1200-ms wait.
- The same controlled request still dispatched one semantic continuation.
- Since the Phase-4 restart, aggregate runtime stats contain no real direct-image
  observations. Startup readiness alone cannot authorize semantic suppression.
- Semantic dispatch avoidance remains zero by design.

## Hypothesis

For one-image direct requests that explicitly ask for visible-text transcription,
a sufficiently long, high-confidence local OCR result can predict a narrow class
where the semantic OCR text is redundant. A default-off, no-effect Shadow can
measure candidate frequency, semantic agreement, semantic latency, and failure
without exposing content or risking reply quality.

## Scope and Single Variable

The only new variable is a deterministic counterfactual semantic-skip eligibility
policy observed in Shadow.

Changed:

- a focused pure policy/aggregate owner;
- transient classification of direct request as `text_only|visual|ambiguous`;
- conservative local sufficiency gates;
- post-semantic fixed agreement proxy and aggregate latency;
- default-off runtime wiring, safe admin, runtime stats, and Prometheus output.

Held constant:

- image download, preprocessing, caches, local OCR, semantic provider/fallback,
  provider deadline, continuation capacity, direct wait, prompt, context update,
  text model, final reply, participation, and send;
- semantic provider dispatch remains exactly once or joins existing single-flight;
- no treatment output can reach production behavior.

## Conservative Policy

A candidate is eligible only when all conditions hold:

1. route is direct and Shadow is enabled;
2. exactly one ordered image is present;
3. Phase-4 inclusion source is local, not semantic cache;
4. local result is usable, at least 12 normalized characters and one line;
5. mean local confidence is at least 0.80;
6. the current request contains an explicit visible-text/transcription cue;
7. no visual/scene/person/object/color/location/meme-analysis cue is present.

Visual cues take precedence over text cues. Requests without a clear cue remain
ambiguous and cannot be eligible. The policy is intentionally narrow; expansion
requires a later isolated phase.

## Post-Semantic Counterfactual Assessment

The Shadow retains request/local/semantic text only transiently in repr-hidden
objects. After the unchanged semantic continuation completes, it emits one fixed
comparison:

- `exact`: normalized local and semantic OCR text are equal;
- `high`: containment or deterministic similarity is at least 0.80;
- `low`: both exist but disagree below the threshold;
- `semantic_empty`: semantic call completed without usable text;
- `semantic_error`: continuation failed/cancelled;
- `not_eligible`: control observation for a rejected candidate.

A semantic description-present boolean is retained only as an aggregate diagnostic.
No description or text is stored.

## Privacy, Safety, and Rollback

- Default `OCR_SEMANTIC_SKIP_SHADOW_ENABLED=false`.
- Candidate and semantic content stay in the current process until assessment and
  are then discarded; repr hides all content-bearing fields.
- No raw request, OCR text, semantic output, box, reference, hash, URL/file ID,
  endpoint, credential, provider/model identity, group/user/message ID, timestamp,
  or per-event record reaches logs, stats, metrics, admin, or research.
- Observer exceptions are fail-open and cannot affect semantic work or context.
- Rollback is the single Shadow flag; Phase 4 remains unchanged.

## Observability Contract

Allowed fixed fields:

- `status=candidate|completed|error`;
- `decision=eligible|keep_semantic`;
- fixed reason and request class;
- local character/line/confidence buckets;
- semantic status and comparison;
- semantic-description-present boolean;
- bounded duration/result counts;
- fixed-size aggregate counters and latency buckets.

Admin exposes enabled/active, thresholds, observation/error counts, fixed counter
maps, content-hidden/identifier-hidden/persistent-false, and
`production_dispatch_unchanged=true` only.

## Tests and Gates

1. Typed config clamps exact thresholds and rejects hostile types.
2. Text-only, visual-precedence, ambiguous, multi-image, low-confidence, short,
   empty, and semantic-cache cases are deterministic.
3. Candidate/result repr and aggregate snapshots contain no transient content.
4. Exact/high/low/empty/error comparisons are fixed and bounded.
5. Runtime always performs the existing semantic dispatch once after eligibility.
6. Shadow failure cannot alter direct local inclusion, context, provider, or send.
7. Stats/metrics/admin reject injected content and identifiers.
8. Controlled invented cases cover pure text, mixed visual+text, and no-text intent.
9. Service deployment is healthy with Shadow active and zero production effect.

## Gate for a Later Actual-Skip Phase

Do not enable real semantic suppression until all are true:

- at least 100 completed eligible live Shadow observations over at least seven days;
- Wilson 95% lower bound for `exact|high` among semantic-success eligible cases is
  at least 0.95;
- zero false eligibility in the frozen visual/mixed negative fixture;
- no privacy, provider-count, direct-latency, context, or service-health regression;
- a separate implementation phase defines its own rollback and changes only the
  dispatch decision.

## Known Limitations

- Semantic/local textual agreement is a proxy, not human correctness.
- No real direct-image observations existed at phase start.
- The initial cue vocabulary is Chinese/English and intentionally conservative.
- Semantic descriptions may add value even when OCR text agrees; actual skip stays
  blocked until the later gate is met.

## Results

Implementation completed as a focused pure owner plus bounded runtime adapters.
The Shadow is active in the deployed direct progressive chain, but its candidate
and observation objects have no production return path. Semantic dispatch, context,
prompt, generation, participation, and send remain unchanged.

Verification:

- pure policy/aggregate, bounded comparison, and frozen invented fixture: 17 passed;
- policy/runtime/stats/metrics/admin target set: 166 passed;
- affected OCR/media/model/config/observability/admin regression: 254 passed;
- all bridge/package modules compiled and `git diff --check` passed;
- full suite: 2913 passed, one skipped, and 20 unrelated failures. Eighteen are the
  existing language-mechanics/repository-state baseline. Two additional language
  factorial tests directly require loose Git objects and fail after Git auto-gc
  packed those objects; the Phase-5 target set and paths are unaffected.

The controlled invented in-memory image smoke invoked no OneBot, archive, context
persistence, or QQ send. Local direct context returned after 149 ms, inside the
unchanged 1200-ms wait. The candidate was eligible, the semantic task was pending
at direct return, the semantic provider ran exactly once, and the later comparison
was exact/high. The candidate/completion runtime-stat phases were fixed and the
semantic pending count returned to zero. Similarity inputs are normalized and
capped to 1200 characters before bounded standard-library comparison; a constructed
long-text regression locks this no-effect CPU boundary.

Deployment state after restart:

- service active, zero restarts, successful health;
- local OCR initialized/prewarmed;
- no-send main-model endpoint returned online;
- Shadow enabled and active with content/identifiers hidden, persistence false,
  `production_dispatch_unchanged=true`, and zero initial candidates/completions/errors.

## Root-Cause Review

The remaining performance problem is not local OCR latency: Phase 4 already makes
text available inside the reply budget. It is the implicit assumption that every
uncached image requires full semantic understanding. Reversing that assumption
directly would be unsafe because visible text does not capture people, scenes,
objects, colors, reactions, or visual joke structure. At phase start there were no
real direct-image observations, so startup readiness and one synthetic success were
insufficient evidence for suppression.

Root-cause category: **E, implicit assumption**, combined with **D, evidence/test
coverage gap**. The prevention is structural: production dispatch remains the fixed
control, the counterfactual is observed only after the same semantic result, visual
cues take precedence, transient text is repr-hidden and discarded, and a later
actual-skip phase is blocked behind an explicit live-sample/statistical/negative-
fixture gate.

A separate repository-quality issue surfaced during the full suite: language
research tests read loose `.git/objects` paths rather than Git object APIs and fail
when auto-gc packs objects. This is unrelated to OCR and was not repaired in this
phase because changing that research lane would mix scope and variables.

## Known Limitations

- Production has zero Phase-5 image observations at deployment, so no actual-skip
  efficacy or safety claim is made.
- Textual exact/high agreement is a proxy, not human correctness or visual-value
  equivalence.
- The cue vocabulary is deliberately narrow and may under-select safe cases.
- No actual semantic call is saved in this phase; dispatch avoidance remains zero.
- The seven-day/100-eligible/Wilson-lower-bound gate requires future live traffic.

## Commit / Rollback Point

Implementation commit: `2489d246bc3fd959baae5aabed8213d500ee7219`.

Operational rollback is `OCR_SEMANTIC_SKIP_SHADOW_ENABLED=false`; Phase 4 remains
active and production semantic dispatch was never modified. Code rollback may
revert that implementation commit while retaining the Phase-1 through Phase-4
checkpoints.
