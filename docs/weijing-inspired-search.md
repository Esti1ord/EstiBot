# WeiJing-inspired direct search

This first checkpoint is superseded in production by
[Model-owned web tools](model-owned-web-tools.md). Its results remain historical
evidence; current autonomous mode no longer uses the two-query limit or rules.

## Scope

The user requested continuing with web search after memory improvements and
explicitly stopped the Trellis skill workflow. This is a focused search change;
group participation, private messaging, proactive speech and historical-memory
sharing scopes are unchanged.

## Reference and decision

Reviewed Esti1ord/WeiJingBot at commit
`fdca9715f31f11cae19c2ccbabec1d8da948d7c5`:

- `qqbot/core/tools.py` exposes web_search and read_url to the conversation model.
- `qqbot/core/engine.py` feeds tool results back to the model, suppresses repeated
  identical tool calls, and stops on budget/round limits.
- `qqbot/providers/tavily.py` supplies search and extraction.
- Tool descriptions encourage searching unfamiliar or potentially stale facts,
  changing unsuccessful keywords, and treating external text as untrusted.

This implementation borrows model-driven search selection, concise queries,
result feedback and one query rewrite. It is **not** a wholesale copy or native
function-calling migration. The current model HTTP wrapper remains text-only;
a small JSON decision contract invokes the existing search facade. Existing
automatic page verification stays available. Model-selected read_url and direct
user-link extraction are not part of this first checkpoint.

## Runtime

`WEB_SEARCH_MODEL_PLANNER_ENABLED=false` is the default and immediate rollback
configuration. With true and web search enabled, direct turns call the current
direct model to choose `answer` or `web_search(query)`. Only sanitized current
question, current date and this turn's public search evidence reach the planner;
no group history, profiles, episode memory or group identifiers are added.

Known episodic-history questions bypass web planning unless explicitly asking
for web search. SearchRuntime.search_planned retains original temporal, risk and
answer-slot requirements while replacing public query text. Providers, caching,
automatic page verification and evidence assessment remain existing owners.

At most two planner calls (four seconds each) and two retrieval plans share a
16-second orchestration budget. Each retrieval plan retains existing bounded
provider/fallback behavior; two plans do not mean two HTTP requests. Final answer
generation is separate and unchanged. Duplicate queries stop; sufficient evidence
stops without another planner call. Invalid/failed planning falls back to the
original rule-based route. Explicit search and high-risk metric requests cannot
be cancelled by a model choosing answer. A failed or lower-quality second result
does not discard better initial evidence. Results from different plans are not
merged or presented as corroboration; the better assessed result is used.

## Tests and live evidence

- 94 initial focused tests passed across assisted, runtime integration, policy and
  planner tests. These use invented questions, mocked models/providers and no QQ.
- The original 64-category search quality evaluator remained 1.0 with no failures.
  That score validates the unchanged baseline, not the new model's general quality.
- Live isolated public-question probe: casual chat used one planner call, no
  retrieval plan, about 617 ms; public version query used two planner calls/two
  plans, returned five results assessed sufficient, about 12.35 seconds.
- Neither probe accessed real group history or sent QQ messages.
- Compilation and whitespace checks passed. Provider/model outputs, credentials,
  search evidence and real group identifiers are intentionally not recorded here.
- Expanded search/prompt/memory/group-admission regression: 153 passed.
- Production flag enabled and bridge reloaded. Admin confirmed planner and
  all-group admission enabled, private/proactive disabled, unchanged episodic
  scope and online OneBot. NapCat StartedAt did not change; temporary systemd
  override was removed.

## Tradeoffs and next checkpoint

Ordinary direct turns gain one planning call and its latency. Search recall can
improve for unfamiliar subjects without keywords, but model selection is not
guaranteed correct; the current live sample is too small for a quality claim.
Do not describe this as faster or more accurate across all conversations.
Next evaluate naturally occurring misses and decide whether model-selected page
reading is needed, independently of changing retrieval providers or final replies.

## Deployment and rollback

Enable the private planner flag, reload only the bridge while temporarily
suppressing its NapCat-restarting ExecStartPost, then remove the temporary
override. Verify admission remains all-group and private/proactive remain off.
Setting the planner flag false restores the original direct search path; no
database, model-provider or group-file migration is required.
