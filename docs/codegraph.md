# qq-hermes canonical code graph

This document is the canonical ownership and data-flow map for the independent
QQ bot runtime. It describes module boundaries, not private deployment values.

## 1. Top-level runtime graph

```text
NapCat / OneBot v11
        |
        | authenticated event
        v
bridge.py (compatibility entrypoint)
        |
        v
qq_hermes_bridge/runtime.py
        |
        +-- ingress parsing ----------> onebot.py / events.py / handlers.py
        +-- group isolation ----------> reply_queue.py / context_store.py
        +-- dialogue entry seam ------> dialogue_frame.py
        +-- background memory --------> background_facts_*.py
        +-- requested past events ----> episodic_recall.py -> existing episodic repository
        +-- turn attribution ---------> dialogue_turn_trace.py / runtime_stats.py
        +-- local reply diagnostics --> reply_trace.py (opt-in, per-group rolling JSONL)
        +-- direct/proactive policy --> conversation_state.py / proactive.py
        +-- media/OCR --------------> media.py / media_fetch.py / vision.py / image_preprocess.py / local_ocr.py / ocr_scheduler.py
        +-- offline OCR research ----> ocr_payload_*.py / ocr_output_budget_benchmark.py / ocr_model_benchmark.py / ocr_prompt_benchmark.py / ocr_local_angle_benchmark.py / ocr_local_det_side_benchmark.py / ocr_local_two_tile_benchmark.py / runtime_stat_snapshot.py
        +-- search -------------------> search/runtime.py
        +-- prompt compilation -------> prompt_envelope.py / prompt_service.py / transcript_prompt.py
        |   +-- scoped source view ---> conversation_view.py (request-local A1, no helper)
        |   +-- scoped turn control --> conversation_controller.py -> answer_agent.py (single native loop)
        +-- generation ---------------> generation_service.py / model_client.py
        +-- output control -----------> model_output.py / reply_processing.py
        +-- outbound -----------------> outbound.py / onebot.py
        +-- learning -----------------> style_learning/ / session_rhythm.py
        +-- administration -----------> admin_view.py / persona_service.py
        +-- observability ------------> metrics.py / runtime_stats.py / model_usage.py
```

`runtime.py` wires these owners together. It must not become a second owner for
search ranking, prompt assignment, style storage, release thresholds, or model
transport rules.

API availability follows the same actual-request boundary as usage accounting:
`openai_compat.py` (or the injected synchronous client in `model_client.py`)
records elapsed time, HTTP outcome and answer-presence state in `model_usage.py`.
Plain/image calls require readable text. Native calls supply the canonical turn
parser's presence classification, so invalid tool-call shapes cannot turn the
monitor green; classification errors remain unverified and cannot interrupt calls.
That owner reads recent route observations from its existing ledger.
`runtime.admin_api_routes` resolves current route identities, `admin_view.py`
combines safe source labels with observed status, and `/admin/api-status` exposes
the read-only report to `admin_dashboard.html`. Dashboard reads make no provider
requests and do not change model routing or answering decisions.

## 2. Direct reply flow

The default-off A1 information view wraps only the transcript compiler's retained
sources, with one explicitly selected test group. `conversation_view.py` owns
source/interpretation/platform metadata and coverage, not new reads or decisions.
Insufficient budget returns the original projection whole. The original projection
travels privately as `source_text` for existing image-observation deduplication;
it is never an additional model message. Runtime owns enrollment and a selected
group's deletion-epoch check under the existing send lock, independently of the
disabled F5 experiment. Other groups keep their previous model requests.

The default-off B controller requires that same enrollment and an actual A1
view. `conversation_controller.py` validates the short plan and its registered
locators; `answer_agent.run` alone calls the model and existing read tools. Reads
may precede participation, and a plan/body boundary replaces the mandatory
understanding/intent chain only on this path. Returning from a plan to reading
invalidates it once. Runtime rechecks enrollment, source epoch and permission
through the final send lock; the legacy loop remains the rollback. No helper,
new memory owner or proactive admission is introduced.

C is currently offline only: `conversation_social_plan.py` extends B's plan with
one social action and a typed addressee, resolving through the original delivery
owner. `conversation_social_study.py` fixes participation and content in both
arms and reuses `answer_agent.run`; the invented-only evaluation script has no
read tools or QQ send path. Runtime does not instantiate either C controller or
the host fixed-decision study seam. No auxiliary model or style rewrite is added.

