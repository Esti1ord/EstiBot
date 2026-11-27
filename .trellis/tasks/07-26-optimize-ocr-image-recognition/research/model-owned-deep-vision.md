# Model-owned deep vision after a basic Flash observation

## Goal and authorization

Following the one-shot route comparison (`0b582bf`, results `ab7534c`), the user
selected daily DeepSeek Flash plus Terra for deeper inspection and explicitly
assigned that boundary to model feedback. This phase implements that workflow,
not a size/text-count/keyword complexity classifier. It is a new authorized
production route; it does not reopen or relabel prior failed OCR ablations.

## Baseline and variable

Baseline is `ab7534c` plus retained unrelated worktree changes. The existing
direct path can include local OCR while semantic vision continues in background;
no question-aware model action requests a second visual pass. Production image
credentials were recently pasted into key-reference fields and need proper
variable indirection. The treatment is model-owned deep inspection before final
reply, enabled only through `OCR_MODEL_REVIEW_ENABLED` (default false).

Routine image configuration becomes official Flash. The configured secondary
image route becomes the user's Terra relay. `OCR_FALLBACK_ENABLED=false` removes
automatic secondary dispatch; model-owned mode also suppresses that legacy
fallback in code, so basic failure cannot silently authorize Terra. Official
Flash image requests explicitly disable thinking on the exact official host.
Other endpoints/models retain their request options. GPT upstream identity is
not independently certified by a relay alias.

## Implementation and decision ownership

- A focused `vision_review` owner presents the current question, numbered image
  slots and existing observations to the conversation model. It accepts either
  `answer` or `inspect_images` with supplied indices and a focused question.
  The model chooses which evidence is sufficient. No classifier or model-reported
  confidence threshold triggers the tool. Invalid output never invokes a tool.
- Current-event and explicitly quoted images reuse existing group-bound media
  resolution. Arbitrary historical image browsing is not added in this phase.
- Existing local/semantic tasks remain authoritative. After search/memory work,
  review can await those exact tasks for at most four additional seconds and
  consume their cached results. It never starts a duplicate basic vision call.
  The original 1200-ms local prompt-wait contract remains unchanged; total visible
  reply latency can nevertheless increase through this new explicit review phase.
- Planning is at most six seconds. Planning plus inspection share 21 seconds.
  One selected multi-image batch makes at most one Terra HTTP request; no recursive
  recheck or automatic provider fallback. Existing image count, download limits,
  preprocessing and scheduler slots remain in force. Provider timeout is recomputed
  after queue admission. Cancellation propagates and shared basic tasks are shielded.
- Deep inspection fetches originals on demand through the existing recovery path;
  it does not retain a new raw-image cache. Repeated successful deep questions use
  the existing bounded in-memory result cache keyed by group, ordered references,
  current/focused question and recognition policy. Different questions or groups
  do not reuse that result. No archive or generic image description is overwritten
  with a question-specific answer.
- Deep evidence reaches final prompt construction before response generation.
  Failed inspection retains initial evidence and explicitly says the requested
  details were not verified. Terra evidence is untrusted image data, not policy.

## Privacy, switches and observability

No new private-message/proactive participation, group enrollment, raw media
storage, external search content, secret logging or cognitive-memory commands.
Decision logs contain fixed status, image/selection counts and duration only.
Admin distinguishes feature enabled/active and deep-provider readiness. Missing
deep credentials makes review inactive. Shared tests pin the feature off before
loading private deployment defaults; focused tests use mocks.

The original OCR research conditions change when the semantic route changes;
new provider-dependent samples must not be pooled into old frozen gates. Preserve
all prior positive and negative records. Disable provider-dependent Shadow
collection on rollout rather than claim its earlier gates passed. Same-call local
diagnostics and local OCR thresholds are not altered.

## Validation plan and limitations

Synthetic unit/integration checks cover schema, model refusal to inspect despite
complex-looking text, model inspection of simple-looking text, multiple indices,
private/cross-group rejection, cancellation, failure context, no implicit fallback,
batch HTTP shape, exact-host Flash override, group/question/image cache isolation,
reuse of semantic continuation and deep evidence before mocked outbound send.
No QQ test sends or private-image replay. A small invented-only smoke may verify
basic Flash, model decisions and one Terra multi-image request after configuration;
it is not a repeat of the route benchmark or statistical routing calibration.

Model feedback can still miss a need for inspection or request unnecessary work.
Initial generic vision can be confidently wrong; this design does not prove
perfect self-correction. Cached initial evidence and finite budgets trade latency
against completeness. Record live validation and deployment results below.

## Rollback

Disable `OCR_MODEL_REVIEW_ENABLED` to remove review overhead, or revert this task
delta only. To restore the old image models, restore the prior private route values
with proper credential indirection; do not restore literal secrets into env-name
fields. Bridge-only reload must leave NapCat's start timestamp unchanged. Never
reset unrelated worktree changes. Provider-dependent Shadow collection remains
off until its original control conditions are explicitly re-established.

## Verification and rollout (2026-09-22)

Final related regression set: **415 passed in 37.62s**, including the separate
image-memory addition. `py_compile` for touched modules and `git diff --check`
passed. A new invented-only integration smoke made exactly two vision calls:
official Flash single-image success in **0.697s**, Terra two-image batch success
in **2.916s**; every requested invented field was present. No QQ send or private
image replay. This verifies connectivity/request shape, not generalized accuracy.

Private key references were repaired without exposing values; the selected
models are Flash / Terra, implicit fallback is off, model review on, and both
one-hour recognition caches now cap at 2048 entries. Result cap is 6000 chars.
Provider-dependent old Shadow sampling was disabled; historical evidence retained.
Bridge-only reload succeeded: model-review enabled/active/deep-ready, service
healthy, transport connected/online, proactive still off, NapCat start unchanged.

No new Git commit has been made: pre-existing changes overlap runtime/config/test
files and the memory tool owner is pre-existing untracked work. They were retained,
not silently bundled into a new commit. Baseline HEAD remains `ab7534c`; initial
runtime blob `0880a8e129fb688f134df1d96b1e8205e612044c`, conftest blob
`30b4a4851398dc1b40f8749b5797eeee01aaf532`, env-example blob
`7ee07509b27d74846072fecf998bf13e6b171eab` identify the exact pre-task worktree
baseline. Runtime switches provide immediate rollback without resetting other work.
