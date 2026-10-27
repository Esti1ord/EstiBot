# User-reviewed development labels: findings and unresolved contracts

Date: 2026-10-27. Follows `conversation-loop-real-context-review.md`.
This is a review analysis, not a new runtime experiment or confirmation result.

Current status: the user resolved the rule and score questions later on
2026-10-27. See the resolution below; the earlier pending observations record
the initial review, not outstanding requests for approval.

## Provenance and validation

The user reports completing the 24-case local form. The form explicitly records
an AI-assisted initial draft followed by the user's review and amendments. Treat
it as user-reviewed development guidance; do not describe it as independent,
multi-reviewer, blind human annotation. Historical outputs were visible and
several cases overlap, so this set is not unseen confirmation material.

JSON parsing, case-ID order and focal-source alignment pass. All 24 cases have
participation judgments: 14 speak, four either, five silence and one uncertain.
Context is sufficient for the stated judgment in 18 cases and insufficient in
six. Insufficient context for factual/visual verification does not necessarily
prevent judging the conversational action.

Revalidated 530 distinct exported source rows against current original row
fingerprints, group binding, recall records and the episodic deleted/disabled
overlay: zero mismatches or ineligible sources. Raw labels were not modified.
Local machine-readable audit: `reports/conversation-real-context-review/review-audit.json`.
The audit binds the reviewed file hash and is explicitly not a human-label file.

## Applicable historical judgments

Only 21 cases contain a specified historical bot output. Within those cases:

| Field | True | False | Unrated |
| --- | ---: | ---: | ---: |
| Reply/action appropriateness | 10 | 10 | 1 |
| Recipient correctness | 18 | 0 | 3 |
| Content/factual-condition preservation | 7 | 6 | 8 |

These are descriptive counts from purposeful development selection, not overall
bot performance, new-candidate results or rollout evidence. Recipient correctness
is scored separately from unnecessary participation; the absence of false labels
there does not establish general recipient accuracy. No naturalness mean is
reported while the scale interpretation is unresolved.

## General design implications

1. Address interpretation and participation value must remain separate. An
   indirect discussion involving the bot can welcome an opinion or joke even
   when the grammatical addressee is someone else. Conversely, an unexplained
   name or acronym in someone else's conversation is not an automatic request
   for the bot to interrupt with a clarification question.
2. A bodyless real mention is an invitation to inspect preceding conversation
   and find a suitable contribution, not a normal-path instruction to emit an
   isolated greeting. It still does not impose a fixed topic or recipient.
   Minimal acknowledgment remains a distinctly counted failure fallback rather
   than a preferred successful response.
3. Quote and follow-up continuity should carry the original question, subject,
   destination and conditions through later turns. Do not replace an explicitly
   quoted question with the most recent neighboring topic or defend a prior
   statement instead of answering the user's follow-up.
4. Appropriate length follows the social action and prior exchange. A request
   for an opinion after a summary, casual choice, compliment or closure generally
   does not call for another explanation report or fresh advice.
5. Preserve who said what and how certain it is. Future possibilities are not
   established habits; different participants' plans and emotional histories
   cannot be merged. Subjective reactions need not become factual claims, and
   empathy should not become confident diagnosis of an absent person's motives.
6. Self-explanations require evidence too. A prior generated claim about why the
   bot answered strangely cannot independently prove its earlier intention,
   image access or tool execution.
7. Missing visual/external evidence should be scoped to the judgment that needs
   it. It is neither proof of fabrication nor a reason to block every light
   conversational action. Preserve the reviewer's ability to leave factual
   scoring unknown while judging interaction quality.

These implications guide the next isolated change. They do not authorize
enabling proactive speech, changing production scope or combining participation,
source interpretation and language changes into one unmeasurable treatment.

## Clarifications and non-destructive handling

- `real_11`: the prose explicitly supports participation despite indirect
  address; this is not a contradiction to correct into silence. Its empty action
  and recipient lists do not authorize inventing human labels. It has no supplied
  historical output, so its false historical-appropriateness value is preserved
  in the form but excluded from the historical-output denominator.
- `real_19`: the example field contains the literal string `null`; interpret
  this as no example supplied, not text to train or send. The original remains.
- `real_20` and `real_24`: naturalness is 0 and 4.5 respectively, outside the
  documented integer 1–5 contract. Preserve both rather than clamp or round.
  The user has been asked whether to retain them as qualitative development
  feedback or revise them to the stated scale.
- `real_14`: a note proposes silent compliance with explicit stop requests even
  under real mentions. This changes the previously explicit real-mention speech
  contract. The user has been asked to choose between retaining one brief
  acknowledgment followed by stopping and adding the silent-stop exception.
  Until answered, the existing mandatory-speech contract remains unchanged.

## Status and next step

The review supplies useful user preferences; it does not make the earlier C/C1
candidate semantically accepted. Resolve the explicit rule choice before freezing
behavior that depends on it. Use the reviewed source/continuity and interaction
failures to define the next single-variable implementation and its tests. Preserve
separate denominators, missing evidence and AI-assisted annotation provenance.
Do not substitute a preference summary for a completed improvement or a passed
fresh confirmation gate.

This turn changed no runtime code, raw human labels, source conversations,
provider routing, deployment configuration or service state. No external model
requests were made. Verification was local source/form consistency checking;
the runtime suite was not rerun for this documentation-only analysis.

## User resolution (2026-10-27)

The user explicitly retained mandatory speech for real platform mentions. The
complaint concerned inappropriate unsolicited intervention, not a request to
disable responses to real mentions. Do not add a silent-stop exception. In that
specific interaction, a brief acknowledgment followed by stopping unsolicited
intervention remains appropriate; it must not suppress later valid real mentions.
Real mentions still do not prescribe a topic or recipient.

The user retained the integer 1–5 naturalness scale: the former 0 becomes 1,
and the user explicitly selected 5 for the former 4.5. Updated only the two
score fields and the contradicted exception proposal in the relevant case note;
all other labels and source materials remain unchanged. The local audit records
both prior values and authorized replacements and binds the new review hash.

The 21 supplied historical outputs now have 21 valid integer scores, totaling
62, for a descriptive mean of **62/21 = 2.9524/5**. This remains an AI-assisted,
user-reviewed, purposively selected development set with overlapping episodes,
not an independent confirmation result or an estimate of overall bot quality.

No rule or score clarification remains pending. The missing-output historical
score stays excluded from the relevant denominator; optional empty fields and
the literal `null` example are handled as documented rather than used to ask
the user to repeat already understandable preferences. No runtime behavior was
changed by this resolution.

### Follow-up: the tone of the stop acknowledgment

The user further specified the social response: after the bot has intruded
unsolicited and a participant mentions it to request that it stop, the preferred
response is a single brief, mildly complaining acknowledgment, followed by
actually stopping unsolicited intervention. Mild complaint can fit the character;
do not prohibit all irritation or require a uniformly formal acknowledgment.
It must not become continued argument, hostility or a reason to ignore future
real mentions. This is a contextual preference, not a global instruction to
complain on every mention or a fixed utterance for all stop requests.

Updated the relevant local case's acceptable action, tone, avoidance guidance,
example and note, and refreshed the audit hash. Existing historical ratings,
other cases and raw conversations remain unchanged. This records user intent;
it does not claim that the runtime behavior has already been implemented.
