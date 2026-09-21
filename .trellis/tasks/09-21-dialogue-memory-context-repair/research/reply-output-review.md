# Dedicated reply-format review

## Goal, baseline and reference

User-authorized production repair following a numbered assistant-label leak.
This is a formatting repair, not a new memory, participation, search or OCR
experiment. Baseline: transcript repair at `71bb135`, deployment record `356f02e`,
plus the retained unrelated worktree. The baseline prompt presented assistant
turns with numbered speaker labels and the finalizer did not remove those labels.

Reference: WeiJingBot at `fdca9715f31f11cae19c2ccbabec1d8da948d7c5`,
`qqbot/core/output.py` and `qqbot/core/prompt.py`. Borrow deterministic output
cleanup and stop-at-tool-markup behavior, not raw tool-markup snippet logging or
its entire tool architecture. No private conversation replay or new model judge.

## Implementation

- A pure `review_reply_format` returns body, status and fixed issue codes.
- Recognized numbered bot labels, bot self-labels, leading numeric mention/CQ
  wrappers, role/source/trace markers and leading reasoning blocks are cleaned.
- Unprotected tool-call markup terminates the answer; its arguments are never
  turned into a visible response. Explicit code/quote examples remain literal.
- Conservative heading/emphasis cleanup preserves arithmetic and ambiguous
  numbers. Code, blockquotes and nested lists bypass legacy prose flattening.
- CQ literals are made inert even in code, since QQ does not honor Markdown as
  an execution boundary. The existing adapter adds the actual reply segment.
- All direct generation attempts and the dormant proactive path review output
  before naturalness checks. Empty direct output uses the existing bounded
  retry/failure path, never a successful placeholder. Finalization reuses review.
- Assistant history is presented as reviewed body-only role messages. Numbered
  human attribution remains; no archive or existing memory record is rewritten.

## Boundaries and limitations

No new provider call, tool execution, content-topic restriction, semantic rewrite,
model change, group scope change or extra retry budget. Private/proactive settings
remain unchanged. Diagnostics contain fixed issue/status codes and a character
count, not raw text, private identifiers or tool arguments. Output body is excluded
from dataclass repr. Existing length limits still apply, including to long code.
This recognizes known format families, not every possible invented wrapper, and
does not establish factual correctness. Explicit literal examples are preserved.

## Validation

Invented fixtures cover plain replies, repeated/nested labels, emphasis/headings,
numeric lists, arithmetic, quotes, code indentation, inert CQ examples, tool tails,
invalid types and representative idempotence. Mocked direct generation covers
guard on/off, no unnecessary retry, recovery and two-empty failure. A mocked
inbound event verifies adapter reply construction and clean recent bot history.
No QQ test message or external model call is needed.

Initial focused suite: 58 passed. Expanded related suite: 248 passed before two
additional structured-output preservation cases. Final validation and deployment
results are recorded below; overlapping runs must not be summed.

Reproduction: set `TARGET_GROUP_ID` to the repository's test group and
`ONEBOT_REVERSE_WS_ENABLED=false`; run `venv/bin/python -m pytest` against
`test_reply_output`, `test_transcript_prompt`, `test_reply_templates`,
`test_direct_reply_inflight`, `test_proactive_speaking`,
`test_naturalness_guard_module`, `test_naturalness_guard_replay`,
`test_bot_reply_context`, `test_reply_to_bot`, `test_search_reply_module`, and
`test_dialogue_memory_context_repair` under `tests/` with `.py` suffixes.

## Rollback and follow-up

Review and revert only this output-review delta, never reset the dirty workspace.
The implementation commit containing this document is the rollback unit; baseline
is `356f02e`. That baseline alone does not reproduce the retained deployment.
Reload only the bridge, temporarily overriding its NapCat-restarting post-start
hook with a uniquely owned drop-in, then removing that drop-in. Verify authenticated
OneBot online state and unchanged NapCat start timestamp. Do not send QQ probes.
Observe subsequent natural traffic for known-format residue or over-cleaning;
add an invented regression before extending the recognized format vocabulary.

## Final result

Implementation commit: `4e0b799`. Final related suite: **250 passed** in 28.50 s;
`git diff --check` passed. Only eight task-owned files/deltas were committed;
unrelated prior runtime and worktree changes remain intact.

Bridge-only reload succeeded. Authenticated OneBot status was connected and
online; NapCat's start timestamp was unchanged. Live state retained transcript_v1,
the 16,000-character direct budget, all-group memory/facts and model recall, with
proactive speech disabled. Health was OK; inspected memory learning,
reconciliation and projection error counters were zero. No QQ test sends were
performed. Readiness and mocked regressions do not prove all future live outputs
will have correct formatting or facts.