With native answering and `DIRECT_REPLY_ACTIONS_ENABLED`, the @/name/quote route
admits a candidate rather than obligating speech. `reply_actions.py` captures
selectable group-local people/messages and a deep conversation snapshot at enqueue;
coalescing carries both forward with the new trigger. Prompt, dialogue frame and
shared-message reads use the same snapshot.

The answering session directly emits a plain body, or explicitly chooses silence
through `skip_reply`. Optional `choose_delivery` selects addressee, quote and
mentions independently. Answering does not force a JSON envelope or require a
classifier request. Plain body JSON remains user data. Silence stops before
send/editor/history; image work remains model-selected. Body repair and the editor
retain selected recipients. Native OneBot segments separate text from controls;
only an explicit refusal of a quoted send allows one plain retry. Deduplication
uses the trigger interaction, not body equality across distinct asks. Actual send
form and recipient are retained in the following chronological context. Local
reply traces expose every control, generation, editing and send/fallback stage.
The flag-off flow below remains the rollback baseline.

```text
group event
  -> authorization + allowed-group check
  -> bounded OCR event-task admission
       async OCR branch: independent fetch admission
         -> policy-bound reference cache
         -> source-content cache before decode
         -> route-aware bounded image preprocessing
              static safe pass-through or EXIF/frame-zero/resize/re-encode
         -> normalized-content cache + direct/background inflight lane
         -> first direct image: independently admitted local_ocr.py fast signal
              one prewarmed engine, bounded text only, fail-open
              offline angle confirmation may compare only its classifier boolean;
              it has no runtime return path and reuses existing config
         -> unchanged route-aware semantic provider admission exactly once
              direct may use local text; later semantic result may enrich context
         -> first background image may run progressive local OCR
         -> only an on-time/relevant result may update context
  -> per-group direct queue / coalescing
  -> immutable dialogue_frame entry snapshot
       final queued event + exact prompt/search text projections
       private in-memory snapshot shared by planner observation and background query
  -> background_facts_adapters.query_from_conversation_frame
       frozen direct prompt projection + current participant + bounded recent topic
       -> group-local SQLite retrieval; confidence/lifecycle/freshness >= 0.60 gate
       -> optional untrusted bounded prompt section under an independent switch
  -> OCR wait if the route explicitly allows it
  -> SearchRuntime.resolve_subject + one typed search execution
  -> one immutable conversation/search/context snapshot
  -> conversation_state.resolve -> ReplyBrief
  -> configured PROMPT_RENDERER (social_v2 by default) + REPLY_STRATEGY
  -> group/user/session snapshot reads at most once
  -> live prompt compile
  -> one text-model generation budget
  -> deterministic naturalness guard
       accept, or at most one targeted direct repair
  -> search-backed visible cleanup / one safe trace at most
  -> per-group rate-limited OneBot send
  -> success-only feedback registration and context update
```

## 3. Proactive flow

```text
allowed group activity
  -> proactive.py bounded heat/opening score
  -> per-group queue and dequeue
  -> immutable dialogue_frame entry snapshot
       private in-memory snapshot built before dequeue suppression
  -> background query from the same frame after dequeue/search eligibility
       frozen current projection + current participant + bounded recent topic
       -> group-local eligible facts or an empty fail-open bundle
  -> cooldown and dequeue revalidation
  -> one typed search execution when current facts require it
       insufficient/conflicting evidence -> silence before model
  -> configured reply strategy
       reply_brief -> conversation_state proactive decision
                      no insertion point -> silence before model
       legacy -> frozen legacy speech decision
  -> same prompt/style/session owners as direct
  -> one live prompt
  -> one model generation
  -> naturalness / repetition / silence suppression
  -> one OneBot send at most
  -> success-only context and feedback update
```

Search capability never makes proactive speech more aggressive.

## 4. Search graph and trust boundary

```text
sanitized current turn
  -> search/policy.py       typed intent and date semantics
  -> search/planner.py      bounded purpose/query variants
  -> search/runtime.py      one facade + subject memory + safe observer
  -> search/orchestrator.py one deadline and reserved budget
       -> Tavily primary
       -> conditional authenticated AnySearch assist
       -> explicit literal-loopback SearXNG fallback
       -> optional bounded page verification / one follow-up
  -> search/ranking.py      normalization, dedupe, provenance, diversity
  -> search/assessment.py   sufficiency/conflict/next action
  -> search/rendering.py    bounded untrusted prompt evidence
  -> search_reply.py        natural visible cleanup and safe trace policy
```

