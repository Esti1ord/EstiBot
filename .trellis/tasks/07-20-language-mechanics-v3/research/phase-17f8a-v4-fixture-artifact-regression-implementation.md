# Phase-17F8A V4 fixture artifact-only regression implementation

## Phase conclusion

A permanent read-only historical regression now verifies the complete committed V4 fixture publication without
importing or calling the spent publisher:

```text
test owner = tests/test_language_mechanics_v4_fixture_artifacts.py
focused result = 9 passed
publisher imports = 0
publisher calls = 0
publisher source-path reads = 0
fixed artifact writes = 0
fixed artifact changes = 0
```

The regression is the only post-publication all-partition fixture reader. A fail-closed collection gate runs before the
pure owner import and unlocks the reader only when this file is the sole explicit pytest target. It therefore does not
enter ordinary development, selection or final evaluator allowlists, even if a broad root accidentally discovers it.

## Goal, hypothesis and scope

### Goal

Pin the exact V4 manifest/development/selection/final/receipt/result transaction and prove that later verification can
detect byte, lifecycle, topology, schedule, isolation, privacy or provenance drift using only read-only fixed evidence,
the pinned canonical decoder and the pure historical fixture owner.

### Hypothesis

If literal filesystem identities, canonical signatures, receipt chain entries, source binding, result linkage, deep
fixture validation and byte-identical pure-owner replay all agree while publisher/runtime/external capabilities are
statically and dynamically unreachable, then the fixed publication lifecycle is reproducible and auditable without
rerunning the spent transaction.

### Scope

Added only:

```text
tests/test_language_mechanics_v4_fixture_artifacts.py
```

No production source, fixture owner, publisher, fixed artifact, runtime, model, search, OneBot/QQ or network path was
modified. Two implementation-test failures are retained separately in Phase-17F8A1 and Phase-17F8A2.

## Baseline, variables and verification conditions

The immutable baseline is evidence commit:

```text
adbd614a90b278ce9d964eb5c8a675dd72da953f
```

The authorized publication source is:

```text
85e1896b6f7639869ee1f15eb455c1e27154b586
```

This phase introduces no treatment variable and computes no language-mechanics effect. Its verification conditions are:

1. exact retained bytes and filesystem identity;
2. exact receipt event/role/source/sequence/chain/signature order;
3. exact result schema/signature/source/provenance and receipt/artifact binding;
4. exact manifest/partition schemas, signatures, topology and schedules;
5. exact zero-count and false-claim maps;
6. cross-partition source-bank and inventory isolation;
7. byte-identical pure-owner historical replay;
8. static and dynamic absence of publisher and external capability edges;
9. aggregate privacy and content-suppression checks;
10. exact-target-only collection before the historical owner import.

Selection and final are read only inside this historical regression. No evaluator, score, contrast, bootstrap, gate or
future authorization is produced.

## Literal fixed evidence

| Role | Bytes | SHA-256 | Git blob | Mode | Links |
|---|---:|---|---|---:|---:|
| manifest | 10993 | `b12c407ac47d2512e2f86ee6f73a420a2ee8575e6305792b2acc1e9ad41820b0` | `1be727c00487806727c1ff198ea3e2ab4a7a033b` | 0644 | 1 |
| development | 701773 | `5eb9ed619fd5e185833c6b5630b1be14f6447997c96dac5beaae0045645791b6` | `369a36dd0f36bc66d674355e3e043aff4ad10bb4` | 0644 | 1 |
| selection | 702726 | `04031b9fef640789f8a806414f2fa06bad87f12dd65f2c89dd6c3bb9e18ec1a6` | `0c0fe7ab2129cd0511352bc7fe152d4969f0f91e` | 0644 | 1 |
| final | 703075 | `573d53354571334b157fca411371092ca99ea6836e6b2595d0149551aed1d1ac` | `f135e97ce4c22b2840d5ff4a0866ad60e4ffdfe1` | 0644 | 1 |
| receipt | 14216 | `4a58f53f8e701dfec4a0735dd474bd3c7ba5c89e62e1c62ffed962040df3b387` | `882f125b6189d313558da72cf15ee36a0db4a86b` | 0644 | 1 |
| result | 2131 | `2b5b939bba5792b457ac3bb77544fb6c7bacfe7a946e732612cd4d96c5e6c18d` | `1d8ce4c07a1e163e1abc7548e73d8ef04e843618` | 0644 | 1 |

The failure target must be absent. Every identity expectation is a test literal rather than a publisher-derived default.

## Receipt and result design

The canonical-only receipt decoder validates each of the eleven independently canonical JSONL lines. It pins every
line SHA-256 and replay signature, then checks the exact event order:

```text
attempt_started
manifest_intent
manifest_published
development_intent
development_published
selection_intent
selection_published
final_intent
final_published
result_intent
result_committed
```

Every line binds the exact preceding line digest, source commit, frozen owner identities, zero-count map and false-claim
map. Intent/published pairs carry identical literal identities. The terminal event binds the actual retained result
bytes. Line hashes, signatures, event roles and identities are literal expectations derived independently from the
committed evidence, not from mutable owner or publisher constants.

The result independently verifies canonical schema/domain signature, authorized source, frozen fixture and publisher
identities, the exact first-ten-line receipt prefix (`12900` bytes), all four actual artifact bytes and the terminal
receipt record. This prevents a self-consistent rewritten result from replacing the retained transaction without also
violating literal file, line, prefix and artifact identities.

## Fixture, topology and construction checks

The regression canonical-decodes all four authored artifacts, validates them through the pure owner and pins the exact
top-level signatures. Each partition remains:

```text
120 cases / 10 groups / 40 sessions / 720 candidates
```

The manifest remains:

