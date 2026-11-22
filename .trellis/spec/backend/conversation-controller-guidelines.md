# Scoped conversation controller B

## Current context delivery (2026-11-22)

The current context path permits direct replies and delivery selection without
a content plan. Optional name invitations still require actual addressing; a
legacy `turn_plan` shape must not bypass that same decision. Real @ and admitted
proactive opportunities retain their separate existing contracts. Other study
stages preserve their earlier plan protocol. See prompt and action-tool specs
for native query prefaces and actual media-notice receipts.

## Minimal reply plan (2026-11-22)

The operator requested fewer formatting obligations. This supersedes older
mandatory plan-field contracts below; archived study evidence is unchanged.

- Only `turn_plan.point` is required. Omitted `focus_refs` defaults to `current`;
  `unresolved` remains optional. Social action defaults to `answer`, and the
  addressee defaults to the current initiator.
- A social addressee accepts a registered person key, an empty string for the
  group, or the existing kind/ref object. Selecting a recipient does not imply @
  or a quote.
- Normalize misplaced `reply_to`, `mentions`, `addressed_to_me` and
  `opt_out_minutes` from the plan into delivery fields without an extra model
  call. Identical duplicates are accepted; conflicting values produce
  `controller_delivery_conflict` before state is committed.
- Target/source validation, participation, actual-send receipts, group isolation
  and shared budgets remain in force. Persona content is unchanged.

## Reply-loop simplification (2026-11-21)

The operator requested general, minimal requirements across the reply pipeline.
This supersedes the older one-return-to-reading and prose-free data-tool
contracts below; archived study results remain historical evidence.

- `Controller.start_read()` invalidates an accepted plan on every return to
  reading. The existing shared round/token/tool/time/context budget bounds the
  loop; there is no independent one-return fuse. Replanning still uses registered
  sources and group-local delivery targets. Reads reserve plan/body rounds.
- Native data/action tools may accompany assistant commentary. The commentary
  stays in the model transcript and is never sent as the final reply. Tool names,
  argument schema, truncation, permissions and single action-call rules still
  apply. `choose_delivery`, `skip_reply`, `send_text` and `finish_reply` retain
  their distinct control protocol; mixed control batches are not executed.
- Per-round budget/send/action/draw state is appended only to the current model
  request, not the persistent session. Keep the actual assistant/tool pairs and
  receipts. Context accounting and trace observation use the exact dispatched
  request including transient state. Never infer tool success from commentary.
- Tests cover repeated replan/read, tool commentary, exact draw execution count,
  latest-only state, source revocation, optional participation and shared fuses.
  This is a production simplification, not a new scored research ablation.

## Single social recipient (2026-11-20)

- Trigger: live social-plan requests repeatedly failed on two differently shaped
  copies of the same recipient. `SocialController.schemas()` now advertises only
  `turn_plan.addressee`; `choose()` resolves that field as the sole authority.
- Contract: nested `{kind, ref}` remains mandatory and group-local. A retired
  top-level `addressee`, if repeated, is inert: it cannot override the nested
  recipient, affect quote/mentions, rescue an invalid recipient or spend repair.
  Other unknown fields and invalid nested shapes remain errors. No new flag/API.
- Matrix: valid nested recipient plus blank/serialized/conflicting retired field
  succeeds; unknown/self nested recipient fails; invalid quote/@ fails. Optional
  name participation, required real-at speech, opt-out and budgets are unchanged.
- Good: select one person in the plan and independently quote another message.
  Bad: expose both recipient copies and demand string/object equality. Never
  decode a retired field to guess the intended recipient.
- Tests: `test_controller_protocol_recovery.py` checks actual dispatched schemas,
  zero-repair delivery, quote/@ independence, invalid targets and one runtime send.
  Archived study classes preserve their original schema, conflict rejection and
  feedback in `conversation_social_study.py`; runtime never imports that adapter.
  Historical fixtures, metrics and negative evidence remain unchanged.

`conversation_controller.py` owns request-local plan shape and transitions only.
`answer_agent.run` remains the sole native model/tool loop. Runtime owns scope,
source lifetime, model routing, queue state and sending; original tool owners
retain history/search/media permissions and retrieval semantics.

