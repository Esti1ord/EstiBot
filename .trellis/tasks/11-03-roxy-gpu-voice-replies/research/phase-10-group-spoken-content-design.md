# Phase 10: Group spoken-content design review — 2026-11-03

## Status and scope
Design only; no runtime edits, deployment or group send. The operator requested
review of test-group history before deciding how spoken replies should differ
from written replies. A clarification is pending because the earlier designated
legacy group and the configured controller test group are different. Findings
here apply only to the earlier explicitly designated legacy group; they must not
be transferred to the controller group without reviewing its own context.
Baseline is 62d0bd8; latency evidence is recorded separately in phase 9.

## Evidence reviewed
Read local archive coverage for the latest seven calendar days, the most recent
three days of contiguous conversation, selected earlier bot-response windows and
the designated group's existing persona. Sampling gives qualitative context,
not a representative topic-frequency estimate. Do not publish message text,
member identities, message identifiers, links or private role contents here.
No group history was submitted to a separate provider during this review.

The reviewed conversations combine informal recurring-member chat, playful
teasing, affection and character interaction, hobbies/media, everyday choices,
study/work discussion and occasional informational questions. They also contain
images, quoted conversations and topic changes. Some prior bot replies overexplain
banter, add unsolicited advice or take exaggerated statements literally. Prior
answers are behavioral evidence, not verified facts or a style gold standard.

## Current executable behavior and gaps
- The same answer conversation already produces a separate Japanese script.
  Model policy currently allows voice only for an explicit current request.
- Delivery supports text OR voice. The spoken script replaces the written draft
  as the actual accepted reply candidate. It is not a second message appended to
  the written answer. Ordinary written reply language remains independent.
- A voice reply currently cannot also use quote or mention delivery. This matters
  for fast multi-member conversation; do not silently address the wrong person.
- The controller route is explicitly excluded. Enrolling that route would require
  a separate integration, not just changing the group allowlist.
- Group voice is disabled; speech worker is not installed as a resident service.

## Proposed content ownership
Keep the existing participation decision, addressee and accepted facts fixed.
Let the answering model determine the communicative purpose from the current
message, its quote, relevant immediate context and the group's role. Spoken
wording is a separate Japanese realization of that purpose, not a sentence-wise
translation or a compulsory summary of the whole written answer. Do not introduce
a new intent classifier, keyword router or additional translation model call.

For example, acknowledgement, light teasing, mild embarrassment and encouragement
can be brief spoken turns. An explanatory text can preserve names, comparisons,
numbers, evidence and conditions in a form that remains easy to inspect. Role
personality should influence phrasing without forcing a magic metaphor, lecture,
stammer or expression of embarrassment into every reply. Warmth is not permission
to invent intimacy, mutual history, relationship status or promises.

Use natural Japanese sentence structure and readable names. Prefer one compact
conversational beat; roughly 5–15 seconds is a listening target for casual turns,
not a hard sentence count or an instruction to crop necessary content. A specific
request for a longer spoken answer can justify longer content within existing
service limits. No stage directions, URLs, Markdown or spoken metadata labels.

## Proposed modality choices for review
| Mode | Content role | Deployment implication |
|---|---|---|
| Text | Full useful reply, especially inspectable facts and instructions | Existing default |
| Voice | Self-contained Japanese conversational answer or explicitly requested spoken explanation | Existing alternative-output path |
| Text plus voice | Useful written answer plus a brief Japanese reaction with the same intent and stance | New optional capability; not implemented or enabled |

The combined mode may suit this mainly Chinese-writing group: readers keep the
useful information while listeners hear the character's reaction. It should be
selected only when each component adds value, not appended to every answer.
The operator has not yet selected combined delivery over the existing alternative
mode. Plain voice should not require understanding missing unsent text. Combined
voice should not introduce unsupported facts, contradict written uncertainty or
amplify a mild statement into a promise. Exact details belong in accessible text
when translating them into a short voice would lose essential meaning.

These are model-facing decision guidelines, not hard-coded topic vetoes. Speech
modality must not create a new opportunity to speak or override a silence decision.
The current explicit-request-only rule stays in place until a different selection
policy is chosen for the scoped deployment.

## Implementation path after the design decision
1. Confirm the target group and whether initial delivery remains text-or-voice or
   includes the proposed combined mode. Preserve that group's persona and route.
2. Update the voice-specific model policy using this group's conversational needs.
   Prepare invented dialogue cases representing the observed interaction types.
   Ask the model for paired text/spoken outputs; human review checks intended act,
   Japanese naturalness, addressee, stance, factual consistency and redundant speech.
3. If combined delivery is selected, add an explicit delivery mode and independent
   accepted text/script fields. Run existing guards on both; editing either must
   not synthesize a stale draft. Keep actual text and synthesis transcript bound
   to the corresponding sent messages in history/archives.
4. Specify paired-send behavior before implementation: text may be delivered first
   and audio follow after synthesis, but failed or uncertain audio must not resend
   the already delivered text. Recall, source invalidation and enrollment checks
   apply to each send; retain group isolation and existing durable receipt rules.
5. Prepare the resident GPU worker to remove per-request load time, then enable
   only the confirmed group for a small explicit-request trial. Verify real input
   to receipt latency, recipient comprehension and interruption behavior. Do not
   infer rollout readiness solely from earlier manual private playback.

## Review gates and rollback
This phase changes no code, persona, model, switches or send behavior. No new
automated tests are warranted for a design-only review. The current alternative
delivery remains the rollback baseline. Stop at this content/modality decision
before introducing combined sending or automatic voice selection. Later tests
must cover each mode, invalid scripts, failed/uncertain second delivery, actual
history/transcripts, recall races, group exclusion and Japanese-only synthesis.
