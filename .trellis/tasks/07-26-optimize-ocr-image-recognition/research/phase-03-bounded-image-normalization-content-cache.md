# Phase 03: Bounded Image Normalization and Content Cache

## Phase Goal

Bound image decoding and provider upload size, define deliberate static/animated
image handling, and reuse successful recognition by downloaded or normalized
content rather than only by a transient media reference.

## Hypothesis

A safe-pass-through normalization policy plus two-level content-addressed reuse
will remove avoidable provider calls for byte-identical or normalized-identical
images, prevent decompression-bomb and oversized upload behavior, and reduce
provider payload cost without adding a large preprocessing tax to ordinary
static images.

## Scope and Experimental Variable

The sole variable group is downloaded-image normalization and content-addressed
recognition reuse.

Changed in this phase:

- bounded decode, orientation, animation-frame, resize, and output-byte policy;
- an independently bounded preprocessing scheduler stage;
- source-content and normalized-content result cache keys;
- route-aware content-level single-flight after download;
- aggregate preprocessing and cache observations.

Held constant:

- URL/file-ID resolution and download safety;
- provider model, endpoint, total deadline, fallback, prompt, and parser;
- direct prompt wait and reply language;
- local OCR remains disabled;
- participation and social-action decisions remain unchanged.

## Baseline

Sanitized process-level OCR stats from 2026-07-19 onward contain no chat or
media identities and show:

| Observation | Aggregate |
|---|---:|
| Successful downloaded images | 3293 |
| Download bytes P50 / P90 / max | 184379 / 1565836 / 5845789 |
| Download latency P50 / P90 | 328 ms / 678 ms |
| Provider latency P50 / P90 | 12280 ms / 103282 ms |
| Reference-cache hit / miss / inflight join | 32 / 3382 / 28 |
| Successful content types | JPEG 1933, GIF 974, PNG 386 |

These process stats may include controlled tests and are not a pure
production-traffic sample. They are used only to size bounded defaults. They do
not estimate content duplication across different URLs because the current
runtime has no content identity.

The current cache key hashes the media reference before download. The same bytes
under a refreshed CDN URL miss, and two different encodings of the same
normalized image cannot join. Provider requests receive the complete downloaded
base64 payload without decoded-pixel validation, animation selection, EXIF
orientation, resize, or output-byte control.

## Synthetic Policy Probe

An in-memory Pillow probe compared a first candidate policy on invented images:

| Case | Input bytes | Candidate output | Duration |
|---|---:|---:|---:|
| Long synthetic screenshot PNG | 743591 | 1585050 PNG | 760 ms |
| Flat transparent graphic PNG | 17612 | 14657 PNG | 139 ms |
| Three-frame synthetic GIF | 4029 | 1650 first-frame PNG | 15 ms |

The long screenshot proves unconditional re-encoding can increase both bytes and
latency. The selected design therefore passes through a safe static image when
no orientation, animation, dimension, pixel, byte, or type transformation is
needed. Re-encoding is reserved for inputs that require normalization.

## Selected Design

### Focused preprocessing owner

Create qq_hermes_bridge/image_preprocess.py. It owns Pillow availability,
strict bounded configuration, source hashing, header/dimension inspection,
decompression-bomb handling, first-frame animation policy, EXIF transpose,
color conversion, resizing, deterministic encoding, normalized hashing, and
content-safe result metadata.

The module imports no runtime, provider, prompt, group, storage, outbound, or
cache owner. Image bytes and hashes are hidden from repr.

### Decode and normalization policy

- Reject empty, unidentified, corrupt, zero-dimension, or over-input-pixel
  images with fixed errors and zero provider dispatch.
- Inspect dimensions before full decode and reject more than 24 million decoded
  pixels.
- Select frame zero for animated inputs and report only an aggregate animated
  boolean/frame-count bucket.
- Apply EXIF orientation.
- Keep a static, supported, already-safe image byte-identical when it is within
  output pixel, dimension, and byte limits and needs no orientation change.
- Otherwise convert to a white-composited RGB image, resize with LANCZOS to at
  most 8 million output pixels and 8192 pixels on either axis, then encode:
  low-color output may use PNG when it fits; other output uses bounded JPEG.
- Enforce a final four-megabyte normalized-byte ceiling. Oversized encoded output
  is iteratively reduced; failure remains fixed and does not fall back to the
  unbounded source bytes.
- Do not persist source or normalized bytes.

### Scheduling

Extend OCRScheduler with an independent preprocess capacity and the same
route-aware direct reservation pattern used for provider work.

Defaults:

| Key | Default |
|---|---:|
| OCR_MAX_CONCURRENT_PREPROCESSES | 2 |
| OCR_DIRECT_RESERVED_PREPROCESS_SLOTS | 1 |

