# Phase 0: Establish Group-chat Naturalness Baseline

## Objective

Create an offline evaluator that can distinguish a natural, context-fitting QQ
group reply from a correct but assistant-like response before runtime prompt
behavior changes.

## Requirements

1. Add a tracked sanitized fixture with representative direct and proactive cases:
   factual and simple questions, continuation, teasing, venting, comfort,
   disagreement, ambiguous reference, technical explanation, search-backed
   answer, and correct proactive silence.
2. Label expected reply act, addressee, length band, tone, required facts,
   forbidden inventions, slang suitability, and proactive speech decision.
3. Implement deterministic offline scoring for:
   - reply-act fit;
   - answer-first behavior;
   - unnecessary disclaimers and false uncertainty;
   - AI/report phrasing;
   - length, paragraph, and list fit;
   - addressee/context correctness;
   - recent bot wording repetition;
   - inappropriate slang/mimicry;
   - persona contradiction;
   - factual/search contract violations;
   - proactive insertion and silence precision.
4. Include the current prompt/profile configuration as explicit baseline metadata.
5. Add a concise blind A/B human-review rubric based on whether the reply looks
   normal for an active group member.
6. Evaluation must be offline and must not read private group files, `.env`, logs,
   network resources, model providers, OneBot, or QQ.
7. Output must be aggregate and content-safe; test fixtures may contain only
   invented, non-sensitive content.

## Acceptance criteria

- At least one meaningful case covers every required behavior and metric.
- Good/base/bad candidate replies produce the expected score ordering.
- Duplicate/filler categories are rejected.
- CLI output is deterministic and contains no fixture prompt/chat text.
- Unit tests cover schema validation, every metric, aggregate scoring, privacy,
  and offline isolation.
- Existing full tests and strict search evaluator remain green.

## Non-goals

- Do not change production prompt rendering or generation behavior.
- Do not invoke a text model to judge naturalness.
- Do not use private runtime conversations as fixtures.

