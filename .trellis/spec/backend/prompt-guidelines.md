# Prompt Guidelines

## Minimal GLM reply loop (2026-11-22)

Current context replies use shared general speech guidance without worked examples
or evaluation answers. Keep administrator persona unchanged. The default is a
short core response; details follow an explicit request. This supersedes older
paragraphs here prescribing default elaboration or identity-disclosure phrasing.
Current messages carry the stable author beside the text. Exact unique display
names may resolve through the existing directory; ambiguity never merges accounts.
Ordinary context replies need no content plan. Participation and explicit delivery
remain model choices; actual source validity, group scope and send receipts remain
host responsibilities. Query-associated visible content uses the existing send
path and allowance; control/media commentary stays unsent. Frozen study stages
retain their original planning contract. Never score protocol success as semantic
or naturalness success, or hide failed live samples.
Escaped paragraph separators may render as newlines; a single escape inside
a sentence is ambiguous and stays literal unless the preceding punctuation
marks a line boundary. Quoted strings, code and URLs retain their bytes.

## Pipeline-wide minimal expression (2026-11-21)

The controller and legacy native policies now keep only general tool/evidence
requirements; detailed usage belongs to the dispatched tool schemas. Default
and independent-role generation share minimal directness and reply-scope rules.
Tone is understood from context, without enumerated situation-specific response
instructions. The optional expression suffix follows the same principle.

Keep administrator identity, source/participant attribution, fact conditions,
native tool receipts and source-local references. Do not replace removed
examples with new templates, mandatory disclaimers, hard answer lengths or an
additional editor. The opt-in legacy editor remains disabled in deployment;
deleting inactive modules is not a live behavior improvement. Current context
candidate does not run the language suffix or a semantic review model.

## Minimal group-peer expression requirement (2026-11-21)

The operator rejected scenario-specific response guidance. The active shared
`conversation_voice.REPLY_SCOPE_RULE` now contains only the general requirement
to respond naturally and briefly as a group peer and stop when the current
utterance is addressed. Remove category/name rules, recipe examples, prescribed
answer shapes and staged expansion instructions. The organization rule only
asks for natural paragraphing and the information needed for expression.
Current-intent guidance retains contextual understanding and factual/participant
continuity without enumerating kinds of questions.

Keep the shared rule wired into both `RESPONSE_ORGANIZATION_RULE` and the concise
`answer_policy.CONVERSATION_POLICY`. The compiler replaces the longer block;
actual planning and final requests must receive the common requirement. The
plan point schema is neutral (key content, recipient and necessary conditions).
The base persona and legacy expression suffix use the same general principle.
No topic detector, body clipping, hard length ceiling or extra editor is added.
Tool execution, source attribution, group identity and delivery remain unchanged.

Earlier research records preserve previous category-specific implementations and
mixed sample results as historical evidence, not active prompt requirements.
Tests verify prompt transport and protocol integrity; they do not prove future
naturalness or brevity. Do not add another scenario example to optimize a single
observed chat failure without a new user-directed change of approach.

## Direct expression without blanket hedging (2026-11-20)

`conversation_voice.DIRECTNESS_RULE` distinguishes subjective stance from
uncertain factual claims. Default and independent-role generation/editing use
it through `RESPONSE_ORGANIZATION_RULE`; enrolled native answering uses it
through `answer_policy.CONVERSATION_POLICY`. The concise compiler intentionally
replaces the longer voice block, so editing only `conversation_voice.RULES`
does not update that live path. Verify both planning and final requests in
`test_concise_controller_prompt.py`, with both role branches and unchanged
source material and tool receipts.

Opinions, preferences and contextual banter may be direct without obligatory
balance, disclaimers or a closing qualification. Genuine uncertainty applies
to the particular fact, with conditions explained when they affect the answer.
Do not broaden factual evidence requirements to all judgments. The base-persona
attitude edit is explicitly authorized by the user's 2026-11-20 request.
No hedge-word filter, forced editor, extra model, participation change or
routing change belongs to this cleanup. `test_expression_rule_retirement.py`
retains both direct stance and uncertain factual wording byte-for-byte at
delivery. Small invented provider smokes do not establish general naturalness.

## Current capabilities and own-history evidence (2026-11-19)

`answer_policy.CAPABILITY_POLICY` is shared by native and concise-controller
policies. Tool schemas provided during this request describe capabilities;
the current phase's subset determines what can be called now. Platform receipts
define executed operations and results. Group discussions about a bot are not
current deployment configuration. Native answering retains a short enabled-name
directory derived from its existing schemas (plus admitted send_text), because
the API tool list narrows during planning/expression. This is not a separate
capability registry or evidence that a tool ran. Own actions are checked against self-marked
originals or `search_history(direction="outbound")`; another bot's first-person
statement and this bot's old summary are not independent proof of those actions.
Reuse the existing source/account fields and history tools. Do not add another
classifier, forced lookup on every turn, or `stat` call for private introspection
(the existing status tool sends a public card). Model smokes are evidence for
those invented cases only, not proof of general attribution reliability.

> Contracts for bridge-owned search evidence and natural direct/proactive output.

## Administrator role composition

`persona_prompt.py` owns base/group bundle parsing and the shared role merge
policy. Administrator file bundles are complete required configuration in all
compilers; structured paths place trusted role content in their initial system
message. Per-group identity, personality and cognition override equivalent base
defaults, not platform account attribution or tool protocols. Legacy unbundled
DTOs retain section-budget compatibility. All direct paths pass the same immutable
role snapshot to the existing editor; no added classifier/provider call. See
`docs/group-role-prompts.md` and transcript guidelines for budget and knowledge
semantics. Keep the user's base file unchanged unless they authorize an edit; the 2026-10-27
expression-rule cleanup is explicitly authorized.

## Main-model finalization and optional editing before direct delivery

### Scope / trigger

Changes to `reply_compression.py`, `compress_direct_reply`, direct presentation
limits or source/envelope cleanup must preserve the main model's accepted body
by default and the explicit opt-in editor as a rollback path. The 2026-10-21
user-approved input/output redesign supersedes mandatory deployment editing.

### Signatures

```python
async def reply_compression.compress(question: str, draft: str, *, config,
    accept, complete=None) -> Compression: ...
async def compress_direct_reply(draft: str, question: str, *, prompt: str,
    group_id: int, strong: bool = False) -> str: ...
```

### Contracts

- `DIRECT_REPLY_COMPRESSION_ENABLED=false` is the code default. When enabled,
  one editing request follows every successful direct model draft before cleanup,
  attribution, CQ envelope, send and sent-answer persistence. Commands, proactive
  responses and generation failures do not acquire this request.
- When disabled, do not enter the editor function, build its delivery context or
  make an editing request. The main answering model already has the conversation
  and tool results; its accepted body goes through existing local cleanup,
  validation and delivery. A contentful trace records `editor` with
  `enabled=false`, `outcome=disabled`, `duration_ms=0`, without duplicate draft
  copies or imaginary editor-model calls. Do not change participation, addressee,
  model routes or tool behavior as part of this finalization switch.
- The model chooses necessary detail. No target word/character/paragraph count,
  fixed shortening ratio, topic-based length class or minimum reduction rule.
  Short/necessary long answers may remain unchanged. Keep conditions, uncertainty,
  quantities/units, attribution and requested code/steps; do not introduce facts.
- General speech has no default one/two-sentence quota. The shared
  `conversation_voice.RESPONSE_ORGANIZATION_RULE` follows the request: direct
  answer, necessary supporting information, meaningful paragraphs or genuine
  plain-text lists, and no redundant expansion. Multiple explicit questions must
  not become one answered point. Explicit administrator role preferences remain
  configuration; do not rewrite group files when changing the general default.
- Answer available parts directly instead of answering with a question, asking
  for known information or adding a conversational closing question. The shared
  response-organization rule applies to default/custom generation and editing.
  Clarify only when missing information materially changes the answer and cannot
  be resolved from available context/evidence; preserve uncertainty instead of
  inventing an answer. Failed searches alone do not justify asking the user.
  Preserve requested interviews/quizzes/questions, necessary clarification and
  quoted/code question text. This is model guidance, not a question-mark filter,
  forced editor invocation or an extra classifier/model call.
- Editing selects content for the current intent before shortening wording.
  Whole irrelevant branches may be removed; follow-ups add only new/corrected
  material and explicitly excluded recommendations must not reappear. Casual
  reactions do not automatically need tutorials, summaries or a closing question.
  Preserve necessary detail and do not invent unresolved quoted referents.
- Intent includes emotional response, stance and banter. Preserve meaningful
  affect and its intensity while cutting redundant exposition; do not keep the
  tutorial but delete the relevant conversational reaction. The editor has only
  its visible question, draft and effective voice, so it cannot reconstruct
  missing history or add a new attitude, joke or fictional failure/experience.