- Default-off `CONVERSATION_CONTROLLER_ENABLED` requires A1's enrolled
  scope (single test group or explicit all-group rollout), native answering, delivery actions, transcript renderer and an actually
  rendered information view. A1 budget fallback also falls back to the legacy
  controller. No private or proactive admission is added; old F5 stays optional.
- Candidate-only `choose_delivery.turn_plan` contains point, registered focus
  refs and optional unresolved items. Existing `Targets` resolves delivery.
  No new social-action taxonomy or language style is selected in B.
- Attribution guidance runs before planning in this same scoped controller.
  Reuse `point` to state the relevant subject/conditions in multi-person or
  quoted material, and `focus_refs` to locate the corresponding originals.
  Distinguish account identity, material speakers and uploaders; follow the
  referenced image instead of a newer distractor. Bubble boundaries alone do
  not establish different speakers. Ordinary banter still needs no identity
  inventory. These are model instructions, not new fields, semantic validators,
  required reads or spoken disclaimers; parser and repair contracts stay fixed.
- Corrections reuse the next request's existing plan: revisit the challenged
  statement and original material, update `point` when subjects/conditions change,
  and never use an earlier bot answer as independent evidence. A challenge is
  not automatically true. No correction classifier, persistent dispute store,
  additional validation round or unconditional apology is introduced.
- Factual conclusions keep the accepted evidence/plan's conditions, comparison
  direction, dates, units and gross/net basis. Assumptions stay assumptions;
  time-sensitive conflicts may use existing model-selected reads. Extra causal
  or personal claims are not justified by banter. No mandatory verifier or
  universal disclaimer is added; semantic acceptance remains separate.
- Observe may read or explicitly skip before deciding to speak. Plan, reading
  and body cannot share one assistant response. No-read speech takes two rounds;
  optional silence takes one. Real platform at cannot skip and does not dictate
  topic/addressee. Optional name invitation and existing opportunity gates remain.
- A planned response may return to reading once; invalidate plan/draft before
  execution, even when reading fails. A second read batch while still observing
  is ordinary reading, not another return. Replan before expression.
- Duplicate JSON keys, unknown refs/delivery targets, mixed calls, early bodies,
  empty results and failed output validation share one repair allowance. There
  is no extra wrap-up round; original deadline/token/tool/context fuses apply.
  Reserve two later rounds for a read (plan and expression). No partial draft
  bypasses the candidate's completion/guard boundary.
- Source aliases travel through typed `view_refs` metadata, including copying
  and naturalness attachment. Never parse model/source text to register them.
  `current`, registered `sN`, directory `message:ID`, retained tool `oN` and host
  arrival `aN` refs are local locators, not truth certificates or tool selectors.
- A tool returning text is only `returned`, never verified. Underlying empty,
  failure and partial reports remain intact; exceptions are `unavailable` without
  raw diagnostics. Host truncation is marked `partial`. Fit the serialized
  wrapper in the shared context budget; retain earlier successful evidence.
- Availability is checked before/after model and tool awaits and under the send
  lock after rate waiting, including quote rejection retry and failure notices.
  Revocation must suppress real-at fallback as well as optional content.
- Candidate plans are private request state; passive status exposes fixed flags,
  counts and error categories only. Existing opt-in traces keep their own policy.
  Mechanical tests are not semantic/human acceptance. Keep A1 and F5 negative
  evidence unchanged; no automatic C stage or deployment after passing tests.
- After a plan is accepted, hide `choose_delivery` until a read invalidates it.
  Still reject stale/repeated calls with the original single repair budget.
  C1+ feedback identifies invalid refs, missing plan, repeated plan, schema and
  read-phase errors. Never auto-correct refs, execute a mixed batch or widen the
  parser. `protocol_error_code` only returns fixed `PROTOCOL_ERRORS` members.
- Persist `controller_protocol` with the existing interaction hash, fixed reason,
  round and repair-available boolean. Runtime-stat sanitation drops every other
  supplied field and maps unknown reasons to `unknown`. This survives content
  trace deletion without preserving source content or claiming semantic failure.