Background preprocessing shares the existing context queue deadline. Direct
work never joins a lower-priority background preprocess owner because content
single-flight begins only after preparation and keeps the Phase-2 lane direction.

### Content-addressed reuse

Keep the existing reference cache as the fastest no-download path, but include a
hashed recognition-policy identity so prompt/model/preprocess changes cannot
reuse an incompatible result.

After download:

1. Compute a full internal SHA-256 of the downloaded bytes.
2. Check the source-content recognition cache before decode.
3. Normalize only on a source miss.
4. Check the normalized-content cache.
5. Join or create route-aware provider single-flight by normalized content.
6. Store successful recognition under both source and normalized identities.

The policy identity includes primary/fallback route identity, prompt,
result bound, preprocessing version/configuration, and enabled switches. It
contains no credential value and is never emitted.

Defaults:

| Key | Default |
|---|---:|
| OCR_PREPROCESS_ENABLED | true |
| OCR_PREPROCESS_MAX_INPUT_PIXELS | 24000000 |
| OCR_PREPROCESS_MAX_OUTPUT_PIXELS | 8000000 |
| OCR_PREPROCESS_MAX_DIMENSION | 8192 |
| OCR_PREPROCESS_MAX_BYTES | 4194304 |
| OCR_PREPROCESS_JPEG_QUALITY | 88 |
| OCR_CONTENT_CACHE_ENABLED | true |
| OCR_CONTENT_CACHE_TTL_SECONDS | 3600 |
| OCR_CONTENT_CACHE_MAX_ENTRIES | 512 |

### Observability

Allowed fields are fixed enums, booleans, durations, counts, and coarse buckets:

- preprocess route/status/fixed error;
- source/output byte, pixel, and dimension buckets;
- output media kind, resized, re-encoded, and animated booleans;
- cache level reference/source_content/normalized_content;
- cache status hit/miss/joined/stored.

Forbidden fields include source/normalized hashes, bytes, URL/file ID, image/OCR
text, prompt/model output, endpoint, credential identity/value, group/user/
message identifiers, exact dimensions, and exception text.

## Privacy and Safety Boundaries

- Raw and normalized bytes remain in memory only.
- Content hashes are internal cache keys, not logs, metrics, admin fields, or
  research evidence.
- Pillow failures map to fixed errors.
- Preprocessing capacity is bounded; no unbounded thread creation.
- A preprocessing failure performs zero provider calls.
- Cache stores successful recognition only; failures and stale results are not
  reusable.

## Tests and Gates

Required deterministic coverage:

1. Safe static JPEG/PNG passes byte-identically.
2. EXIF orientation is applied.
3. Animated GIF selects frame zero and produces one static output.
4. Input pixel bombs fail before full decode/provider dispatch.
5. Oversized images are resized within pixel/dimension/byte bounds.
6. Corrupt/unsupported images return fixed content-safe failures.
7. Source-byte cache hits across different references skip preprocessing and
   provider dispatch.
8. Different source encodings with identical normalized output reuse one result.
9. Concurrent different references with the same normalized content join one
   route-aware provider owner.
10. Cache policy changes invalidate reference/content reuse.
11. Preprocess capacity remains independent and direct-reserved.
12. Runtime stats, Prometheus, and admin output contain only the declared
    aggregate fields.

## Rollback

- Set OCR_PREPROCESS_ENABLED=false and OCR_CONTENT_CACHE_ENABLED=false for an
  immediate operational rollback to the Phase-2 byte/provider path.
- Revert the Phase-3 implementation commit to remove preprocessing/content
  cache code and configuration.
- Phase-1 total provider deadlines and Phase-2 route-aware scheduling remain
  intact.

## Results

### Implementation

- Added the focused optional Pillow owner with fixed failures, hidden bytes/hash/
  reference fields, safe static pass-through, frame-zero animation handling,
  EXIF orientation, bounded resize, and bounded PNG/JPEG encoding.
- Added independent route-aware preprocessing admission with one direct-reserved
  slot under the deployed defaults.
- Bound the reference cache to recognition policy and added bounded source-content
  and normalized-content result caches plus lane-aware content single-flight.
- Added fixed aggregate runtime stats, Prometheus series, and admin capacity/
  enabled/availability fields without content identities.
- Updated the deployed private environment with the Phase-3 defaults and restarted
  the user service.

### Automated verification

| Check | Result |
|---|---:|
| Core preprocess/scheduler/OCR/stats/metrics/admin tests | 154 passed |
| Complete affected image/config/transport/auth set | 236 passed |
| Python compilation | passed |
| Patch whitespace check | passed |
| Full repository suite | 2873 passed, 1 skipped, 18 failed |
| Phase-3 documentation regressions after correction | 2 passed |

The 18 full-suite failures are the retained unrelated language-mechanics
lock/artifact-state and runtime-independence baseline. The first full run exposed
two Phase-3 documentation consistency failures: public-doc digit scanning rejected
an eight-digit literal, and the canonical graph compatibility test required the
existing media-owner substring to remain contiguous. Both were corrected and the
exact tests passed before the final full-suite run.

