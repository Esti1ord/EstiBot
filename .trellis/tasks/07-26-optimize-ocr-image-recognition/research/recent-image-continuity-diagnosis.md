# Recent image follow-up continuity: production diagnosis

Date: 2026-10-12
Scope: read-only diagnosis requested by the user. No provider requests, QQ sends,
runtime changes, database writes or service restart were performed.

## Finding

The latest multi-image follow-up failure is primarily an image-reference and
evidence-continuity defect. One explicitly quoted image was successfully inspected
by the configured deep tool; adjacent text-only follow-ups had no selectable image
directory and no advertised `open_images` tool. Empty image-memory queries were
then incorrectly described as blank images or transport failures.

This evidence does not establish visual recognition accuracy against the original
pixels or the health of every media URL. No private images were replayed. The
successful tool result verifies that this specific inspection path returned usable
content; it contradicts the blanket claim that all images were unreadable.

## Production evidence

Four nearby reply transactions were compared using receive, context, first model
request, tool result, draft, editor and final validation records:

| Transaction | Selectable images | Image tool advertised | Observed behavior |
| --- | --- | --- | --- |
| Text-only availability follow-up | 0 | No | Empty image-memory query; claimed an unreadable image/channel |
| Direct quote of an image | 1 | Yes | One successful deep inspection, approximately 5.05 seconds |
| Request to combine with another preceding image | 0 | No | Two empty image-memory queries; claimed the other image failed to load |
| Later two-image availability follow-up | 0 | No | Empty image-memory query; contradicted the previous successful read |

The first requests still contained five or six chronological image placeholders.
Those are evidence that the conversation references image messages, but are not
selectable media handles. The preceding images were still within prompt history,
so history eviction alone does not explain these failures.

Effective admin state showed image reading, image memory and the deep provider
active. The affected group was outside `OCR_CONTEXT_GROUP_IDS` in the current
configuration. This explains the absence of routine background observations for
that group; global enablement is not effective per-group enablement.

Read-only database checks found ten stored image observations in this group,
including the newly successful deep result. Its sole source key was absent from
`episode_turns`. Only two of the ten observations passed current episode-source
eligibility, and both were older than the follow-up's three-day window. The fresh
deep result was therefore stored but unavailable to `search_images`.

## Code attribution

- `runtime.remember_message` retains `media_refs` in the group-local recent
  message record, separately from the text placeholder.
- `runtime.media_refs_for_event` enumerates only the current event and explicitly
  quoted messages. `generate_direct_agent_reply` uses that collection for image
  indices; recent-history images are not added. `answer_tools` does not advertise
  image inspection when no references are available.
- `runtime.ocr_context_enabled_for_group` applies the explicit background group
  scope independently of the global image-reading switches.
- `runtime.persist_image_results` stores a successful observation under original
  source-message keys without independently registering those sources as eligible
  episode turns.
- `memory_tools.search_images` obtains eligibility exclusively from
  `repository.history_sources`, and `ImageMemory.candidates` discards every row
  with an absent source. The affected source is actually absent, rather than merely
  disabled or out of the date range. The exact reason that this particular message
  was not admitted into episode storage was not reconstructed; do not label it a
  proven segmentation rejection.
- Tool output explicitly distinguished an empty memory query from proof that an
  image had never been sent. The answer nevertheless inferred image blankness,
  download failure and random channel behavior without a fetch/vision error in
  those failed transactions. The existing model editor retained those claims.

## Recommended implementation order

1. Build a group-local selectable image directory from the frozen reply snapshot,
   including current, quoted and recent image references, with message ownership,
   order and relation. Let the answering model select the actual images; do not
   guess the intended previous image by simply choosing the globally last image.
   Resolve selected originals on demand, preserving current cost/time bounds.
2. Preserve successful image evidence and original source association across
   follow-ups. Decouple image-source availability from whether the text episode
   segmenter assigned that message. Reuse archive/source validation and deletion
   semantics rather than removing eligibility checks or resurrecting deleted
   records. Distinguish a question-specific deep observation from generic image
   evidence. Background recognition for more groups is an independent cost choice,
   not a prerequisite for on-demand inspection.
3. Expose precise evidence states to the answer and existing editor: message
   reference known, not yet inspected, successful observation, download failure,
   recognition failure, or memory query with no match. An empty image-memory
   result cannot become a claim that the picture is blank or QQ transport failed.
   A previously successful observation remains usable unless a concrete reason
   invalidates it.

Relevant regressions should reproduce two separate image posts followed by a
text-only question, quote of a bot answer about an image, inspection of two images
from distinct authors, successful inspection without episode assignment, repeated
follow-up reuse, withdrawal/deletion and group isolation. Use invented fixtures;
never validate by sending synthetic QQ messages.

## Local evidence and limits

The contentful diagnostic subsets are retained only in local temporary files
`/tmp/esti-latest-vision-traces.json` and
`/tmp/esti-today-vision-traces.json`, with restricted file permissions. This record
contains no raw chat text, prompts, private identifiers, source keys, media URLs or
credentials. No code changed, so no implementation test or reliability/latency
improvement is claimed. The existing deployed speech refactor remains in place.
