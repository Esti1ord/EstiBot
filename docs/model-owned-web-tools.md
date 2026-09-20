# Model-owned web tools

## User-directed change

The user explicitly requested WeiJing-style freedom: the model decides whether
to search, what to search, which pages to read, and when enough work has been
done. The previous two-plan assisted implementation is superseded for production
when WEB_SEARCH_MODEL_PLANNER_ENABLED=true. False restores the legacy rules.
Trellis skills and task operations were not used for this change.

## Implementation

`search/autonomous.py` runs JSON actions `web_search`, `read_url`, and `answer`.
This is model-directed tool execution over the existing text transport, not a
claim of native provider function calling. The configured direct model owns all
three decisions and can select source IDs for final answer context.

`SearchRuntime.search_tool` executes one model-written query through the existing
primary provider/cache. It does not classify keywords, expand queries, rank
sources, automatically fetch, call assist, or run an evidence sufficiency gate.
`read_url_tool` reads public HTML through the existing DNS-pinned reader, including
user-provided URLs. HTTP credentials and private-network destinations remain
rejected. Tool failures are observations, not forced refusal or rule fallback.
Duplicate calls return feedback so the model can choose a different action.

The final answer generator receives the model-selected actual source material,
not a fabricated evidence score or a model-authored claim disguised as a source.
It still uses the normal group's answer pipeline. No group history, profiles,
episodic memory or private identifiers are added to search-planning input.
Private chat and proactive speech stay disabled; group admission stays open.

## Operational fuses

Eight decision rounds and 45 seconds per reply bound runaway calls. Individual
model decisions have five-second deadlines and tools ten-second deadlines.
These are request-count/time limits, **not** an exact currency ledger. No keyword
override forces searching or stopping, including explicit-search, high-risk or
history-worded questions. Model failures do not silently run rule-based search.
Already retrieved sources remain available to the final answer after a timeout.

Source text, source count and final prompt size are bounded independently of HTML
download size. Provider result ordering is retained; cross-query score ranking
does not choose the final evidence. `answer.sources` selects/reorders sources.

## Larger pages

The old reader limited raw HTML to 512,000 bytes. A public documentation page of
536,853 bytes reproduced `too_large`, despite being a normal usable document.
Autonomous reads now accept a bounded prefix with an explicit truncation marker
if a page exceeds the resource cap. Legacy reads retain rejection by default.

Following the user's separate explicit request, both the deployment setting and
default are raised to **5,000,000 bytes**, configurable to **10,000,000 bytes**.
Configuration normalization and the former hidden two-million-character HTML
parser limit are aligned with the new ceiling. A regression fixture puts real
paragraph text after 2.1 million script characters to detect silent parser loss.
The prompt excerpt remains independently bounded: downloading a large document
does not send its scripts or entire HTML to the model.

## Verification and retained failures

- Initial new tests exposed two fixture mismatches (old four-second assertion and
  a DNS mock missing keyword arguments); both corrected to the real interfaces.
- Live public search: model made two decisions, one search, selected two sources,
  then ended in about 3.25 seconds.
- Initial live page request failed at the old 512 KB cap; this negative result is
  retained. After bounded-prefix handling, the model made two decisions and one
  page read, selected one source, and explicitly received the truncation marker,
  in about 2.52 seconds. The no-send final generation succeeded (44 characters).
- 186 focused tests passed before the final larger-page tests; the final suite
  includes configuration and late-page extraction regressions as well.
- Final combined suite: 188 passed, including the larger-page regressions.
- A separate live full-download check after raising the default hit a network
  timeout. This is retained as a limitation, not reported as successful full-page
  retrieval. The earlier no-send model/page pipeline passed with an explicitly
  marked prefix; deterministic tests prove reading beyond the former parser cap.
- The legacy 64-category evaluator remained 1.0, with no failures. This validates
  the rollback path, not the model's open-ended retrieval accuracy.
- No real group history was replayed and no test messages were sent to QQ.

## Deployment / rollback

Reload only the bridge with its NapCat-restarting ExecStartPost temporarily
suppressed, then remove that drop-in. Verify model_owned mode, QQ online,
all-group admission on, private/proactive off, unchanged memory consent scope,
and unchanged NapCat container start time. WEB_SEARCH_MODEL_PLANNER_ENABLED=false
restores the old rules; the prior implementation commit is c7d639e.
There is no model/provider/credential migration and no database migration.
Deployment checks confirmed model_owned mode and a 5,000,000-byte page limit,
online OneBot, unchanged NapCat start time, unchanged memory scope, private and
proactive disabled, and removal of the temporary restart override.

## Limitations

This is not unlimited network access or an exact reproduction of WeiJing's
currency accounting. It supports public readable HTML, not login-protected pages,
JavaScript browser rendering or arbitrary binary files. Truncated documents are
explicitly marked. Current-turn context is available to planning; private history
is not newly granted. Live probes establish mechanics, not broad answer quality.
