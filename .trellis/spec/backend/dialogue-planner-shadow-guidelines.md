# Dialogue Planner Shadow Guidelines

## Scenario: Same-frame ambiguity and reference planning

### 1. Scope / Trigger

- Trigger: changing `dialogue_planner_shadow.py`,
  `dialogue_planner_study.py`, `dialogue_planner_gate.py`, the runtime
  observer wiring, or the `dialogue_planner_shadow` runtime-stat schema.
- Why: reference resolution, thread continuity and intent classification can
  change who or what the bot answers. They must be evaluated independently from
  prompt, model, participation, retrieval and sending changes.
- Phase 2 is a default-off, allowlisted, observer-only comparison. It cannot
  authorize Phase 3 or visible behavior until both the human-label and
  cross-restart runtime gates pass.

### 2. Signatures

```python
def legacy_control_plan(frame: object) -> DialogueSemanticPlan: ...

def relation_aware_treatment_plan(frame: object) -> DialogueSemanticPlan: ...

def compare_planners(frame: object) -> PlannerComparison: ...

def is_shadow_candidate(frame: object) -> bool: ...

class DialoguePlannerShadowObserver:
    def observe(
        self,
        *,
        group_id: object,
        frame: ConversationFrame,
    ) -> ConversationFrame: ...

def evaluate_challenge(
    path: Path,
    *,
    expected_sha256: str = FROZEN_CHALLENGE_SHA256,
) -> dict[str, object]: ...

def build_adjudication_template(
    challenge_path: Path,
    assignments_path: Path,
    annotation_packet_paths: object,
    *,
    expected_annotation_packet_sha256s: object,
) -> dict[str, object]: ...

def evaluate_human_adjudication(
    challenge_path: Path,
    assignments_path: Path,
    annotation_packet_paths: object,
    adjudication_path: Path,
    *,
    expected_annotation_packet_sha256s: object,
    expected_adjudication_sha256: str,
) -> dict[str, object]: ...

def evaluate_lines(lines: object) -> dict[str, Any]: ...
def evaluate_file(path: object) -> dict[str, Any]: ...
def validate_result(value: object) -> dict[str, Any]: ...

python -m qq_hermes_bridge.dialogue_planner_study \
  packet <challenge> <assignments> <annotator-a|annotator-b> <output>

python -m qq_hermes_bridge.dialogue_planner_study \
  adjudication <challenge> <assignments> \
  <packet-a> <sha-a> <packet-b> <sha-b> <output>

python -m qq_hermes_bridge.dialogue_planner_study \
  evaluate <challenge> <assignments> \
  <packet-a> <sha-a> <packet-b> <sha-b> \
  <adjudication> <adjudication-sha>
```

### 3. Contracts

- The frozen experimental arms are `legacy_flat_v1` and
  `relation_aware_v1`. Both consume the exact same deeply revalidated,
  immutable `ConversationFrame`.
- Plans use fixed enums for thread relation, reference kind, speech act, intent,
  addressee kind, confidence and reasons. Private anchors are bounded relative
  turn offsets only. Plans, comparisons, summaries and persisted stats contain
  no text, names, IDs, hashes or precise turn timestamps.
- `PlannerComparison` recomputes its agreement and fallback fields from the
  two validated plans. Callers cannot provide contradictory derived booleans.
- Low-confidence or unresolved treatment projects control fallback. Runtime
  production always remains on the legacy path, including high-confidence
  treatment cases.
- Runtime observes at most once after entry-frame construction and before
  search, OCR wait, prompt or generation. Disabled, disallowed, missing-frame,
  malformed and callback-failure paths are fail-open.
- Environment:
  - `DIALOGUE_PLANNER_SHADOW_ENABLED=false`
  - `DIALOGUE_PLANNER_SHADOW_ALLOWED_GROUP_IDS=`
  Both a true flag and a positive explicit allowlist are required.
- The persisted `dialogue_planner_shadow` stat has exactly:
  `status`, `route`, `eligible`, four match booleans,
  `projected_fallback`, `confidence`, `thread_relation`,
  `reference_kind`, `speech_act`, `intent`, and `duration_ms`.
  `duration_ms` is an exact built-in finite number, clamped to
  `0..60000` and rounded to three decimals. Do not truncate it to an integer:
  `5.999 ms` must remain above the `5 ms` live threshold.
- Offline development labels are machine-authored and may verify mechanics only.
  The development entry accepts only its frozen hash and cannot evaluate a
  relabelled file or a `None` hash. Human evidence requires two actual completed
  annotation-packet files whose hashes are pinned and distinct. Each file must
  retain the exact generated schema, assignment, case order and visible invented
  dialogue; only complete valid `labels` may differ. The adjudication template is
  derived from those verified packets, includes both label sets and the frozen
  invented dialogue, and starts with empty gold plus false attestations. Scoring
  requires a separately hash-pinned adjudication file that differs from the
  template only in complete gold and two true attestations.
- Human scoring uses only adjudicated gold, never the challenge's development
  gold. Its public result adds aggregate disagreement counts by critical field
  and total disagreement cases, without case IDs or dialogue content.
- The human-study CLI is a thin owner adapter around these exact functions. Packet
  and adjudication outputs use canonical UTF-8 JSON, mode `0600` and exclusive
  create; an existing path is never overwritten. Success receipts contain only
  the fixed schema/status, assignment enum when applicable, SHA-256 and privacy
  booleans. Errors use allowlisted `study:*` codes and never echo paths, dialogue
  or exception text. `evaluate` writes nothing and returns the aggregate result.
