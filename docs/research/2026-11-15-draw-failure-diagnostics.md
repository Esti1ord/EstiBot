# Image response diagnostics and authorized failed-request replay

## Scope and baseline

The user requested safe error classification/recording followed by retries of
five failed drawings. Baseline `3fbf501`. No change to models, generation
parameters, refinement policy, review, timeouts, quotas, participation or queues.

Historical failures: two HTTP 200 responses rejected at `response_shape`, and
three HTTP 400 responses. Historical raw provider bodies and final refined
prompts were not retained. Original `draw` tool descriptions are recoverable
from existing private per-group traces; no other conversation is needed.

## Implementation and boundaries

- Add fixed-label provider-error/response-format/image-shape/field/stage
  classification. Existing usage records and safe runtime-stat projection carry
  the labels; no schema migration or raw response persistence.
- Error bodies have a 64 KiB / five-second diagnostic read cap. Preserve known
  HTTP failure when diagnostics are unreadable. Keep the image generation's
  existing no-total-deadline behavior and network inactivity bounds.
- Reuse the network exception classifier. Keep HTTP 200 invalid-image accounting
  distinct from valid images through `response_state` and new structure labels.
- No automatic retries, content edits, URL downloads or fallback image route.

## Verification

243 relevant tests passed in 15.07 seconds with the deployed patched SQLite.
Coverage includes diagnostics, generation, transport deadlines, review, context,
group tools, quotas, delivery grounding, usage and runtime-stat sanitization.
Changed modules compile; `git diff --check` passes. Full repository suite not run.

## Replay protocol

Exactly one retry per recovered original description, in chronological order,
sequentially, using current configured refinement/review and generation. This
is not a byte-identical replay of the lost final prompt: refinement runs again,
without extra group history. Sources are read from the existing per-group trace;
identifiers and descriptions are excluded from this report. No QQ delivery or
user quota mutation. Actual calls enter the normal content-free usage ledger.
Successful decoded images and a content-free result manifest are saved only in
a private local diagnostic directory. Do not rewrite rejected content or retry
again to obtain a successful outcome.

## Replay results

| Case | Actual image retry | HTTP | Safe category | Image duration |
| --- | --- | --- | --- | --- |
| 1 | Failed; JSON error envelope, no image array | 200 | policy_rejection | 36.88 s |
| 2 | Failed; JSON error envelope, no image array | 200 | policy_rejection | 35.13 s |
| 3 | Valid image saved locally | 200 | none | 22.22 s |
| 4 | Rejected | 400 | policy_rejection | 2.60 s |
| 5 | Rejected | 400 | policy_rejection | 2.96 s |

Case 3 initially exhausted the unchanged ten-second preparation budget before
any image call. One additional preparation attempt succeeded, followed by its
only image-generation retry. Total actual image calls: five; preparation calls:
six. No second image attempt was made for any rejection, and no rejected request
was edited to seek acceptance. All original descriptions were reviewed and
refined by the existing pipeline; final prompt variability is uncontrolled.

The HTTP 200 response-shape failures are now attributable to provider policy
errors wrapped in a successful HTTP status. Two reproduced HTTP 400 failures
also explicitly indicate provider policy rejection. No specific trigger or
original third-request 400 explanation can be established from this replay;
that request succeeded after new refinement. This does not prove a permanent
ban, a particular keyword cause, or that the provider's rejection is justified.
One decoded image and content-free manifests remain local; nothing was sent
to QQ and no user daily drawing quota was modified.

## Rollout and rollback

Commit the scoped repair after review and restart only the bridge when ordinary
reply/media jobs are idle. Preserve unrelated working-tree edits. Revert this
repair commit to remove the diagnostic fields; existing old/new ledger records
remain compatible. A probe success does not establish all future requests work.

Deployment completed at 22:33:50 CST on 2026-11-15, implementation `dee44b6`.
All reply/media jobs were idle before the bridge-only restart. Health, confirmed
QQ online/fresh heartbeat, zero event errors and empty reply queues passed.
Rollback: revert `dee44b6` and restart the bridge when idle; preserve unrelated
working-tree changes. No NapCat, model credential or host-network change.
