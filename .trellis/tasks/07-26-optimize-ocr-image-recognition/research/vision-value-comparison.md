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

Pending one authorized live run. No recognition or production improvement is
claimed by writing this protocol. Revert only this standalone runner/test/record
commit to roll back the research tooling; no runtime rollback is needed.