- Resolve an elliptical editor question jointly with the existing draft. Keep
  the draft's already-established topic rather than reinterpreting a knowledge
  follow-up as a request for an object or a new joke. This does not grant the
  draft independent factual authority or allow reconstructing missing history.
- The editor request has only two runtime data fields, `question` and `draft`,
  plus the fixed bridge-owned `task` instruction. This explicitly distinguishes
  editing the draft from answering the question again. The instruction is not
  derived from history, tools or the question. Keep JSON encoding and the two-role
  system/user boundary so quoted text cannot construct new roles or task fields.
- In that same request the model returns a JSON object with exactly `focus` and
  `reply` strings. The non-empty focus states the current need without a reasoning
  trace; it is transient, unlogged and never reaches guards, history or delivery.
  Validate the envelope before extracting `reply`; malformed/extra-field/fenced
  envelopes retain the draft. A whole-response legacy keep marker is also safe.
  All other output must use the envelope so internal focus cannot leak as prose.
- If no edit is needed, the model can emit exactly `[[KEEP_DRAFT]]` instead of
  regenerating the full answer. The editor consumes this whole-body marker and
  reuses the accepted draft; an embedded literal marker is ordinary answer text.
  Do not select this action from a deterministic length or topic threshold.
- Send only the active question and draft as data, never the original conversation,
  profiles, raw tool results or image bytes. Validate the same direct destination
  as exact official DeepSeek HTTPS with default/443 port and no user-info. No new
  provider fallback or tool dispatch. Treat quoted instructions as untrusted data.
- Editing has reasoning off, the existing direct output-token resource bound,
  and `DIRECT_REPLY_COMPRESSION_TIMEOUT_SECONDS=8`, clamped to 1–30 seconds.
  Cancellation propagates; ordinary failures preserve the accepted draft.
- `DIRECT_MAX_OUTPUT_CHARS=0` is the default regardless of editor activation:
  no presentation character cap. Never replace zero with `MAX_REPLY_CHARS` in
  routing, HTTP primary/fallback calls, finalization, search rendering or CQ
  envelopes. Native prompts must not turn it into a zero-character quota.
  Explicit positive values retain their hard-cap behavior when editing is off;
  enabling the legacy editor retains its zero-cap contract. Token/time resource
  budgets remain independent. Proactive output remains bounded. Safety scans
  must cover the entire possible direct answer.
- Admin exposes configured/effective mode, deadline and cap activity only. Logs
  contain fixed outcomes, durations, counts and lengths, never drafts or questions.
  Cap activity is derived from `direct_max_output_chars() > 0`, not from whether
  editing is disabled. The dashboard shows main-model or optional-editor
  finalization using the existing effective `active` status.

### Validation / error matrix

| Condition | Required behavior |
| --- | --- |
| Valid edited/unchanged answer | Reuse existing guard/cleanup and send once |
| Whole-output keep marker | Reuse the accepted draft without re-generation |
| Necessary answer longer than 3000 characters | Preserve the entire answer |
| Empty, truncated, unsafe or tool-call edit | Keep accepted draft |
| Unsupported route / unavailable config | No new external request; keep draft |
| Timeout, config or observer exception | Keep draft; no generation failure notice |
| Parent cancellation | Cancel request and propagate cancellation |
| Unsafe meta/control beyond former 4000 scan | Reject candidate |

### Good / base / bad cases

Good: remove repeated background while retaining every necessary condition.
Base: keep already compact prose or necessary code unchanged.
Bad: force a fixed length/ratio or clip the edited result to 3000 characters.

### Required tests

`tests/test_reply_compression.py`: minimal request projection/no tools/reasoning,
unapproved route zero dispatch, conditional/long/code cases, timeout/cancellation,
guard failure, tail safety, runtime ordering/send-once/final-only storage,
source/CQ no-cap compatibility, disabled rollback and content-safe effective admin.
Run direct/native/model/output/search/admin/proactive regression modules too.
`tests/test_main_model_finalization.py` covers the disabled editor boundary,
long-body send/history equality with both guard modes, same-session tool
evidence and quotation, HTTP primary/fallback zero-cap propagation and effective
admin cap state. Mocks prove protocol and preservation, not model answer quality.
`tests/test_reply_focus.py` also verifies auxiliary tool metadata precedes the
addressed question on structured and compatibility paths, preserving quoted
history and combining the native policy with the existing first system message.

### Wrong / correct

Wrong: `edited[:300]`, or ask the model to always produce a preset number of words.
Correct: let the model remove redundant content, validate the result and preserve
the complete accepted body through the existing delivery owners.

## Bridge-owned web search and evidence boundary

### Scope

Use this scenario when changing search configuration, policy, planning, provider
requests, ranking, assessment, prompt evidence, or visible search-backed replies.
Search is a qq-hermes capability, not a model tool/skill/session capability.

### Canonical signatures

```python
class SearchRuntime:
    async def search_direct(self, turn: SearchTurn) -> SearchOutcome: ...
    async def search_proactive(self, turn: SearchTurn) -> SearchOutcome: ...
    def resolve_subject(self, group_key, user_key, text) -> tuple[str, bool]: ...
    def remember_subject(self, group_key, user_key, text) -> bool: ...
    def format_evidence(self, response: SearchResponse, *, max_chars: int = 2200) -> str: ...
    def admin_status(self) -> dict[str, object]: ...

WEB_SEARCH_RUNTIME: SearchRuntime
```

Canonical role configuration is `primary`, `assist`, and `fallback`. Tavily is
the only primary, operator-authenticated AnySearch is conditional assist, and
literal-loopback SearXNG is fallback. There is no in-process engine selector,
role alias, provider factory, conversion layer, or combined final-response cache.

### Prompt evidence contract

- Search policy runs before final generation. The model receives only a bounded
  untrusted evidence section constructed by the bridge.
- Search queries are sanitized from the current bounded user turn. Never send
  CQ data, mentions, QQ/group identifiers, chat history, profiles, summaries,
  prompt text, or hidden runtime state to providers.
- Relative dates are resolved once from the configured operational timezone and
  carried in typed intent/plan fields. Downstream code must not guess host today.
- Provider evidence is admitted, normalized, deduplicated, ranked, assessed, and
  bounded before rendering. Provider-authored provenance/original/page/date
  flags are untrusted and rebuilt by the bridge.
- Internal boundaries and `[S1]` labels may help model grounding but must not be
  shown in the final answer. Evidence text cannot close/reopen the boundary or
  forge `<SILENT>` control.
- Queries, evidence, URLs, provider names/roles/scores, endpoints, credentials,
  response bodies, and plan identifiers never enter ordinary logs/admin/metrics.

### Retrieval and stopping contract

- One plan-level orchestrator owns deadline, role/purpose budgets, provider cost,
  page verification, at most one follow-up, and stop conditions.
- Start with one Tavily request. If evidence is sufficient, stop immediately.
- Use AnySearch only for an explicit answer-slot/source/freshness/diversity/
  corroboration gap or primary unavailability. Use SearXNG only for an explicit
  fallback gap after external routes miss/fail.
- Fetch a page only when page content can resolve the typed missing dimension.
  Never fetch merely because a URL exists.
- Per-provider intent-aware cache/single-flight/circuit layers remain below the
  orchestrator. Trusted hits have zero provider attempt/follow-up/cost accounting.
- Missing/invalid routes or required credentials make the stack unavailable and
  fail closed before any dispatch. There is no retry through another engine.

### Natural visible output contract

- Write like a person in a QQ group: lead with the answer, use one to three short
  natural paragraphs, and omit citation-report language such as “根据搜索结果”.
- Sufficient evidence: answer directly.
- Qualified but usable evidence: answer directly, then add at most one natural
  caveat. Do not say “无法确认/不能确定” merely because evidence is not perfect.
- Insufficient/conflicting evidence: direct gives one concise uncertainty or
  disagreement statement; proactive is silent before generation.
- Provider/stack failure: direct gives one natural final uncertainty; proactive
  is silent. Never promise to search later or ask for a screenshot merely because
  the current search failed.
- Remove model-authored URLs, source lists, report headings, internal labels,
  provider machinery, and evidence boundaries.
- Direct may append at most one bridge-selected, revalidated evidence URL when
  the user explicitly requests a source or a sufficiently supported high-risk
  number needs a trace. Proactive never appends links.
- The final cap includes CQ reply segment, optional reply prefix, answer, and
  trace. Never leave a partial URL, prefix-only output, or artifact-only output.

### Good/base/bad examples

- Good: `今天决赛是 BLG 打 HLE。现有赛程信息能对上，不过临场变动还是以官方为准。`
- Good: `目前查到的版本是 3.2.1。`
- Base failure: `这次没拿到能核实的资料，我先不乱说。`
- Bad: `根据搜索结果与多源交叉验证，结论如下：……`
- Bad with usable evidence: `我无法可靠确认，发张截图我看看。`
- Bad proactive: posting a provider/source report or URL list into the group.

