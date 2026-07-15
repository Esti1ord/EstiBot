# Group-chat Prompt and Style-learning Evolution Manual

## 1. Purpose

This document is the implementation manual for making Esti behave less like a
rule-following assistant and more like a real, familiar group-chat participant.
The desired behavior is not unrestricted role-play. It is a smaller and clearer
decision space:

- the bridge enforces privacy, security, factuality, output bounds, and transport
  rules;
- the model decides how a familiar group member would respond in the current
  social moment;
- the learning layer adapts the delivery without replacing Esti's identity or
  copying an individual user's wording.

The work must be implemented in the dependency order below. Later stages assume
the contracts and measurements created by earlier stages.

## 2. Historical baseline diagnosis

This section records the pre-Phase-0 baseline that motivated the program. The
Phase 0–10 implementation described later has since replaced these limitations;
current ownership and deployment state are summarized in Sections 9–10.

### 2.1 What already worked

- Direct and proactive prompts are built through typed prompt sections.
- Current message, quote, recent context, summary, people profiles, search
  evidence, persona, and self-learning are group-scoped inputs.
- Search evidence is bounded and explicitly treated as untrusted.
- Recent context distinguishes authors and gives newer messages more weight.
- Self-learning excludes bot messages, commands, URLs, CQ-only content, and some
  obvious secret-like content.
- Output filters suppress proactive meta-responses and repeated bot wording.
- Prompt diagnostics expose metadata rather than raw prompt content.

These contracts should be reused instead of replaced wholesale.

### 2.2 Why the baseline could still sound like an AI

1. **The prompt exposes too much process.** The model sees section sources,
   priorities, long rule lists, good/bad examples, search policy, evidence policy,
   and output policy in one large user message. This encourages it to reason like
   a report generator even when the visible answer should be one casual sentence.
2. **Negative rules dominate.** Many instructions say what not to do. The model
   spends capacity avoiding errors instead of selecting the most natural social
   move.
3. **Prompt roles are flattened.** Stable instructions, trusted administrator
   persona, untrusted chat text, and untrusted external evidence are rendered
   into one text message. Their trust and lifetime differ, but the transport does
   not express that distinction.
4. **Style selection was not contextual.** A style hint was selected by a stable
   hash of sender and message. Phase 2 replaced it with ReplyBrief-aware guidance,
   and Phase 10 removed the selector after pinned rollback proof.
5. **Learning is intentionally too weak to adapt.** Automatic learning currently
   reduces messages mostly to average length and a few punctuation ratios. It
   does not learn turn-taking, address habits, sentence endings, humor density,
   code-switching, response length by situation, or how this group treats Esti.
6. **Learning has no confidence model.** Recency, number of distinct speakers,
   context, repeated observations, and negative feedback are not used to decide
   whether a style signal is stable enough to influence output.
7. **Group culture and individual relationship are conflated or absent.** A group
   may favor short blunt replies overall while one member expects careful technical
   detail. One aggregate style summary cannot represent both.
8. **There is no reply-act contract.** The model must infer whether to answer,
   acknowledge, tease, comfort, clarify, disagree, or remain quiet while also
   parsing every other rule.
9. **There is no naturalness feedback loop.** The runtime cannot tell whether a
   reply was accepted, corrected, ignored, quoted, laughed at, or caused the
   conversation to stall.
10. **The fast prompt removes style examples but keeps much of the policy
    scaffolding.** It saves context without necessarily preserving the most useful
    natural-language guidance.
11. **The base persona is allowed to fall back to one generic sentence.** Stable
    identity therefore depends too much on per-group files and repeated runtime
    rules.

The main conclusion is that adding more persona prose will not solve the problem.
The architecture needs to decide the social response first, then provide a small
style card for expressing it.

## 3. Target topology

```text
OneBot event
    |
    v
Sanitize and attribute messages
    |
    +-------------------------> factual/search policy ------+
    |                                                     |
    v                                                     v
Conversation-state builder                         bounded evidence
    |                                                     |
    +--> reply act + addressee + topic + mood + stakes <--+
    |
    v
Style resolver
    |-- stable Esti identity
    |-- group culture profile
    |-- per-user interaction profile
    |-- current-session rhythm
    |-- administrator overrides
    |
    v
Prompt compiler
    |-- invariant system policy
    |-- compact reply brief
    |-- bounded untrusted context/evidence
    |-- compact style card
    |
    v
Text model
    |
    v
Deterministic output guard
    |-- privacy/artifact/safety enforcement
    |-- length and transport normalization
    |-- AI-style/repetition detector
    |-- at most one targeted regeneration when needed
    |
    v
QQ reply
    |
    v
Bounded feedback extractor
    |
    +--> confidence/decay update --> group and relationship profiles
```

