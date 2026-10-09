# Model compression before direct reply delivery

## Goal

After the answering model finishes a successful direct group answer, perform one
model editing pass before delivery. Remove repetitive explanation and secondary
detail while preserving the conclusion, necessary conditions, uncertainty and
requested steps. Keep the improved research/reasoning/context budgets intact.

## Known evidence

- The user finds recent replies accurate-looking and detailed but too verbose,
  and requests automatic model compression after each output.
- A local read-only sample of eight recent outbound messages averaged 430
  characters, including non-model command output. Two explanatory replies had
  671/699 characters, seven/nine paragraphs and repeated concluding material.
- No private reply content, identifiers or topics enter this task's records.
- Successful drafts share `process_direct_reply_intent` before existing search
  output cleanup, source attribution, envelope and single-send owners.
- Native output guards preserve details; reducing generation tokens would risk
  reversing the prior answer-quality improvements.

## Requirements and decisions

- Edit every successful model-generated direct group reply when enabled; short
  drafts may be returned unchanged. Commands/templates, failures, private messages
  and proactive behavior remain outside this path.
- The user explicitly rejected preset lengths. No target characters, sentence or
  paragraph counts, fixed compression ratios, topical length classes or hard
  presentation caps decide the edit. The model chooses necessary detail per reply.
  Token/deadline resource bounds remain independently in place.
- Send only the active question and accepted draft to the same configured official
  DeepSeek direct endpoint. No original history, tool conversation, evidence bundle,
  profiles, image bytes, cross-group data or new provider route is introduced.
- One no-tool, reasoning-off request with a bounded deadline and token cap; no
  recursive shortening, retried search or separate automated factual judge.
- The user explicitly consented to the extra configured-model request and
  prioritized reply latency. Use an 8-second editing deadline; when no edit is
  needed the model can choose a whole-output keep marker rather than echo a long
  draft. This is a model editorial decision, not a length-based bypass.
- Keep meaning, names, quantities, dates, negation, uncertainty, conditions,
  attribution, requested steps/code and instructions needed for correct use.
- Use the existing output/safety guard; an empty, truncated, malformed,
  unsafe or failed edit retains the original accepted draft. This is not a blanket
  claim that semantic faithfulness can be mechanically guaranteed.
- Search citation/envelope ownership remains after compression. Send once and
  archive/store only the delivered answer, not the uncompressed draft.
- In enabled compression mode bypass the existing direct character cap before
  editing and in finalization/search/CQ-envelope layers. Disabled mode retains
  existing character-cap behavior. The native prompt must not contain a length quota.
- Default code switch off; activate on the user-authorized production path after
  meaningful tests and invented-only provider checks. Preserve unrelated settings,
  existing workspace work, group isolation/deletion and NapCat uptime.
- Logs/admin expose only mode, lengths, durations and fixed outcomes, never text.

## Alternatives considered

1. Lower token/character generation budgets: cheap but mixes information gathering
   and presentation and risks truncating complex answers; rejected.
2. Prompt-only concision: useful but does not implement the requested per-output
   editing pass and current prompt concision has not prevented verbose replies.
3. One separate draft-editing pass: selected. Clear delivery boundary, model decides
   what is necessary; extra request latency/cost are bounded and measured.

## Acceptance criteria

- [ ] Every successful direct model draft is edited once when enabled.
- [ ] Failures, disabled/unapproved endpoints and unsafe edits preserve the draft.
- [ ] Synthetic tests cover numeric/conditional uncertainty, detailed steps/code,
      compact input, malicious draft instructions and cancellation/timeouts.
- [ ] Runtime integration proves compression precedes cleanup/send, sends once,
      and stores only the final visible answer.
- [ ] Invented provider examples are shorter while preserving explicit core facts;
      actual latency and lengths recorded without private content.
- [ ] Related existing tests pass; service/config health checked after activation.
- [ ] Standalone research/rollback notes completed; unrelated dirty files preserved.

## Out of scope

New search/memory/vision capabilities, changed participation, lower reasoning
budgets, private archive replay, QQ test messages, nonofficial failover, full
repository cleanup and rewriting frozen research gates.

## Technical notes

Implement a pure editing policy/async request owner; runtime supplies existing
route and naturalness/output acceptance. Reuse `native_chat.complete` transport,
`OpenAICompatibleTextConfig` and `parse_model_reply`. Research is inline under the
Codex workflow. Main session owns all implementation; no agent dispatch.