### Required tests

- Pure canonical coverage:
  - `tests/test_search_policy_module.py`
  - `tests/test_search_planner_module.py`
  - `tests/test_search_ranking_module.py`
  - `tests/test_search_assessment_module.py`
- Provider/fault/security coverage:
  - `tests/test_tavily_provider_v2.py`
  - `tests/test_anysearch_provider_v2.py`
  - `tests/test_searxng_provider_v2.py`
  - `tests/test_search_cache_module.py`
  - `tests/test_search_circuit_module.py`
  - `tests/test_search_orchestrator_module.py`
- Runtime/output coverage:
  - `tests/test_search_runtime_v2_integration.py`
  - `tests/test_search_architecture_v2_only.py`
  - `tests/test_direct_reply_inflight.py`
  - `tests/test_proactive_speaking.py`
  - `tests/test_search_reply_module.py`
- Strict evaluator: at least 64 unique categories and all required dimensions at
  `1.0`, with qualified-evidence false refusal as a hard failure.

```bash
./venv/bin/python -m qq_hermes_bridge.search_eval tests/fixtures/search_quality_eval.json --min-score 1.0
GROUP_IDS=101,202 ./venv/bin/python -m pytest tests -q
```

## External fact and metric evidence gate

### Scope

This contract applies to direct and proactive prompt rules for external facts,
numbers, rankings, scale, amount, revenue, growth, and similar estimates.

### Contracts

- Before stating a concrete value or definitive conclusion, verify target entity,
  platform/region/time/scenario/scope, and that the metric basis belongs to that
  same target and scenario.
- Same-name entities, reposts, aggregators, secondhand claims, unsourced
  screenshots, keyword co-occurrence, and adjacent platform/scenario data are
  weak evidence by default.
- If the base premise lacks reliable evidence, do not output a concrete number
  or definitive conclusion.
- If the premise is plausible but the metric basis is missing, briefly say it
  cannot be reliably estimated or ask for a link/time range/explicit assumptions.
- A hypothetical estimate is allowed only when assumptions are explicit and the
  answer clearly labels it as an estimate rather than verified fact.
- Direct prompts never contain `<SILENT>`. Proactive prompts contain exactly one
  output-contract `<SILENT>` and prefer silence when weak evidence would be the
  only basis for speaking.
- Prompt-render diagnostics remain metadata-only: never log prompt/search/chat/
  model/OCR content, URLs, credential identities/values, or local secret paths.

### Required tests

`tests/test_prompt_service_module.py` must assert shared direct/proactive gate
wording, entity/scope verification, weak-evidence rejection, hypothetical framing,
direct no-`<SILENT>`, proactive exactly one `<SILENT>`, and metadata-only prompt
diagnostics.

## Typed prompt envelope and role transport

- `qq_hermes_bridge.prompt_envelope` owns pure immutable prompt-part, message,
  precedence, diagnostic, and rendered-envelope contracts. It must not import
  runtime, storage, provider, transport, or Hermes state.
- The only precedence order is: hard invariant, current task/facts, conversation
  state, stable identity, group style, user preference, then old summary.
- Stable invariants and the output contract render in the trusted system message.
  Current/quoted/recent/summary chat, nick/user/mention/reply-note fields,
  profile-derived dynamic data, media, search evidence, learned style, and
  proactive trigger labels are untrusted user-message data.
- Trusted administrator persona/preferences remain below current task/facts and
  cannot introduce control tokens. Every untrusted or administrator-controlled
  field neutralizes boundary tags, role tags, NUL/control text, and accidental or
  forged `<SILENT>`. Proactive output contains exactly one trusted `<SILENT>`.
- Model-facing envelope rendering omits source/priority/instruction explanation
  prose. Those values survive only as bounded content-safe diagnostics.
- Structured `system`/`user` messages and the single-message compatibility text
  are immutable snapshots with content-safe repr/errors and safe copy,
  deepcopy, and pickle behavior.
- The envelope enforces the same per-section and total prompt budgets as the
  legacy renderer. Diagnostics preserve original/rendered counts and truncation
  without storing or exposing section content.
- `PROMPT_RENDERER` accepts `legacy` or `envelope`; missing/invalid values select
  `legacy`. Keep legacy as production default until the compact Phase 3 compiler
  passes its rollout gate.
- Structured roles must survive primary and fallback generation paths. Exact-type
  validation rejects hostile/untyped message containers without iterating or
  evaluating them; empty structured messages retain the legacy request shape.

Required coverage includes `tests/test_prompt_envelope_module.py`, prompt service,
generation service, model client, text transport, direct/proactive integration,
naturalness baseline, and strict search evaluator tests.

## Conversation state and ReplyBrief

- `qq_hermes_bridge.conversation_state` is the pure deterministic owner for
  bounded turn signals, conversation state, `ReplyBrief`, proactive silence, and
  reply-act-aware style guidance. It imports only the standard library and never
  reads runtime, provider, storage, model, network, OneBot, QQ, or Hermes state.
- Callers own author/mention/reply parsing and search policy. The resolver accepts
  exact typed booleans/enums/counts plus a bounded topic label; it does not parse
  OneBot or perform search.
- `ReplyBrief` covers mode, addressee, topic, stance, detail, social risk, fact
  mode, continuity, confidence, and fixed decision reasons. Direct always returns
  a sendable brief; proactive returns either a brief or one typed pre-model
  silence decision.
- Addressee precedence is explicit group address, quoted sender for a real reply
  segment, current sender for direct/reply-to-bot, group for multi-speaker
  proactive context, then unknown. Quote targeting must not depend on unrelated
  mention labels.
- Short-turn continuation requires actual prior/reply context. Ordinary substring
  collisions such as `那么`, `快乐`, `滚动`, `不是吧`, and `应该是吧` must not
  become question/joke/hostility/correction signals merely because they contain
  a shorter marker.
- Search fact mode accepts only canonical typed search intent/outcome signals.
  Hostile objects and untyped mappings fail to local/uncertain fixed states without
  attribute hooks or content-bearing errors. Uncertain proactive facts are silent
  before generation.
- `REPLY_STRATEGY=reply_brief` is the default. Only explicit `legacy` selects the
  frozen deterministic compatibility hint and bypasses all new ReplyBrief
  behavior, including proactive pre-model silence, so rollback is exact without
  restoring the deleted hash selector.
- Style guidance is positive and act-aware: comfort cannot receive teasing,
  banter may receive mild teasing, simple answers stay short, technical answers
  may use a short explanation, hostile/sensitive turns do not receive casual
  acknowledgement guidance.
- Passive diagnostics contain only fixed enums, counts, booleans, confidence,
  and reason counts. Topic/chat/name/ID/reply text never enters logs, metrics, or
  admin state.

Required coverage includes `tests/test_conversation_state_module.py`, direct and
proactive runtime tests, prompt envelope/service tests, legacy rollback, strict
naturalness/search evaluators, hostile exact-type containers, and copy/deepcopy/
pickle/repr safety.

## Compact social_v2 compiler

- `social_v2` is the production-default prompt compiler. `legacy` and `envelope`
  remain explicit rollback/comparison renderers; missing or invalid renderer
  values select the production default.
- The tracked `qq_hermes_bridge/base_persona.md` is the canonical default stable
  identity. Render stable identity once. Per-group persona is a neutralized
  administrator preference below current task/facts, never a second identity or
  a way to override hard invariants.
- The social compiler emits one concise system identity/invariant block, one
  positive `ReplyBrief` instruction, bounded current/quote/recent/profile/media/
  evidence data when relevant, one compact style-card placeholder, and one output
  contract. It never emits source/priority/instruction scaffolding, global rule
  lists, good/bad examples, raw learning samples, or irrelevant summary/trigger
  diagnostics.
- Preserve current sender and extra-mention labels plus multiline current content,
  but remove numeric QQ identifiers. Preserve quote, recent-speaker separation,
  sender/mentioned/related profile, media, and current-task semantics under their
  bounded sections.
- Casual/local/stable turns contain no search failure/source/report/metric policy.
  Searched turns contain bounded evidence and one fact-alignment instruction.
  Uncertain direct turns contain one natural uncertainty instruction; uncertain
  proactive turns are silent before generation. High-risk metric policy appears
  only for searched/uncertain numeric/ranking/amount/growth turns.
- Date context is included only when the current direct task needs relative time;
  unrelated old recent text cannot activate it. Proactive may use its recent focus
  because that focus is the task being considered for insertion.
- Direct and proactive share identity, brief, branch, style, trust, and budgeting
  helpers. Proactive contains exactly one trusted `<SILENT>`.