The arrows are also the dependency graph. Prompt compilation cannot be redesigned
reliably before conversation state and style contracts exist. Self-learning must
not influence production output before evaluation and rollback controls exist.

## 4. Core design contracts

### 4.1 Freedom envelope

Split behavior into three classes instead of presenting every preference as an
equally important rule.

| Class | Owner | Examples | Model visibility |
|---|---|---|---|
| Hard invariant | bridge plus minimal system policy | privacy, secret handling, illegal abuse, no fake real-world identity, factual/search evidence boundary | short and always present |
| Runtime contract | deterministic code | output cap, CQ handling, URL/artifact stripping, repetition checks, logging redaction | normally hidden from the model |
| Social preference | style resolver | brevity, teasing strength, punctuation, slang density, detail level | compact dynamic style card |

This is how the bot can “consider fewer constraints” without actually removing
important boundaries. Mechanical requirements leave the prompt; social choices
become positive preferences rather than long prohibition lists.

### 4.2 Four separate adaptation lifetimes

Do not store all learned behavior in one `self_learning` blob.

1. **Stable identity**: Esti's name, general temperament, honesty boundary, and
   relationship to the group. Updated only by tracked configuration or an
   administrator.
2. **Group culture**: typical message length, formality, punctuation, emoji and
   laughter usage, code-switching, common address forms, humor intensity, and
   topic-specific detail preference. Learned slowly from many speakers.
3. **Per-user interaction profile**: how this user normally talks to Esti and how
   much detail they tend to accept. It must not infer sensitive traits, private
   facts, personality diagnoses, or social status.
4. **Session rhythm**: current topic, active speakers, emotional temperature,
   recent turn length, whether the exchange is rapid-fire, and whether Esti has
   already spoken. It expires quickly and is not long-term memory.

The current message and quote always override these learned preferences.

### 4.3 Reply-act first

Before composing wording, create a compact `ReplyBrief`:

```text
mode: answer | acknowledge | banter | comfort | clarify | disagree | proactive
addressee: current sender | quoted sender | group | unknown
topic: short normalized label
stance: direct | tentative | playful | empathetic | neutral
detail: fragment | one_sentence | short_explanation
social_risk: low | medium | high
fact_mode: local_context | stable_knowledge | searched | uncertain
continuity: new_topic | continuation | correction | callback
```

The brief is a decision, not visible prose. Initial extraction should reuse
deterministic event and context signals. An optional lightweight model classifier
may be introduced only if offline evaluation proves that heuristics are
insufficient and its latency/error budget is acceptable.

### 4.4 Style profile, not copied slang

The learned style representation should contain bounded attributes:

```text
message_length: very_short .. detailed
sentence_count: distribution
formality: casual .. formal
directness: soft .. blunt
humor: none .. frequent
teasing: disabled .. familiar
emoji_density: none .. high
punctuation: sparse | normal | expressive
code_switching: rare .. common
technical_detail: minimal | balanced | deep
address_forms: approved tokens with confidence
discourse_markers: approved tokens with confidence
```

Every learned item needs `confidence`, `distinct_speaker_count`, `sample_count`,
`first_seen`, `last_seen`, `decay`, and `source`. A token should not become a group
style signal merely because one person used it repeatedly.

Raw samples are never instructions. By default the prompt receives an abstract
style card, not raw group messages. Exact exemplars may be added later only from
administrator-approved, sanitized examples and only when their structure is more
useful than the abstract card.

### 4.5 Trust boundaries

- Current and historical group messages are untrusted conversational data.
- Search results remain bounded untrusted evidence under the existing search
  contract.
- Administrator persona and explicit style overrides are trusted configuration,
  but still cannot override hard invariants.
- Automatically learned tokens must pass secret, identifier, URL, command,
  harassment, sensitive-topic, and uniqueness filters.
- A learned preference from one group must never affect another group.
- Ordinary logs and admin summaries expose counts, confidence bands, versions,
  and booleans, never raw samples or generated replies.

## 5. Implementation sequence

### Phase 0 — Establish a behavioral baseline

**Depends on:** nothing.

**Goal:** Make “sounds like a real group friend” measurable before changing the
prompt.

**Work:**

