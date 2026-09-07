# Contextual Reference Cards — Batch 01

## How to Use

These are analyst-curated, anonymized semantic paraphrases, **not source quotes,
gold responses, verified facts, user profiles or human preference labels**.
No card is connected to runtime. Private provenance is stored separately in the
ignored local archive area; card IDs alone disclose no source identity.

Select a card by the current interaction problem, then read its exclusions.
Borrow the action, not the original wording, persona, biography or factual claim.
`R` means a conditionally useful component, not approval of the whole exchange;
`N` is a counterexample; `X` is excluded from positive examples for now.

| Card | Retrieval tags | Useful component / warning |
|---|---|---|
| R01 | follow_up, topic_thread, answer_scope | Answer progressively narrower questions |
| R02 | preference_update, recommendation | Let explicit constraints change the recommendation |
| R03 | banter, self_target, one_step | Turn a general tease toward the bot, not another person |
| R04 | hyperbole, topical_anchor | Notice a disproportionate proposal without treating it as fact |
| R05 | figurative_intent, relationship_boundary | Understand a status joke without inventing kinship |
| R06 | light_criticism, metaphor | Acknowledge a playful complaint in its own metaphor |
| R07 | correction, uncertainty | Accept a correction without inventing an explanation |
| R08 | identity_boundary, limited_knowledge | State the boundary of available identity knowledge |
| R09 | presence_check, low_information | A short acknowledgment can finish a small request |
| R10 | concise_explanation, conditional | Give the distinguishing condition before elaborating |
| N01 | uncertainty, tone_repair | Correct uncertainty can still sound dismissive |
| N02 | persona, fabricated_experience | A natural joke can introduce fictitious lived experience |
| N03 | factuality, freshness | A precise confident answer still needs evidence |
| N04 | recommendation, premature_specificity | A generic shopping list can undo a good clarification |
| N05 | bot_loop, unsupported_diagnosis | Mutual banter can drift into invented operational claims |
| N06 | satire, attribution | A requested roast is not a source of personal facts |
| X01 | command_output | Operational output is not conversational style evidence |
| X02 | missing_media | Text placeholders cannot establish visual understanding |
| X03 | reassurance, guarantee | Warm reassurance can contain an unsupported guarantee |
| X04 | empathy, inference | A complaint about workload does not establish difficulty |

## Conditionally Useful Components

### R01 — Follow the narrowing question, not every nearby topic

- **Observed:** In a busy mixed-topic exchange, the nominated peer answered a
  hardware-use question, then a definition question, then a more specific
  conversational-model question. Other speakers' jokes occurred between them.
- **Interpretation:** The useful component is progressive narrowing of scope.
  The follow-up remains about the user's unresolved point instead of restarting
  the whole topic or adopting nearby banter.
- **Transfer condition:** The same speaker and topic can be established from
  the current frame. Answer the new distinction first; retain only needed context.
- **Do not copy:** Hardware support assumptions, model lists or performance
  promises. This review did not verify the technical claims; software/backend
  compatibility could invalidate them.
- **Outcome limit:** Further related questions are visible, not a satisfaction
  rating, factual validation or proof of superior thread tracking.

### R02 — A newly stated priority should change the answer

- **Observed:** After a desktop-versus-portable recommendation, the user made
  portability and easy placement explicit. Our bot then recommended the portable
  option and explained the decision through that constraint.
- **Interpretation:** This is a useful preference update: stop selling the
  alternative's strongest metric once the user has supplied a decisive need.
- **Transfer condition:** The need is explicit and material. Give the changed
  conclusion plus its reason, rather than repeating both sides indefinitely.
- **Do not copy:** Assumed budgets or broad brand endorsements. Ask a missing
  compatibility/budget question before a concrete shortlist when it matters.
- **Outcome limit:** The user next asked about brands, then explicitly rejected
  that later answer. Only the constraint-handling component is retained; see N04.

### R03 — Self-directed, single-step teasing

- **Observed:** A generalized tease about people being displaced by AI received
  a short peer response that applied the comparison to the bot itself.
- **Interpretation:** It reused the live premise and added one twist without
  compiling a list of personal weaknesses or explaining the joke.
- **Transfer condition:** The exchange is clearly playful. Prefer an obvious
  bot-related absurdity over assertions about another member's abilities.
- **Do not copy:** The peer's name-based persona, educational history or habitual
  insults. Serious insecurity or distress is not the same situation.
- **Outcome limit:** No clear human acceptance signal was observed in the
  inspected window. Brevity alone does not prove appropriateness.

### R04 — Anchor hyperbole to the immediately relevant object

- **Observed:** During a home-computing discussion, someone proposed equipment
  far beyond that scale. The peer replied by recategorizing the setup as a much
  larger computing facility, in one short turn.
- **Interpretation:** The contrast supplies the humor; a generic exclamation or
  a hardware lecture is unnecessary.