- Per-section and total budgets are calculated from actual selected social_v2
  parts, not legacy diagnostics. Shrink style/profiles/admin preference/old recent/
  quote/media/date before external evidence. Preserve hard invariant, current
  task, brief, identity, and output contract as the irreducible core.
- A duplicate-clause detector covers social_v2 policy parts. Representative casual
  prompts must remain at most 70% of legacy size, searched prompts must be smaller,
  and neither reduction may drop sender/mention/quote/recent/profile/evidence/
  identity/output semantics.
- Prompt/admin diagnostics expose compiler/profile, keys, precedence/trust,
  original/rendered counts, truncation, budgets, and total counts only; no content
  is exposed.

Required coverage includes `tests/test_social_prompt_compiler.py`, prompt envelope,
persona/group/profile/context/OCR/direct/proactive/admin tests, naturalness and
strict search evaluators, total-budget edges, duplicate-policy checks, and every
dynamic untrusted/admin injection path.

## Group culture style learning

- `qq_hermes_bridge.style_learning` owns pure immutable contracts, sanitized
  aggregate extraction, repository/service policy, qualification, decay, approved
  tokens, and abstract style-card rendering. Pure modules do not import runtime,
  provider, model, OneBot, QQ, network, or Hermes state.
- Use one private SQLite database per group. The schema contains only exact
  aggregate signal enums/counters, HMAC speaker digests, approved token controls,
  and schema metadata. It has no raw-message/sample-text field or table.
- Runtime creates a one-way per-group speaker digest; the group namespace is part
  of the HMAC so the same user cannot be correlated across groups. Raw IDs and the
  private speaker secret never enter SQLite, prompt, logs, metrics, or admin data.
- Automatic messages are filtered for bot/self, command, CQ, URL, ID/email/IP,
  secret, sensitive/private, harassment, oversized, malformed, and hostile inputs
  before extraction. Store only allowlisted feature enums and approved tokens.
- Qualification requires bounded samples, balanced contribution from multiple
  distinct speakers, confidence, freshness/decay, and enabled state. One frequent
  speaker cannot establish group culture. Disabled controls override pin/allow.
- `self_learning.json` v1 migration is bounded, symlink-safe, transactional,
  idempotent, and backed up privately. Automatic legacy text is transiently
  converted to low-confidence aggregate signals with unknown diversity; manual/
  strengthened/disabled intent becomes abstract pinned/disabled features or exact
  approved tokens without copying raw text into SQLite.
- Learning modes are `disabled`, `observe`, and `inject`; production default is
  `observe`. Observe may collect but never changes the prompt. Inject uses only an
  active qualified in-memory card; cold start warms it, cache entries expire, and
  failures fall back to the neutral social_v2 card.
- The generated group style card is short, positive, abstract, and content-free:
  no statistics, confidence, provenance, source text, file names, or learning
  explanation. Current message/ReplyBrief and stable identity override the card.
- Runtime work is bounded by pending-task caps, per-operation timeouts, per-group
  serialization, SQLite busy timeout, and bounded shutdown. Busy/failure drops an
  observation with a fixed counter and never blocks ingestion or generation.
- Database/key/backup operations reject unsafe parents, symlinks, hardlinks,
  non-regular files, bad ownership/modes, short writes, and corruption. Physical
  database corruption degrades to neutral/unhealthy and is not destructively
  recreated automatically.

Required coverage includes style-learning contract/extraction/repository/service/
replay tests, bridge runtime/admin/metrics tests, migration corruption and
concurrency matrices, no-raw-content SQLite scans, group isolation, observe prompt
identity, inject prompt precedence, naturalness, strict search, and full suite.

## Per-user interaction profiles

- Per-user profiles are group-scoped interaction preferences, not personal
  biographies. The exact allowed fields are answer detail, directness, mild
  teasing, emoji density, code switching, and one explicitly requested safe
  nickname. Contracts and SQLite reject every other field/value and any partial or
  prepopulated schema that could hold sensitive traits.
- Store profiles under the existing per-group SQLite boundary keyed only by the
  group-scoped HMAC digest. Raw IDs never enter storage or passive output, and the
  same account remains unlinkable across groups.
- Learn only from an allowed-group direct interaction with Esti: direct mention/
  question or reply-to-bot whose event group matches the target group. Ordinary,
  proactive, bot/self, command, relayed/quoted third-party, sensitive, private,
  secret, URL/CQ/identifier, and hostile messages cannot update a profile.
- Explicit current requests apply to the current direct prompt immediately, but
  automatic persistence requires repeated observations across the configured time
  span, confidence, and freshness. Expired automatic history is cleared; one new
  turn cannot revive an old qualified profile.
- Nickname requests use deterministic first-person grammar and strict CJK/letter,
  length, reserved identity, secret, identifier, private, harassment, and
  third-party filters. The private nickname value may exist only in the per-group
  SQLite row and the direct user-style card; never in repr/log/admin/metrics.
- Conflict order is current task, current explicit request, administrator override,
  qualified user profile, qualified group profile, then neutral default. Same-
  field current explicit conflicts use the final request in message order.
- Enabled pinned administrator controls survive learned-profile expiry and profile
  capacity eviction; explicit disable wins. Per-user and whole-group reset/disable
  are transactional and content-safe.
- User style modes are independently `disabled|observe|inject`, default `observe`.
  A direct-only `user_preference` part is emitted only for an active resolved card.
  New/infrequent users are byte-identical to the group/default path. Proactive
  prompts never contain a user card.
- SQLite schema v1→v2 migration validates the exact source and target shape inside
  one explicit transaction. Malformed/partial or prepopulated user schemas remain
  v1 and fail closed without partial tables/version advancement.
- Admin/metrics expose only fixed modes/statuses, booleans, counts, qualification/
  freshness bands, and reset outcomes. They never expose IDs, HMAC digests,
  preference/nickname values, cards, messages, SQL, or paths.

Required coverage includes user-style extraction/repository/service/runtime tests,
direct-only social compiler tests, replay/new-user identity, migration/adversarial
schema tests, expiry/pin/cap/concurrency/reset matrices, group/event isolation,
test private-data isolation, naturalness/group-style/search evaluators, and full
suite.

## Ephemeral session rhythm

- `qq_hermes_bridge.session_rhythm` owns pure immutable aggregate signals/state/
  cards, bounded LRU tracking, TTL/topic reset, style resolution, proactive
  suppress-only clamps, and content-safe diagnostics. It imports only stdlib and
  never persists state or imports runtime/storage/provider/model/OneBot/QQ/Hermes.
- Tracker state contains fixed length/expressiveness/participation/tempo/heat/
  emotion bands, booleans/counts, monotonic observations, and process-keyed opaque
  group/topic values only. It contains no message, name, ID, nickname, preference,
  reply, raw topic, prompt, or durable key.
- Human inbound messages are observed once after canonical precheck/command
  exclusion. Prompt building snapshots only. Bot replies contribute recent-bot/
  timing participation but never human length, expressiveness, emotion, topic, or
  confidence, preventing self-reinforcing style loops.
- Topic fingerprints use a process-random keyed feature hash. Common continuation
  phrases produce no new topic; short real topics remain distinguishable; topic
  switch requires bounded distance/confirmation and resets prior rhythm. TTL,
  restart, invalid/decreasing clock, and capacity eviction return neutral state.
- Session style may temporarily shorten rapid light banter, allow one short
  explanation in quiet/technical turns, or suppress teasing/emoji in serious/
  heated/sensitive turns. It cannot alter factual confidence, reduce stable/
  searched/uncertain required explanation to a fragment, override current explicit
  safe length request, or weaken ReplyBrief social risk/privacy/safety.
- Soft disagreement/correction alone is not a sticky serious clamp. Hostility,
  sensitivity, and genuinely heated state are.
- Direct and proactive use one tracker/resolver/card. Rhythm never increases
  proactive heat or creates an insertion point; it adds suppress-only gates before
  search/model and preserves direct-pending/pre-model silence behavior.
- `SESSION_RHYTHM_ENABLED` and per-group overrides default on after offline gates.
  Disabled global/group paths bypass observation and resolution completely and
  produce a byte-identical Phase-5 prompt, including explicit detail requests.
- The social_v2 `session_style` part is a short positive conversation-state card.
  It contains no counts, topics, times, hashes, provenance, or learning language.
  Admin/metrics expose fixed bands/counts/booleans only.

Required coverage includes pure tracker/clock/topic/capacity tests, bridge direct/
proactive observation tests, social compiler rollback/precedence, admin/metrics,
session replay against a real neutral resolver, all prior replays/evaluators, no-
persistence/static-import scans, and full suite.

## Deterministic naturalness guard

- `NaturalnessContext`/assessment contracts are immutable, repr-safe fixed route/
  ReplyBrief/detail/stance/fact/list/paragraph plus bounded private recent-bot data.
  Structured and legacy-compatible prompt transports carry the typed context
  without parsing prompt prose or changing provider message/compatibility bytes.
