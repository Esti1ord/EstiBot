# Invented-only vision route value comparison

## Authorization and scope

User explicitly authorized paid synthetic comparison of official DeepSeek with
their GPT relay, including GPT models beyond the prior configured pair, with
value for money as the goal. Production baseline `5a03db5` remains unchanged.
No QQ sends, private images, chat replay, model configuration edits or service
restart. This is a route-screening study, not a rerun of any frozen OCR ablation.

## Preflight and fixed protocol

Authenticated relay model discovery listed three selected candidates:
gpt-5.6-luna, gpt-5.6-terra and gpt-5.5. Other advertised models are excluded to
bound spending; image-generation models are not image-understanding candidates.
The directory does not prove upstream identity or image capability. Pricing
lookup returned HTTP 401 both without and with the supplied API key. Thus relay
currency costs are unknown; official OpenAI rates must not be substituted.
Official OpenAI documentation was inaccessible during preflight. DeepSeek's
official vision documentation establishes Flash image-input support.

The operator populated image key-reference fields with literal keys. The isolated
runner accepts that supplied key in memory without logging it or modifying the
production loader. Official DeepSeek credentials go only to its official host;
the relay key goes only to the configured relay endpoint.

Before any inference, freeze four new deterministic images: Chinese receipt,
dense inventory table, spatial/color/arrow diagram with an absent-author check,
and a simple cartoon. Each has four fixed structured answer fields. The same
PNG bytes and per-case questions are shared across routes. Exact typed field
matching is scored; missing keys do not score as correct unknowns. The cartoon
emotion field is an authored subjective proxy, not real meme comprehension.

Two rounds with rotating model order; one outstanding request; no retry or
fallback; maximum 32 calls. Each call uses a 30-second total deadline, 512 output
tokens, high image detail and short JSON output. Flash explicitly disables
thinking; GPT routes use their default. This compares usable route defaults,
not pure model quality under equal reasoning effort. Record empty/truncated
outputs and token usage rather than silently increasing budgets or rerunning.
HTTP 401/403/404 disables subsequent calls to that route. Other errors retain
their scheduled observations. Measure full response latency, not first token.

## Privacy, validation and limits

Runner: `scripts/compare_vision_value.py`; explicit `--live` required. Uses the
existing total-deadline HTTP helper and never imports runtime or persistent stores.
Only fixed labels, status, time, token counts and scores are emitted. No raw
responses, prompts, keys, endpoints or uploaded image bytes enter research logs.
Unit tests verify fixture construction, scoring, missing-key and type behavior.

This small suite can screen clear failures/latency gaps, not establish production
P95, broad accuracy or statistically significant superiority. Repetition may
benefit caches, and relay queueing is part of observed latency. No measured
currency price means no definitive cost-efficiency ranking. Retain all negatives.
Any production selection or changed budget requires a separate authorized change.

## Results

Protocol/tooling freeze: `0b582bf`. Executed once with
`PYTHONPATH=. venv/bin/python -u scripts/compare_vision_value.py --live`.
Exactly 32 HTTP calls completed, all with valid structured output, no timeout,
HTTP error or reported truncation. Aggregate-only observations are retained in
`vision-value-observations.jsonl`; raw answers were not retained.

| Route | Calls | Exact fields | Median seconds | Max seconds | Input tokens | Output tokens |
|---|---:|---:|---:|---:|---:|---:|
| deepseek-flash | 8 | 29/32 | 0.752 | 1.205 | 4698 | 250 |
| gpt-5.6-luna | 8 | 30/32 | 4.040 | 5.819 | 9072 | 524 |
| gpt-5.6-terra | 8 | 32/32 | 3.985 | 5.968 | 9072 | 292 |
| gpt-5.5 | 8 | 31/32 | 4.743 | 6.088 | 9072 | 752 |

By family, each has eight possible field hits across two repetitions. Flash
scored receipt/table/diagram/cartoon = 8/7/6/8; Luna 8/6/8/8; Terra 8/8/8/8;
5.5 8/8/8/7. These are structured-field matches, not audited semantic OCR
character recall. Only total correct fields were retained per response, so the
wrong field itself cannot be reconstructed without a new call; none was made.
Cartoon scores include an authored emotion proxy. Do not classify its miss as
proven factual hallucination. Two repeats of four images are not 32 independent
real-world image samples, and cannot establish a production error rate.

Flash reports 1664 cached input tokens. Under the retrieved official peak versus
off-peak published input/cache/output rates, these eight short-answer calls cost
approximately USD 0.000610092–0.001220184, before account-specific differences.
This is a formula estimate, not a billing reconciliation or a production per-image
forecast. Relay rates remain inaccessible; token counts alone cannot rank costs
across different model-specific tariffs or image-billing policies.

Screening interpretation: Flash offers a large observed latency advantage with
some accuracy loss; Terra is the strongest GPT candidate on this small suite.
Luna's name is not proof of better value, and 5.5 showed no quality/latency reason
to prioritize it here. A proposed cheap-fast default plus detailed-image review
route remains a design option, not a deployed behavior or a validated confidence
router. If choosing one quality-oriented route, verify Terra's actual relay rate
before calling it the best value. GPT defaults included model-dependent reasoning
tokens whereas Flash thinking was disabled, a deliberate route-level difference.

Three offline tests passed before inference. Final comparison/vision-adapter suite
passed 36 tests; compilation and `git diff --check` passed. Checks cover evidence
count, request caps and totals without additional paid calls. No service restart or
production configuration modification occurred; the operator's literal-key-in-
reference-field issue remains a separate deployment configuration repair.
Revert only `0b582bf` and this result-record delta to roll back tooling; no runtime
rollback is needed. All negative evidence and original OCR ablations are retained.