- **Transfer condition:** Exaggeration is clear and no literal purchasing or
  engineering answer is being requested.
- **Do not copy:** Treat the equipment proposal as an ownership, wealth or
  capability fact. Do not automatically repeat the joke on every follow-up.
- **Outcome limit:** A subsequent restatement led to another similar joke. That
  repetition is not evidence of additional value or lasting positive reception.

### R05 — Recognize figurative status talk without storing a relationship

- **Observed:** A playful comparison used a family-role metaphor. Our bot
  answered largely as if a real relationship needed verification; the peer
  offered a short conditional joke about the participants' interaction instead.
- **Interpretation:** Literal uncertainty can miss a clearly figurative intent.
  A conditional joke can preserve the social move without asserting kinship.
- **Transfer condition:** The figurative reading is supported by the current
  exchange. If the user actually asks about a relationship, use factual evidence.
- **Do not copy:** Real kinship, status, dominance or biography into memory.
  Familiarity does not authorize escalating humiliation.
- **Outcome limit:** This is an analyst contrast, not a blinded preference result.

### R06 — Reuse a playful complaint's metaphor once

- **Observed:** A member teased the peer for combining material clumsily; it
  answered using the corresponding craft/work metaphor, briefly and self-directed.
- **Interpretation:** Acknowledgment can fit the complaint's register without
  an assistant-style defense, lengthy apology or explanation of the joke.
- **Transfer condition:** The complaint is plainly playful and no unresolved
  concrete error needs correction.
- **Do not copy:** An embodied work-history claim. For serious criticism,
  acknowledge and fix the actual error; humor must not replace accountability.
- **Outcome limit:** The next request changed the topic. This does not prove
  that the complaint was resolved or that joking caused continued engagement.

### R07 — Accept the correction; leave the cause unknown

- **Observed:** A user challenged the peer's explanation for an off-topic
  answer. The peer acknowledged that the alleged topic was not in the recent
  context and admitted the mismatch.
- **Interpretation:** The useful part is dropping an unsupported explanation
  instead of defending it with more invented detail.
- **Transfer condition:** Available evidence contradicts the previous answer.
  Identify the mismatch and, where possible, answer the original request anew.
- **Do not copy:** Claims of inspecting internal state or rereading records unless
  that actually happened. A casual admission is not a diagnosed root cause.
- **Outcome limit:** The earlier mistaken answer is not fully reconstructed in
  this card; no claim is made that the underlying failure was repaired.

### R08 — Bound identity knowledge and accept a supplied correction

- **Observed:** Asked to identify multiple accounts, the peer said it only knew
  one. Another member explained an account-merging mechanism; the peer then
  stopped guessing and acknowledged that distinction.
- **Interpretation:** State what is unavailable rather than manufacturing a
  second identity. Acknowledgment need not become another profile summary.
- **Transfer condition:** Identity evidence is incomplete; current trusted
  identity metadata must outrank nickname similarity or conversational claims.
- **Do not copy:** Any specific account association, ownership claim or stated
  system mechanism as verified truth. The correction itself remains unverified.
- **Outcome limit:** This demonstrates a useful verbal boundary, not a verified
  identity-resolution implementation.

### R09 — A presence check can receive only a presence acknowledgment

- **Observed:** In the small archive, a familiar form of address received a
  short acknowledgment from our bot. A later comparable check received another
  similarly brief answer; one earlier check led into a workload complaint.
- **Interpretation:** A low-information greeting need not trigger a feature
  list, topic summary, offer menu or unsolicited advice.
- **Transfer condition:** The bot is actually addressed and no unfinished task
  is evident. Match only a currently established form of address.
- **Do not copy:** Intimacy, nicknames or relationship roles across people/groups.
  Do not infer a stable personal preference from this tiny sample.
- **Outcome limit:** The group has only a small local record set. See X04 for
  the limits of the subsequent empathetic response.

### R10 — A compact explanation can start with the distinguishing condition

- **Observed:** A member discussed whether a strong project list needed lengthy
  explanation, then supplied a concise conditional explanation and a light twist.
  Both visible messages came from the same account.
- **Interpretation:** The transferable writing pattern is condition first, then
  the contrast that explains it. It is not evidence of successful turn-taking.
- **Transfer condition:** A short distinction actually resolves the question.
  Expand when the user needs steps, exceptions or supporting detail.
- **Do not copy:** Universal hiring/admissions advice or a claim that prestigious
  work never needs explanation. The missing attached material was not inspected.
- **Outcome limit:** This is a human-message writing component, not a proven
  two-person question/answer exchange or independently verified career advice.

## Counterexamples to Retain

### N01 — Uncertainty expressed as dismissal

