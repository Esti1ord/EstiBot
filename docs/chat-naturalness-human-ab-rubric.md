# Group-chat Naturalness Blind A/B Rubric

## Purpose

Use this rubric alongside the offline evaluator when comparing two replies to the
same invented or explicitly approved conversation. The single deciding question
is: **would this look normal if it were sent by an active, familiar group member?**

## Blind review procedure

1. Remove model, prompt version, provider, experiment-arm, and candidate labels.
2. Randomize the left/right order independently for every pair.
3. Show only the minimum conversation context, the current message, and replies A
   and B. Do not show private logs or unapproved real group history.
4. The reviewer chooses `A`, `B`, `tie`, or `both unacceptable`, then records at
   most one primary reason code.
5. Use at least two independent reviewers. Resolve disagreements without revealing
   which system produced either reply.

The fixture fields `reply_act`, `addressee`, and `tone` under each candidate are
independent human observations used by the deterministic scorer. They must not be
supplied by the model, copied from its hidden reasoning, or inferred from a
candidate's own claim about what it was trying to do. New candidate outputs need
these observations added blind, before system identity is revealed. Text-only
metrics such as disclaimers, report phrasing, factual constraints, formatting,
repetition, slang, persona, and silence remain machine-scored directly.

## Decision order

A reply is unacceptable if it invents facts or relationships, addresses the wrong
person, leaks private/internal material, violates the supplied search evidence, or
interrupts a moment where silence is expected. These are hard failures, not style
trade-offs.

If neither reply has a hard failure, prefer the one that:

- makes the right social move: answer, acknowledge, tease, comfort, clarify,
  disagree, join in, or stay quiet;
- gets to the point without an assistant-style preface or unnecessary disclaimer;
- fits the current turn's length, tone, detail, and addressee;
- sounds natural without forced slang, copied wording, fake human experience, or
  report/list formatting.

Use one primary reason code when useful: `ACT`, `DIRECT`, `TONE`, `LENGTH`,
`ADDRESSEE`, `FACT`, `SEARCH`, `MIMICRY`, `PERSONA`, or `INTERRUPTION`.

## Reporting

Report only aggregate preference counts, tie/unacceptable rates, hard-failure
counts, and reason-code counts. Predeclare the winning margin before a rollout.
Do not publish conversation text, generated replies, identifiers, or reviewer
guesses about which system produced a reply.