Tests: `test_conversation_controller.py`, `test_conversation_controller_runtime.py`,
A1 projection/runtime tests and unchanged native/intent regressions.
`test_conversation_attribution.py` verifies existing plan/body acceptance and
scope with invented attribution cases; scripted passing outputs are not proof
of model comprehension. `conversation_attribution_s2.json` also supports the
bounded development comparison recorded separately in D8.
`test_controller_protocol_recovery.py` covers stage exposure, stale calls,
specific bounded recovery, persistent safe reasons and private-data rejection.

## Concise controller instructions (2026-11-02)

- Scope: only an instantiated controller selects `CONVERSATION_POLICY` and
  `CONCISE_DELEGATION_POLICY`. Ordinary native requests retain their policies.
- Signature: `transcript_prompt.concise_controller_system(text: str) -> str`
  replaces the complete recognized compiler prefix in the answer loop's private
  message copy. It consumes the existing ordered optional focus/evidence/role
  blocks and stops at `IDENTITY_HEADING`; everything after that boundary is
  byte-preserved. It never searches inside administrator role text.
- Contracts: compilation, source selection, view metadata and fallback remain
  unchanged. The view guide, controller protocol and expression handoff are
  shorter. Voice/organization prohibitions are not re-added after compaction.
  Existing schemas, budgets, real-at obligation, name participation, opt-out,
  read invalidation and source revocation still enforce the same behavior.
- Validation: unknown/incomplete prefixes are returned unchanged; repeated
  compaction is idempotent. Disabled/outside/fallback paths use legacy rules.
  Runtime data or role text containing policy literals cannot become a match
  unless the entire compiler-owned leading sequence matches.
- Examples: compact a recognized compiler prefix, preserve an identical policy
  quoted inside the role; preserve custom standalone system messages. Never use
  unrestricted replacement across the complete system message to remove prose.
- Tests: `test_concise_controller_prompt.py` checks actual request composition,
  role/source preservation and reduction; existing controller/runtime/candidate
  tests cover admission and protocol. Subagent workflow studies must import the
  active concise delegation block so removal, measurement and frozen manifests
  describe the actual request. Existing frozen study artifacts remain frozen.
- Shorter instructions and scripted tests do not establish improved semantic
  accuracy or naturalness; record those as subsequent natural-traffic outcomes.

## Scoped decimal calculator

### Scope / trigger
Only an actually constructed controller adds `calculate` to the parent tools.
Ordinary groups, disabled controllers and view-budget fallback do not expose it.

### Signatures
`calculator.calculate(expression: object) -> str` returns JSON. The tool takes
one required string `expression` (at most 512 characters).

### Contracts
Support decimal literals, parentheses, unary signs and `+ - * /`, with 34-digit
decimal precision, at most 128 AST nodes, depth 32 and nonzero magnitudes within
1e-100..1e100. No eval, names, calls, powers, files, network or state. Return
`ok`, the expression, result text and `rounded`; do not certify units/formulas.
The model chooses whether to call it under the existing tool/round/time budget.

### Validation / errors
Invalid/unsupported syntax, excessive complexity, division by zero and range
overflow return fixed errors, never raw exceptions or a fabricated result.

### Good / base / bad cases
Good: `(24-20)+4` after identifying the intended midnight interval. Base: simple
chat uses no tool. Bad: execute arbitrary Python or treat a correct sum as proof
of a health assumption or gross/net formula.

### Required tests
`test_calculator.py`: exact decimal arithmetic, rounding, units/assumptions,
hostile/expensive expressions, actual parent execution and disabled-scope absence.

### Wrong versus correct
Wrong: use `eval` or globally append the tool. Correct: parse a small arithmetic
AST and register only after controller admission, returning a normal observation.

## Selectable continuation candidates (default off)