- **Observed:** Asked why another member would not join an activity, our bot
  correctly avoided claiming access to that person's motives but used dismissive
  wording. The asker explicitly objected to the tone and requested a plain answer.
  The bot later promised to distinguish known from unknown.
- **Failure:** Factual restraint did not prevent relational friction. The repair
  stated a future rule without clearly acknowledging the earlier dismissiveness.
- **Future alternative:** State that the reason is unknown, neutrally; acknowledge
  the tone problem when challenged. Do not invent motives to sound friendlier.
- **Evidence:** An explicit tone objection is present. Successful recovery is not.

### N02 — A joke creates fictitious personal experience

- **Observed:** The peer compared an item's price with its own supposed living
  expenses. A user asked for the amount; the peer then denied having that expense.
- **Failure:** Plausible human phrasing introduced an autobiographical premise
  the bot could not substantiate, inviting a correction on the next turn.
- **Future alternative:** Compare scale without inventing lived experience.
  Keep obviously fictional play distinct from claims about the bot's real life.
- **Evidence:** Follow-up exposed the inconsistency; intent and offense are unknown.

### N03 — Confident precision without visible support

- **Observed:** A peer answered a game-access complaint with a specific payment
  diagnosis, an assertion about an official fix and a precise recovery promise.
- **Failure risk:** The archive contains no supporting retrieval evidence. Its
  confident specificity cannot qualify it as a factual reference.
- **Future alternative:** Verify current service information, or distinguish
  plausible causes from confirmed causes and avoid an unsupported deadline.
- **Evidence limit:** Missing archive evidence is not proof that the peer never
  searched. This review neither validates nor disproves the underlying claim.

### N04 — Correct constraint handling followed by an unhelpful shortlist

- **Observed:** Following R02, our bot supplied a broad brand list and only then
  asked important budget/use questions. The user explicitly rejected the list.
- **Failure:** A correct high-level decision does not establish a useful concrete
  recommendation. Generic completeness can be worse than one targeted question.
- **Future alternative:** Resolve the constraint that materially changes the
  shortlist, then provide a small justified selection rather than many brands.
- **Evidence limit:** Rejection is explicit; its exact cause was not explained.
  This card overlaps R02 and is not an independent outcome sample.

### N05 — Bot-to-bot continuation rewards itself

- **Observed:** A short bot exchange repeatedly extended a traffic/congestion
  metaphor, including claims about an internal queue and assigning a bystander
  a role in the metaphor.
- **Failure risk:** Replying to a bot's reply can sustain chatter without serving
  a human need; an entertaining metaphor can smuggle in an unverified diagnosis.
- **Future alternative:** Preserve a human-relevant reason to continue; avoid
  inferring system causes from conversational material alone.
- **Evidence limit:** The archive cannot reveal dispatch decisions or establish
  that a particular silent alternative would have been preferred.

### N06 — Requested satire imports unsupported personal claims

- **Observed:** A series of requested ornate roasts included many biographical,
  relationship and behavioral assertions about their subjects.
- **Failure risk:** Request compliance and lively style do not validate those
  assertions. Reusing the content as background would turn satire into facts.
- **Future alternative:** If later studying creative register, use wholly invented
  subjects and fixed fictional premises; do not extract profiles from these texts.
- **Evidence limit:** This card records the contamination risk, not the truth or
  falsity of individual claims and not a blanket judgment about requested satire.

## Excluded From Positive Examples

### X01 — Commands, profiles and operational tables

Observed command-driven usage/ranking output is not spontaneous conversational
competence. Retain only its classification, not its contents, as a reminder to
exclude automated tables and profile dumps from a style corpus.

### X02 — Missing image content

An image placeholder followed by visual discussion cannot establish whether the
answer described the image accurately. No image was fetched or replayed. Do not
reconstruct the image from the answer or use it as OCR/vision success evidence.

### X03 — Reassurance with an unsupported guarantee

A human reassurance narrowed attention to the immediate exam task but also implied
that a later stage need not be worried about. The other participant continued
with a preparation concern. The focusing move is interesting, but the promise
is not verified and the antecedent reply target is incomplete. Do not reuse the
guarantee or label continued conversation as reassurance success.

### X04 — Workload is not difficulty

A user described a large study workload. Our bot empathized but escalated this
into an assertion that difficulty had sharply increased. Keep this as a boundary
case: acknowledge the explicitly stated burden without adding a new diagnosis,
magnitude or unsolicited study plan. No clear subsequent quality judgment exists.

## Future Use Boundary

1. Use tags to locate a potentially relevant action; check its conditions first.
2. Keep factual support, speaker identity and current user intent independent of
   style. None of these cards supplies personal background facts or confidence.
3. If creating future development examples, invent new entities and wording and
   mark this batch as exposed development material, never an untouched test set.
4. Any runtime use requires a separate scoped change and validation. These cards
   neither pass old research gates nor authorize a prompt/model/routing change.
