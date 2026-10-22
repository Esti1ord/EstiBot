# Model-owned deep vision

## Scope

After existing basic/local OCR and direct memory/search, let the conversation
model decide whether selected current/quoted/recent images need a deeper visual pass.
No keyword, dimension, confidence or image-density complexity threshold.

## Signatures

- `vision_review.review(question, overview, image_count, *, decide, inspect)`
- `answer` or `inspect_images` with `images: list[int]`, `question: str`.
- `OpenAICompatibleVisionProvider.recognize_images(images, *, prompt)` batches
  selected image_url blocks in one request; recognize_image delegates to it.

## Contracts

`OCR_MODEL_REVIEW_ENABLED` defaults false. Primary canonical image route is basic;
secondary canonical image route is explicit inspection. Model-owned mode prohibits
automatic secondary fallback after basic failure. No original-image disk store.
Existing basic tasks may be shield-awaited for 4s; planning at most 6s, planning
and deep inspection together at most 21s, one batch/turn. Request deadline is
recomputed after scheduler admission. Deep cache includes group, ordered refs,
question and provider policy. Official Flash host/model gets thinking disabled;
other hosts/models are unchanged.

All connected groups have the same image access. `OCR_CONTEXT_GROUP_IDS` is a
deprecated ignored setting, including when it contains an old nonempty list.
Image storage and `search_images` availability do not inherit episodic-memory
group or learning permissions. Group-local data ownership remains unchanged.
The native answer directory includes current, quoted and recent images from the
frozen conversation snapshot, preserving original authors and chronological
order. The directory retains up to 32 images, independently of the per-message
extraction limit (default 8); inline shared images can add their own slots.
Existing successful observations for those actual recent source messages are
usable without requiring episode assignment. The editor consumes the resulting
draft as before; no additional model planner or failure-state taxonomy is added.
Restart-restored image placeholders remain selectable. Only an explicit image
tool selection reads their original message through NapCat `get_msg`, verifies
group/message/author, and recovers the selected image positions. Several images
from the same message share one lookup. No eager per-image HTTP hydration or
additional original-image disk store is added.

## Validation/errors

No images / disabled / private / wrong group / missing secondary credentials:
no planner/tool. Invalid schema, bool/out-of-range indices or extra fields: no
tool. Planner failure: keep overview. Deep failure: keep overview with explicit
unverified-detail note. Propagate cancellation; do not cancel shared basic task.

## Cases

Good: model requests one pair of images to compare arrows. Base: sufficient
overview -> answer without Terra. Bad: a provider error silently calls Terra or
a returned URL/path is treated as a tool parameter.

## Tests

`tests/test_vision_review.py` verifies parsing, model-only decision ownership,
one batch, deadline/failure/cancellation, scoped provider options, cache isolation,
shared semantic reuse and deep evidence before mocked send.

## Wrong versus correct

Wrong: classify a large image as complex and always invoke the secondary model.
Correct: expose available evidence and image slots; dispatch only an explicit
validated model inspection action bound to those slots.