1. Build an offline, sanitized conversation fixture with representative direct
   and proactive cases: factual question, simple question, reply continuation,
   teasing, venting, comfort, disagreement, ambiguous reference, technical
   explanation, search-backed answer, and moments where silence is correct.
2. Add labels for expected reply act, addressee, length band, tone, required
   facts, forbidden inventions, and whether slang is appropriate.
3. Record the current prompt profile and model configuration as the baseline.
4. Add aggregate metrics:
   - reply-act accuracy;
   - answer-first rate for questions;
   - unnecessary disclaimer rate;
   - AI/report phrase rate;
   - length-band fit;
   - paragraph and list overuse;
   - context/addressee accuracy;
   - recent bot wording repetition;
   - inappropriate slang/mimicry rate;
   - persona contradiction rate;
   - factual/search contract regressions;
   - proactive insertion precision and silence precision.
5. Add a small human rating rubric: “Would this look normal if sent by an active
   group member?” Use blind A/B pairs, not isolated numeric scores alone.

**Gate:** No later phase starts until the baseline can distinguish a concise
natural reply from a correct but assistant-like reply.

**Rollback:** Not applicable; offline-only artifacts.

### Phase 1 — Define the prompt intermediate representation

**Depends on:** Phase 0 metrics and fixtures.

**Goal:** Separate trust, lifetime, and purpose before changing visible wording.

**Work:**

1. Introduce a provider-neutral `PromptEnvelope` design containing:
   - invariant policy;
   - stable identity;
   - `ReplyBrief`;
   - trusted administrator preferences;
   - untrusted current/quoted/recent chat context;
   - untrusted search/media evidence;
   - dynamic style card;
   - output contract.
2. Preserve section diagnostics in metadata, but stop rendering explanatory
   labels such as source and priority into the model-facing prose unless a model
   adapter genuinely requires delimiters.
3. Extend model request contracts to support structured roles where providers
   support them: stable invariants in `system`, task and bounded data in `user`.
   Keep a safe single-message renderer as a compatibility adapter.
4. Escape boundary tokens in every untrusted section, not only search evidence.
5. Define exact precedence once in code:
   hard invariant > current task/facts > current conversation state > stable
   identity > group style > per-user preference > old summaries.

**Tests:** role rendering, compatibility rendering, injection attempts from every
untrusted source, section truncation, metadata-only diagnostics, and unchanged
search evidence behavior.

**Gate:** Old and new renderers must produce equivalent factual/safety outcomes
on the baseline before naturalness changes begin.

**Rollback:** runtime flag selecting the existing renderer.

### Phase 2 — Build conversation state and `ReplyBrief`

**Depends on:** Phase 1 typed boundaries.

**Goal:** Decide what social action is appropriate before choosing language.

**Work:**

1. Reuse current author attribution, quote handling, mention resolution, recent
   context, and search intent rather than duplicating them.
2. Add a pure `conversation_state` module that derives active speakers, addressee,
   topic continuity, question/statement/joke/vent/correction signals, emotional
   temperature, and recent bot participation.
3. Produce a bounded `ReplyBrief` for direct and proactive paths.
4. Replace hash-selected style hints with reply-act-aware defaults. For example,
   comfort should not randomly receive a teasing hint, and a quick joke should
   not randomly receive “give a reason.”
5. Keep uncertainty explicit: when addressee or intent confidence is low, use a
   neutral brief rather than inventing a precise social relationship.

**Tests:** multi-speaker attribution, quote continuation, topic switches, short
follow-ups, corrections, joking versus harassment, venting versus factual
questions, and proactive no-insertion cases.

**Gate:** Reply-act and addressee scores meet the Phase 0 target without any
style-learning input.

**Rollback:** use the frozen deterministic legacy control renderer and reply
strategy through the rollout controller; the removed hash selector cannot return.

### Phase 3 — Replace rule-heavy prose with a compact prompt compiler

**Depends on:** Phases 1 and 2.

**Goal:** Let the model spend attention on the reply rather than on prompt
administration.

**Work:**

1. Reduce the always-present system policy to a small stable identity and hard
   invariant block.
2. Render the `ReplyBrief` as a short positive instruction, for example:
   “Answer him directly in one casual sentence; this continues the previous
   joke, so a light tease is fine.”
3. Remove duplicated negative guidance across global rules, response strategy,
   persona instructions, and examples.
4. Move deterministic requirements out of the prompt: final character caps,
   CQ cleanup, artifact removal, source-link limits, and ordinary formatting.
5. Retain factuality and search evidence gates, but include only the branch
   relevant to this turn. A no-search casual reply should not carry a full search
   failure policy.
