# Dialogue Planner Blind Annotation Rubric

## Purpose and separation

This rubric is shared by both independent annotators and the later adjudicator. It
defines labels only. It contains no control or treatment prediction and no answer key.

Each annotator receives this rubric and exactly one assigned packet. Annotators must
work independently and must not inspect:

- the other annotator's packet or labels;
- `gold` in the development challenge;
- planner source, planner output or test expectations;
- an adjudication file before submitting their own completed packet.

All dialogue and identities in the packets are invented. Change only the values below
each case's `labels` object. Do not add, delete, reorder or rewrite cases, dialogue,
keys or metadata.

## Relative turn offsets

The `recent` array is chronological from oldest to newest. A relative offset counts
backward from the current message:

- `1`: the newest relevant turn, normally the last item in `recent`;
- `2`: the second-newest relevant turn;
- higher values continue backward;
- `null`: there is no defensible single anchor.

Use an offset only when one particular prior turn is the best structural anchor. If
two or more turns are equally plausible, retain the ambiguity in the categorical label
and use `null` rather than choosing arbitrarily.

## Required labels

Every case requires exactly these six fields.

### `thread_relation`

- `new_topic`: the current message starts a distinct topic and does not structurally
  continue a recent thread.
- `continuation`: it continues the currently active or immediately relevant thread.
- `correction`: it revises, retracts or corrects a prior contribution.
- `callback`: it returns to an older thread after another topic intervened.
- `unknown`: the thread relation cannot be resolved safely from the shown context.

### `thread_anchor_offset`

The relative offset of the prior turn that best anchors the thread relation. Use
`null` for `new_topic`, or when no single defensible anchor exists.

### `reference_kind`

- `none`: no material anaphoric, quoted, named or deictic reference.
- `bot_reply`: an explicit reply relationship to the bot's prior turn.
- `quoted_turn`: the current message explicitly quotes or replies through another
  shown turn.
- `deictic_turn`: wording such as “这个”“那个”“刚才的”“他/她” depends on a prior
  turn or participant without naming it directly.
- `named_participant`: exactly one relevant participant is named explicitly.
- `multi_participant`: multiple relevant participants are named or jointly targeted.
- `ambiguous`: a reference exists but its target cannot be selected safely.

### `reference_anchor_offset`

The relative offset of the single prior turn that supplies the referenced content or
participant. Use `null` for `none`, multiple targets, or unresolved ambiguity.

### `primary_addressee`

Choose the social target whose contribution the bot's reply should principally answer:

- `current_sender`: the person who sent the current message;
- `quoted_sender`: the author represented by an explicit quoted/replied-to turn;
- `bot`: the bot itself is the explicit conversational target;
- `group`: the message is directed to the group collectively;
- `recent_participant`: one non-quoted recent participant is the target;
- `unknown`: no single target can be resolved safely.

This field describes the conversational target, not merely who transported the current
message. Do not infer a private identity beyond the displayed invented context.

### `intent`

- `information`: seeks a factual answer or explanation.
- `help`: requests practical assistance, diagnosis or an actionable solution.
- `clarify`: asks to disambiguate or restate something already under discussion.
- `correct`: corrects or replaces a prior claim.
- `disagree`: expresses substantive disagreement without primarily correcting a fact.
- `comfort`: primarily expresses distress, frustration or a need for emotional support.
- `banter`: joking, teasing or playful social interaction.
- `acknowledge`: confirms, accepts or briefly acknowledges prior content.
- `share`: contributes information or experience without principally requesting an
  answer.
- `unknown`: the intent cannot be resolved safely.

Questions that are rhetorical, venting or playful must not automatically receive
`information` or `help`. Conversely, a genuine troubleshooting or assistance request
should not be reduced to `banter` merely because it is informal.

## Submission checklist

- All 28 cases still exist in their original order.
- Only the 168 label values changed from `null` to valid values.
- All offset values are either `null` or integers within the displayed recent context.
- No field, case, dialogue line or metadata was added, deleted or edited.
- No prediction, answer key, external discussion or other annotator label was used.
- Submit the completed file without renaming its `assignment_id`.

The coordinator will hash and structurally verify each completed packet before any
adjudication file is generated.
