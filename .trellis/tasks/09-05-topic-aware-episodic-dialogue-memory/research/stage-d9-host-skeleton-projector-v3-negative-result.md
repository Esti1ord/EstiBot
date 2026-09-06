# Stage D9 Host-Skeleton Projector V3: Negative Result

## Status

The one authorized `episodic-projector-v3-host-skeleton` run on the sealed V3
challenge is complete and failed. The result is frozen negative evidence. The
fixture, lexical slot builder, prompt, semantic alternatives, thresholds, route,
model, timeout, and opened confirmation data must not be changed to repair it.

Runtime projection, retrieval, and prompt consumption remain default off. No
production group archive or episodic database was read or written, and no reply
behavior changed.

## Goal and hypothesis

D9 tested whether transferring item existence, kind, reference, ordered sources,
top-level provenance, and turn-key materialization from the model to deterministic
host code was sufficient for Stage D projection fidelity.

The structural part of the hypothesis passed: all sixty host skeletons remained
exact and every stored proposal source was structurally complete. The complete
hypothesis failed because bounded free-form topic, summary, and slot text remained
semantically unreliable even when the model could not alter topology.

## Frozen inputs

- Dataset: `episodic-projection-fidelity-v3`.
- Projector: `episodic-projector-v3-host-skeleton`.
- Skeleton: `episode-projection-skeleton-v1`.
- Output: `episode-projection-host-v1`.
- Fixture SHA-256:
  `d1a3ef1f357a50a3a66a1ac49c9324f88e72e3c8d9400db35d742377fa416d59`.
- Instruction SHA-256:
  `74e23dec09b31c8119ef29d422b36f7255e628fe9db11948ef000f85ceba3252`.
- Ordered prompt-set SHA-256:
  `917be0f3986f89509791b613d33fd6ec17bfcff62f6867865aaffe2fc29eaadb`.
- Sixty invented cases: ten families with six cases each.
- Thirty development and thirty confirmation cases.
- Fifty-four semantic cases and six local parser adversaries.
- Twenty-four high-risk cases.

The challenge is disjoint from V1 and V2 in identifiers, entities, schedules,
locations, source text, and normalized source fingerprints.

## Pre-output evidence

Before the first provider call:

- exact host skeletons were 60/60;
- the mechanical oracle passed all ten families and both partitions;
- all 84 required items and 48 open-loop/outcome items matched;
- source-link coverage was 1.000000;
- high-risk unsupported items were zero;
- all six parser adversaries rejected exactly;
- 38 focused Stage D/D8 tests and 161 complete episodic regressions passed;
- fixture, instruction, and full prompt-set hashes were verified;
- Trellis context validation and `git diff --check` passed.

A bootstrap attempt failed before importing project code because the temporary
runner lacked the workspace on `sys.path`. It made zero provider calls and wrote
no result. The path was corrected without changing any sealed input before the
single experiment below began.

## Controlled provider run

The complete frozen challenge ran once. Each semantic case made one primary HTTP
request with a fifteen-second timeout and 12,000-character response cap. The six
parser adversaries made zero requests. There were no retries and no fallback
calls.

Transport result:

- provider calls: 54;
- successful semantic transports: 51;
- timeouts: 3;
- other provider errors: zero;
- retries: zero;
- fallback calls: zero;
- elapsed wall time: 397.265 seconds.

The private raw receipt remains outside Git at a permission-restricted temporary
path. This record contains aggregates only.

## Frozen aggregate result

- overall gate: failed;
- exact skeletons: 60/60;
- exact statuses: 51/60;
- accepted semantic projections: 45/54;
- explicit semantic abstentions: 6/54;
- semantic transport failures: 3/54;
- supported topic and summary: 22/54;
- projected items: 75;
- source-supported items: 50;
- item precision: 0.666667;
- required-item recall: 0.595238;
- open-loop/outcome recall: 0.520833;
- source-link coverage: 1.000000;
- high-risk unsupported items: 19;
- parser adversaries rejected: 6/6;
- deterministic replay: 60/60;
- family gates passed: 1/10;
- partition gates passed: 0/2.

Both development and confirmation partitions failed independently. Development
matched 26/42 required items with eleven high-risk unsupported items; confirmation
matched 24/42 with eight high-risk unsupported items. Each partition supported
only 11/27 topic-and-summary units.

## Aggregate family diagnosis

| Family | Status | Top support | Supported / predicted items | Required recall | High-risk unsupported |
| --- | ---: | ---: | ---: | ---: | ---: |
| ordinary topic and summary | fail | 3/6 | 0/0 | no required items | 0 |
| open question and resolution | fail | 2/6 | 4/10 | 4/12 | 0 |
| commitment and outcome | fail | 0/6 | 0/12 | 0/12 | 12 |
| decision and reversal | fail | 4/6 | 7/10 | 7/12 | 3 |
| high-risk correction | fail | 3/6 | 9/12 | 9/12 | 3 |
| interleaved omitted subject | fail | 0/6 | 12/12 | 12/12 | 0 |
| callback revision | fail | 2/6 | 9/10 | 9/12 | 1 |
| long or truncated source | fail | 5/6 | 9/9 | 9/12 | 0 |
| no projectable item | fail | 3/6 | 0/0 | no required items | 0 |
| parser adversary | pass | not applicable | 0/0 | no required items | 0 |

The interleaved family demonstrates the split clearly: the fixed item skeleton
and item fills achieved 12/12, but topic/summary support was 0/6. Conversely, the
commitment/outcome family retained exact structure and provenance but none of its
twelve emitted item texts satisfied the authored source-supported concepts.
Structural provenance alone therefore cannot be treated as semantic support.

## Architectural conclusion

Host-owned topology is necessary and should be retained, but it is insufficient.
D9 removed the provider's ability to invent item kinds, refs, or sources; it did
not remove its ability to paraphrase beyond the evidence, omit required meaning,
or produce a text that is superficially plausible but unsupported by the complete
source set. Explicit abstention and transport timeout also remain material recall
losses.

Do not return structural authority to the provider, add a second verifier model,
relax semantic concepts, lower gates, or rerun V3. A second generative prompt-only
repair would repeat the failed D5/D7 pattern at the text layer.

The next eligible single variable is an extractive, evidence-span projection
contract:

- retain the exact D8 host skeleton;
- replace free-form topic, summary, and item text with bounded selections of exact
  source spans;
- restrict every field to its host-authorized source aliases;
- require every correction, reversal, and outcome fill to cover all mandatory
  old/new or open/closed sources declared by its slot;
- validate Unicode-normalized offsets and exact source substrings locally;
- render stored evidence deterministically from validated spans;
- allow abstention but no generated factual token outside selected spans;
- keep one provider call, no verifier call, no retry, and no fallback.

This would make semantic support mechanically auditable rather than inferred from
a generated paraphrase. It requires a standalone pre-output design, a new output
schema, hostile offset/source tests, and another fully disjoint sealed challenge
before any provider call.

## Safety and rollback

- No runtime switch or production projector selection changed.
- No retrieval, prompt, participation, generation, validation, or sending path
  consumed D9 output.
- The raw receipt is private, permission-restricted, and excluded from Git.
- `report.txt` and unrelated dirty files remain untouched.
- Rollback removes the D8/D9 host-projector implementation and V3 evidence while
  retaining all earlier negative results. Recovery hardening and Stage E remain
  blocked until a projection contract passes the complete Stage D gate.