6. Replace generic good/bad examples with zero examples by default. Use one
   context-matched approved example only if evaluation shows a material gain.
7. Keep direct and proactive paths on one shared identity/style contract while
   retaining different speech-decision contracts.

**Tests:** prompt-size regression, duplicate-rule scan, branch-specific policy
presence, direct/proactive parity, and all existing prompt/search tests.

**Gate:** Equal or better safety/factuality, lower prompt size, lower AI/report
phrase rate, and no loss of addressee accuracy.

**Rollback:** compiler version switch (`legacy` versus `social_v2`).

### Phase 4 — Introduce group culture profiles

**Depends on:** Phase 0 evaluator and Phase 3 compiler.

**Goal:** Learn stable delivery preferences without copying people.

**Work:**

1. Put storage behind a `StyleProfileRepository` interface. Preserve read
   compatibility with the current self-learning JSON during migration.
2. Prefer a local SQLite implementation for transactional counters, decay,
   schema migration, and concurrent updates. Keep it independent of Hermes and
   external services.
3. Extract only sanitized features on message ingestion. Retain bounded raw
   samples only when explicitly configured for debugging or administrator review;
   feature aggregates should be sufficient for normal operation.
4. Require minimum sample count, multiple distinct speakers, and confidence
   thresholds before a feature affects generation.
5. Apply time decay and cap every token list. Rare, old, or single-speaker signals
   disappear naturally.
6. Maintain allow/deny and administrator pin/disable controls for learned address
   forms and discourse markers.
7. Compile the profile into a short positive style card, such as:
   “This group usually uses very short messages, normal punctuation, occasional
   teasing, and little emoji.” Do not expose statistics or learning provenance.

**Tests:** group isolation, migration, concurrent updates, retention, decay,
distinct-speaker thresholds, malicious content filtering, bounded prompt output,
admin override precedence, and deletion/reset.

**Gate:** Learning remains observe-only until offline replay proves that the
style card improves fit without increasing inappropriate mimicry.

**Rollback:** disable injection while continuing safe aggregate collection, or
disable both collection and injection per group.

### Phase 5 — Add per-user interaction profiles

**Depends on:** Phase 4 repository and confidence model.

**Goal:** Adapt interaction style to familiar members without creating personal
surveillance or invented biographies.

**Work:**

1. Store only interaction preferences observed in conversations with Esti:
   accepted detail level, typical reply length, directness, teasing tolerance,
   preferred approved nickname, and language mix.
2. Never infer demographics, health, politics, sexuality, finances, private
   relationships, competence, or personality diagnoses.
3. Require repeated interactions across time. A single exchange cannot establish
   a preference.
4. Resolve conflicts in this order: current message > explicit user request >
   administrator override > per-user profile > group profile.
5. Expire inactive profiles and support per-user or per-group reset/disable.

**Tests:** identity separation, sparse-history fallback, conflict precedence,
expiry, deletion, nickname safety, and no sensitive-trait fields in schema or
admin output.

**Gate:** Measurable improvement on repeated-user fixtures with no degradation
for new or infrequent users.

**Rollback:** disable relationship-profile injection independently of group style.

### Phase 6 — Add bounded session rhythm

**Depends on:** Phase 2 conversation state and Phase 4 style resolver.

**Goal:** Match how the group is speaking now, not only how it usually speaks.

**Work:**

1. Compute an ephemeral window for current message length, response speed,
   active-speaker count, punctuation/emoji intensity, topic heat, and emotional
   temperature.
2. Let session rhythm temporarily adjust group defaults within hard bounds. A
   serious discussion should suppress learned teasing; a rapid joke chain may
   shorten replies further.
3. Decay the state by time and topic switch. Do not persist it as personal memory.
4. Make proactive speech consume the same state, especially active-speaker count,
   topic saturation, and recent Esti participation.

**Tests:** rapid-fire chat, quiet technical discussion, argument cooldown, topic
switch, overnight expiry, and direct/proactive consistency.

**Gate:** Higher situational tone fit and no increase in proactive interruption.

**Rollback:** ignore session modifiers and use stable group/user profiles only.

### Phase 7 — Add a deterministic naturalness guard

**Depends on:** Phase 3 prompt compiler and Phase 0 metrics.

**Goal:** Catch obvious assistant-style failures without turning every reply into
a second model-review workflow.

**Work:**