### Controlled online verification

- The restarted service was active with zero process restarts and returned a
  healthy local readiness result.
- The authenticated aggregate admin state reported preprocessing enabled and
  available, total/background preprocessing capacity 2/1, the documented
  pixel/dimension/byte limits, and an enabled empty bounded content cache.
- The no-send direct model probe returned an OK non-empty bounded reply.
- A synthetic in-memory static PNG used a substituted downloader, never entered
  OneBot, archive, context, or QQ send paths, and emitted aggregate-only results:
  safe pass-through succeeded; standalone preprocessing took 1 ms and runtime
  preprocessing recorded 2 ms; the first complete recognition took 3843 ms with
  3836 ms in the provider; a second distinct reference to identical bytes took
  1 ms, hit source-content reuse, and kept provider dispatch count at one.
- The synthetic output remained inside the configured byte bound. No image bytes,
  hash, recognition text, prompt, private identifier, endpoint, or credential was
  copied into this record.

### Known limitations

- The online result is one invented-image smoke, not a production duplication-rate
  or latency distribution.
- Static safe pass-through deliberately does not create a cross-encoding canonical
  form; normalized reuse applies only when re-encoding is required.
- Local RapidOCR, semantic dispatch, file-ID resolution, long-image tiling, and
  late-message relevance policy remain unchanged and out of scope.

## Debug Retrospective

### 1. Root Cause Category

- **Primary: E - Implicit assumption.** The previous path treated the downloaded
  byte ceiling as sufficient image safety, although decoded pixels and provider
  upload representation are separate resource domains.
- **Secondary: B - Cross-layer contract.** Download, provider scheduling, cache
  identity, observability, and admin capacity had no shared normalization/content
  contract.
- **Secondary: D - Test coverage gap.** Reference-cache tests could not prove reuse
  across refreshed references or equivalent normalized images.

### 2. Why earlier work did not remove this cause

Phase 1 deliberately bounded only provider wall-clock time. Phase 2 deliberately
bounded only fetch/provider admission and route priority. Those isolated changes
were valid, but their experiment boundaries left decode/upload safety and content
identity unchanged. The first Phase-3 candidate also showed why a surface fix
would be harmful: unconditional re-encoding increased an invented long screenshot
from about 744 KB to about 1.59 MB and added about 760 ms, so the final design
required byte-identical safe pass-through rather than universal canonicalization.

### 3. Prevention mechanisms

| Priority | Mechanism | Specific action | Status |
|---|---|---|---|
| P0 | Architecture | Focused preprocessing owner plus independent admission | done |
| P0 | Runtime | Hard decoded/output pixel, dimension, byte, and provider deadlines | done |
| P0 | Cache safety | Policy-bound reference/source/normalized identities | done |
| P0 | Privacy | Fixed aggregate stats/metrics/admin; hashes never emitted | done |
| P0 | Tests | Cross-reference reuse, lane direction, policy invalidation, zero-dispatch failures | done |
| P1 | Process | Run invented byte/latency probes before choosing normalization defaults | done |
| P1 | Documentation | Record executable contracts in backend specs and canonical graph | done |

### 4. Systematic expansion

- RapidOCR must consume the same prepared image and preprocessing admission rather
  than decode source bytes through a second unbounded path.
- A future file-ID adapter must terminate at the existing bounded fetch result and
  cannot bypass MIME/byte policy.
- Long-image tiling or semantic multi-crop would create a new fan-out budget and
  must not be mixed into the RapidOCR variable.
- Any future semantic-dispatch cache must include its complete dispatch/prompt/
  model policy and preserve the same direct/background inflight direction.

### 5. Knowledge capture

- Backend directory, error-handling, and logging specs now contain the Phase-3
  ownership, signatures, env keys, error matrix, metrics, admin, tests, and
  wrong/correct examples.
- The repository has no `src/templates/markdown/spec/` mirror, so no generated
  template sync applies.

## Commit / Rollback Point

Implementation commit: `d6bdbc35499da2b8e7a5d60f07dcffee78a749f3`.

Operational rollback keeps the commit deployed and sets both Phase-3 switches
false. Source rollback reverts that exact implementation commit while retaining
the Phase-1 deadline and Phase-2 scheduler commits.

## Next-Phase Gate

The Phase-3 engineering gate is satisfied: deterministic normalization/privacy
tests pass, the controlled online sample stayed well inside the direct
preprocessing budget, and cross-reference reuse was observed with one provider
dispatch. Proceed to local RapidOCR only as a separate variable that reuses this
prepared-image owner. Do not simultaneously add semantic dispatch policy, change
prompts/reply language, add file-ID resolution, or alter participation behavior.