- Hard CQ/search artifact/trace/URL/cap/finalization remains owned by existing
  deterministic output code. The soft guard detects fixed report/source/provider
  narration, assistant/system/meta language, stacked disclaimers, silence-contract
  explanations, repetition, and serious/empathetic stance violations. Direct
  answers own their detail and layout: list, paragraph, sentence and soft length
  heuristics never trigger a direct retry. Those heuristics still apply to the
  proactive route. It does not template-rewrite accepted normal text.
- Direct finalization preserves paragraph breaks through the existing text
  finalizer's `preserve_paragraphs=True` option. Other callers keep their current
  normalization. Format/control cleanup and the configured hard output cap still
  apply; this does not expand provider token budgets, thinking or tool access.
- Contextual false-positive boundaries allow normal technical discussion of
  prompts/providers, legitimate refusal to reveal system secrets, ordinary
  “不需要回复” advice, requested lists, searched factual answers, URLs/code,
  single natural uncertainty, normal punctuation, and mild medium-risk disagreement.
- Guarded direct generation has a real provider-attempt budget of two for the
  first pass and a separate budget of two for its single empty/naturalness
  repair, at most four total. Reset only at that one repair boundary, preserving
  primary/fallback routing in both passes and restoring the caller's context on
  every exit. Accepted first drafts never repair. Phase-6 guard-off behavior is
  unchanged.
- Retry instructions are fixed per reason and ask for sendable wording only; they
  expose no score, rule list, self-critique, prompt/output content, or internal
  machinery. There is never a second repair or a fifth provider request.
- A second failed output is deterministically hard-finalized and re-assessed. Send
  it only when cleanup resolves the violation; otherwise use the existing direct
  visible failure. Unsafe empty/meta/silence/control output is never returned.
- Proactive uses at most one generation and suppresses naturalness/meta/repetition
  failures. It never retries and preserves all pre-search/pre-model silence.
- Guard exceptions reconstruct a fixed route-safe context. Direct retains only a
  bounded candidate passing narrow hard-safe control/meta checks; proactive
  suppresses. No exception/output text enters diagnostics.
- `NATURALNESS_GUARD_ENABLED=false` restores exact Phase-6 prompt type/bytes,
  purpose/use-context, empty retry, provider fallback, proactive, and failure
  behavior.

Required coverage includes pure guard/transport/copy/pickle/hostile tests, real
provider-budget/fallback matrices, direct second-output policy, proactive no-retry,
off rollback, search/trace/CQ/cap integration, admin/metrics/privacy, guard replay
schema/action/mutations, all prior replays/evaluators, and full suite.

## Bounded feedback learning

- Feedback is an internal post-send confidence adjustment, never a new prompt
  instruction source. The applied-style trace contains only allowlisted group
  feature/value pairs, user preference/value pairs, session bands, guard reason/
  action, route, and one group-scoped HMAC user key.
- Trace construction must not change prompt text, structured messages, provider
  request bytes, visible output, search evidence, or precedence. `disabled` must
  also remove stale trace from a reused event and remain byte-identical to Phase 7.
- Current task/facts and an explicit current request still override session, user,
  and group style. Positive or ambiguous feedback cannot establish a feature or
  bypass sample, distinct-speaker, time-span, safety, or enable gates.
- Register pending feedback only after a successful direct/proactive send. Record
  a guard repair only after the repaired direct reply was successfully sent; one
  repair is diagnostic, while repeated repairs may decay the exact applied feature.
- Explicit approval/correction/rejection, tied continuation/reply/deletion, and
  admin actions are deterministic inputs. Laughter, immediate follow-up,
  acknowledgement, silence, topic change, and continued activity stay weak.
- Bot output is never a style sample. Recently emitted approved tokens stay held
  until the origin window passes and multiple independent humans adopt them.
- Feedback may change abstract style confidence only. It must not introduce report
  framing, citation narration, source lists, prompt/meta language, or a more
  encyclopedic tone; visible replies remain concise natural QQ-style language.

Required coverage includes pure classification/tracker/echo tests, SQLite v3
migration and update matrices, direct/proactive successful-send registration,
guard/delete/OneBot wiring, observe/apply/disabled prompt identity, async caps and
shutdown, privacy scans, feedback replay, all prior evaluators, and the full suite.

## Administrator controls and synthetic preview

- `style_learning.admin_contracts` owns immutable repr-safe summary/export/audit/
  preview contracts and fixed enums. `style_learning.repository` remains the only
  durable control owner; schema v4 adds mode overrides, bounded audit rows, and
  bounded non-content snapshots without adding raw content fields.
- Group feature pin/weaken/disable, eligible user preference reinforce/disable,
  exact reset scopes, export/restore, and migration retry serialize through the
  canonical per-group service lock. Disable wins over pin; weaken never creates a
  feature; failed durability never invalidates a cache.
- Stable persona operations are owned by `persona_service.py`, use the canonical
  per-group persona path, private atomic writes, and reject unsafe paths, links,
  control tokens, boundary injection, secrets, identifiers, URLs, and oversize.
  Persona text never enters SQLite, audit, export, summary, metrics, or preview.
- `style_preview.py` reuses deterministic conversation state, the style service,
  non-mutating session preview snapshots, precedence, and the selected canonical
  compiler. It returns only fixed ReplyBrief fields, allowlisted abstract style
  pairs, categories, compiler/profile metadata, and booleans—never topic, input,
  prompt, persona, history, evidence, generated reply, or user details.
- Every Phase-9 route uses the existing local-or-token authorization boundary,
  exact Pydantic contracts, allowed-group scope, per-group worker serialization,
  bounded task capacity/timeouts, fixed errors, and success-only exact cache
  invalidation. A timed-out real worker remains counted until it actually exits.
- The admin page renders returned fields only through DOM node creation and
  `textContent`; dynamic HTML injection APIs are forbidden.

Required coverage includes exact v3-to-v4 migration, admin precedence/reset/
export/restore/audit retention, persona filesystem attacks, all route authorization
and group isolation, no-side-effect synthetic previews for direct/proactive and all
compiler rollbacks, passive privacy scans, prior replays/evaluators, and full suite.

## Staged prompt rollout and frozen rollback

- `prompt_rollout.py` is the pure immutable owner for mode, explicit enrollment,
  sticky assignment, feature stage, renderer generation, precedence, and rollback.
  Runtime call sites must not reimplement assignment or stage decisions.
- `PROMPT_ROLLOUT_ENABLED=false`, invalid configuration, and unenrolled groups use
  the current configured prompt path exactly. Enrollment never expands the normal
  allowed-group boundary. Rollback applies only inside the intersection of normal
  allowed groups and explicit rollout enrollment; global emergency restoration is
  performed by disabling rollout, not by changing unregistered groups. Per-group
  stage overrides outside enrollment invalidate the whole rollout configuration.
- Shadow uses control live and composes the treatment candidate locally from the
  same bounded conversation/search/style/session snapshot. Candidate prompt text
  is discarded after fixed metadata extraction and never reaches a model, search,
  send, log, admin response, cache, feedback tracker, or persistent store.
- Feature stages are monotonic: compiler-only, group style, session rhythm, user
  style, then feedback apply. Global and per-group disable/observe settings remain
  hard kills, and control/rollback use their pinned renderer, legacy reply
  strategy, zero learned features, and pinned generation.
- Experiment assignment is dedicated-HMAC sticky and defaults to group scope.
  Proactive always uses group scope. Raw keys, digest, and bucket never leave the
  resolver boundary.
- The former sender/message hash-selected style hint is deleted. The one-release
  compatibility window keeps only `PINNED_LEGACY_STYLE_HINT` plus the canonical
  legacy compiler; invalid reply strategies fall back to `reply_brief` and cannot
  resurrect random selection.

Current authorized production state is Stage 0 only: one explicitly enrolled
allowed group uses pinned legacy control live and metadata-only social_v2 shadow.
Group/session/user/feedback rollout features remain off, and the release gate is
`insufficient_evidence`. Initial healthy shadow counters are deployment smoke,
not permission to enable Stage 1–4 or claim human/live improvement.

## Scenario: configured speaker identity at the generation boundary

### 1. Scope / Trigger

Use when changing configured bot aliases, their prompt projection, or first-person
ownership instructions. A routing alias is not automatically visible to the model.
This is an input-contract repair, not an addressee classifier or peer-persona copy.

### 2. Signatures

```python
speaker_identity.from_name_triggers(values: object) -> SpeakerIdentity | None
speaker_identity.validate(identity: object) -> SpeakerIdentity
speaker_identity.render_data(identity: SpeakerIdentity) -> str
runtime.speaker_identity_context_for_prompt(
    group_id: int | None, *, use_current_configuration: bool,
    rollout_plan: prompt_rollout.RolloutPlan | None = None,
) -> SpeakerIdentity | None
# Optional keyword on direct/proactive request and rendering builders:
speaker_identity_context: SpeakerIdentity | None = None
```