- The live gate requires at least 100 eligible observations across seven UTC
  dates, error rate at most 1%, nearest-rank p95 latency at most 5 ms, at least
  95% fallback among eligible low-confidence observations, valid evidence and
  zero remote calls.
- `validate_result()` must rederive count invariants, rates, gates, pass state
  and status. It must not trust serialized summary booleans.

### 4. Validation & Error Matrix

| Condition | Required behavior |
|---|---|
| Frame or nested frozen value is forged | Fixed `planner:frame`; runtime continues legacy behavior |
| Plan enum, anchor, candidate or reason is malformed | Fixed content-free planner error |
| Comparison booleans disagree with its plans | Reject with `planner:comparison` |
| Observer is disabled or group is not allowlisted | Return the exact input frame; inspect no private context |
| Planner, clock, aggregate or callback raises | Count only a fixed error where possible; return the exact frame |
| Runtime-stat field is unknown or content-bearing | Sanitizer drops it |
| Runtime-stat enum is hostile | Normalize to fixed `unknown` |
| Latency is a subclass, string, nonfinite or negative | Persist bounded `0.0`; never coerce hostile objects |
| Target JSONL record is malformed | Count invalid target evidence; gate cannot pass |
| Summary counts, rates, gates or status are forged | `validate_result()` raises `gate_error:evaluation` |
| Fewer than 100 eligible samples or seven dates | Valid `insufficient_evidence`, never rollout authorization |
| Machine development labels pass | Mechanical gate may pass; human/offline gate remains pending |
| Development evaluator receives `None` hash or a relabelled human file | Reject; it cannot certify human evidence |
| Human packet paths/hashes are missing, malformed or equal | Reject before reading labels |
| Completed packet hash, assignment, order, visible dialogue or schema drifts | Reject before adjudication generation |
| Completed packet labels are absent, partial or invalid | Reject before adjudication generation |
| Human adjudication is unpinned, incomplete, unattested or differs from its generated template outside gold/attestation | Reject before planner scoring |
| CLI output path already exists, is a symlink or cannot be created/written/fsynced | Fixed `study:output`; do not overwrite it or print the path |
| CLI arguments or an unexpected error code are malformed | Fixed content-safe `study:invalid_arguments` |

### 5. Good / Base / Bad Cases

- Good: an explicit quote of another participant yields a quoted-turn treatment
  plan while the current sender remains separate; only anonymous agreement
  fields are persisted.
- Good: an ambiguous pronoun with multiple plausible speakers becomes
  low-confidence, unresolved and projects control fallback.
- Good: six of 100 observations above 5 ms produce nearest-rank p95 above the
  live threshold and fail the latency gate.
- Base: a low-ambiguity message is observed locally, adds no awaited work or
  remote call, and production still uses legacy interpretation.
- Bad: pass treatment into prompt construction, tune rules after reading the
  frozen result, record names/text/offsets, round 5.9 ms down to 5 ms, or treat
  disagreement frequency as correctness without human labels.

### 6. Tests Required

- Typed owner tests cover exact built-in types, forged nested values, immutable
  copies, relative-anchor bounds, repr/privacy and derived comparison fields.
- Frozen challenge tests pin the challenge and assignment SHA-256 values, all
  seven categories, mechanical errors, retained treatment errors, blinding and
  the absence of human-evidence claims.
- Human-protocol tests write two actual completed temporary packets, pin both
  hashes, generate the adjudication template from their verified content and
  exercise an attested mechanical rehearsal. They reject stale and recomputed
  hashes over drifted packets, missing files, incomplete labels, altered visible
  dialogue, altered annotator labels inside adjudication and duplicate hashes.
  Test-authored labels remain rehearsal evidence only and are never recorded as
  real human annotation.
- CLI tests prove exact packet/adjudication/evaluate shapes, canonical output
  hashes, `0600` mode, no-overwrite behavior, fixed failures and absence of paths,
  invented dialogue and case collections from stdout.
- Runtime golden tests prove one direct/proactive observation before existing
  retrieval or queue suppression, unchanged prompt/model/send arguments and
  fail-open observer callbacks.
- Sanitizer tests prove exact field allowlisting, enum parity with the typed
  owner, hostile-value handling and sub-millisecond threshold precision.
- Gate tests cover sample/date/error/fallback/p95 boundaries, invalid JSONL,
  fixed CLI failures, read-only input, privacy and forged-result rejection.
- Run affected direct/proactive/frame/trace/runtime-stat regressions, Python
  compilation, the full suite and `git diff --check`. Attribute unrelated
  dirty-worktree failures explicitly rather than changing other experiments.

### 7. Wrong vs Correct

#### Wrong

```python
plan = relation_aware_treatment_plan(frame)
prompt = build_prompt(event, intent=plan.intent)
safe_duration_ms = int(float(duration_ms))
human = evaluate_human_adjudication(
    challenge_path,
    adjudication_path,
    expected_adjudication_sha256=declared_hash,
)
```

#### Correct

```python
original = observe_runtime_dialogue_planner_shadow(group_id, frame)
assert original is frame
prompt = build_prompt(event)  # unchanged production owner
safe_duration_ms = round(max(0.0, min(60_000.0, duration_ms)), 3)
human = evaluate_human_adjudication(
    challenge_path,
    assignments_path,
    {
        "annotator-a": completed_a_path,
        "annotator-b": completed_b_path,
    },
    adjudication_path,
    expected_annotation_packet_sha256s=pinned_packet_hashes,
    expected_adjudication_sha256=pinned_adjudication_hash,
)
```
