# Model-owned search follow-up subject repair

## Scope and hypothesis

In the small-group direct-reply path, a short request to check again can reach the autonomous search planner without the public subject of the previous turn. The old subject cache only stored questions selected by legacy keyword rules. The model then has too little context to search and may answer as if search were unavailable. This phase changes only the short-lived public search subject passed to the planner and its instructions; it does not change participation, private-message routing, proactive speech, model choice, or search-tool ownership.

## Baseline and variable

Baseline: autonomous planning already owns search/read/answer decisions and successful search-tool calls occur. However, subject retention still uses the legacy classifier, and short recheck requests are not all recognized as elliptical follow-ups.

Treatment: autonomous mode stores the sanitized current direct question without legacy classification. A short omitted-subject recheck in the same group and from the same user inherits that subject during the existing five-minute cache window. Legacy mode retains its prior behavior. The planner is reminded to verify changing public model-release and pricing facts with current material; the answer context distinguishes an unused tool from an unavailable tool.

## Boundaries and rollback

The cache remains process-local, bounded and keyed by group and user. Sanitization precedes storage and outbound planning. No chat archive or recalled private history is sent to web search. The follow-up recognizer only supplies an omitted subject; it does not force a tool call. Tool budget, URL safety checks and existing provider limits remain unchanged. Rollback is to remove the `model_owned` subject path and the two prompt additions in this phase's search files and runtime call site.

## Verification and limits

Synthetic decision probes with the existing production model previously selected search for short release/pricing questions, but directly answered an isolated subjectless recheck. This supports a context-loss hypothesis, not a claim of live answer accuracy. No QQ test message was sent in this phase.

Focused regression: `ONEBOT_REVERSE_WS_ENABLED=false python -m pytest -q tests/test_search_policy_module.py tests/test_search_autonomous.py tests/test_search_assisted.py tests/test_dialogue_frame_runtime.py tests/test_direct_reply_inflight.py` — 143 passed. The environment override is only for one older outbound test that assumes HTTP; without it, 142 pass and that unrelated test fails because the configured reverse WebSocket path is selected. Tests include same-user/same-group retention, isolation, expiry, legacy-rule independence, planner guidance and truthful no-search context.

The repair does not prove that every future question will be searched or correctly answered. Search evidence quality and answer synthesis remain separate failure modes. A later live review should compare planner decisions, actual tool calls and answer correctness without logging private content into this record.

## Next gate

After reload, verify service health and unchanged NapCat session, then observe normal group traffic for short follow-ups and current public facts. Only address answer synthesis as a separate variable if search actually ran and the final answer was still wrong. The rollback point is the pre-reload code state; this working tree contains unrelated in-progress edits and no commit is made here.
