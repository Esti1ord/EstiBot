# Uniform image access and recent-image follow-ups

Date: 2026-10-12

## User request and scope

The user requested image functionality for all connected groups without separate
group permissions, and explicitly rejected a more elaborate failure-reason
workflow. This implementation removes image-specific enrollment and connects
recent images to the existing answer tool. No failure-state classifier, new
planner, group-tone behavior or unsolicited speech was added.

## Baseline and design

The baseline exposed current and directly quoted images, while background OCR
used a separate group list. Image storage inherited episodic-memory permissions.
Follow-ups could have image placeholders in history but no selectable originals.
A successful deep observation could exist without an eligible text episode.

This is an engineering correction, not a controlled one-variable model-quality
experiment. The existing models, endpoint owners, provider deadlines, queues,
credential handling and native reply mechanism remain the baseline owners.

## Implementation

- Ignore legacy `OCR_CONTEXT_GROUP_IDS` in code and remove it from deployment
  configuration. All incoming connected groups use the same background access.
  Group message admission and group-local storage still establish data ownership.
- Image storage/source binding and native `search_images` availability no longer
  inherit text-memory group/learning permissions. Historical observation searches
  still require valid source records; that is record validity, not group enrollment.
- `reply_images.py` builds one directory from current, quoted and recent image
  references in the frozen group snapshot. It preserves authors and chronology,
  deduplicates references and exposes up to 32 directory slots. Per-message
  extraction defaults to eight images. Shared records can append their slots.
- A text-only follow-up can select multiple original images using the existing
  `open_images` tool. Source keys refer to original posts rather than the asker.
- Already stored successful observations associated with actual recent image
  messages accompany the directory, independently of text-episode assignment.
  At most eight applicable observations / 10,000 prompt characters are projected.
  Source messages containing multiple images remain labelled as message-level
  evidence, rather than claiming an ambiguous observation belongs to one image.
- The context cache continues to omit expiring media references. Restored image
  placeholders remain selectable; on explicit tool selection, NapCat `get_msg`
  recovers the originals and verifies message, group and author. Several images
  in one message share one lookup. No eager recovery of every prior picture or
  new raw-image disk store is introduced.
- Cached ordinary observations are reindexed to the actual directory slot.
  Admin reports uniform connected-group scope and recent-image selection.

## Boundaries and performance

Private messages and proactive speech remain disabled. Uniform image access does
not merge group histories. Withdrawn messages are pruned from queued snapshots
by the existing recall owner and are absent from later image directories. Provider
requests retain existing time/cost fuses and credentials protections.

Ordinary replies acquire no additional model-planning request. Reading old image
posts after a restart adds a NapCat lookup only if the model selects them.
Background image work now covers more groups, so aggregate recognition traffic
can increase. Reusing recent observations can avoid repeated inspections; this
has not been measured as a statistical latency improvement.

## Verification

Final related regression suite: **403 passed**, with the existing Starlette
deprecation warning. It includes all-group and recent-image scenarios, reply
actions/mechanism, image memory/search, vision review, OCR, shared messages,
answer tools, direct inflight, traces, model editing, admin and reverse-WebSocket
runtime. Compilation and diff-format checks passed.

New tests exercise separate-image posts followed by a text-only comparison,
correct original authors, current/quoted priority, newest chronological window,
legacy group-list bypass, storage independent of episode permission, independent
image-search availability, multi-group inspection, frozen context despite later
posts, successful evidence reuse without episode assignment, recall pruning,
restart recovery, multi-image positions and rejected wrong-group/wrong-author
recovery. All provider results are invented/mocked and no QQ send is performed.

An additional pre-existing group-isolation module reported three failures:
two old persona/profile rendering expectations and an old proactive-route
expectation. An isolated process executed the exact pre-change runtime from the
backup with the same tests: the same three failed and six passed. These failures
are retained as baseline evidence, not hidden or fixed by unrelated changes.

No private image was replayed to a provider and no live vision-quality benchmark
was run. A standalone read-only transport probe did not run: the script assumed
an explicit direct HTTP configuration key, while production uses the existing
reverse-WebSocket owner. This is a verification-script limitation. Mocked recovery
tests and the prior successful production deep read verify their respective paths,
not a new live `get_msg` probe.

## Deployment and rollback

Pre-change file backup: `/tmp/esti-open-vision-before-ccd8pi1q`, including private
environment configuration. A scoped review patch excludes that environment file
and unrelated pre-existing worktree changes. No blanket staging or commit is done.

Deployment enables ordinary/background/deep images and image storage globally,
removes the old image group list, and restarts only the bridge after its reply
queue is idle. Deployment results are recorded below. NapCat and login behavior
remain untouched. Rollback restores only files modified in this step plus the
previous private image settings, then restarts the bridge when idle; do not reset
the dirty workspace or unrelated configuration.

### Deployment status

Deployment was rejected twice by automatic approval review. The reviewer requires
explicit user authorization for all connected groups' image payloads to reach the
configured DeepSeek Flash and Terra destinations, beyond the general request to
open image functionality. A read-only comparison established that these external
routes were already enabled and no vision endpoint, model or credential had
changed; the second review still rejected the same deployment. A specific user
confirmation has been requested. No workaround, indirect deployment or restart
was performed; private configuration remains identical to the pre-change backup.

Authorization-check summary: `/tmp/esti-open-vision-authorization-check.json`.
Review/rollback patch: `/tmp/esti-open-vision-review.patch`, excluding environment
credentials. The implementation is ready, but cannot be described as live until
that confirmation is received and deployment health checks pass.

## Production activation after explicit confirmation
The user confirmed all-group image egress to the existing basic and deep vision
providers. Deployment together with uniform group capabilities succeeded: bridge
healthy, QQ online, NapCat unchanged, all-group image memory/deep review active,
recent images selectable. Provider routes and credentials remain unchanged.
See uniform-group-permissions.md for final deployment and rollback evidence.
