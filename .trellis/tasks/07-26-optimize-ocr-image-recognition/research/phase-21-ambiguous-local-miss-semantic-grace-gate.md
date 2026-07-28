# Phase 21: Ambiguous Local-Miss Semantic Grace Gate

> Status: non-authoritative concurrent duplicate retained for audit. The earlier
> committed protocol at `54f75daaf27875b997a9da163425ef95a84e80b0` and
> `phase-21-ambiguous-local-miss-semantic-grace-eligibility.md` is authoritative.
> In particular, its frozen treatment includes `ambiguous_request`; no gate in
> this later duplicate may override or narrow that earlier freeze.

## Phase Goal

Determine whether the existing six-second projected semantic grace would capture
a useful image description often enough for direct requests classified as
`ambiguous` when their local/cache signal is absent or unusable. This phase is a
read-only Shadow evaluation. It does not add a wait, model call, task, retry,
prompt field, context mutation or send-side behavior.

## Goal Alignment and Baseline

The active goal is faster and more reliable image understanding in real direct
replies. Phase 18 froze the exact six-second projection but admitted only
explicit `visual` requests. Its live evidence remains empty. The first real
Phase-20 direct miss was instead classified `ambiguous`, had no local/cache text
signal, completed the existing fast task well inside 1200 ms and received a
successful semantic continuation in the five-to-ten-second band. The current
Phase-18 eligibility therefore cannot measure the closest observed miss class.

Phase 20 remains independently frozen: its 1200/1600 local/cache projection and
evidence are unchanged. This phase also does not alter local OCR resolution,
confidence, angle classification or preprocessing. It changes exactly one
research variable: which already-persisted direct semantic completions are
eligible for the same projected grace analysis.

## Experimental Conditions

- G0 reference: the exact Phase-18 explicit-visual eligibility and six-second
  projection, retained as a separately attributed diagnostic arm.
- G1 treatment: the exact same projection plus a treatment-only ambiguous stratum
  whose request class is `ambiguous`, decision is `keep_semantic`, and reason is
  one of `not_local`, `local_unusable`, `local_too_short`, or
  `local_low_confidence`.

`ambiguous_request` with otherwise sufficient local text is excluded because it
does not represent a local miss. `semantic_cache`, `multiple_images`, text-only,
background, visual-only and impossible policy combinations are excluded from the
G1 numerator and denominator.

The semantic task, provider/model/endpoint/credential identity, payload, prompt,
deadline, fallback behavior, completion duration owner and runtime-stat lifecycle
remain exact. No new runtime event or feature flag is added.

## Canonical Record and Pairing Owner

Extract the Phase-18 content-safe target-record validation and cross-restart
anonymous candidate/completion pairing into one focused shared module. Both the
unchanged Phase-18 evaluator and the new Phase-21 evaluator consume that owner.

The shared owner may expose only typed fixed enums, a transient parsed timestamp
and bounded duration to its evaluators. It must preserve candidate, completion,
error, interrupted-owner, completion-without-owner and pending-owner counts. It
cannot retain or return chat/OCR/semantic content, identifiers, hashes, paths,
provider identity or exact timestamps.

Phase-18 public constants, exception type/codes, `evaluate_lines`,
`evaluate_file`, `validate_result`, CLI exit behavior, aggregate result schema and
canonical serialized bytes are regression contracts and must not change.

## Phase-21 Aggregate Result

The new evaluator reads only `bridge_start` and sanitized
`ocr_semantic_skip_shadow` JSONL through the existing safe snapshot owner. Its
aggregate output contains:

- global line/target/malformed/error and anonymous pairing counts;
- separate G0 visual-reference and G1 ambiguous-treatment eligible, capture,
  semantic-success, timeout and projected-wait aggregates;
- separate sample span, rates, Wilson lower bound and gate booleans for each arm;
- one treatment authorization boolean that can be true only from G1.

Visual-reference samples cannot satisfy, dilute or fail the G1 quality gates.
Global malformed target records, owner errors or pairing loss invalidate the
whole evaluation.

## Frozen Treatment Gate

G1 uses the exact Phase-18 thresholds without post-hoc adjustment:

1. at least 30 eligible ambiguous/local-miss completions;
2. eligible completion span at least 604800 seconds;
3. semantic capture within 6000 ms at least 0.80;
4. two-sided 95 percent Wilson lower bound for capture at least 0.65, with the
   same Phase-18 constant and formula;
5. semantic success at any valid duration at least 0.95;
6. projected added-wait median at most 5000 ms;
7. zero observer error records, malformed target records and anonymous pairing
   loss;
8. zero excluded request class/reason combinations counted in G1.

Before sample/span maturity, status is `insufficient_evidence`. Mature quality
failure is `gate_failed`; malformed/pairing/error evidence is
`invalid_evidence`. Only a fully passing G1 returns
`treatment_authorized=true`, and that authorizes only a separately frozen,
default-off actual grace experiment for the ambiguous/local-miss stratum.

## Privacy, Safety and Rollback

- Do not read chat archives, group files, OCR text, semantic text or raw images.
- Never emit paths, exact timestamps, content, IDs, hashes, prompts, URLs,
  provider/model/endpoint/credential identity, exception text or per-event rows.
- Input is bounded, regular-file, single-link and read-only through
  `runtime_stat_snapshot.py`; hostile input fails with fixed content-free codes.
- Evaluator modules import no runtime, media, provider, prompt, network, OneBot,
  outbound, archive, database, task or process-control owner.
- There is no production rollout in this phase. Rollback reverts only the shared
  record owner and Phase-21 evaluator while preserving the Phase-18 public bytes.

## Tests and Verification

Tests must cover:

- exact Phase-18 public result and CLI byte parity before and after extraction;
- canonical validation of every valid/invalid policy combination;
- G0 visual/G1 ambiguous separation and treatment-only reason allowlist;
- exact 6000/6001 ms boundary, 30-sample, seven-day, capture, Wilson,
  semantic-success and median-wait boundaries;
- visual samples unable to satisfy G1 and excluded ambiguous samples unable to
  enter its denominator;
- malformed lines/targets, owner errors, restarts, excess/pending completions,
  counter bounds and privacy sentinels;
- shared safe-file failures, fixed CLI exits, import isolation and aggregate-only
  output.

Compilation, focused/adjacent OCR tests and `git diff --check` must pass before
the committed-source live evaluation. The service must remain active and healthy
with zero restart loop; no service restart or private configuration mutation is
needed.

## Known Limitations and Next Gate

The evaluator estimates the timing/reliability tradeoff only for direct requests
that the existing text classifier labels ambiguous and that already reached the
semantic Shadow lifecycle. It cannot prove answer quality, user tolerance for a
visible delay, natural prevalence or benefit on explicit visual, text-only,
multiple-image or semantic-cache cases.

Retain an initial insufficient result without synthesizing traffic or weakening
the gate. A pass still requires a new actual-wait protocol with rollback and
visible-delay safety; any other status leaves production reply timing unchanged.

Protocol commit: to be recorded after this freeze is committed.