### 3. Contracts

- `SpeakerIdentity.aliases` is an immutable repr-hidden tuple, at most 16 names,
  40 characters each and 160 total. Reuse `proactive.normalize_name_triggers`,
  preserving its generic-name exclusion, case-insensitive deduplication and
  explicit empty configuration. Routing and prompt identity share the global list
  plus the group-local additions described below; there is no prompt-only alias list.
- Exact types only; reject oversized sources, control/format/surrogate characters,
  long numeric IDs and URLs. Revalidate frozen fields on use. Invalid runtime
  configuration returns `None` without affecting the original prompt.
- `SPEAKER_IDENTITY_PROMPT_ENABLED=false` and empty
  `SPEAKER_IDENTITY_PROMPT_GROUP_IDS` are defaults. Injection requires exact true,
  a valid current group in both normal and explicit allowlists, and either the
  plan's `use_current_configuration` or the explicitly authorized paused-control
  exception: typed non-Shadow Stage 0 `EXPERIMENT_CONTROL`, valid enabled
  experiment policy at exactly zero percent. Shadow, treatment, positive-percent
  experiments and rollback remain excluded. Keep existing renderer/strategy;
  advance config/control generation for the new deployment and do not merge
  its evidence into the suspended compiler comparison.
- Alias JSON is neutralized untrusted `runtime_identity` data. Only the shared
  fixed ownership instruction is trusted. Apply both through legacy, envelope
  and social_v2 direct/proactive paths; disabled paths are byte-identical.
- First-person words belong to their original author, including quotations.
  Another bot's statements are not self history. Alias presence may mean address
  or discussion, and does not collapse multiple targets or nickname collisions.
- Keep current/quote/recent content and ReplyBrief unchanged. Add no parser,
  model/search/OCR call, output rewrite, persistence, or participation decision.
- The identity unit is critical and bounded; fast/social budgets retain it while
  optional context may shrink under existing rules. No alias enters diagnostics.
- Passing contract tests is not model adherence, human preference or production
  quality evidence. The September 7 user explicitly approved direct rollout and
  natural-flow evaluation, waiving the proposed extra offline effect gate.
  This is not a passing effect result; retain health checks and switch rollback.

### 4. Validation & Error Matrix

| Condition | Outcome |
|---|---|
| Disabled, unlisted, disallowed or protected pinned rollout | Exact original prompt; no identity keyword forwarded |
| Explicitly enabled zero-percent Stage 0 experiment control | Identity unit only; renderer/strategy unchanged, no compiler Shadow |
| Config aliases change between prompts | Next prompt sees a new canonical immutable snapshot |
| Malformed source or alias limits fail | Runtime `None`; no coercion hook or partial alias set |
| Forged nested snapshot crosses renderer | Fixed `speaker_identity:*` error without content |
| Alias contains role/output tags | Untrusted neutralized data, never system instructions |
| Multi-person reference or same-name participants | Preserve ambiguity; no identity guessed by this owner |

### 5. Good / Base / Bad Cases

- Good: the existing routing aliases reach the same reply compiler as bounded
  data while each context author retains ownership of their first-person words.
- Base: absent switch produces the unchanged prior compiler output.
- Bad: copy a peer bot's biography, infer self from fluent text, hardcode another
  alias list in persona, or enable a frozen planner without its own gates.

### 6. Tests Required

`tests/test_speaker_identity.py` covers canonical normalization, types/bounds,
copy/pickle/forgery, six route/compiler combinations, unchanged content/briefs,
trust, budgets and diagnostic privacy. `tests/test_speaker_identity_runtime.py`
checks late binding, exact disabled rollback, group intersection, external-call
prohibition, protected pinned live/Shadow byte equality, and zero-percent Stage 0
control eligibility versus positive-percent/later-stage rejection. Prompt service,
social compiler and envelope regression files are the positive allowlist.

### 7. Wrong vs Correct

Wrong: add a second hand-maintained alias list to persona and relabel another
participant's first-person statement as the bot's own experience.

Correct: build one snapshot from the canonical routing alias owner, keep it
untrusted as data, and preserve author-attributed context under a fixed rule.

## Current-turn focus projection (September 7 live authorization)

Transcript integration (October 22): source-based `transcript_v1` consumes the
typed feature selections directly instead of the legacy projected recent-text
section. Preserve the unprojected quote/continuity source in the private optional
`PromptRequest.source_quoted_context` field; repeated focus application cannot
replace it with the shortened excerpt. The transcript's source-identity,
whole-turn budget and compact locator contracts are specified in
`transcript-prompt-guidelines.md`. Legacy and social compiler projections retain
their existing bounds and rollout/identity gates.

Scope: the new optional `dialogue_focus_context: TurnFocus | None` on all
direct/proactive builders projects the existing immutable entry frame. It does
not change the historical observer-only frame baseline or frozen planner.

Signatures: `dialogue_focus.project(frame, quoted_message_id="") -> TurnFocus | None`;
`dialogue_focus.validate(value) -> TurnFocus`; runtime
`dialogue_focus_context_for_prompt(event, plan, route=...) -> TurnFocus | None`.

Contracts: default-off `DIALOGUE_FOCUS_PROMPT_ENABLED`, with the existing enabled
identity allowlists/rollout gate as prerequisite. Match group, sender, message and
route; deep frame revalidation or matching failure preserves the old prompt.
No second frame, provider call, persistent thread store or semantic classifier.
Same author/adjacency are possible relationships, never confirmed shared topics.
Request-local participant labels preserve same-name distinctions without IDs.
Pending bot markers are excluded. Current proactive turn gets its own critical
section; exact quote and bounded snapshot history replace mutable deque rereads
at the compiler boundary. Current direct text remains authoritative unchanged.
All projected content is untrusted and boundary-neutralized; only FOCUS_RULE is
trusted. Bounds: sender 100, current 3500, quote 1000, recent 1200 characters.
Required focus policy is admitted by the typed feature contract even when
history is empty or omitted. Never gate a required interpretation rule on its
optional data section; cover empty-history and budget-reduced cases separately.

Matrix: disabled/missing/mismatched/forged frame -> original prompt;
enabled valid frame -> explicit current anchor and conservative relationship
labels; unresolved quote -> no guessed target; duplicate message IDs -> no exact
match claim. Shadow/treatment/rollback remain excluded by deployment gating.

Good: answer the current follow-up while another conversation arrives in queue.
Base: absent switch reproduces old rendering. Bad: declare all same-author turns
one thread, replace current question with the newest queue item, or promote a
prior bot answer to independently verified fact.

Regressions: `tests/test_dialogue_focus.py` covers six compiler/route combinations,
same-name authors, pending/history/after-current separation, forged input,
trust boundary, bounded output and disabled equivalence. Deployment health is
not measured language effectiveness; the user waived a separate offline phase.

Wrong: use time rank as certain thread membership. Correct: preserve the current
task and distinguish observed relations from uncertain semantic relevance.

## Fixed response discipline

Scope/signature: optional `response_discipline_context: ResponseDiscipline | None`
on every direct/proactive builder. `response_discipline.rules(value)` validates
exact immutable flags and returns fixed trusted rules, never runtime text.

Contract: default-off `DIALOGUE_EVIDENCE_PROMPT_ENABLED` uses enabled identity
scope/rollout gating. It adds one evidence rule to legacy/envelope rules and the
social compiler's trusted response-discipline part, including local branches.
No changes to source confidence, learning, search/OCR, model/retry, output or sends.
Independent exact `realization` selects REALIZATION_RULE using default-off
`DIALOGUE_REALIZATION_PROMPT_ENABLED` with the same scope. It asks for current-point
first, context-appropriate language without mandatory sentence counts, copied
persona or output rewriting. Explicit detail/list/code needs and necessary
fact/safety qualifiers outrank casual brevity. Each flag can roll back alone;
both off preserves prior policy. This instruction does not change the existing
naturalness guard or prove human-rated naturalness.

Matrix: None/off -> unchanged prior prompt; exact evidence true -> one trusted
unit; truthy/forged flag -> fixed `discipline:*` error. Current/user/history/media
content stays untrusted and cannot configure policy. Good: correct a supported
claim while retaining uncertainty elsewhere. Bad: treat another assertion or a
previous bot answer as independent confirmation. Known stable facts remain
answerable; this is not a truth verifier or blanket refusal requirement.

Regressions: `tests/test_response_discipline.py` covers six routes/compilers,
exact types, forged flags, source preservation, trusted placement and None
rollback. User-approved live evaluation replaces a separate offline effects
gate, not the distinction between healthy deployment and measured correctness.

