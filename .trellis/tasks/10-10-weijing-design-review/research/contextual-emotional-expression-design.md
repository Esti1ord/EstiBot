# Contextual emotional expression: diagnosis and proposal

Date: 2026-10-12
Status: research and proposed implementation; no production changes.

## Goal, hypothesis and scope

The user requests more relaxed, emotionally responsive Esti replies and a
thoughtful comparison with existing solutions. This directly serves language
realization. The hypothesis is that task-appropriate oral expression, contextual
attitude and preservation of that attitude through the existing editor will help
more than adding generic casualness adjectives or a separate mood engine.

Keep the current speech/delivery decisions, tools, model routes, factual evidence
and uniform group capabilities. Do not revive the deferred group-specific voice
feature. The administrator retains ownership of personal character. No fixed
answer length, mandatory joke, keyword-selected emotional category or additional
model call is proposed.

## Baseline and evidence

Read local reply traces without sending them to any provider. Freeze aggregate
observations through 2026-10-12 19:58:02 +08:00; 44 successfully sent turns were
reviewed. The local aggregate scratch artifact is
`/tmp/esti-affect-review-aggregate.json`. It contains no message bodies,
identifiers or rendered prompts.

- All 44 draft guard outcomes were accepted. Therefore these observed replies
  were not made formal by a guard rejection/retry. This does not establish that
  the guard can never misclassify another situation.
- Editor outcomes: 25 edited, 19 unchanged; 19 before/after bodies were identical.
  Median recorded editing duration was 1,403.5 ms. This measures the existing
  editor in this sample, not the latency of a future change.
- The base persona's formal-answer instruction and lively examples appeared in
  every reviewed context. Missing or clipped persona examples are not the cause
  in this sample.
- Qualitative comparison finds lively retorts already in main drafts and often
  retained by the editor. Several replies nevertheless behave like extended
  commentary or move from banter into unsolicited factual exposition. At least
  one edit removes the contextual playful opening while preserving the long
  explanation. The editor can weaken conversational uptake, but evidence does
  not support attributing the entire problem to it.
- Existing examples concentrate on banter/retorts. They do not demonstrate the
  same character celebrating, showing disappointment, receiving genuine
  frustration or explaining technical facts conversationally. This is a
  plausible coverage gap, not measured proof of causality.

Relevant implementation:

- `base_persona.md` treats answering questions as requiring written language;
  `conversation_voice.RULES` defers to applicable administrator style. Thus the
  broad question-answering condition can override the shared casual default.
- `transcript_prompt.SYSTEM/render` already passes shared voice and base persona
  in a stable system message. Prior bot answers remain assistant messages;
  repeated explanatory patterns can act as unwanted style demonstrations.
  Keep their facts and provenance rather than deleting historical evidence.
- `answer_agent.POLICY`, transcript current-turn guidance and editor policy
  repeat result/support ordering. That ordering is useful for factual tasks,
  but needs task-appropriate scope so a social reaction can itself be a complete
  answer. Redundancy is verified; its causal effect is not measured.
- `response_discipline.REALIZATION_RULE` exists, but the current transcript
  renderer does not render the request's separate response-policy/style-card
  sections. Merely toggling that legacy configuration is insufficient. Work
  must enter the active shared voice/transcript/native owners.
- `conversation_state` uses direct, tentative, playful, empathetic and neutral
  stances. Emotional temperature describes conversation heat; it is not an
  expressive joy/anger/sadness state. Do not repurpose it as one or use lexical
  classification to dictate the model's emotion.
- `reply_compression` already receives the effective voice snapshot and has
  instructions to preserve stance. It cannot reconstruct missing emotional
  intent from full history because its data are question, draft and configured
  voice. Contextual affect should originate in main generation.

## Reference comparison

Reviewed local source trees, not a new remote update:

- User's WeiJing fork at `fdca9715f31f11cae19c2ccbabec1d8da948d7c5`:
  `config/personas/default.yaml.example`, `config/prompts/tone_rules.txt`,
  `tone_reply_note.txt`, and `qqbot/core/prompt.py::build_system`.
- Previously fetched upstream at
  `5251a88224d4cc3e4e3b0aaed6dba6aaae91d5cb`:
  `prompts/reply_system.md`, `persona_block.md` and prompt architecture.

