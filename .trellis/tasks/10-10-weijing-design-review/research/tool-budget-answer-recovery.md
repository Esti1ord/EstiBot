# Answer recovery after local history retrieval exhausts context

Date: 2026-10-14

## Observed failure and hypothesis

A production direct reply failed at 15:49:55 with `round_budget` after eight
model rounds and fifteen tool-call attempts. Generation took about 35.9 seconds;
the failure notice was successfully delivered. The request concerned a group
nickname's identity and used local history search/reading, not web retrieval.

The trace showed successful evidence observations before input-context pressure
closed retrieval. Later observations contained only a truncation notice inviting
further queries. The budget-stop observation had been passed through the same
data truncator and lost its actual instruction. The model continued emitting
old retrieval calls even though only delivery metadata was advertised. Rounds
six through eight produced no answer body; retrieval was already disabled.

The baseline therefore mishandled operational closure after useful retrieval.
This is independent of the new real-self-mention requirement: the trace contained
no silence request. Required responses made this turn obliged to answer, but did
not create the discarded stop instruction or missing final-answer reminder.

## Implementation

Only `answer_agent.py` changes runtime behavior:

- Add one explicit answer-from-retained-evidence reminder when retrieval closes.
  Preserve the position and priority of an existing specific body-repair request.
- Reserve up to 2000 characters inside the existing input budget for control
  observations and final-answer instructions. No larger input or output budget.
- Apply evidence truncation to retrieved data, not fixed budget, error or invalid
  format observations. When input space runs out, describe closure without
  suggesting another query. Earlier successful observations remain intact.
- Stop the remainder of a retrieval batch after input exhaustion instead of
  fetching observations which cannot be included.
- Required or already-fixed speech closes with disabled tool choice; traces now
  expose `tool_calls_allowed` separately from `retrieval_allowed`. Native request
  coverage verifies actual `tool_choice=none`, retaining thinking mode.
- A stale retrieval request at the reserved final round may use the existing
  single bounded body wrap-up. The original time/token fuses and maximum of one
  extra wrap-up remain. Repeated unusable calls still fail honestly.
- Discretionary candidates retain explicit silence, existing delivery selection
  remains fixed through repairs, and successful partial evidence is not treated
  as proof of an unsupported identity.

## Verification

Initial focused run after preserving repair ordering: 135 passed. Final expanded
run: 184 passed, including seven new budget-recovery cases, native payload checks,
required-mention behavior, discretionary silence, independent delivery, final
rounds, partial preservation, search provenance and reply editing.

```bash
venv/bin/python -m pytest -q tests/test_answer_agent_budget_recovery.py tests/test_answer_agent.py tests/test_reply_actions.py tests/test_required_at_reply.py tests/test_reply_mechanism.py tests/test_direct_answer_preservation.py tests/test_direct_answer_budget.py tests/test_search_answer_provenance.py tests/test_reply_compression.py
```

Fixtures and provider responses are invented; HTTP payload verification uses
MockTransport. No production history was replayed to a provider, and no QQ test
messages were sent. A test assertion for provider-specific thinking metadata was
corrected to use the recognized synthetic model name with the existing official
route, rather than an unrecognized generic model alias. Runtime validation is
bridge restart plus authenticated online/connection checks, not a claim of
human-rated factual accuracy or measured reply-latency improvement.

## Boundaries and rollback

No persona, account mapping, search service, storage schema, proactive speech,
group admission, provider route, output-length quota or routine extra model pass
was added. Existing group separation, deletion and credentials protection stay
active. A bounded recovery request is used only after otherwise-unusable final
output; resource closure does not replace semantic retrieval decisions earlier.

Exact pre-fix runtime source snapshot:
`backups/tool-budget-recovery-20261014/answer_agent.py` (private permissions).
No standalone commit was created in the already-dirty workspace. To roll back
this runtime change alone, restore that snapshot to
`qq_hermes_bridge/answer_agent.py` and restart only `qq-bot.service`; it retains
the previously completed required-at behavior. Reverse the associated new test
and specification paragraphs selectively, without resetting earlier work.

Follow-up gate: observe normal user-initiated retrieval traces and confirm that
closure produces a grounded response or a truthful uncertainty statement. Do not
raise round/context limits merely to hide repeated-query failures.