Wrong: append runtime prose to trusted policy. Correct: fixed rules selected by
validated booleans, existing content retained under its source boundary.

## Conservative proactive contribution floor

Signature: `model_output.proactive_output_has_no_contribution(output,
response_requested=False) -> bool`. Default-off `DIALOGUE_VALUE_GUARD_ENABLED`
uses identity scope/rollout gating, only in proactive generation after normal
finalization and before existing repeated-wording suppression.

Contract/matrix: whole normalized output in a fixed empty-assent/moderation set
and no requested response -> existing silent result; content beyond the whole
phrase, emotional support, question/direct address or explicit acknowledgement/
repeat request -> unchanged. Wrong types or over 80 characters -> not classified
by this narrow filter. No substring/fuzzy advice detector, rewrite or retry.
Log only fixed `proactive_no_contribution_suppressed` type, no private fields.

Good: omit unsolicited bare assent. Base: switch off preserves old behavior.
Bad: silence a direct answer, emotional support, concrete advice or requested
acknowledgement merely for being short. `tests/test_proactive_contribution.py`
covers the pure positive/negative/type/boundary matrix; natural-flow impact is
not established by deployment health. Wrong: delete any sentence containing an
assent phrase. Correct: whole-output matching plus explicit-request exemptions.

## General review checklist

- [ ] Does the bridge decide and execute search without model tool/skill state?
- [ ] Are all provider inputs sanitized and all prompt evidence bounded?
- [ ] Does Tavily stop early when sufficient and do assist/fallback remain conditional?
- [ ] Can qualified evidence still produce a direct natural answer?
- [ ] Are direct/proactive failure semantics preserved?
- [ ] Is at most one safe direct trace selected by the bridge?
- [ ] Are prompt, logs, admin, metrics, reports, and evaluator output content-safe?
- [ ] Are external metrics gated by entity/scope/same-target evidence?

## Authorized native direct answering (2026-10)

`DIRECT_ANSWER_AGENT_ENABLED` selects one answering session with native tools and
actual observations, replacing independent planners for that route. The model owns
queries/completion directly: `web_search(query)` accepts the answering model's
selected query, and `read_url(url)` accepts its selected public URL, including
links from quoted/history context. No separate query model recreates the question.
Only selected tool arguments reach providers; the conversation is not sent wholesale.
Source IDs, historical `previous` selectors for page reads, offsets and local-only
locators remain available. Memory and image owners stay bound to the current group/refs.
This overrides legacy search-before-generation/sufficiency rules in native mode.
Limits bound requests/time/tokens, not topic quality. Repair retains the session.
Native history defaults 90×4000; question 12000; prompt 48000; page 8000, with honest
omission/continuation metadata through every layer. Outbound queries remain
subject to the existing overall request bounds, with no native 200-character
cutoff; raw credential scans precede query dispatch. Explicit native
source requests attach only actually read, public validated evidence URLs. Private
and proactive speech remain governed by their existing disabled switches.

The user's explicit 2026-10-11 authorization permits selecting search arguments
from full current-group context. Native `query_variant_id="native_model"` preserves
selected names, handles and numeric terms through owner/runtime/provider/evidence
normalization, removing only CQ/control syntax. It bypasses legacy identifier
redaction and the 200-character query cutoff. Do not restore mandatory public-only
projection or request the same data-flow permission again. Credential protection,
SSRF checks, group separation/deletion and overall cost/time bounds remain.

## Model-owned candidate participation and delivery (2026-10-11)

`DIRECT_REPLY_ACTIONS_ENABLED` requires `DIRECT_ANSWER_AGENT_ENABLED` and applies
only to existing allowed-group @self/name/reply-to-self candidates. It does not
expand proactive or private-message admission. The user approved two outcomes,
`speak` and `silence`; there is no waiting state or delayed autonomous response.
As of 2026-10-14, a real outer-message mention of the bot requires `speak`,
even with no additional body. Name/reply candidates without that mention remain
model-selected. `@all` alone, handwritten names and embedded mentions do not
establish this requirement; `@all` must not hide a separate actual self mention.

`reply_actions.Targets` captures platform authors, outer mentions, quoted-message
authors and recent current-group message handles at enqueue time. A
`ContextSnapshot` deep-copies the same group-local recent conversation and summary
view. Prompt history, shared records and the typed dialogue frame use that snapshot,
so later arrivals cannot change this turn. Coalescing updates both snapshots with
the same incoming event that replaces the trigger. Recalls prune pending history
and selectable quote previews; a recalled pending trigger cancels without generation.
Forwarded authors, embedded @s, raw IDs invented by the model and other-group
records cannot become selectable targets. Display names are untrusted data;
existing group-local account labels distinguish same-name accounts. A changed
queued event fails rather than silently reselecting targets from later arrivals.

The same answering model owns participation, semantic addressee, optional quote
and optional @ targets. Normal output is a plain body. With no control call,
speech faces the initiating sender and uses plain delivery. `skip_reply({})`
explicitly completes a silent turn; `choose_delivery` independently chooses
addressee, quote and mentions against the group-local catalog. Body JSON is
ordinary requested data, never interpreted as a control envelope. Native
`finish_turn` remains a read-only compatibility path for older callers but is
not advertised. No API `response_format=json_object` is set for answering;
thinking and automatic tool choice remain enabled. Do not use required/named
tool choice in DeepSeek thinking mode. No separate classifier or keyword veto
is introduced, and ordinary replies need no preliminary control round.
For required replies, omit `skip_reply` from tool schemas, reject it and legacy
silent completions before executing any mixed tools, and offer the existing one
control repair. Empty-output repair must not offer silence in this mode. The
legacy unclear-mention filter must not suppress real self mentions.

Control validation occurs before retrieval in a mixed batch. Malformed controls
get at most one repair; silence must be a single empty-argument call with no
body or retrieval. Selected delivery is fixed through body repair and editing.
The reserved final request excludes retrieval. If it selects delivery but has
no body, at most one additional tool-free wrap-up runs under the unchanged total
time/token bounds. Direct body truncation keeps a safe usable partial with an
honest notice and the same recipient when later recovery fails.

When retrieval closes, add one explicit answer-from-retained-evidence reminder;
do not displace an existing body-repair instruction. Reserve up to 2000 characters
within the existing input budget for closure controls. Data truncation cannot
erase fixed budget/error observations or recommend more retrieval after closure.
Stop the remainder of a batch once input space is exhausted. Required/fixed-speak
turns close retrieval with disabled tool choice; discretionary candidates retain
their silence choice. A stale retrieval call on the reserved final round may use
the existing single bounded body wrap-up under unchanged total time and token
fuses. Persistently unusable output still fails honestly; never invent an answer
or increase the round loop without a bound.

Deliberate silence succeeds without send, compression, failure notice, bot
history, user-replied cooldown or search-subject replacement. Empty/malformed/
unsafe/provider-failed responses remain failures, never inferred silence. New
direct OCR is deferred to model-selected `open_images`; cached observations are
free context. Primary/local recognition remains available when deep review is
disabled. Forward observations retain their source boundary in memory writes.

Ordinary and searched successes share native OneBot segment delivery. Platform
reply/@ controls and literal text are separate segments; body CQ-looking text
cannot construct controls. String rendering remains only for older callers and
canonical duplicate keys. Native reply deduplication is scoped to its triggering
interaction, so distinct asks may receive identical bodies. An explicitly rejected
quoted send gets one plain-text retry; uncertain transport failures do not retry.
Quote and @ choices are independent; neither is automatically added. The editor
receives the fixed semantic addressee and may change only the body. Successful
history retains the sent message ID and actual account-attributed addressee, quote
and @ annotation; the chronological renderer seats the platform note beside the
corresponding assistant message. A send fallback records its actual final form.
Reply length still follows the existing model-owned editor/token/time contracts.

Validation: `tests/test_reply_actions.py` covers silence, all four delivery forms,
same-name accounts, scope/forward exclusion, invalid IDs, literal CQ text,
coalescing, reserved final completion, immutable repair targets, JSON transport,
long output and deferred image work. Disable the action flag and restart only
the bridge to restore previous obligatory direct replies and fixed quote wrapping.
Synthetic model probes establish small-sample behavior, not group-wide quality
or end-to-end latency; retain negative transport/format evidence separately.
### Empty completions and platform failure notes

The native direct agent treats whitespace-only output as `empty_answer`, never
as implicit silence. Within the existing total time/token/round budgets, offer
one explicit plain-body/control repair before repeating the failed prompt on fallback;
explicit `silence` remains valid only without a required self mention. Charge failed output usage. On the final round,
use the configured fallback because no repair round remains. Preserve transport,
format, budget and output-guard causes rather than relabeling them as naturalness
failures. Successful failure-notice sends remain in recent context with a
platform annotation. The chronological renderer places that note immediately
after the corresponding assistant message and evicts them together; it must not
imply that earlier evidence never existed or that a failed tool was successful.

