# Phase 23: Local Two-Tile Recovery Confirmation

## Phase Goal

Determine whether replacing one full-frame local OCR call with exactly two
overlapping crops along the image's longer axis can recover small text and long
layout content while the complete treatment strategy remains inside the existing
1200 ms direct fast-path budget.

This phase is an invented-only offline confirmation. It changes no runtime
configuration, production OCR call, wait, prompt, context, provider, participation,
generation or send behavior. Even a passing result authorizes only a separately
frozen, default-off real local-miss Shadow.

## Evidence Gap and Goal Alignment

The mature Phase 20 gate observed 45 local/cache captures in 48 direct candidates
inside 1200 ms. Extending the wait to 1600 ms added zero captures. Phase 21 found
that ambiguous/local-miss semantic continuations usually exceeded six seconds.
Phase 22 then showed that raising detector max-side from 1024 to 1600 added
latency but no recall on its frozen clean fixtures.

The remaining behavior gap is therefore a small local no-text tail, not general
queue or wait insufficiency. Splitting a large prepared image into two overlapping
long-axis regions increases effective text scale for the unchanged 1024 detector.
It is a distinct input-strategy variable and does not reopen the rejected 1600
detector treatment.

## Alternatives and Decision

Three approaches were considered:

1. deploy tiling directly after a local miss;
2. add a real-traffic tile Shadow immediately;
3. first run one committed-source invented-only confirmation.

Direct deployment is unsafe because the local engine has one shared slot and
extra calls could delay replies. A real Shadow would still consume production CPU
before the strategy has shown basic recall/latency value. This phase therefore
selects the third approach. A pass is necessary but not sufficient for a later
real Shadow.

## Baseline, Treatment and Single Variable

- T0 control: run one local OCR call on the complete source PNG.
- T1 treatment: decode the same source PNG, split it into exactly two overlapping
  crops along its longer axis, encode both as PNG, run local OCR once per tile,
  then combine marker hits across the two transient results.

Both arms use independent engines with byte-identical `LocalOCRConfig`:

- detector max-side 1024;
- angle classification true;
- confidence 0.50;
- maximum 64 lines;
- maximum 800 result characters;
- the same installed RapidOCR/ONNX dependency and model files.

The overlap is fixed at one eighth of the long axis on each side of the midpoint.
Landscape and square images split left/right; portrait images split top/bottom.
Tile generation is performed inside each measured T1 strategy, so decode, crop
and PNG encoding cost is included. No tile is reused across repeats.

## Frozen Fixture Bank and Schedule

Create six deterministic PNG families disjoint from Phase 19 and Phase 22 text,
hashes, dimensions and layouts:

1. an easy landscape control with moderate text;
2. a large landscape panel with small labels on both sides;
3. a tall timeline with small text near top and bottom;
4. a dense two-column board;
5. a long portrait list;
6. a large compact grid.

Every fixture contains four invented expected markers distributed across the two
tile regions. The exact source PNG SHA-256 values are verified before engine
construction, warmup or inference. Three repeats per fixture and arm yield:

- 18 control strategies and 18 treatment strategies;
- 18 full-image control engine calls;
- 36 tile treatment engine calls;
- 54 measured engine calls in total.

For each fixture/repeat pair, strategy order alternates T0/T1 then T1/T0. Each T1
strategy always processes the first tile then the second tile.

## Frozen Confirmation Gate

T1 passes only when every condition is true:

- both arm warmups return valid `status=ok`;
- all 18 T1 strategies have at least one valid local result and no owner failure;
- T1 token recall is at least 0.95;
- T1 full-recall rate is at least 0.833333;
- T1 has zero full-recall regression on the easy F0 control;
- T1 strictly improves full recall on at least three of F1...F5;
- T1 full-recall rate improves over T0 by at least 0.25 absolute;
- T1 median end-to-end strategy latency is at most 800 ms;
- T1 P90 latency is at most 1100 ms;
- T1 maximum latency is strictly below 1200 ms;
- T1 median latency overhead versus T0 is at most 650 ms;
- fixture, split geometry, schedule, schema, call-count and privacy validation
  all pass exactly.

A valid failed gate selects none, preserves the aggregate result and closes this
two-tile treatment. Do not change fixtures, overlap, thresholds, schedule or
strategy after opening and do not rerun until a stochastic pass.

## Implementation Boundary

Add one focused offline benchmark module and mechanical tests. The owner may
import Pillow and `local_ocr` only. It must not import runtime, scheduler,
provider, media fetch, model, network, OneBot, archive, database, outbound or
process-control owners.

Source and tile bytes, OCR text and marker text are transient and hidden from
result/repr/CLI output. Output contains only fixed schema/status/error values,
arm/family counts, strategy/engine-call counts, recall, latency, contrasts and
gate booleans.

Compile the package and run focused plus adjacent OCR tests before the
implementation commit. Run the installed-engine confirmation exactly once from
that committed source.

## Validation and Failure Behavior

- Missing Pillow/font maps to a fixed content-free font error.
- Source hash drift fails before engine construction.
- Invalid image shape, crop geometry or encoded tile bounds map to a fixed tile
  error before OCR calls for that strategy.
- Engine construction, warmup or inference failure maps to a fixed execution
  error without exception, content or path text.
- Invalid CLI arguments exit two without benchmark calls.
- A valid false gate exits one with `selected=none`; a pass exits zero.
- Forged schemas, counts, formulas, gates or private fields fail fixed result
  validation and cannot authorize a later phase.

## Tests

Tests must cover deterministic disjoint source hashes, exact split geometry and
overlap, identical configs, exact alternating strategy order and 18/36/54 call
counts, marker union/deduplication, inclusion of tile-generation latency, every
frozen gate, fixed CLI exits, aggregate privacy, forbidden imports, hash drift
before engine construction, malformed images and engine failures.

Adjacent local OCR, detector-side benchmark, angle benchmark, preprocessing,
vision, media fetch, configuration, admin and bridge OCR tests must remain green.
Python compilation and both working/staged diff checks are required.

## Known Limitations and Next Gate

Invented small text does not represent blur, handwriting, occlusion or text-free
images. Two tiles may improve scale while duplicating overlap text, and the
single-machine latency result cannot prove production CPU isolation.

A pass authorizes only a new no-effect real local-miss Shadow with independent
capacity, strict task ownership and zero prompt/context/send return path. That
later phase must prove it does not delay direct control work. A failure closes
two-tile recovery and redirects research to another independently justified OCR
gap.

Protocol commit: `1f4625b`.
