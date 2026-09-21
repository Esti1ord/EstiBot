# Joint image-memory retrieval

## Goal, authorization and baseline

The user prioritized retrieval by time, uploader, conversation topic and image
content. This phase changes retrieval only: no new recognition/model calls,
provider switch, automatic image scope expansion, embeddings, corrections or
trusted-fact writes. Prior image memory is deployed on the existing worktree;
HEAD is `ab7534c`. Exact initial owner blobs: image memory
`357e27b75a47a1ad190f4a49d9481ac00319b8b7`, memory tools
`f8e1fddef648826f201b3a39340652d88d92118f`.

Hypothesis: verified original captions and bounded temporal neighbors recover
images whose visual description omits the topic word, while same-source time and
uploader filters reduce wrong-image matches. The baseline searches only image
body/question and has no nickname support; date-only filters use UTC.

## Treatment and data flow

The model-owned `search_images` tool now accepts optional query/topic/speaker,
days/hours, after/before, and relevance/recent ordering. Image calendar dates are
Asia/Shanghai; `local_date` and timezone are provided to the planner. Original
history-search dates retain UTC compatibility. All supplied filters intersect.
Image time is original-message time, not OCR creation/completion time.

Read fresh eligible episode sources (up to 50000), load unexpired image rows,
select date candidates, then join only their original source turns and at most
two eligible neighboring turns per side within 120 seconds. Reuse the existing
four-second/64-MiB digest-verified archive reader, including per-loop source cache.
No archive or image-database schema changes, backfill, or copied persistent chat.
Existing image rows benefit immediately when their verified archive is available.

Match literal AND/OR/exclusion queries against image/question, source captions and
nearby text. Rank exact image matches above caption matches, then nearby clues;
tie-break by original source time. A batch must retain all source eligibility,
and at least one original source must satisfy both date and uploader conditions.
Nickname matches do not collapse distinct speaker keys. Temporal neighbors are
explicitly uncertain context, never assertions of shared topic or uploader identity.

Return at most eight candidates/8000 characters, distributing the budget across
candidates instead of allowing one long OCR to consume it all. Matching excerpts
can come from late text. Existing planner-selected evidence cap still applies.

## Privacy, degradation and rollback

No raw images, remote calls, QQ sends, new persistence, credentials or content
logs. Existing expiry/capacity remain unchanged. Missing archive metadata allows
visual-only results with an incomplete-coverage warning; cannot infer nicknames.
Deleted/ineligible original or nearby sources are excluded on each tool call,
including cached metadata. Multi-source observations require all source owners.

Rollback restores the two exact initial owner blobs and removes only the new
search helper, then reloads only the bridge. No data migration reversal required.
Keep unrelated worktree changes intact. Prior failed OCR experiments stay frozen.

## Validation and limitations

Invented, private temporary archives and real episodic repositories cover joint
filters, local midnight, original vs storage time, nearby-window bounds, source
deletion after cached lookup, duplicate nicknames, group isolation, unavailable
archive metadata, relevance/recency, invalid fields, model action allowlists,
long-result diversity, restart with byte-identical image storage, late matching
excerpts and multi-source time/uploader binding. No natural-traffic accuracy claim.

Temporal context can include unrelated conversation, so results retain explicit
labels and evidence for model inspection. Nickname changes and duplicate names
remain ambiguous; no identity guessing. No embedding semantics: the model may
reformulate queries. Read budget/source count can limit coverage and are disclosed.
Final regression, commit and bridge-only readiness results are recorded below.

## Validation results and rollback checkpoint

The related OCR/memory/reply-chain suite passed **431 tests in 38.32s**. After
adding the real runtime-orchestrator joint-retrieval integration case and final
wording fixes, the focused suite passed **49 tests in 1.76s**. Compilation and
`git diff --check` passed. No separate repository lint/type-check configuration
was found. Initial invented fixtures incorrectly seeded one episode twice and
created a nested archive parent with non-private permissions; those fixture
errors were corrected without weakening production validation.

Baseline commit **`e975efc`** captures the previously deployed image-memory owners
and their tests, without changing the running worktree. The next implementation
commit contains only the retrieval diff, helper, tests and contracts. This is
scoped source capture on the existing deployed runtime: unrelated prior runtime,
episode/archive and deployment changes remain uncommitted and are not silently
bundled. Restoring the two owners from `e975efc` rolls retrieval back without
deleting image rows or changing recognition/model routing.

## Deployment

Implementation commit: **`df91356`**. Bridge-only reload completed successfully;
service active/running with zero exit status, admin healthy, image memory enabled,
model-owned recall and all-group memory enabled, OneBot connected/online, proactive
disabled, and NapCat start timestamp unchanged. No .env changes, QQ test sends,
private-image replay or live archive mutation were needed for this phase.
Natural-traffic retrieval quality remains to be observed; these checks establish
mechanical integration and readiness, not an accuracy estimate.
