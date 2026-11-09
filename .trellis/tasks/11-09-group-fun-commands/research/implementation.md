# Manual daily report and local meme workshop

## Goal and scope

Implement the two user-selected entertainment functions, initially in the approved
Roxy test group. This is a requested product feature phase, not a participation,
OCR or voice experiment. Existing participation, voice/GPU processing, ordinary
chat and proactive/private controls remain unchanged. No scheduled dispatch.

Baseline: current bridge has archive-backed historical queries, draw/speak
commands, safe public-page transport, per-group sends and source invalidation;
it has neither manual fun-report nor meme-template commands. Added explicit
`/日报` (`/daily`) and `/表情` (`/meme`) entry points.

## Implementation and decisions

Reuse current daily JSONL-backed history index rather than introduce storage or
import a bot framework. Calculate statistics in code, sample bounded same-group
messages, validate source references and exact quote attribution. One existing
auxiliary-model call generates prose; local Pillow creates a measured poster.
Unavailable/malformed generation falls back to clearly marked statistics.

Original CPU templates: caption, top/bottom text, surprise, animated head pat and
sign board. Attachments, validated same-group quoted images and public QQ avatars
supply inputs. No third-party assets, package installers or GPU model allocation.
The ideas were informed by the previously reviewed group-daily-analysis plugin
and meme-generator engines; no upstream code was copied.

## Boundaries and rollback

Both commands are default-off with an explicit group allowlist. Model processing
has a separate default-off switch, existing route and normalized usage purpose.
One model request with bounded excerpt/token/time use, no extra tool or search
calls. Binary media follows the existing DNS-pinned public-network boundary;
never protocol-local paths, credentials or redirects. Real threads, active jobs,
input bytes/pixels, output dimensions and request dedup are bounded.

History exclusions, recall epochs, file/repository leases and final send-lock
checks protect source lifetime. Images live only in memory; central outbound
archive keeps normal visible summaries, not base64. Unknown delivery never
causes automatic retry. Clear rollout group config and restart to roll back;
model switch alone preserves local reports and memes. No data migration needed.

## Verification and limits

Invented temporary archives validate dates, group isolation, deletion, recall,
account counts, sample endpoints and exact quotes. Mocked runtime tests validate
entry points, source changes at send, disabled groups, model fallback, quoted
image scope, receipt loss and lack of duplicate sends. Image tests cover all
five templates, malformed inputs, SSRF and redirects. Synthetic posters and
memes were rendered locally and visually reviewed without sending to QQ.

Initial focused suite: 167 passed (fun unit/runtime, history query, draw command,
group draw tools and speak command). Final verification and deployment results
are recorded below when complete. Sample coverage is not full-day semantic
coverage, paraphrases remain model-generated, avatars require public network,
and imported animated images use their first frame.

The initial real-history smoke was blocked by automatic approval review before
execution because the configured auxiliary destination was not explicitly
approved for this data flow. A separate user choice was requested. Synthetic
model validation contains only invented text; no actual history was sent by the
rejected command. Rollout must respect the resulting choice.

## Checkpoint and next steps

No template expansion, scheduling or rollout to additional groups in this phase.
After deployment, user testing can assess report usefulness and preferred meme
templates. Commit identifier and measured checks are attached at finalization.

## Final verification

The user explicitly approved the current auxiliary model destination and the
160-by-300-character excerpt limit. One authorized, no-send real-history run used
37 samples, produced three topics and two source-validated quotes, and rendered
a 258,422-byte PNG in 12.1 seconds. Sources were still valid at completion. No
raw records, labels, prompts or model output are retained in this document.
A synthetic-only provider run completed in 4.9 seconds; a public test-account
avatar successfully rendered a 57,104-byte animated GIF.

The final 190-test combined regression suite passed, including the additional
model-off, account-count and empty-report cooldown checks. Syntax compilation and diff whitespace
checks passed. The two feature gates are configured only for the user-approved
test group, with model use enabled after consent. No trial QQ broadcast occurred.

Post-restart local admin state confirmed the exact approved group-only scope,
model enabled, all five templates, zero active jobs and scheduling disabled.
NapCat was connected and online with a fresh heartbeat and zero event errors.
The deployment's inbound token is unset, so the existing local-only admin
endpoint was used for detailed checks; access policies were not broadened.

Pre-feature source rollback point: `375491d6eed51ab5e4b67a1e730ba84c6ebca239`. Reverting the feature
commit does not touch the separate deployment environment; disable its switches
first. Existing unrelated working-tree edits are intentionally excluded.