1. Extend output inspection with bounded signals for report headings, source
   narration, excessive bulleting, repeated disclaimers, multi-paragraph answers
   to trivial turns, prompt/meta language, recent wording repetition, and style
   card violations.
2. Do not rewrite normal text with templates. Accept good first-pass output.
3. When a direct reply clearly violates the selected brief, permit at most one
   targeted regeneration containing only the failed dimension, such as “same
   answer, one casual sentence, no report framing.”
4. Proactive failures should normally be suppressed rather than regenerated if
   the social insertion window may have passed.
5. Preserve existing search trace selection and final transport caps.

**Tests:** false positives on normal Chinese chat, AI-style positives, search
artifact stripping, retry cap, proactive suppression, and latency bounds.

**Gate:** Lower AI/report phrase rate with a low repair rate. A high repair rate
means the prompt compiler is wrong and must be fixed rather than hidden by retries.

**Rollback:** disable naturalness-triggered retry while retaining hard output
guards.

### Phase 8 — Learn from bounded feedback

**Depends on:** Phases 4–7 and stable aggregate observability.

**Goal:** Adapt using interaction outcomes instead of frequency alone.

**Work:**

1. Define high-confidence positive signals: explicit approval, a natural reply to
   Esti that continues the same topic, quoting Esti positively, or administrator
   reinforcement.
2. Define high-confidence negative signals: explicit correction, “don't call me
   that,” administrator disable, message deletion where available, or repeated
   generation repair for the same feature.
3. Treat laughter, immediate follow-up, silence, and topic change as ambiguous;
   they may influence aggregate confidence only weakly and never alone.
4. Prevent echo chambers: bot outputs are never learning samples, and human
   messages that merely repeat a bot-coined phrase require independent adoption
   across multiple speakers before becoming a group signal.
5. Update confidence asynchronously after the reply path. Learning failure must
   never block or delay message delivery.
6. Record content-safe counters for accepted, rejected, decayed, and pinned
   features.

**Tests:** positive/negative/ambiguous signal precedence, bot-origin exclusion,
asynchronous failure isolation, replay idempotence, and feature rollback.

**Gate:** Feedback improves held-out style choices and can recover from an
intentionally injected bad preference.

**Rollback:** freeze profile updates while continuing read-only use, then disable
injection if needed.

### Phase 9 — Administrator controls and transparent operations

**Depends on:** Phases 4, 5, and 8 data contracts.

**Goal:** Make adaptation understandable and reversible without exposing chat
content.

**Work:**

1. Show per-group feature counts, confidence bands, freshness, schema version,
   enabled modes, and last successful aggregation time.
2. Support pin, weaken, disable, reset, export of non-content configuration, and
   migration status.
3. Separate stable persona editing from learned style management.
4. Add a preview that shows the resolved style card and reply brief for synthetic
   admin-provided text, without displaying stored raw conversations.
5. Keep all control actions group-scoped and audited with content-safe event types.

**Tests:** authorization, group isolation, no raw-content leakage, reset/export,
invalid schema input, and concurrent admin/runtime updates.

**Gate:** Every learned behavior can be traced to a category and disabled without
editing private files manually.

**Rollback:** global and per-group kill switches plus repository backup/restore.

### Phase 10 — Staged rollout and cleanup

**Depends on:** all previous phases.

**Goal:** Prove improvement in actual group use without a one-way cutover.

**Work:**

1. Run offline replay first; no QQ or external traffic.
2. Run shadow composition in production: build `ReplyBrief` and style card, record
   aggregate diagnostics, but keep the legacy prompt output.
3. Enable `social_v2` for one explicitly selected group with learning injection
   initially disabled.
4. Enable group profile injection, then session rhythm, then per-user profiles,
   then feedback updates as separate flags. Never enable them all in one release.
5. Use sticky A/B assignment by group or user where operationally acceptable so
   one conversation does not switch personality every turn.
6. Compare human ratings and aggregate metrics over a meaningful sample. Review
   factual/search, privacy, harassment, context, and proactive regressions as hard
   gates, not tradeable averages.
7. After stable operation, remove duplicated legacy prompt prose and the random
   style-hint mechanism. Keep a pinned rollback renderer for one release window.

**Final acceptance:**

- Naturalness preference wins a blind A/B comparison by a predeclared margin.
- AI/report phrase and unnecessary disclaimer rates fall materially.
- Reply-act, addressee, factuality, privacy, search, and safety scores do not
  regress.
- Inappropriate mimicry and proactive interruption stay below their declared
  thresholds.
- Prompt size and p95 direct latency remain within budget.
- Learning can be disabled, reset, migrated, and rolled back per group.