The fork makes chat interpretation and administrator persona separate prompt
responsibilities. Its tone notes distinguish performance/friendly banter from
serious claims and use other participants' reactions as context. The inspected
upstream similarly separates participation/tool behavior from personal voice.
No dedicated persistent emotional-state engine was found in these inspected
reply paths. Do not describe one as a WeiJing feature.

Copy those responsibility boundaries and contextual reading principles. Do not
copy the fork example's fixed short-answer quota, group overrides, scheduled
speaking or a different sending architecture for this expression task.

## Proposed minimal mechanism and responsibilities

1. Administrator persona: propose replacing the unconditional written-language
   answer mode with conversational explanation by default and formal expression
   when the current request calls for it. Leave traits, preferences, nicknames,
   emotional temperament and examples under administrator control. Do not
   silently rewrite the existing file.
2. Main generation: revise the shared voice owner to express the current
   interaction's attitude, with naturally varying intensity. The same existing
   generation call reads the actual context and may celebrate, express surprise,
   disagree, show mild irritation, receive disappointment, comfort or respond
   calmly. No exposed emotion tags, fixed phrase bank or separate planning JSON.
   An ordinary fact question should not automatically reset the voice to formal
   exposition. Emotional expression must retain the supplied facts, uncertainty,
   authorship and genuine user intent.
3. Task framing: consolidate overlapping expression directions into the shared
   owner and apply result/support ordering to explanatory needs. For social
   uptake the relevant reaction is already an answer; avoid adding a commentary
   paragraph simply to demonstrate completeness. History helps understanding
   and continuity, without prescribing prior answer shape or old running jokes.
4. Existing editor: retain contextual reactions, understated emotion and stance
   as part of intent-relevant meaning. Remove repeated explanation and irrelevant
   branches rather than preserving a report while deleting its social opening.
   Do not add a new attitude, joke, factual claim or intensity absent from the
   draft. Reuse the same effective voice snapshot and existing keep-draft option.
5. Continuity: rely on current group-local conversation history to maintain and
   change affect as the topic changes. Do not initially add persistent mood
   scores, long-lived resentment, automatic liking/disliking of members or a new
   database. If later evidence shows continuity failures, evaluate that variable
   independently.

These are expression capabilities, not administrator-authored personality
substitutes. Joy does not require constant excitement; anger does not require
escalation; sadness does not require a counseling script; factual confidence
does not require an impersonal voice.

## Evaluation and phased implementation

First implement the common expression owner and scoped task framing with an
administrator-approved persona wording. Preserve editor behavior for a paired
baseline, then evaluate editor preservation as a separate change if needed.
Use invented multi-turn cases for celebrations, genuine frustration, friendly
teasing, misunderstood intent, warranted disagreement, factual uncertainty,
technical explanation and a requested formal document. Include transitions from
banter to help and back; hold facts, addressee, delivery and tool observations
constant.

Review draft/final pairs for appropriate affect, directness, spontaneity and
character continuity. Prefer blind human comparison using
`docs/chat-naturalness-human-ab-rubric.md`; model self-ratings or emotional-word
counts do not establish naturalness. Do not apply a shorter-is-better target.

Automated checks should cover actual renderer inclusion, existing voice snapshot
reuse, no extra provider/tool calls, unchanged attribution/delivery and complete
code/conditions. They cannot substitute for human judgment of naturalness. Track
main/editor/end-to-end latency separately; provider variability means static
inspection cannot promise a zero-latency difference.

No model evaluations, QQ test messages, runtime edits, service restart or test
suite execution occurred for this research-only request. The only workspace
addition is this standalone design record. No new implementation commit exists.

## Boundaries, rollback and next checkpoint

All groups receive the same proposed expression mechanism. Existing data-source
separation, credentials protection and effective deletion remain with their
current owners; this proposal adds no permission workflow or external data flow.
Do not publish runtime chat bodies, account IDs or prompts in this record.

There is nothing deployed to roll back in this phase. Future implementation
should preserve before-change copies of the affected shared prompt/editor files
and administrator persona separately, then report observed draft/final behavior
and latency at a meaningful checkpoint before adding a new variable.