```text
development + selection + final
360 cases / 30 groups / 120 sessions / 2160 candidates
conditions = V4_00, V4_10, V4_01, V4_11, V4_X, V4_M
```

All partition names, twelve families, six conditions, total counts and partition-specific context, length,
concise-operation, style-difficulty, uncertainty and proactive/silence schedules are literal expectations. The owner
performs deep case, context, style, condition and partition validation. The test also proves every source-bank digest
family and every text/token/context/profile/semantic inventory digest has three distinct partition values, then
reconstructs the inventories and checks pairwise disjointness. Expected fixed identities never come from mutable owner
constants.

Historical replay is permitted only here. `owner.render_artifacts()` must reproduce all four retained files byte for
byte, and the reconstructed aggregate identities must equal the fixed literals.

## Publisher and external-capability isolation

The regression does not import, call, resolve or open a filesystem path to the publisher. Publisher success-path names
remain a literal forbidden call-edge set:

```text
_publish_to_root
_publish_invented
_run_fixed_publication
main
```

AST checks prove neither the pure owner nor the artifact regression contains a call edge to those functions. Exact
import contracts restrict the pure owner to dataclasses, hashing, regex and the package-relative canonical owner, and
restrict the historical test to its listed standard-library, pytest, canonical-owner and pure-owner dependencies.

During actual owner replay, a guarded import boundary fails immediately on any publisher, runtime, search, OneBot/QQ,
socket, subprocess or HTTP-client import. Replay completed with an empty attempted-import list and the publisher absent
from `sys.modules` before and after the operation. This is stronger than relying on the publisher's disabled constant:
the spent module itself is unreachable, and no publisher source path is opened for static inspection.

Before either research owner import, the module requires the sole positional pytest target to resolve exactly to:

```text
tests/test_language_mechanics_v4_fixture_artifacts.py
```

Broad roots, repository roots and mixed test lists receive a fixed module-level skip. The exact-target predicate is
covered with positive relative/absolute cases and negative broad/mixed cases inside the authorized focused run.

## Privacy, safety, observability and rollback

Manifest, receipt and result are aggregate-only. The regression rejects content-bearing case/style/turn/speaker
containers, V4 group/session/case/member/profile/referent/template token prefixes, URLs, environment/private-path/API-key
markers and prompts. It also extracts every sensitive content leaf from all three fixed partitions and proves none of
those literal values occurs in aggregate evidence.

All owner and publication zero-count keys are exact zero. All language, model, human, real-group, runtime, production,
selection/final and authorization claims are exact false. No real chat, QQ identifier, private input or external evidence
is read. Raw replay comparisons and partition-content absence checks raise fixed content-free codes, so a later
regression cannot print invented fixture leaves into logs or research records.

The publisher remains permanently spent. A later regression failure must be retained; it cannot authorize deletion,
overwrite, regeneration, republishing or relaxed literal identities. Rollback of this test removes only the new reader
and does not change the fixed evidence.

## Commands and results

Initial implementation run:

```text
./venv/bin/python -m pytest -q tests/test_language_mechanics_v4_fixture_artifacts.py
6 passed / 2 failed
```

First corrected run:

```text
./venv/bin/python -m pytest -q tests/test_language_mechanics_v4_fixture_artifacts.py
7 passed / 1 failed
```

Implementation-stage corrected run:

```text
./venv/bin/python -m pytest -q tests/test_language_mechanics_v4_fixture_artifacts.py
8 passed in 5.38s
```

Independent-check first run:

```text
./venv/bin/python -m pytest -q tests/test_language_mechanics_v4_fixture_artifacts.py
8 passed / 1 failed
```

The failure was an AST checker normalization defect for a legitimate package-relative import and is preserved in
Phase-17F8B1. After exact import-contract correction, the same sole target reported:

```text
./venv/bin/python -m pytest -q tests/test_language_mechanics_v4_fixture_artifacts.py
9 passed in 5.68s
```

After the exact gate was tightened to reject node selectors as well as broad/mixed roots, final validation reported:

```text
./venv/bin/python -m pytest -q tests/test_language_mechanics_v4_fixture_artifacts.py
9 passed in 6.03s
```

The independent checker then added direct current-file blob binding for the frozen owner and canonical decoder. Its
first run exposed an over-strict local source-mode expectation (`8 passed / 1 failed`, retained in Phase-17F8B2); the
source-specific regular/single-link/non-executable plus exact-blob correction reported:

```text
./venv/bin/python -m pytest -q tests/test_language_mechanics_v4_fixture_artifacts.py
9 passed in 5.66s
```

The four failures were checker/test-definition findings and are preserved in standalone records. No broad pytest root,
publisher test, publisher command, old sealed reader or V1/V2/V3 future reader was run.

## Known limitations and claim boundary

- This regression proves retained artifact and publication-lifecycle integrity, not mechanics effects.
- Pure-owner replay proves deterministic authored construction, not semantic independence from every unknowable text.
- Selection/final content is visible only to this historical regression and cannot be used by development code.
- No model-generated naturalness, human preference, runtime behavior or production improvement is established.
- The implementation commit is pending; the exact test Git blob and documentation commit must be recorded after the
  parent phase commits this coherent unit.

## Next gate

Named compile, fixed-evidence diff, whitespace and Trellis validation are complete. Commit the implementation plus
independent-check records, then create a separate Phase-17F9 fixture lifecycle completion audit and backend quality/error
spec update. Development evaluator work remains unauthorized until that audit is independently committed.

```text
artifact regression implementation = complete, commit pending
artifact regression independent check = complete, record pending commit
fixture lifecycle completion audit = pending
development evaluator = unauthorized
selection/final evaluator access = unauthorized
```