The explicit `CONVERSATION_CANDIDATE_STAGE` enum is interpreted only after the
existing B enrollment, rendered A1 view and source checks pass. Empty or invalid
values retain B. Valid stages are cumulative: `participation`, `context`,
`language`, `unedited`, `release`, `continuity`. They select C1 social planning,
name-entry participation, C2 context, D1 wording, D2 editor bypass, D3 release
and E2 final delta as documented in `conversation-expression-guidelines.md`.
A stage change invalidates an in-flight enrolled request. No fallback to a
second controller, ordinary-group enrollment or proactive dispatch is allowed.

`allow_unaddressed` is for host-admitted name entries only: address interpretation
stays explicit but does not alone determine whether the bot may contribute.
Existing chance callbacks still apply; names remain optional and real mentions
remain obligatory. `fixed_decision` and the study's fixed social plans stay
strictly offline. Candidate stages are implemented, not semantically accepted.

## Scoped serialized-context budget

### 1. Scope / trigger

A rendered view can fit its 80,000-character ceiling while JSON serialization,
delivery catalogs and controller handoffs exceed the answer loop's 100,000-char
default. Raise capacity only for an actually instantiated enrolled controller.

### 2. Signatures

- `answer_agent.configured_context_budget(raw: str | None) -> int`.
- `CONVERSATION_CONTROLLER_CONTEXT_BUDGET_CHARS` defaults to `100000`, with
  inclusive bounds `100000..200000`; invalid values use the default.
- `answer_agent.run(..., context_budget=...)` and any later
  `speech_consistency.review(..., context_budget=...)` receive the same captured
  request budget. The answer-agent default remains unchanged.

### 3. Contracts

The setting applies only after enrollment, renderer, view and controller checks.
Ordinary groups, disabled controllers and projection fallback retain 100000.
It does not increase selected history, rendered view size, message count, model
output tokens, provider attempts, rounds, deadlines or participation scope.
The passive admin controller object exposes configured `context_budget_chars`;
`eligible` and actual projection still determine whether a request uses it.

A rejected controller context emits `controller_context_budget` to its observer
and the passive runtime log with fixed `phase=model|tool`, `context_chars`,
`context_budget_chars`, `message_count`, `reserve_chars` only.
The tool phase reports its control reserve separately. Never log source content,
IDs, prompts, tools, URLs or provider diagnostics as part of this event.

### 4. Validation / error matrix

| Input or path | Result |
| --- | --- |
| Missing/invalid/below minimum setting | 100000 |
| Setting 160000 | Enrolled controller receives 160000 |
| Setting above 200000 | Clamp to 200000 |
| Ordinary group/disabled/projection fallback | Original 100000 |
| Later semantic review | Same captured request budget |
| Escaped JSON exceeds old budget but fits new one | Preserve sources and reach normal plan/body loop |
| Character cap exceeded | No model call; content-free diagnostic and existing failure result |
| Tool-session growth crosses 128 messages within the character cap | Continue with the same session, tool pairs and source records |

### 5. Good / base / bad cases

Good: increase serialized headroom for already-selected dense context. Base:
legacy default remains fixed. Bad: raise output tokens/timeouts to address a
zero-round input rejection, or silently drop original messages to pass the fuse.

### 6. Required tests

`test_controller_context_budget.py` exercises parsing, escaped dense input,
source preservation, native HTTP payload preservation, char/message fuses,
runtime scope/fallback, later review propagation and content-free error logging.
Existing controller, view, candidate, transport and admin regressions still run.

### 7. Wrong versus correct

Wrong: change only the renderer ceiling or globally relax the answer-agent
default, overlooking the loop and review. Correct: capture one bounded budget
for the eligible controller and pass it through the complete existing path.

## Native session growth and source aliases (2026-11-04)

The 128-message constant bounds initial rendered snapshots, not evolving native
sessions. `answer_agent.run` no longer rejects a controller round or skips an
arrival/final recheck based on session message count. The serialized character,
round, tool, token and wall-time budgets remain authoritative. `native_chat`
transmits admitted sessions unchanged; do not drop tool pairs/history to reduce
message count. `test_controller_context_budget.py` verifies a real tool sequence
starting below 128 and ending above it, retained source/tool messages and the
mocked HTTP payload, alongside the remaining character-budget rejection.
