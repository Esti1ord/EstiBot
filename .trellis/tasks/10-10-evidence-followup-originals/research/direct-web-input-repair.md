# Direct model-owned web input repair

## Goal, baseline and scope

The user requested WeiJing-style model choice of queries and URLs after
calendar/elliptical-follow-up failures. Baseline: the native answering model could
request a search without specifying its query; a separate public-only projection
model recreated the task without date or full context. Page reads accepted
registered source IDs only. Old-period results were mistaken for indexing failure.
This phase changes web input ownership, not persona, participation, memory scope
or model/provider selection.

## Authorization and initial review

Automatic approval review initially rejected direct production mutation because
context-derived arguments could export selected group information without specific
consent. That rejected command did not execute. A credential-free candidate was
prepared and tested without activation. On 2026-10-11 the user explicitly authorized
context-derived search arguments to the existing search services and directed that
this class of permission need not be requested again. Application and activation
followed that authorization. AGENTS.md records it outside the managed block.

This supersedes public-only projection and identifier-redaction requirements for
native web inputs. Credentials protection, SSRF checks, group separation/deletion,
cost/time bounds and existing private/proactive switches remain. It does not
authorize unrelated external writes or cross-group memory.

## Applied implementation

The answering model supplies web_search(query) and read_url(url), resolving entities,
dates, previous messages and quoted links in its normal conversation. Remove the
mandatory second query-model call. Preserve source/previous selectors, offset/find,
public URL validation and the existing SSRF owner. Native answer metadata supplies
current time/timezone. Observations name the selected query/URL and distinguish
not_executed, empty, failed and ok. Successful evidence survives later failures.

Remove native 200-character truncation through owner, runtime, primary provider and
evidence storage. Authorized normalization removes CQ/control syntax and normalizes
whitespace only. Selected handles and numeric terms reach Tavily unchanged through
the existing native_model request marker and route cache; legacy requests retain
their older normalization. Compact valid calendar periods survive legacy cleanup.
Evidence capsules preserve admitted queries within the existing serialization
budget, reporting omitted queries and dropping excess query entries before useful
sources. No topic veto, keyword ranking or sufficiency gate decides continuation.

Prompt/schema wording permits model-selected context-derived terms. Attribution
still distinguishes group history from public namesakes. Private/proactive speech,
memory/image owners and the native manual-login configuration are unchanged.

## Validation

Earlier calendar/status regressions: 84 passed. Credential-free candidate: 169
passed. Applied regression: 306 passed; expanded final regression: 318 passed in
9.61 seconds. Two old query-projection tests now exercise the direct interface.
Existing capacity assertions expecting temporary person numbers were updated to
verify stable account attribution; memory production behavior was not changed.
One new assertion initially mismatched whitespace normalization and was corrected.

Final command: venv/bin/python -m pytest over test_direct_web_model_inputs,
test_answer_agent, test_public_evidence_followup, test_tavily_provider_v2,
test_search_answer_provenance, test_search_runtime_v2_integration,
test_search_policy_module, test_reply_focus, test_search_cache_module,
test_search_v2_contracts, test_episode_originals, test_reply_compression,
test_account_identity, test_direct_answer_budget, test_direct_answer_preservation,
test_generation_service_module, test_transcript_prompt and
test_answer_context_capacity, with -q. Compilation of the touched answer/search
modules and git diff --check passed. Fixtures cover query/URL chaining, calendar
selection, numeric/handle preservation, actual mocked HTTP dispatch, previous
sources, pagination, evidence retention, credentials and storage omissions.

Live functional probes used the configured official model and existing search/page
stack with invented public conversation only. An implicit-current-period question
selected the correct current year in both queries, each returning five sources;
the two-round probe took 8.81 seconds. A follow-up referring to a URL in preceding
conversation directly opened that URL and recovered the requested directory entry;
it took 6.19 seconds and one tool call. No private-history model replay or synthetic
QQ message was sent. The isolated probe did not run production reply compression.

These smoke measurements are not a before/after latency benchmark or comprehensive
recommendation evaluation. An earlier separate public-page probe returned an HTTP
failure; availability remains site-dependent. Natural group-chat accuracy and
full-pipeline response time require subsequent real traffic.

## Deployment and rollback

Deployed 2026-10-11 by restarting qq-bot.service only, after asserting ExecStartPost
is empty. Service is active, bridge health is OK, authenticated OneBot is connected
and online with zero pending calls and zero event errors. NapCat StartedAt is
unchanged, confirming it was not restarted.

No commit created; the pre-existing dirty worktree is preserved. The pre-direct-input
baseline is /tmp/esti-direct-web-approved-uim113ef. The earlier calendar/status-only
backup is /tmp/esti-web-calendar-uf676ya6. The credential-free candidate patch remains
at /tmp/esti-direct-web-candidate-q2j5_019 for review; it predates authorized native
normalization refinements and must not be reapplied as the final version. Revert
only phase-specific hunks using these private baselines, rather than whole-file
resets over other work.

## Follow-up and gate

Observe naturally occurring follow-ups for entity/year selection, direct-page
continuity, evidence retention and elapsed time. Broader accuracy/latency claims
require several real questions. Do not add another planner, keyword veto or
sufficiency score on the basis of these limited smoke results.
