# GLM Chat Evaluation

## 1. Scope / Trigger

Use this suite to evaluate the configured GLM's current group-answer behavior.
It replaces the three attribution/text-send/action probes and prewritten S2
behavior scores. Preserve code regression tests and frozen research evidence.
See `docs/glm-chat-evaluation.md` for case coverage and local review instructions.

## 2. Signatures

```bash
venv/bin/python scripts/evaluate-glm-chat.py --output logs/glm-plan
venv/bin/python scripts/evaluate-glm-chat.py --live --concurrency 2 --output logs/glm-run
venv/bin/python scripts/evaluate-glm-chat.py --summarize logs/glm-run
```

The runner is `qq_hermes_bridge.glm_chat_eval.main(argv=None)`; fixtures live in
`tests/fixtures/glm_chat_cases.json`. Optional `--case`, `--seed`, `--repeats`
select diagnostic scope. Default repetitions are two, concurrency one.

## 3. Contracts

- Offline mode must not load `.env` or call providers. Live mode uses the current
  primary GLM, direct timeout/token settings and controller stage, without fallback.
- Reuse transcript/view/source identity, answering loop, calculator, text receipt
  and final text rendering owners. Never import production runtime or bridge.
- Fixtures contain invented histories only, with current/history times on the
  same clock. Rubrics, expected answers and archive records remain outside the
  initial model input. Archive content becomes available only through tool calls.
- All external tool execution is local simulation. Media acceptance is not
  delivery. Busy draw has no fabricated receipt; repeated accepted media requests
  return duplicate; repeated stat returns the cached receipt. Accepted draw
  deterministically receives its simulated background notice before the next turn;
  voice does not complete synthesis during the fixture.
- Save every attempt, provider error, repair and displayed output. Record suite
  and working-code hashes. Require a new directory; never overwrite a failed run.
- `review.json`: attribution/facts/appropriateness/brevity are null/pass/fail/na;
  naturalness is null or integer 1–5. Preserve existing reviewer input. Report
  only completed-run ratings; missing ratings are not passes. Interrupted runs
  can rebuild `review.md` from saved results without a provider call.
- Mechanical checks are protocol evidence, not semantic correctness. Explicit
  multi-message requests check send-before-search order, not just message count.

## 4. Validation & Error Matrix

| Condition | Outcome |
|---|---|
| Non-GLM primary in live mode | Stop before evaluation |
| Existing output directory | Refuse overwrite |
| Timeout, transport or controller failure | Retain failed attempt |
| Optional response failed without explicit silence | Not a successful silence |
| Fluent promise without required tool execution | Fail required-tools check |
| Queued media | No invented delivery receipt |
| Missing review or score 4.5 | Pending or invalid; never rounded silently |

## 5. Good / Base / Bad Cases

- Good: paired authors, equal histories, independent evaluation of attribution.
- Base: successful tool protocol with semantic review still pending.
- Bad: prewrite the plan/body, assert equality, and claim GLM understands speakers.

## 6. Tests Required

`tests/test_glm_chat_eval.py` covers identity/time/input integrity, real send
receipts, no-tool false claims, media admission/dedup, cache behavior, explicit
silence versus failure, scoped archive retrieval, calculator, partial web failure,
send ordering, offline isolation and review recovery/preservation. Fake completion
tests verify the evaluator only; live results remain separate.

## 7. Wrong vs Correct

Wrong: a successful JSON response counts as a natural and correct reply, or only
the best of repeated calls is retained.

Correct: all calls are retained; mechanical, provider and independent semantic
judgments are reported separately. Harness corrections invalidate affected
conclusions and receive a new full-run directory, never selective reruns to pass.
