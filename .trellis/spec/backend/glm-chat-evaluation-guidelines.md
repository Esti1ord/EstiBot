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

## Paired attribution ablations (2026-11-22)

### Scope and signatures

`attribution_ablation.Adapter(arm, prepared, complete=...)` wraps only the local
synthetic evaluator's provider boundary. It is never imported by production
runtime. `scripts/evaluate-attribution-ablation.py --live --split diagnostic|holdout|natural
--arm <name> --output <new-dir>` reuses the same prompt preparation, answer loop,
local tools, transport and receipts. Omit `--live` for no-provider preflight.

### Contracts

- `baseline` is byte-equivalent at the API boundary. `short_labels` consistently
  projects account strings and restores tool arguments before local execution;
  raw provider output remains in the trace. This experimental inverse also
  restores labels emitted inside text-tool arguments; that is not a leak fix.
- `author_index` adds only author-to-message relationships, never oracle facts.
  `native_names` adds API message names without editing original content.
  `evidence_first` selects at most four existing message IDs with the same model
  and appends their original records, not generated factual summaries.
- A failed/invalid locator keeps original history, records failure and consumes
  its time and usage. Its tokens are charged to the existing answer budget.
  There is no independent retry, fallback or actual side effect.
- Preserve original 25-case fixtures/checks. Diagnostic oracles and reviewer
  rubrics are local evaluation data, never sent to the model. Tests use invented
  accounts exclusively. Save all arms/repeats, source hashes, raw requests,
  results and errors under a new output directory.

### Error and interpretation matrix

| Observation | Interpretation |
|---|---|
| API accepts message.name | Transport acceptance only; not proof model sees it |
| Locator returns a temporary ordinal instead of message ID | Invalid selection; no guessed identity binding |
| Correct target plus correctly attributed contrast | Strict token proxy may fail; not automatically a semantic error |
| Correct opening followed by false account merge | Attribution failure in full visible output |
| Missing/failed response | Unavailable; remains in total denominator |
| Missing human review | Pending, never inferred from protocol checks |

### Good/base/bad and validation

Good: compare matched author-swapped cases and independently inspect complete
outputs. Base: protocol success with semantic quality still pending. Bad: select
an identity scheme only because HTTP succeeded or a brevity-sensitive proxy rose.

`test_attribution_ablation.py` checks immutable original records, no oracle
leakage, invertible labels/tool targets, API field serialization, shared locator
costs and invalid-selection behavior, no-live preflight and non-overwrite. Mock
transport only proves client serialization; provider field visibility requires
a separate, recorded live capability probe.

### Wrong versus correct

Wrong: reinterpret a failed frozen gate or count a natural-case completion flag
as semantic attribution. Correct: retain failed evidence, label the metric's
limits, and define a distinct experiment before testing a different hypothesis.
Developer source comparisons live in `developer-review.json`; user `review.json`
ratings are never filled automatically.

## Grounding optimization arms (2026-11-22)

### Scope and signatures

`--arm source_focus|clean_locator|metadata_scope` adds explicit experimental arms;
old defaults remain unchanged. `--split grounding_holdout` selects eight invented
independent cases, including an identical-history/current-author-swapped pair.
`glm_chat_eval.prepare(..., source_focus=False)` uses the real renderer.

### Contracts

- `source_focus` changes only existing candidate projection to complete originals.
- `clean_locator` uses the same locator rule/parser/cost budget as `evidence_first`,
  with just original message records and current author/text/quote IDs. Omit the
  answer persona, view/ref aliases and temporary ordinals from that request.
  Full original answer context remains after locator success or failure.
- `metadata_scope` replaces only the view reading-guide prefix at the experiment
  provider boundary; view data and production constant remain unchanged.
- `api_calls[].http_status` records the existing provider diagnostic status when
  supplied. Do not retain provider error text or invent absent historical codes.
- Natural and independent natural summaries label checks as nonsemantic. Preserve
  original 25-case fixtures/checks; developer review remains separate from user
  review. Correct target attribution is not a complete-factuality pass.

### Validation, examples and tests

Invalid locator structure/foreign ID: keep failure and originals, never guess.
Locator timeout followed by a sent answer: keep both failure and visible output.
Successful target followed by false identity merge: whole-output failure; a
correct opening cannot erase contradictory continuation. Missing user score:
remain pending. Extra-source facts and internal-ID leakage are separate findings.

`test_attribution_ablation.py` tests both locator arms' parsing, one-time charges
and failed-locator continuation. `test_attribution_source_focus.py` checks real
source projection, minimal locator input, prefix-only metadata replacement,
status-only diagnostics and independent pair/rubric isolation.

Wrong: deploy because locator JSON validity improved. Correct: record structural
improvement separately, confirm full-output attribution on independent material,
and retain negative results when the benefit does not reproduce. All three
optimization arms remain experimental after this run.

The optional `directory_names` arm omits a historical message's `name` only when
the existing delivery directory contains the same display name for its stable
author. Changed historical names stay attached to their messages. The
`directory_holdout` split contains author-swapped pairs, a reported event and a
renamed author. Compare the entire output and inspect the first actual request
when measuring input length. `Prepared.messages` precedes the adapter projection.

After directory rollout, the normal answer loop applies the directory projection
before the first provider call. The legacy ablation arms restore their original
history from the same request for comparison. The optional current_author_field
arm builds on directory_names and marks complete raw records by account equality.
The speaker_holdout split uses three author-swapped scenarios and two controls.

The speaker_confirm split compares directory_names and current_author_field on
fresh invented target dialogues. Its third swapped-author pair includes a
reported statement. Keep the record author fixed when interpreting which
participant owns each object. Review all displayed messages, including text
delivered before a later API failure, against the original wording.

The continuation and continuation_confirm splits use reply_ownership versus
directory_names. Apply the one-clause substitution after controller policy
assembly on each answering request. Inspect the full displayed replies for the
owners of incidental experiences, recording direct-answer accuracy, explicit
misattribution, ambiguous jokes and requested commentary separately.

For multi-person follow-up comparisons, score the entire reply against the invented
source lines. Keep missing replies in the denominator, and identify transport failures
separately. Compare required commentary and optional jokes, swap the requesting
account, and distinguish the reporter from the subject. Record developer judgements
separately from user review. The owner_transfer split is a held-out model comparison.