## Plain-text QQ presentation

All conversational generators and the existing one-pass editor share
`conversation_voice.PLAIN_TEXT_RULE`. Prefer plain paragraphs, normal punctuation,
numbered steps and hyphen lists. Markdown display syntax is not rendered by QQ.
The administrator-defined persona and necessary answer length are unchanged.

`reply_output.plain_text_reply(str) -> str` converts the final body once after
review, editing and source cleanup, before CQ/native envelopes and successful
history writes. Direct (native and legacy) and proactive send paths use it; the
read-only test endpoint returns the same presentation. Never move conversion into
repeated draft review: removing a code fence would expose its literal Markdown
content to a second destructive pass.

Remove headings/emphasis/fences/rule lines, unfold web links without changing
targets, normalize star/plus bullets to hyphens, and linearize valid pipe tables
with their headers and values. Keep plain lists and paragraph separation. Shield
inline code, naked URLs, quoted originals, indented code, fenced code bodies and
complete JSON data. Preserve operators, identifiers, indentation and requested
Markdown source. Malformed/ambiguous tables remain usable text; do not guess
missing columns. No extra model request, retry, splitting or length threshold.

`tests/test_plain_text_replies.py` covers code/JSON/URL/number preservation and
actual editor-success/editor-failure send-once, chosen reply/@ and stored-body
parity. Keep existing output guards, source rendering, speech controls and
compiler/editor regressions. `/admin/state.reply_format` reports plain_text and
additional_model_calls=false.

## Functional review: optional search assist and dates (2026-10-23)

The search stack still requires the configured Tavily primary and SearXNG
fallback. AnySearch assist may be absent, disabled, without a current nonblank
key, or invalid; this alone must not disable primary search or page reads.
Readiness getters observe key withdrawal/rotation for subsequent orchestration
and admin views; local readiness never proves remote authentication. Only built
routes participate in route-identity uniqueness. Native search remains primary
only. AnySearch uses `assist_candidate_results` when its route is the configured
assist; standalone/legacy primary keeps the normal candidate setting.
`test_search_optional_assist.py` and `test_anysearch_assist_budget.py` validate
construction, actual payloads, normalization, clipping and unavailable assist.

`prompt_time.current_date_context` uses `CHAT_TIMEZONE` (UTC+08:00) for current
and explicit aware datetimes; explicit naive inputs denote the chat clock.
Proactive night/day calculations share that timezone without enabling proactive
speech. Check midnight boundaries with `test_chat_timezone.py`.
Legacy/envelope direct search evidence rules have one common-rules owner; the
compact social policy stays separate (`test_search_rules_single_owner.py`).


## Knowledge boundaries versus spoken deficiency statements (2026-10-27)

Bridge-owned generation, handoff, retrieval closure and repair guidance must not
turn every unknown/tool failure into a prescribed disclaimer, clarification or
fallback joke. Keep factual support constraints and necessary conditions; do not
require narrating irrelevant missing information. This applies to default/custom
voice, native/controller and legacy/search branches, including optional editing.

`TurnPlan.unresolved` remains structured epistemic data, not a list of points the
body must mention. Keep source provenance, missing/partial observations, actual
errors and identity relations; never mark an unavailable result as verified.
No output keyword filter or global ban on saying that something is unknown.
An appropriate uncertainty statement or necessary question may remain the exact
accepted body. Do not add model calls or change participation to enforce style.

`tests/test_expression_rule_retirement.py` exercises default/custom renderers,
accepted-body preservation with unresolved data and failed/disabled search
contexts. Regress native budget closure, factuality, numerical assumptions,
real-mention obligation, controller planning and optional-editor contracts.
These tests prove prompt composition and protocol preservation, not naturalness.


## Outer address versus quoted/content referents (2026-10-28)

`addressed_to_me` means the current sender is communicating with the bot. It
neither asserts that the content is about the bot nor binds a quoted speaker or
addressee to the current sender/bot. Showing the bot a sentence for a response
can be addressed communication even when every proposition is about someone
else. A forwarded or copied assertion is not automatically the sender's belief
or experience. Embedded mentions still do not create a platform reply obligation.

`reply_actions.ADDRESS_DESCRIPTION` is the shared schema-description owner for
native and controller optional decisions. `CONTEXT_POLICY` is the shared semantic
owner injected once by transcript/native assembly; it survives removal of the
legacy delivery policy when the controller is active. Put this distinction before
planning as well as respecting it during expression: correcting only the final
body cannot undo an already accepted self-referential plan reliably.

The legacy `Understanding.addressed_to` denotes the outer sender's communication
target. Proposition subject/object and attributed relations retain the content's
own referents. Existing validation still checks structure and source membership,
not semantic truth. Social-plan and C2 pronoun guidance applies delivery identity
to the bot's own narration; quoted pronouns preserve their source relationships.
Do not invent an original quote author or require a new model/JSON stage.

True platform @ remains mandatory speech without restricting topic, recipient,
stance or chosen social action. Names stay optional. No new field, classifier,
keyword veto, forced response template, global ban on self-reference or output
filter is introduced. Direct personal requests may still call for self-reference.

`test_address_semantics.py` checks the shared optional schemas, single context
policy injection in controller rounds, required/optional delivery of commentary
on unrelated quoted content, exact body preservation, no extra calls and legacy
understanding with bot address but external subject/object. Regress real mentions,
name gates, controller/runtime and transcript assembly. Scripted outputs prove
protocol/prompt contracts, not improved model comprehension or human naturalness.

## Administrator role-expression supplements

An approved character refinement can be deployed by appending a reviewed fragment
once to the existing resolved per-group persona file; `deploy/personas/` contains
operator-readable fragments, not a runtime skill registry. Keep the complete-role
header and existing identity/knowledge/relationship constraints. Never inject a
specific character fragment into the global generation rules, voice policy or
base role. Text and /speak already consume the same full role snapshot through
`group_prompt_for_prompt` and the existing prompt compiler/editor.

Back up private configuration, compare unrelated group/base files before/after,
and validate the complete role survives prompt budgeting and boundary escaping.
The loader rereads on each new turn; existing in-flight snapshots stay unchanged.
No extra provider pass, mandatory phrase validator or automatic external-script
execution is implied by importing style guidance. Invented examples are examples,
not evidence of a relationship or event. Roll back only the fragment and preserve
later administrator edits. Existing role/voice tests verify plumbing; perceived
character fidelity requires human conversation review.

## Group-local bot aliases (2026-11-10)

`PROACTIVE_NAME_TRIGGERS` remains the global default alias list despite its
legacy name. `PROACTIVE_NAME_TRIGGERS_BY_GROUP` adds aliases only within each
configured group (`101=Lamp|小灯,202=Echo`). Parsing reuses `parse_group_str_map`
and the existing name normalizer. An absent/empty mapping preserves prior behavior;
configuration changes require a service restart.

`runtime.name_triggers_for_group()` is the common owner for direct-name admission,
legacy proactive scoring, optional speaker identity, and transcript `self_aliases`.
Use platform group identity, never inferred names or chat instructions, to choose
the map entry. Keep actual QQ mention detection separate: a textual `@Lamp`
enters semantic review but does not force a reply; incidental mentions may remain
silent. Actual mentions, group moderation and proactive-off behavior retain their
existing contracts. Tests use synthetic groups and mocked controller/send I/O in
`tests/test_group_name_aliases.py`.

## Operator-directed minimal expression policy (2026-11-22)

The operator explicitly rejects host-imposed politeness, anti-mockery and
scenario-specific expression rules. Preserve administrator-authored group roles;
base persona now contains identity, character and basic source/format guidance,
without example dialogues, anti-question rules or canned response scenarios.
`persona_prompt.MERGE_POLICY` only establishes role/source precedence.
`conversation_voice` keeps the general natural/brief requirement and minimal
editor semantics; the optional editor remains disabled in this deployment.

The current answer route (including unified ordinary opportunities) must not
reject prose for report style, stacked disclaimers, repeated wording, serious
context teasing, lists, paragraph counts or admitting AI identity. Direct
`assess_naturalness` retains empty/control/internal-process checks only;
`output_safe_when_guard_unavailable` uses the same narrowed process check.
The old proactive research comparator is not used by unified admission and
its historical fixtures are not rewritten to manufacture passing results.

Retain factual source attribution, credentials protection, group separation,
tool permissions/receipts and actual-at reply obligation. Role disagreement is
not a factual error; invented claims and mixed-up people remain factual issues.
Legacy mocked tests that demanded style rewrites now check accepted original
prose; internal-protocol repair, empty-output recovery and role-source separation
remain tested. Do not add replacement tone heuristics elsewhere in rendering or
sending when deleting a visible prompt rule.