Provider output, page text, URLs and evidence are untrusted. They cannot alter
system policy, style learning, model routing, or transport.

## 5. Prompt and adaptation ownership

| Concern | Canonical owner | Persistence |
|---|---|---|
| Base rules/default identity and group character | `base_persona.md`, group `persona.md`, `group_files.py` -> `persona_prompt.py` -> prompt compilers | tracked/admin-managed text; complete generation/editor snapshot |
| Self-alias/statement ownership grounding | `speaker_identity.py` -> `prompt_service.py`; aliases from `proactive.normalize_name_triggers` | none; explicit group opt-in |
| Current-turn focus projection | `dialogue_frame.py` -> `dialogue_focus.py` -> `prompt_service.py` | existing snapshot only; opt-in identity scope; no persistent thread inference |
| Fixed evidence and realization discipline | `response_discipline.py` -> `prompt_service.py` | independent exact flags only; no runtime text, truth classifier or extra provider calls |
| Prompt/message IR | `prompt_envelope.py` | none |
| Reply act/addressee/state | `conversation_state.py` | none |
| Compiler/renderers | `prompt_service.py`, `commands.py` compatibility | none |
| Background fact contracts/query adapters | `background_facts_contracts.py`, `background_facts_adapters.py` | none |
| Automatic fact extraction/coordinator | `background_facts_extractor.py`, `background_facts_service.py`, `background_facts_runtime.py` | bounded process queues plus async text-provider calls |
| Learned group facts | `background_facts_repository.py` | private `groups/<group_id>/background_facts.sqlite3` |
| Background retrieval replay | `background_facts_replay.py` | tracked invented fixture only |
| Group culture | `style_learning/contracts.py`, `service.py`, `repository.py` | per-group SQLite |
| User interaction preferences | `style_learning` user contracts/repository | per-group SQLite |
| Session rhythm | `session_rhythm.py` | bounded process memory only |
| Feedback | `style_learning/feedback_classifier.py`, `style_learning/feedback_tracker.py`, repository | bounded memory + aggregate SQLite |
| Naturalness/output guard | `model_output.py` | aggregate counters only |

Precedence is:

```text
hard invariants
  > current task and verified facts
  > current conversation / explicit request
  > stable identity
  > eligible session/user/group style
  > older summaries
```

Learning changes delivery only. It cannot promote search evidence, weaken
privacy/safety, invent identity facts, or override a current explicit request.

## 6. Administration graph

```text
authenticated admin request
  -> exact Pydantic contract
  -> per-group serialized operation
       -> style mode / feature / user preference controls
       -> precise reset / export / restore / migration retry
       -> persona replace / reset
       -> background fact list / enable / disable / delete / subject delete
       -> background fact index rebuild / private export / backup / reset
       -> side-effect-free synthetic preview
  -> content-safe DTO
  -> admin_view.py DOM text nodes only
```

`/admin/state` exposes fixed counts, booleans, enums and readiness only.
Synthetic preview does not update telemetry or learning state.

## 7. Persistence and external-call boundaries

```text
Tracked repository
  base persona, code, schemas, synthetic fixtures, release thresholds

Private local persistence
  deployment environment, per-group configuration, optional context cache,
  style SQLite, per-group background-fact SQLite, runtime logs/stats

Process memory
  queues, cooldowns, recent context, subject memory, session rhythm,
  pending feedback, one local OCR engine, bounded semantic continuations

External calls
  OneBot inbound/outbound, OpenAI-compatible text/OCR HTTP,
  asynchronous background fact extraction through the configured text route,
  configured search providers and optional public-page fetch
```

No passive output may contain chat, prompt, reply, query, evidence, URL,
credential, endpoint, assignment, private identifier or private filesystem path.

## 8. Rollback paths

- Prompt path: select the legacy `PROMPT_RENDERER`/`REPLY_STRATEGY` and restart
  the same user service.
- Learning: independently disable group, user, session or feedback application.
- Background facts: independently disable learning or prompt
  consumption; retained per-group databases remain inert and need no migration.
- Persona/admin: restore a non-content snapshot or reset the exact scope.
- Search: use the versioned search release drill; there is no runtime engine
  selector that silently resurrects deleted search code.
- Local OCR: set `OCR_LOCAL_ENABLED=false`; semantic dispatch and Phase-3
  preprocessing/cache behavior remain unchanged.
- Transport failure: preserve the existing one-path failure semantics; rollback
  never adds a second model, search or send attempt.