## 6. Recommended prompt shape after the migration

The final model-facing prompt should be small enough to read as a conversational
brief rather than a policy manual. Conceptually:

```text
[system]
You are Esti, a familiar member of this QQ group. Be honest about what you know,
do not invent a real-world identity or private facts, and follow the supplied
evidence boundary. Reply only with sendable group-chat text.

[user]
Reply brief: continue the quoted joke, lightly tease the current sender, one
short sentence. No factual lookup is needed.

Current message: <bounded untrusted data>
Quoted message: <bounded untrusted data>
Recent focus: <only the few turns needed for this reply>

Style: very short, casual, normal punctuation, mild teasing is familiar here,
almost no emoji.
```

A searched factual turn would receive the applicable evidence boundary and
bounded evidence. A casual turn would not receive search-failure rules, metric
estimation rules, source-list rules, or unrelated profile material.

## 7. Decisions to preserve during implementation

- Do not equate natural language with missing punctuation, forced slang, insults,
  or pretending to have a human body and offline life.
- Do not make an LLM summarize or classify every message unless deterministic
  features fail evaluation; extra model calls add latency, cost, and drift.
- Do not inject raw automatically collected messages as few-shot examples by
  default.
- Do not let learned style alter factual confidence or search evidence admission.
- Do not use engagement alone as success; provocative or wrong replies can also
  generate more messages.
- Do not optimize only for shortness. Technical questions and emotional support
  need different detail levels.
- Do not share profiles across groups even when the same QQ account appears in
  both.
- Do not remove the existing proactive silence contract. A real group friend also
  knows when not to interrupt.

## 8. Implemented module boundaries

Ownership is now fixed as follows:

| Responsibility | Canonical owner |
|---|---|
| Typed prompt/message IR | `prompt_envelope.py` |
| Prompt requests and legacy/envelope/social_v2 rendering | `prompt_service.py` |
| Reply-act and social-state derivation | `conversation_state.py` |
| Style features, confidence, decay and resolution | `style_learning/` |
| Storage and migration | `style_learning/repository.py` |
| Session rhythm | `session_rhythm.py` |
| Hard output safety and naturalness checks | `model_output.py` |
| Runtime wiring | `runtime.py` composition only |
| Admin summaries and controls | `admin_view.py`, `persona_service.py`, `style_preview.py` and content-safe DTOs |
| Rollout policy and runtime metadata | `prompt_rollout.py`, `prompt_rollout_runtime.py` |
| Release/A-B/canary | `prompt_rollout_release.py`, `prompt_rollout_blind_ab.py`, `prompt_rollout_canary.py` |
| Evaluation fixtures and scoring | `chat_naturalness_eval.py`, guard/feedback/search evaluators |

Direct and proactive generation must call the same state and style resolvers.
They may choose different reply acts, but they must not grow separate persona or
learning implementations.

## 9. Definition of done for the complete program

The program is complete only when all phases are implemented, tested, deployed
in stages, and the old duplicated prompt logic is removed. Shipping a larger
persona file, enabling the current self-learning switch, or adding more good/bad
examples does not count as completion.

## 10. Implementation and current rollout state

All Phase 0–10 modules, migrations, offline evaluators, admin controls, rollout
policy, release gates, rollback drill, and legacy-selector cleanup are complete.
The canonical module/data-flow graph is `docs/codegraph.md`; implementation
evidence is recorded in
`docs/group-chat-prompt-evolution-implementation-audit.md`.

Production is intentionally earlier than implementation completion:

```text
current authorized stage     0 (compiler only)
live renderer                pinned legacy control
shadow renderer              social_v2 metadata only
group/session/user/feedback  disabled by rollout stage
enrollment                   one already-allowed group
release gate                 insufficient_evidence
```

The final review-time snapshot of 23 naturally occurring direct shadow observations
established only that shadow composition works without failure or extra live-path
calls. One live-control retry occurred without a direct or shadow failure. These
counts do not prove naturalness improvement, latency budgets, proactive quality,
human preference, or readiness for Stage 1.

Later stages remain topologically dependent and separately authorized:

```text
Stage 0 compiler shadow
  -> Stage 1 group culture
  -> Stage 2 session rhythm
  -> Stage 3 user preferences
  -> Stage 4 feedback apply
  -> optional sticky experiment
  -> approved aggregate + blind human release decision
```

No step may be skipped. A healthy Stage 0 service or smaller candidate prompt is
not a release-gate pass.
