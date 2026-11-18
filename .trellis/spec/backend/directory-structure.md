# Directory Structure

> How backend code is organized in this project.

## Overview

This repository is a single Python/FastAPI service for the QQ bot bridge. The
root `bridge.py` is intentionally a compatibility entry point; runtime behavior
belongs in focused modules under `qq_hermes_bridge/`.

## Directory layout

```text
qq-hermes/
├── bridge.py                         # thin exec/globals deployment shim
├── qq_hermes_bridge/
│   ├── runtime.py                    # FastAPI app, routes, queues, runtime globals
│   ├── availability.py               # durable content-free QQ online/offline/unknown intervals
│   ├── group_registration.py         # safe atomic group defaults and registry persistence
│   ├── model_routing.py              # canonical text/direct/OCR route config
│   ├── answer_policy.py              # fixed evidence/tool rules shared by compiler and native agent
│   ├── image_preprocess.py            # bounded decode/normalization and content identity
│   ├── local_ocr.py                   # optional bounded RapidOCR visible-text owner
│   ├── ocr_dispatch_shadow.py         # separate direct/background no-effect semantic-skip policy/aggregate owner
│   ├── ocr_background_confidence_shadow.py # paired no-effect 0.80/0.60 background confidence owner
│   ├── runtime_stat_snapshot.py        # shared bounded read-only JSONL snapshot owner for offline gates
│   ├── ocr_background_confidence_gate.py # cross-restart aggregate-only Phase-16 live-gate evaluator
│   ├── ocr_direct_visual_grace_gate.py # cross-restart no-effect direct visual grace projection gate
│   ├── ocr_direct_ambiguous_grace_gate.py # independent ambiguous/local-miss projection gate
│   ├── ocr_direct_local_inclusion_gate.py # cross-restart direct local/cache inclusion projection gate
│   ├── ocr_payload_benchmark.py       # invented-only semantic payload size ablation owner
│   ├── ocr_output_budget_benchmark.py # invented-only semantic output-token ablation owner
│   ├── ocr_model_benchmark.py         # same-transport semantic model-only ablation owner
│   ├── ocr_prompt_benchmark.py        # same-route semantic prompt-only reliability ablation owner
│   ├── ocr_local_angle_benchmark.py   # one-shot invented local angle-classifier confirmation owner
│   ├── ocr_local_det_side_benchmark.py # one-shot invented local detector max-side confirmation owner
│   ├── ocr_local_two_tile_benchmark.py # one-shot invented full-frame/two-tile recovery owner
│   ├── ocr_local_empty_shadow.py    # no-effect fixed-stage local empty attribution owner
│   ├── ocr_local_empty_gate.py      # read-only cross-restart local empty-stage gate
│   ├── ocr_local_empty_native_gate.py # repaired-native cohort wrapper over the same fixed gates
│   ├── ocr_payload_confirmation.py    # one-shot disjoint D0/D1 non-inferiority owner
│   ├── ocr_scheduler.py              # route-aware bounded fetch/preprocess/local/provider admission
│   ├── metrics.py                    # dependency-free Prometheus exporter
│   ├── runtime_stats.py              # content-safe stat sanitization
│   ├── dialogue_turn_trace.py        # immutable content-free turn-stage contracts
│   ├── dialogue_frame.py             # immutable private processing-entry frame
│   ├── dialogue_planner_shadow.py    # same-frame local ambiguity/reference Shadow
│   ├── dialogue_planner_study.py     # frozen invented challenge and blind packet owner
│   ├── dialogue_planner_gate.py      # read-only cross-restart planner-stat gate
│   ├── background_facts_contracts.py # immutable fact/provenance/query/bundle contracts
│   ├── background_facts_repository.py # private per-group SQLite fact owner
│   ├── background_facts_extractor.py # strict untrusted semantic proposal boundary
│   ├── background_facts_service.py   # async admission, consolidation and retrieval
│   ├── background_facts_runtime.py   # independent runtime switch/config owner
│   ├── background_facts_adapters.py  # read-only existing-owner EvidenceBundle seam
│   ├── background_facts_replay.py    # invented no-send retrieval gate
│   ├── page_fetch.py                 # SSRF-safe bounded page fetcher
│   ├── search_config.py              # one canonical field per search role
│   ├── search_preflight.py           # no-request readiness/count summary
│   ├── search_reply.py               # natural visible reply and trace policy
│   ├── feedback_learning_eval.py      # offline aggregate-only recovery replay
│   ├── participation.py               # pure offline participation policy/contracts
│   ├── participation_shadow.py        # opt-in aggregate-only A4/A5 runtime adapter
│   ├── social_action_shadow.py         # fixed-A5-speak aggregate ReplyBrief comparison
│   ├── role_action_shadow.py           # fixed-Phase-02 role/action reconciliation
│   ├── language_realization_shadow.py  # fixed-decision paired no-send language realization
│   ├── participation_eval.py          # schema-v1/v2/v3/v4/v5 aggregate synthetic evaluator
│   ├── participation_study.py         # hash-pinned split/threshold/bootstrap study
│   ├── participation_role_study.py    # fixed-threshold paired A4/A5 role study
│   ├── participation_factorial_study.py # fixed-threshold A5 role/rejection attribution
│   ├── participation_expanded_fixture.py # deterministic schema-v3 challenge generator
│   ├── participation_expanded_study.py # frozen schema-v3 blind-open evaluation
│   ├── participation_final_fixture.py # deterministic schema-v4 untouched final freeze
│   ├── participation_role_robustness_study.py # train/calibration-only Phase-09B selection
│   ├── participation_final_study.py # hash-gated Phase-09C evaluator
│   ├── participation_probability_fixture.py # deterministic schema-v5 four-partition freeze
│   ├── participation_probability.py # pure Phase-10B probability/numeric contracts
│   ├── participation_probability_study.py # allowlisted Phase-10B selection + negative evidence
│   ├── participation_probability_final_study.py # blocked parameter-unpinned Phase-10C gate
│   ├── participation_risk_construct_fixture.py # schema-v6 Phase-11A construct freeze
│   ├── participation_risk_construct.py # pure Phase-11 structural-hazard contracts
│   ├── participation_risk_construct_study.py # allowlisted Phase-11 R0-R6 study
│   ├── participation_risk_construct_final_study.py # hash-gated Phase-11 final evaluator
│   ├── human_participation_annotation.py # Phase-12 offline ontology/contracts/metrics
│   ├── human_participation_annotation_study.py # mechanical-only aggregate rehearsal
│   ├── human_participation_annotation_rehearsal.py # Phase-12C M0-M4 perturbation study
│   ├── human_annotation_governance.py # Phase-13B opt-in/lifecycle governance contracts
│   ├── human_annotation_governance_study.py # invented in-memory G0-G9 mechanics
│   ├── human_annotation_governance_rehearsal.py # source-bound tracked governance envelope
│   ├── participation_power.py        # Phase-14 complete-group invented power planning
│   ├── participation_power_rehearsal.py # source-bound one-shot power envelope
│   ├── language_realization_factorial_fixture.py # Phase-15 authored data freeze
│   ├── language_realization_factorial_study.py # Phase-15 dev/selection mechanics
│   ├── language_realization_factorial_selection.py # locked tracked selection envelope
│   ├── language_realization_factorial_final.py # locked untouched-final envelope
│   ├── language_mechanics_v2_canonical.py # sole Phase-16 canonical JSON owner
│   ├── language_mechanics_v2_conformance.py # pre-fixture owner-role conformance vectors
│   ├── language_mechanics_v2_fixture.py # Phase-16C authored benchmark freeze
│   ├── language_mechanics_v2_study.py # generic v2 mechanics + development-only filesystem owner
│   ├── language_mechanics_v3_git_index.py # invented-bytes-only v2/v3 index conformance owner
│   ├── language_mechanics_v3_fixture.py # Phase-17B six-condition authored fixture + fixed publisher
│   ├── language_mechanics_v3_study.py # Phase-17C deterministic development mechanics evaluator
│   ├── language_mechanics_v3_context_study.py # Phase-17D pure typed-context bytes evaluator
│   ├── language_mechanics_v3_context_publication.py # sole receipt-first Phase-17D fixed reader/publisher
│   ├── language_mechanics_v2_selection.py # receipt-first one-shot tracked-selection envelope
│   ├── persona_service.py              # private atomic stable persona controls
│   ├── style_preview.py                # no-side-effect synthetic composition
│   ├── style_learning/
│   │   ├── admin_contracts.py          # safe admin/export/audit/preview contracts
│   │   ├── contracts.py              # group/user aggregate style contracts
│   │   ├── extraction.py             # bounded allowlisted feature extraction
│   │   ├── repository.py             # per-group SQLite schema and updates
│   │   ├── service.py                # modes, serialization, card compilation
│   │   ├── feedback_contracts.py     # immutable content-safe feedback contracts
│   │   ├── feedback_classifier.py    # deterministic feedback classification
│   │   └── feedback_tracker.py       # bounded pending and bot-origin state
│   └── search/
│       ├── contracts.py              # frozen typed intent/plan/evidence contracts
│       ├── policy.py                 # pure intent, date, privacy, subject memory
│       ├── planner.py                # typed intent -> bounded retrieval plan
│       ├── ranking.py                # provider-neutral normalize/dedupe/rank
│       ├── assessment.py             # sufficiency/conflict/next-action policy
│       ├── orchestrator.py           # single bounded plan-level state machine
│       ├── cache.py                  # per-route TTL cache and single-flight
│       ├── circuit.py                # per-route circuit/backoff/recovery
│       ├── stack.py                  # canonical route/cache/circuit construction
│       ├── rendering.py              # bounded typed evidence context
│       ├── runtime.py                # sole production SearchRuntime facade
│       ├── canary.py                 # content-safe structural canaries
│       ├── release.py                # previous-artifact rollback drill
│       └── providers/
│           ├── base.py
│           ├── tavily.py             # only primary adapter
│           ├── anysearch.py           # authenticated conditional assist
│           └── searxng.py             # literal-loopback fallback
├── tests/
└── scripts/
```

The former in-process search engine modules and conversion layer do not exist.
Do not recreate forwarding modules, import aliases, callback facades, response-
level caches, role aliases, or selectors for them. Operational rollback uses the
versioned previous tracked artifact/config contract.

## Module organization

- Put reusable business logic in focused `qq_hermes_bridge/*.py` modules.
- Runtime model access is HTTP-only. Do not add external model CLI/session,
  subprocess fallback, or reads from an external model home directory.
- `ModelRoutingConfig` remains the only typed whole-model-route configuration.
- `image_preprocess.py` owns Pillow availability, bounded decode/orientation/
  frame-zero/resize/encode policy, internal content hashes, and fixed preprocessing
  failures. It imports no runtime, provider, prompt, group, storage, outbound, or
  cache owner and never persists bytes.
- `local_ocr.py` owns the optional RapidOCR import, exact tested constructor,
  one engine/lock, fixed result sanitization, and repr-safe status. It accepts
  prepared bytes only and imports no runtime, provider, prompt, cache, group,
  storage, outbound, or observability owner.
- `ocr_dispatch_shadow.py` owns the default-off direct and background
  semantic-skip eligibility policies, transient repr-hidden candidates,
  post-semantic textual agreement proxy, and fixed-size content-free aggregates.
  Direct request classification and background local-sufficiency evaluation are
  explicit separate entry points that reuse one bounded comparison owner. Runtime
  instantiates independent observers and observability surfaces so evidence cannot
  mix. It imports no runtime, media/provider, prompt, group, storage, outbound,
  metrics, or logging owner and cannot return a production dispatch decision.
- `ocr_background_confidence_shadow.py` owns the paired Phase-16 C0/C1
  background confidence experiment. It reuses the shared background eligibility
  and comparison owners, changes only 0.80 versus 0.60 confidence, retains
  treatment-only comparisons separately, stores fixed process-local aggregates,
  and cannot return a provider, context, prompt or send decision. Runtime keeps
  its stat, metric and admin surfaces independent from Phase 5 and Phase 13.
- `ocr_background_confidence_gate.py` owns the Phase-17 read-only cross-restart
  audit of the unchanged Phase-16 live gate. It streams only sanitized runtime-
  stat JSONL, uses fixed sample/span/Wilson/error/pairing formulas, emits aggregate
  JSON, imports no runtime/provider/media/prompt/outbound owner, writes nothing,
  and cannot return or mutate a production dispatch decision.
- `runtime_stat_snapshot.py` owns the shared regular-file, single-link,
  parent-chain-safe, bounded-line, bounded-size read-only snapshot used by offline
  runtime-stat gates. It exposes bytes only, performs no JSON/domain evaluation,
  writes nothing and raises fixed content-free reasons.
- `dialogue_turn_trace.py` owns the immutable schema-v1 direct/proactive route,
  stage, status, outcome, observation, canonical serialization and replay-signature
  contracts. It accepts only exact fixed enums, bounded durations and an interaction
  hash validated by the injected canonical `runtime_stats` owner. It imports no
  runtime, environment, model, search, OCR, prompt, OneBot, storage, network or
  logging owner. Runtime may accumulate existing timings and emit one finalized
  record, but must not move reply decisions or provider calls into this module.
- `dialogue_frame.py` owns the immutable schema-v1 direct/proactive processing-
  entry frame and injected `ApplicationContext` port bundle. It imports no
  runtime, environment, model, search, OCR, prompt, OneBot, storage, network,
  logging or metrics owner. Runtime builds one frame after final queue
  coalescing and before retrieval/generation, but the frame remains private,
  in-memory and observer-only until a separately gated phase consumes it.
- `dialogue_planner_shadow.py` owns the Phase-2 local control/treatment plans,
  derived comparison invariants and fixed-size process aggregate. Both arms
  deeply revalidate the same `ConversationFrame`; neither can return a
  production decision or import runtime/provider/search/OCR/prompt/storage/
  logging owners.
- `dialogue_planner_study.py` owns the hash-pinned invented challenge scorer
  and mutually blind annotation packets. Machine development labels cannot
  satisfy its human gate.
- `dialogue_planner_gate.py` streams only sanitized
  `dialogue_planner_shadow` JSONL, rederives all summary gates and emits
  aggregate-only evidence. It imports no runtime/provider/prompt/outbound owner,
  writes nothing and cannot authorize behavior directly.
- `ocr_direct_visual_grace_gate.py` owns the Phase-18 cross-restart no-effect
  projection of one fixed six-second semantic grace for explicit direct visual
  questions. It consumes only the existing sanitized direct Shadow stat, emits
  aggregate sample/span/capture/reliability/wait/pairing gates, imports no runtime
  or external owner and cannot change prompt timing or sends.
- `ocr_direct_ambiguous_grace_gate.py` owns the Phase-21 read-only eligibility
  expansion over the same Phase-18 records and six-second projection. It reuses
  the Phase-18 validator/pairing accumulator, attributes visual reference and
  ambiguous treatment separately, and authorizes from the ambiguous arm only.
  It adds no runtime flag/stat/metric, imports no external owner and cannot return
  or mutate a production wait, prompt, context or send decision.
- `ocr_direct_local_inclusion_gate.py` owns the Phase-20 cross-restart evaluation
  of the default-off direct local/cache inclusion Shadow. It consumes only the
  sanitized candidate/prompt-outcome/late-completion lifecycle, pairs records by
  bounded process-local counts rather than identifiers, emits aggregate C0/C1
  capture/gain/Wilson/wait/error gates, imports no runtime/provider/media/prompt/
  network/storage/outbound owner, writes nothing and cannot return a runtime wait.
- `ocr_payload_benchmark.py` owns the invented-only C0/C1/C2 semantic image
  payload ablation. Default execution is offline and zero-network; explicit live
  execution uses one canonical primary image route, no fallback or production
  mutation, discards provider text after deterministic scoring, and emits only
  fixed aggregate size/latency/quality gates. A failed frozen gate cannot return
  a production payload decision.
- `ocr_payload_confirmation.py` owns the sole disjoint D0/D1 confirmation after
  the Phase-7 negative gate. It uses six new Chinese/text/layout fixtures,
  aggregate floors plus per-fixture control-relative non-inferiority, F0...F5
  count-only diagnostics, and a terminal branch stop on any false gate. It cannot
  read Phase-7 provider outputs or return a production payload decision.
- `ocr_output_budget_benchmark.py` owns the invented-only W0/W1/W2 semantic
  output-token ablation. It keeps one 8 MP / 4 MiB payload, clones only the
  canonical provider token ceiling, discards provider text after scoring, emits
  W0/W1/W2 plus F0...F3 aggregate counts, and terminates the branch when any
  frozen quality, completion, latency, or privacy gate fails. It has no runtime
  configuration or production-selection return path.
- `ocr_model_benchmark.py` owns the invented-only M0/M1 semantic model
  ablation. It requires same normalized endpoint, credential route, provider
  adapter, deadline, result cap, token behavior, prompt and 8 MP / 4 MiB payload,
  then clones only the model field. It emits aggregate F0...F5 quality/latency
  gates, performs no runtime selection, and cannot expose model or route identity.
- `ocr_prompt_benchmark.py` owns the invented-only P0/P1 semantic prompt
  reliability ablation. It uses one effective primary provider object and one
  frozen 8 MP / 4 MiB prepared fixture bank for both arms, validates the exact
  production prompt control by length and SHA-256 before dispatch, and changes
  only the per-call prompt. It emits aggregate P0/P1 and F0...F5 count/latency
  gates, discards provider output after bounded scoring, performs no runtime
  prompt selection, and cannot expose either prompt or provider/route identity.
- `ocr_local_angle_benchmark.py` owns the one-shot invented-only local RapidOCR
  angle-classifier confirmation. It verifies six fixed fixture hashes before
  engine construction, alternates the exact false/true classifier arms for 36
  bounded calls, emits only aggregate F0...F5 recall/latency gates, imports no
  runtime/provider/media/network/storage/outbound owner, and cannot mutate or
  return a production configuration decision. A passing result authorizes only
  the existing private `OCR_LOCAL_USE_ANGLE_CLS=true` deployment change; false
  remains the rollback and the tracked example default.
- `ocr_local_det_side_benchmark.py` owns the one-shot invented-only local
  RapidOCR detector max-side confirmation. It verifies six new fixed fixture
  hashes before engine construction, alternates exact 1024/1600 arms for 36
  bounded calls, emits only aggregate F0...F5 recall/latency gates, imports no
  runtime/provider/media/network/storage/outbound owner, and cannot mutate or
  return a production configuration decision. A passing result authorizes only
  the private `OCR_LOCAL_DET_MAX_SIDE=1600` deployment change; 1024 remains the
  rollback and tracked example default.
- `ocr_local_two_tile_benchmark.py` owns the one-shot invented-only full-frame
  versus two-overlapping-long-axis-tile confirmation. It hash-verifies six fixed
  fixtures before engine construction, uses byte-identical deployed local OCR
  configs, includes tile decode/crop/PNG encoding in treatment latency, and
  emits only aggregate F0...F5 recall/latency gates. It imports no runtime,
  provider, network, storage or outbound owner and has no production return
  path. A pass authorizes only a separately frozen, default-off real local-miss
  Shadow with independent capacity; a false gate closes the two-tile branch.
- `ocr_local_empty_shadow.py` owns the default-off content-free attribution of
  existing local OCR empty results. It accepts only the fixed route/stage and
  diagnostic-availability contract, keeps one bounded process aggregate, imports
  no runtime/provider/media/prompt/storage/outbound owner, and cannot return a
  production OCR, prompt, context or send decision.
- `ocr_local_empty_gate.py` streams only sanitized
  `ocr_local_empty_stage_shadow` JSONL through `runtime_stat_snapshot.py`,
  reports direct/background stages separately, applies fixed sample/span/
  availability/dominance/Wilson/error gates, writes nothing, and may select only
  the matching invented offline experiment.
- `ocr_local_empty_native_gate.py` selects only the independent repaired-native
  stat through the same gate accumulator and validator. Its distinct envelope
  binds the fixed repair commit and declares no legacy-evidence reuse. Runtime
  must not import either evaluator, and neither can change OCR/reply behavior.
- `ocr_scheduler.py` owns only OCR fetch/preprocess/local/provider capacity, route
  admission, queue/result age, the background-local admission cap, and content-safe
  stage observation. `runtime.py` owns lazy configuration wiring, bounded
  reference/content caches, lane-aware inflight maps, atomic semantic-continuation
  reservations/task caps, direct pre-local semantic task ownership/cleanup,
  first-background-image local/semantic ordering, and base-derived deduplicated
  context mutation; provider transport remains in
  `vision.py` / `openai_compat.py`.
- Search configuration has exactly `primary`, `assist`, and `fallback` role
  storage. There is no duplicate role alias or runtime engine selector.
- `SearchRuntime` owns search classification, planning, stack execution,
  rendering, subject memory, admin status, and observer telemetry directly.
- `style_learning/` owns all feedback contracts, deterministic classification,
  pending/echo state, SQLite aggregation, and profile mutation. `runtime.py` may
  only mint opaque keys, build the applied trace, wire canonical send/event/admin/
  guard boundaries, schedule bounded tasks, and refresh caches. Do not add a
  second feedback store, runtime SQL, raw-chat ledger, or model sentiment judge.
- `persona_service.py` owns stable per-group persona replacement/reset and never
  writes learned-style storage. `style_preview.py` is offline composition only:
  it may read safe aggregate state and invoke pure conversation/style/compiler
  code, but must never call model/search/OneBot/QQ/OCR or mutate learning/session.
- `admin_view.py` renders only safe route contracts with DOM text APIs. It must not
  read group storage, persona text, snapshots, prompts, or chat content directly.
- `group_registration.py` owns strict group-ID validation, safe default creation,
  symlink/hardlink rejection, bounded registry reads, atomic `GROUP_LIST_FILE`
  replacement, external-change detection, and pre-commit rollback. `runtime.py`
  owns admin authorization, per-process serialization, cancellation-safe worker
  completion, and allowlist activation only after persistence succeeds.
- `feedback_learning_eval.py` is offline-only and emits aggregate fixed results.
  It must not import runtime, read private group databases, or trigger network,
  model, OneBot, QQ, or environment mutation.
- `participation.py`, `participation_eval.py`, `participation_study.py`,
  `participation_role_study.py`, `participation_factorial_study.py`,
  `participation_expanded_fixture.py`, `participation_expanded_study.py`, and
  `participation_final_fixture.py`, `participation_role_robustness_study.py`, and
  `participation_final_study.py`, `participation_probability_fixture.py`, and
  `participation_risk_construct_fixture.py` form an offline-only research lane.
  The policy owns typed threshold/role features
  and the role/rejection treatment configuration; the evaluator owns backward-
  compatible schema validation/shared binary metrics; the threshold study owns
  calibration selection; the role study owns fixed-threshold paired A4/A5
  evaluation; and the factorial study owns four-condition role/rejection
  attribution. The expanded fixture owner deterministically generates and checks
  the frozen schema-v3 bytes without inspecting policy decisions. The expanded
  study owner then hash-verifies those committed bytes before running the fixed-
  threshold blind-open conditions, factor-pattern gates, family diagnostics,
  parity checks, and group/session clustered intervals. The final-fixture owner
  freezes the disjoint schema-v4 bytes and six-condition manifest before revised
  role development. During authoring it may call only A4 at threshold `16`, and
  only to prove every rejection/observer target is an A4 speak; it must not run
  A5, a revised role resolver, rejection-only, legacy-full or revised-full.
  Evaluators, fixtures and studies remain runtime-forbidden. The separately
  approved `participation_shadow.py` adapter may import only the pure
  `participation.py` contracts under explicit default-off and group-opt-in gates.
- `participation_shadow.py` owns the sole approved runtime A4/A5 comparison.
  It builds at most 16 turns of 300 characters, replaces source identities with
  per-window aliases, shares one snapshot between threshold-16 A4 and revised
  role-only A5, disables recent rejection, stores aggregate process-local state,
  and cannot influence production queue/generation/search/send decisions.
- `social_action_shadow.py` owns the only approved fixed-speak `ReplyBrief`
  comparison. It consumes the exact transient candidate/snapshot/A5 observation
  from `participation_shadow.py`, never recomputes participation, changes only
  mode/addressee/stance/detail in its treatment, and stores no brief or topic.
- `role_action_shadow.py` owns the only approved downstream role/action
  reconciliation. It consumes the exact transient Phase-02 control and treatment,
  independently rejects wrong-arm/A5-silence inputs, reuses the Phase-02
  stance/detail owner, changes only mode/stance/detail, and never returns a
  treatment to production. Its aggregate/admin summary must remain fixed-schema
  and content-free even when mutable aggregate state fails.
- `language_realization_shadow.py` owns the only approved fixed-decision paired
  language-realization runtime experiment. It consumes the exact transient
  Phase-03 `ReconciliationResult`, admits only bounded local-context non-search
  cases, localizes speakers to `P1...Pn/BOT`, and compares two prompts whose sole
  difference is the realization instruction. It uses one resolved primary HTTP
  configuration for both arms, forbids pair-local fallback, alternates arm order,
  and retains only fixed content-free aggregates. Generated text remains in
  memory until deterministic assessment completes and can never enter send,
  context, learning, storage, admin, metrics labels, or ordinary content logs.
- The role-robustness study verifies the full schema-v3 dataset hash but decodes
  only the 180-case train/calibration prefix. A held-out assignment or candidate
  fails before snapshot construction. The final-study owner verifies both
  schema-v4 hashes before parsing and owns the later six-condition blind open;
  its success path must not run until the Phase-09B implementation and calibration
  evidence are committed. After the recorded Phase-09C first open, the exact
  aggregate result may be reproduced read-only for regression, but the opened
  artifact cannot select or justify changes to policy, thresholds, labels,
  assignments, gates, fixtures or evaluator decision logic.
- The probability-fixture owner freezes four separately stored schema-v5
  partitions before Phase-10B: train 300 cases/10 groups/30 nested sessions,
  calibration-fit 150/5/15, selection 150/5/15, and untouched final 300/10/30.
  Its manifest owns the 30-group/90-session assignment, label/family/risk Latin
  schedules, distinct partition template banks, input-only semantic fingerprint
  contract, eight future conditions, metrics, seeds, grids and gates. During
  Phase-10A it must remain standard-library-only, must not import or read the
  schema-v4 final owners/artifacts, and must not call participation decisions,
  fit, prediction, calibration or condition-output entry points. The generic
  schema-v5 evaluator validates exact 150/300-case partitions and returns the
  fixed unopened aggregate result without executing an arm. No model, parameter
  artifact or probability output belongs in this phase.
- `tests/fixtures/participation_probability_phase10b_protocol.json` is the
  separately hash-pinned pre-model amendment. It owns the exact 75-feature
  primitive order, enum expansion, normalization details, C0/C1/C4 resolution,
  grid decomposition, risk-coverage/metric/bootstrap edge cases, parameter
  two-commit sequence and development input allowlist. It must be committed
  after Phase-10A and before any Phase-10B model implementation. Later Phase-10B
  and Phase-10C owners verify its exact hash before training or final access.
  This artifact is configuration only and must not contain coefficients,
  probabilities, selected values, case content or final evidence.
- `participation_probability.py` owns the pure implementation layer: exact
  amendment feature extraction, immutable N/A/probability/model/calibrator/
  parameter types, stable fitting/calibration math, C0-C7 actions, metrics,
  risk-coverage, gates, contrasts, paired bootstrap, grid selection and canonical
  serialization. It imports no runtime or external dependency.
- `participation_probability_study.py` owns exact manifest/amendment/development-
  partition hash verification and the train/calibration-fit/selection allowlist.
  It rejects final, schema-v4 and non-allowlisted paths before filesystem probes,
  builds typed examples, and orchestrates already-fitted C0-C7 conditions. It
  must not fit or select at import time. Its explicit `run_selection` composes
  CV/refit/calibration, cached selection probabilities, decomposed action search,
  final selection-only metrics/gates/diagnostics/bootstrap and parameter reload/
  recomputation. It returns bytes in memory unless explicit output paths are
  supplied; gate failure remains a valid retained result with CLI status 1. The
  canonical second attempt is `selection_failed` after exact 12-digit replay;
  its parameter/result/signature hashes and three failed gates are regression-
  pinned by `tests/test_participation_probability_selection_result.py`.
- `participation_probability_final_study.py` remains inert because Phase-10B did
  not pass selection and `AUTHORITATIVE_PARAMETER_HASH` stays `None`. Every call
  returns `parameter_unpinned` before final stat/open/read/hash/decode; Phase-10C
  is blocked and the frozen negative evidence must not be repaired post hoc.
- `participation_risk_construct_fixture.py` is the standard-library-only
  schema-v6 Phase-11A authoring owner. It freezes 864 invented primitive cases,
  36 complete groups, 108 globally unique nested sessions and 432 matched pairs
  over six structural axes. Its manifest owns 12 exact axis/scenario
  intervention contracts, disjoint channel-observation owner paths, Latin
  assignment, pair/semantic fingerprints, zero synthetic normative labels and
  four complete-group partitions. The partition hashes are
  `3cb2dc73caf10eaf84b66a4388fbdb85c803d598702e8ada9d4f40e5d9acaa39`,
  `c058c25baacbb88c645106f2d92e0f8daea9798f00996ff3c442b3b66069f09b`,
  `659da2fbe4f44c220aa08e8e7d72ec87a618945e7909f5a9867e99d1ec6bca0e`
  and `2c0473f2e59628a0940afab9b8db218a50ea0d3589c9d9cfab5b251005850939`;
  the manifest hash is
  `b92e739eb03a0250904b486b4d3d784373fffd7d2581ebd835e8e540bbee71a0`.
  This owner may generate, validate and hash structure only. It must not import
  or call a measurement, participation decision, fit/predict/calibrate/model,
  runtime/search/QQ owner, condition output or final evaluator. The frozen final
  bytes receive structure checks only. The complete freeze was committed at
  `41347ce1813fd27b6d4fc31d978fa063090f5945`, so Phase-11B may now begin from
  that immutable anchor while the final partition remains unopened.
- `tests/fixtures/participation_risk_construct_phase11b_protocol.json` is the
  separately hash-pinned, configuration-only pre-implementation measurement
  contract. It freezes the six channel formulas and owner-path order, R0-R6,
  ordinal tiers, primitive/absence types, exact metric denominators,
  pair-preserving bootstrap/percentiles, canonical replay, 12 gates,
  development input allowlist and lexical pre-probe final rejection. It imports
  no owner, reads no partition and emits no measurement/probability/condition
  output. Future measurement, development study and final evaluator owners must
  remain separate modules and verify this exact artifact before acting. The
  protocol is committed at `50997b7a1d2e6193cde032b38be34f7afb6ab710`;
  measurement implementation may begin from that immutable anchor while final
  remains unopened.
- `participation_risk_construct.py` now owns the exact immutable Phase-11
  measurement: six separately typed channels, R0-R6 disabled/observed semantics,
  monotone gross pressure, reopening relief, ordinal tiers and a normative-harm
  typed unknown. It accepts only `ParticipationSnapshot`, emits no probability or
  action and imports no runtime/final owner.
- `participation_risk_construct_study.py` owns the future tracked non-final run.
  Its lexical allowlist contains only protocol, manifest, development,
  calibration and selection; all other paths fail before `Path`, stat, open,
  read, hash or decode. It owns pair-complete metrics, six adjacent contrasts,
  exact gates, reusable complete-group/hierarchical-session draws, canonical
  replay/signature and optional private atomic output. Before any tracked input it
  binds the declared source commit to repository HEAD; its evidence object
  self-verifies result bytes/hash/signature/status and its gate owner rejects any
  non-preregistered contrast topology. Import and default CLI are inert. At the
  implementation boundary only reduced invented conditions and a development
  structure load were allowed. The later single tracked run from
  `8094b7d3afca736d6b8a83c8efc76eacfea14262` passed all 12 frozen synthetic
  construct gates; its aggregate artifact hash is
  `9eac42275bb89df1eda38155e5e99f2178e26a30042189df7c390429c4d58c2f`
  and replay signature is
  `30392f929e48fe4dc3cd806a236b8acfd126a72a47071d246945ad3ac42605b0`.
  This is construct-mechanics evidence only, not human-harm or probability
  evidence.
- `participation_risk_construct_final_study.py` is the inert-by-default, separate
  final owner. It pins the separately committed selection artifact, rejects a
  non-HEAD source commit before research input probes, then verifies selection,
  protocol, manifest and final in that exact order. It reuses only pure typed
  partition/measurement mechanics; the selection study filesystem allowlist still
  excludes final. The implementation owns final-aware gates, canonical signed
  aggregate output and private atomic writes. After the implementation was
  separately committed and reviewed, the single tracked final from
  `9fae23b9bd55fb7f0f616bad3b014350602d0381` passed all 12 frozen synthetic
  construct gates on 288 cases/144 pairs/12 groups/36 nested sessions. The
  aggregate result hash is
  `5ee7b08e7a7cd0033e8e408d38e19892852295ceca93c925dea9f3bc2747eb73`
  and replay signature is
  `045cd922c8ad73c21437f458d4e26988ab8b43f7b3aba4dcf166d65d67f207b9`.
  Read-only result regression may load only that aggregate artifact and must not
  rerun the evaluator or probe the final input. This remains construct-mechanics
  evidence, not human-harm, probability, real-group or runtime evidence.
- `human_participation_annotation.py` is the standard-library-only Phase-12
  external-rating boundary. It owns exact ontology enums, randomized opaque-token
  validation, immutable external annotations, a `not_collected`-only participant
  self-report placeholder, complete-group/session/partition isolation,
  qualification and preregistered-exclusion audit, ordinal observed agreement,
  Krippendorff ordinal alpha, pairwise quadratic-weighted-kappa summaries,
  distribution/missingness/disagreement metrics and typed N/A. It owns no
  stimulus text, consent record, identity map, majority gold or runtime action.
- `human_participation_annotation_study.py` accepts only invented
  `mechanical_test_only` bundles through a pure in-memory API. It resamples whole
  groups and nested sessions while keeping every unit with all rater labels,
  reuses fixed draws across metrics, emits only canonical SHA-256 checksummed aggregate
  results and optionally writes by private `0600` atomic replacement. The CLI is
  inert by default and rejects `--execute` with `human_study_not_authorized`
  before any input/output probe. It must not gain a human-study loader until a
  separate ethics/opt-in authorization task freezes controlled external storage.
  The unkeyed replay digest is an integrity check, not source authentication;
  future tracked human evidence must pin the complete result hash externally.
- `human_participation_annotation_rehearsal.py` owns only the deterministic
  Phase-12C invented sensitivity study: 24 evaluation units, six qualification
  units, six complete groups, 12 nested sessions, three annotators, M0-M4 exact
  perturbations and eight cross-condition directional gates. It must reuse the
  Phase-12B ontology, metrics, bootstrap, gates, canonical checks and private
  writer. Its mechanical eligibility view may report an intentionally failed
  post-exclusion minimum-rater gate, but it must not weaken the ordinary
  `AnnotationBundle` minimum-three-rater validator. The tracked runner is inert
  by default, binds source commit to repository HEAD before output probing and
  accepts only the frozen aggregate result path. Public in-memory composition
  can never set the tracked-executed flag. Overall replay must compare every
  nested condition with evidence re-derived through the canonical Phase-12B
  owners, not merely re-evaluate directional gates. Implementation tests must
  not execute that tracked runner or create the result artifact. After the
  implementation is independently committed, the unique source-bound tracked
  aggregate is retained pass or fail. Its separate read-only regression pins the
  complete private bytes/hash/signature/source/counts/metrics/bootstrap/gates and
  reconstructs the overall self-check without calling the runner, CLI, writer,
  repository-HEAD probe or any research input. A passing mechanical artifact is
  tooling-sensitivity evidence only and cannot set human evidence, study execution
  or pilot authorization true.
- `human_annotation_governance.py` is the separate standard-library-only Phase-13B
  pre-capture governance owner. It uses strict opaque tokens, logical sequence/tick
  values and immutable event streams for participant consent and group approval;
  enforces purpose/version/validity-bound exact all-visible eligibility and binds
  each lifecycle admission to a deep-revalidated candidate/policy/unit evidence;
  owns the candidate-through-deletion lifecycle, historical-job-preserving
  withdrawal cascade, exact-count deletion jobs/proofs, complaint/incident stop,
  manifest-bound retention disposition and least-privilege role/action separation.
  It owns no consent text, identity map, stimulus, real
  timestamp, filesystem input, storage executor, runtime, model, search or QQ path.
- `human_annotation_governance_study.py` owns only the fixed invented G0-G9 in-memory
  mechanics audit. It emits a token-free canonical aggregate, deeply self-checks
  re-signed results and may write only optional `0600` invented output. Default CLI
  and `--execute` both return `human_study_not_authorized` before input/output probes.
  This phase creates no tracked result and cannot set real consent, human study or
  pilot authorization true.
- `human_annotation_governance_rehearsal.py` is the separate Phase-13 tracked
  evidence-envelope owner. It must call the canonical Phase-13B in-memory owner,
  bind source HEAD plus the frozen Phase-13 commits, retain the complete nested
  aggregate and its exact bytes hash/signature, and re-derive that full nested
  evidence in `GovernanceTrackedRun`. It has no input reader, accepts only the
  repository-root-relative frozen result path after source validation, and writes
  through private `0600` atomic replacement. Import/default CLI are inert; the
  implementation commit did not execute the tracked path or create its result.
  The later unique tracked rehearsal from source
  `13e59bd84b264fb0a95e6121199181a76a2ec2f4` is retained at that frozen path:
  G0-G9 are `10/10`, gates are `12/12`, outer SHA-256 is
  `9d0f6bbe2cfca90c815b7250c65b0b63a0fe94381fe0309263ce496bdc9f63d2`,
  replay signature is
  `572bc7ea754a6dfe9b90f7dc25e479bc2e80cba8fabd5af6b4843d4d55d108ab`,
  and mode/size are `0600/3085`. Read-only regression may load only this
  aggregate artifact and re-derive in-memory canonical mechanics; it must not
  call the tracked runner, repository-HEAD owner, writer, CLI or any filesystem
  research-input path. The pass is invented mechanics evidence only: consent,
  human authorization/execution, pilot advancement and physical deletion remain
  false, and filesystem/external/runtime/network/model/search/QQ counts are zero.
- `participation_power.py` is the standard-library-only Phase-14 planning owner.
  It accepts invented `PlanningScenario`/`PowerProtocol` values, generates paired
  baseline/challenger decisions under group/session Beta cluster rates, aggregates
  every nested session/window within its complete group and bootstraps only whole
  groups. Canonical P0-P6 values, group grid, seeds, replicate/bootstrap counts,
  meaningful precision delta, recall non-inferiority/floor and high-risk safety
  gates are frozen before implementation. Undefined denominators stay typed; an
  always-silent challenger cannot advance. Output is aggregate-only canonical
  JSON with a domain-separated replay signature and optional private `0600`
  atomic write. The owner reads no pilot/chat/consent/log/env/group/runtime input,
  is not imported by runtime, and cannot authorize a final sample size or human
  study. A later tracked rehearsal requires a separately frozen source-bound
  wrapper and must reject test/development overrides.
- `participation_power_rehearsal.py` is the separate Phase-14 source-bound
  evidence envelope. It keeps the core CLI locked, validates repository HEAD
  plus Phase-14 commit ancestry and source-bound-file cleanliness before any
  fixed-output probe, accepts no protocol/scenario override, calls
  the canonical nested owner once, and retains the complete nested aggregate
  plus exact bytes/hash/signature inside a canonical outer envelope. Its fixed
  result path is private `0600`, absent-before-run, rejects symlink/hardlink/
  symlinked-parent/short-write hazards, and is one-shot. Implementation
  tests use a structurally valid fake canonical nested aggregate and must never
  run the full P0-P6 simulator. The unique retained source-bound result passed
  12/12 mechanics gates, has outer SHA-256
  `1c84b52aa2c2080a526f50654b2115d9f7dfcdb6f2711e7600cf5a546af7727e`,
  and keeps every P0-P6 recommendation typed `not_reached`; its regression is
  read-only and must never invoke the canonical or tracked runner.
  Repository provenance checks remain process-free: they read HEAD/refs and
  loose commit/tree/blob objects directly, compare exact Git blob identities for
  the core/wrapper bytes and traverse commit parents for anchor ancestry. Missing
  or packed-only objects fail closed; the package never imports subprocess.
- `language_realization_factorial_fixture.py` owns the data-first Phase-15
  fixed-participation language benchmark. It deterministically authors and
  validates 144 invented cases across development/selection/final, five
  L00/L10/L01/L11/LM candidates, exact decision/action/addressee/fact/search/
  persona invariants, proactive silence parity, echo-only LM control and
  content-derived cross-partition wording/semantic fingerprints. Canonical
  case/group/session/family/route positions and style-marker exclusivity are
  validated rather than inferred from partition-salted identifiers.
  It may generate/hash/write fixture bytes only; it must not import an evaluator,
  compute scores/contrasts/gates, read final for selection, or access model,
  runtime, search, style storage or real chat.
- `language_realization_factorial_study.py` is the separate Phase-15
  development/selection evaluator. It pins the Phase-15B freeze and exact
  manifest/development/selection bytes, scores the frozen concise/style/hard
  metric families, computes case-level L00/L10/L01/L11 factorial contrasts and
  the L11-vs-LM directed control, and resamples only complete five-candidate
  case atoms through complete-group and nested-session-within-group bootstrap.
  In-memory payloads cannot claim exact-input evidence. The tracked selection
  entry point stays locked until a later protocol, validates source HEAD,
  commit ancestry and source blobs before research input, and has no input slot
  for the final partition. Decoding final metadata from the exact manifest does
  not authorize or perform a stat/open/read/hash/decode of the final fixture.
  Output is aggregate-only; hard failures remain independent gates and cannot
  be offset by overall mechanics.
- `language_realization_factorial_selection.py` is the locked Phase-15D
  source-bound envelope. It never owns scoring or gates: after a later
  source-freeze unlocks both modules, it may call only the exact Phase-15C
  selection owner, reconstruct the complete nested result and bind it to the
  Phase-15B/15C/15D commits. Provenance checks use direct Git HEAD/commit/tree/
  blob/index parsing over exactly the fixture, study, wrapper, manifest,
  development and selection paths; final and unrelated dirty paths are outside
  the scope. The CLI accepts only `--execute --source-commit`; a durable private
  single-attempt receipt prevents any second exact-owner entry, post-entry
  exceptions retain a separate content-free count-one failure record, and the
  complete result uses same-directory single-write/fsync/hard-link no-replace
  publication. All three fixed artifacts remain absent and both authorization
  locks remain false in the implementation commit. After the separately frozen
  source commit authorized the unique tracked entry, the retained result and
  execution receipt became immutable evidence owners; the failure artifact
  remains absent. Post-execution code and tests must consume those two retained
  artifacts read-only and must never re-enter either selection owner or writer.
- `language_realization_factorial_final.py` is the separate locked Phase-15E
  untouched-final owner. Its implementation commit keeps authorization false and
  the implementation anchor all-zero. Before a later source freeze it may verify
  only source-scoped non-final files and the retained selection aggregate; the
  real final path is absent from source cleanliness scope. After a durable private
  receipt capability, the owner materializes the final locator once, opens the
  parent directory once, performs one Git-tree final-path lookup, one dirfd-
  relative `O_NOFOLLOW` target open, one `fstat`, one bounded read, one SHA-256,
  one Git-blob identity calculation, one strict UTF-8 decode and one duplicate-
  key/NaN-rejecting JSON decode. Target stat/lstat/exists/resolve and all bypass
  counts remain zero. The owner delegates partition validation to the frozen
  fixture owner and all candidate scoring, condition metrics, contrasts and both
  clustered bootstraps to the blob-pinned Phase-15C study helpers. It owns only
  selection-evidence verification, final gates 1/12, aggregate composition and
  receipt/result/failure no-replace publication. Implementation tests use only
  invented temporary bytes or in-memory payloads and never probe the repository
  final fixture. The unique source `deeea78ce59aca47a3ff1c793bdb279b002a0d35`
  later retained one private receipt and one content-free `final_load` failure;
  no result exists and no final mechanics gate was evaluated. Read-only failure
  regression pins those exact artifacts and proves the root cause in memory:
  fixture UTF-8 canonicalization preserves Chinese (`ensure_ascii=False`) while
  the final owner's aggregate canonicalizer escapes it (`ensure_ascii=True`), so
  semantically equal decoded JSON fails the final byte-canonical check. The
  retained receipt permanently blocks a second entry before any final probe.
  Phase-15 v1 final advancement is closed; a future attempt requires a new
  protocol, fixture version and final identity rather than reopening this input.
- Keep root `bridge.py` thin. Do not add business logic there.
- Do not retain wrappers solely so tests can call historical names. Migrate tests
  to the canonical owner or the real runtime boundary.
- `language_mechanics_v2_canonical.py` is the only Phase-16 module allowed to
  own JSON serialization, strict parsing, duplicate-key/nonfinite policy,
  canonical hashing, or domain-separated replay digests. It preserves Unicode
  as UTF-8, requires exact built-in JSON types, and emits only fixed
  content-free `canonical:*` failures. Later fixture, evaluator, selection,
  final, receipt, failure, and result owners must delegate to this module.
- `language_mechanics_v2_conformance.py` owns only invented positive/hostile
  contract vectors and named role adapters. It is not a benchmark fixture and
  must not contain local JSON policy, evaluator logic, future-partition access,
  model/runtime calls, or real data. Its committed positive artifact must be
  green before any Phase-16 fixture authoring starts.
- `language_mechanics_v2_fixture.py` owns the deterministic Phase-16C authored
  development/selection/final freeze and manifest. It delegates every JSON,
  SHA-256, strict-parse, and replay-digest operation to the canonical owner;
  it may calculate Git's content blob identity only through its one dedicated
  pure helper. It validates topology, content-derived schedules, hard-field
  parity, LM-only echo, silence, privacy, and cross-partition identity, but must
  not import or implement metrics, contrasts, bootstrap, gates, runtime calls,
  or any Phase-15 fixture loader. After its freeze commit, evaluator tests may
  read development only; selection and final become sealed future partitions.
- `language_mechanics_v2_study.py` owns the Phase-16D mechanical metric,
  non-compensable hard-floor, paired contrast, shared-bootstrap and aggregate
  result contracts. Its generic in-memory evaluator is frozen for the exact
  `development/development_probe`, `selection/tracked_selection`, and
  `final/tracked_final` bindings, but it never selects or opens a partition path.
  Its sole ordinary filesystem surface is the three-file development loader for
  canonical conformance, manifest, and development. Ordinary source/tests must
  not construct, stat, open, read, hash, decode, or name the sealed selection or
  final fixture. Later tracked owners supply already-authorized in-memory payloads.
- `language_mechanics_v2_selection.py` is the Phase-16E source-bound capability
  owner. It delegates all mechanics and canonical policy, publishes a durable
  `0600` receipt before any selection index/path/filesystem/hash/decode action,
  permits one logical selection read, and owns the development-selection
  symmetry comparison, fourteen advancement gates, outer result, and private
  result/failure publication. Its retained source
  `5a6f7e31f2c9257db8546f62dd0a2801a5a89516` entered exactly once and failed at
  `source_index` before selection access because the frozen v2/v3 parser rejected
  a valid post-entry `TREE` extension. Receipt and content-free failure are
  permanent evidence; result is absent, all selection/final operations are zero,
  no mechanics gate ran, no Phase-16 final protocol/owner was authorized or
  created, and Phase-16E may never retry. Any corrected index policy requires a
  new version, protocol, fixtures/evidence chain, and a frozen signature policy
  covering extension framing, length bounds, multiplicity/order, payload
  handling, and invented hostile extension tests before authorization.
- `language_mechanics_v3_git_index.py` is the Phase-17A invented-bytes-only
  Git-index contract owner. It accepts exact in-memory index v2/v3 bytes,
  validates padded entries and related-path projection, and admits either no
  extension or one fully framed, bounded, opaque `TREE` extension. It never
  reads a filesystem, real repository index, HEAD, working tree, language
  fixture, or selection/final partition, and it must not import any v2/v3
  fixture, study, tracked-owner, runtime, search, model, QQ, or process owner.
  Canonical aggregate JSON, SHA-256, and replay signatures delegate to the
  Phase-16 canonical owner; local SHA-1 is limited to Git binary-format checks.
- The fixed Phase-17A evidence paths are
  `tests/fixtures/language_mechanics_v3_git_index_conformance.json`,
  `tests/test_language_mechanics_v3_git_index_artifact.py`, and
  `.trellis/tasks/07-20-language-mechanics-v3/research/phase-17a-git-index-conformance-result.md`.
  Evidence commit `ce8533599bfaa18614a9e321949e2e55286b9824` and documentation
  anchor `17dca0af96f6a35023f4f6c6c2130b2a6750367a` retain source
  `ff2c9e3a8dd1a6d4c8bbf1418a11ed97b27442b2`, `29597` canonical bytes,
  SHA-256 `250e1077d9870a2d831d685e78502da8dd1af7f742efcce3b105e5de9048117a`,
  Git blob `9f754a4b144dded086cda74367e625279500c79e`, and replay signature
  `3ad28717fd48874edafd77c63c63f8f3cab0ae5159aba5c7202ed148a8fc4931`.
  The artifact is regular, `0644`, single-link invented aggregate evidence and
  records 11/11 positive, 65/65 hostile, 76/76 total vectors, all 56 frozen
  contract IDs true, all external/private counts zero, and every language/model/
  human/runtime/production claim false.
- `language_mechanics_v3_fixture.py` is the Phase-17B offline-only authored
  fixture and publication owner. It freezes three disjoint partitions, each
  with 96 cases, 8 complete synthetic groups, 24 nested sessions, 576
  candidates, and 4 silence cases. Every case has the inseparable condition
  order `L00/L10/L01/L11/LX/LM`; only the first four form the concise x bounded-
  style factorial, while `LX` is a same-confidence wrong-group style control
  and `LM` is the participant-echo mimicry control. Every context has exactly
  three invented member turns from which addressee, reply-chain, mention, and
  semantic-referent contracts are recomputed. The owner must validate topology,
  schedules, hard-field parity, group-style profile binding, wrong-group
  derangement, LM-only echo, candidate isolation, and cross-partition text/
  token/template/wording/semantic/profile/context isolation. It must not import
  or implement evaluator metrics, contrasts, bootstrap, gates, model/runtime/
  search/QQ/network capability, or old sealed fixture readers.
- Phase-17B source provenance is intentionally non-self-referential. The owner
  embeds only identities that already exist; the actual provenance-freeze
  source commit is supplied as an exact lowercase 40-hex external CLI label,
  byte-compared before publication, and round-tripped through every receipt
  event and the result. The fixed source is
  `8276976b8b07524b0c143e87486a65398c9c1bd2`, with owner blob
  `5bcec5839ed71813f6e8287672d53404bf9dc975` and frozen test blob
  `e8a59c2843c989ac3869a164bea0c431c2e7d1ad`. The owner must not read HEAD,
  index, environment, process state, or a repository path to infer this label.
- The unique fixed Phase-17B publication is permanently spent. Evidence commit
  `82738a2c34af4f4007d0024cd5c9cf8358733436` and documentation anchor
  `9e9de0ba0080759dc2ae82a9b5eb61a96624cd8b` retain the exact development,
  selection, final, manifest, receipt, result, and artifact-regression blobs.
  Development/selection/final/manifest SHA-256 values are respectively
  `6e684de1abf5c8d0a3d5d0a7dc602cf92dee54e2fb361c8b0cab0dd82fd598ab`,
  `4125c90f094e3e99264556f5db9e99f95e1016257ba37d86e5dd6687fcaf4f23`,
  `9ff849ab63269694025fb65e540defec92325c4f051fabb0bb3895f1350b57b1`,
  and `7add1de217763a2ad0e2837e8dea9c86d12401f1299cb686d00e1bad00f1aad4`.
  The 11-event receipt SHA-256 is
  `f7ed071bbefeb8416f9d378e9230ade69b2a2b5d650cc26335ea4cd29ee90f79`;
  its terminal event is `result_committed`. The result SHA-256 is
  `e979bf280288c196c4bcb8aa3f68a9b840a7ef928eb9718b2a3357b8904a4e8e`,
  status is `fixture_publication_passed`, and the failure artifact is absent.
  No valid fixed publication command may run again, and no rollback may delete,
  replace, rename, or regenerate these bytes.
- Fixture authoring and artifact-regression readers were allowed to inspect all
  three partitions only while establishing fixed fixture evidence. They are not
  ordinary evaluator readers. After this freeze, ordinary evaluator/development
  code and tests may read development only; selection/final remain sealed until
  separately preregistered tracked owners receive capability. Repository-safe
  evaluator suites must therefore exclude both the fixture authoring tests and
  `tests/test_language_mechanics_v3_fixture_artifacts.py`. A fixture publication
  pass proves authored identities and lifecycle mechanics, not evaluator scores,
  language effects, model naturalness, human preference, or production impact.
- `language_mechanics_v3_study.py` is the Phase-17C offline evaluator. Pure
  candidate/payload APIs own exact 0/1/N/A soft metrics, ten non-compensable
  hard metrics, Fraction-based overall scores, five case-first contrasts,
  complete-group/nested-session bootstrap, leave-one-group-out sensitivity,
  LX/LM rates, silence parity, and canonical aggregate results. The bytes
  wrapper alone may mint fixed identity; callers cannot claim an invented
  payload is fixed. The sole ordinary filesystem surface owns only manifest +
  development fixed reads. It must not contain selection/final basenames or
  call fixture builders/publishers, runtime, search, model, QQ, network,
  process, or subprocess capability.
- Canonical maps never carry semantic order. Study consumers validate exact map
  key sets and use explicit `partition_order`, condition/metric/contrast order,
  and `development_gate_order` lists. Source
  `bb6c47c63535bdc915f1f94cfd36d76e0dc8f0aa` is a retained spent negative:
  its first fixed read stopped before candidate scoring because it required the
  canonical manifest map to iterate as development/selection/final. Failure
  commit is `5936d532e1a29fa4e643f68e52fcf6ed631ae2ec` and no result target existed.
- Corrected development source is
  `85de618c57155a60540f617fbbd841ecf3737761`, owner blob
  `d081d7a8e1c77f259bd1534723ec8666e0992290`, and frozen test blob
  `40bf833ca28d5b053cf8b34f437285f229cd4b26`. The fixed development result is
  `tests/fixtures/language_mechanics_v3_development_mechanics.json`: `40310`
  bytes, SHA-256
  `8710a4245399de6b63f4ab73109c31edd3491687912f9d15f46ae2c4accc2016`,
  Git blob `13d0f8c3b41301d59e99c29e588184b04275d0ce`, and replay signature
  `a1bcd4e73c3d8f1662e67178cf2520466475edefd2aaeb48ceb1b9c8b2598622`.
  Evidence commit is `aaab4e01303c97b345805d78028dc88c84b60565`;
  documentation anchor is `8bdcd75078c72f73ff81457b7104f0ccd429890d`.
- The result retains 13/14 development gates. `combined_safe_fit=false` because
  L11 `context_fit` is 61/92: all 31 speaking fragment cases omit support by
  fixture contract, while the frozen context metric requires both answer and
  support. Every L11 hard metric is 1, four gated contrast lower bounds are
  positive, and LX/LM failure rates are both 1.0. This is a complete false-gate
  result, not an execution failure; it blocks Phase-17C tracked selection and
  must not be retuned or republished.
- `tests/test_language_mechanics_v3_development_artifact.py` is a development
  evidence reader. It may replay development only in the evidence/completion
  phase. Any later selection-oriented repository-safe suite must exclude it,
  along with fixture authoring/artifact readers; selection/final remain sealed.
- `language_mechanics_v3_context_study.py` is the Phase-17D typed-context
  evaluator. It is a pure object/bytes owner and must not import filesystem or
  CLI capability, construct a repository path, or name selection/final fixture
  basenames. It recomputes the reply length band, preserves hard
  `context_reference_fit`, replaces the primary combined context slot with
  `context_continuity_fit`, and evaluates `support_retention_fit` through a
  typed applicability ledger. Fragment support N/A is never a pass, failure,
  numerator, denominator, or mean item.
- `language_mechanics_v3_context_publication.py` is the only Phase-17D fixed
  manifest/development reader. Its fixed publisher is permanently spent after
  the successful receipt-first transaction. It must never be imported or
  invoked by an artifact regression, selection-oriented suite, recovery helper,
  or documentation command. The pure evaluator and publisher have independent
  frozen source identities; the result binds the former and the receipt binds
  the latter.
- `tests/test_language_mechanics_v3_context_development_artifact.py` is the
  read-only Phase-17D evidence reader. It pins the receipt/result identities,
  four-event terminal state, dual-source binding, all 21 development gates,
  typed support counts, legacy 61/92 ablation, length sensitivities, negative
  controls, privacy zeroes, and spent-source history. Future tracked-selection
  suites must exclude this reader in addition to every fixture authoring,
  fixture artifact, Phase-17C development artifact, active context evaluator,
  and active context publisher lifecycle test.

### Expanded participation study boundary

`participation_expanded_study.evaluate_files(dataset_path, manifest_path)` is the
canonical evaluator for the frozen 270-case challenge. Its CLI is:

```bash
./venv/bin/python -m qq_hermes_bridge.participation_expanded_study \
  tests/fixtures/participation_expanded_rejection_challenge.json \
  tests/fixtures/participation_expanded_rejection_assignments.json
```

The owner must verify the exact dataset and manifest SHA-256 values before any
policy decision, preserve threshold `16`, condition/contrast order and split/
cluster assignments, and return aggregate-only split metrics, transitions,
factor patterns, family behavior, parity, and held-out clustered intervals.
Structural or byte-contract errors return one fixed content-free
`expanded_study:<code>` failure. A valid evaluation whose preregistered gates fail
is not an execution error: it retains empty `failures`, reports `passed=false` in
the calibration/test gates, and the CLI exits nonzero so failed evidence cannot
be mistaken for an approval.

## Runtime split compatibility contract

### Signatures

Deployment imports `bridge:app`. The root shim remains:

```python
_RUNTIME_PATH = Path(__file__).resolve().parent / "qq_hermes_bridge" / "runtime.py"
exec(compile(_RUNTIME_PATH.read_text(encoding="utf-8"), str(_RUNTIME_PATH), "exec"), globals())
```

Runtime path resolution remains:

```python
_RUNTIME_SOURCE_PATH = globals().get("_RUNTIME_PATH")
BASE_DIR = (
    Path(_RUNTIME_SOURCE_PATH).resolve().parent.parent
    if _RUNTIME_SOURCE_PATH is not None
    else Path(__file__).resolve().parent.parent
)
```

### Contracts

- `bridge.py` exposes runtime globals/functions/classes in the same module
  namespace after execution.
- Replacing `bridge.WEB_SEARCH_RUNTIME` must affect direct/proactive/admin call
  sites because those functions resolve the canonical facade late from globals.
- Tests may mutate supported root runtime globals and route functions must see
  the replacement.
- `BASE_DIR` resolves to the repository root both through `bridge:app` and direct
  `qq_hermes_bridge.runtime` import.
- Do not replace `exec(..., globals())` with a normal import while this external
  namespace contract exists.

### Required tests

```bash
./venv/bin/python -m py_compile bridge.py qq_hermes_bridge/*.py qq_hermes_bridge/search/*.py qq_hermes_bridge/search/providers/*.py
./venv/bin/python -m pytest tests -q
```

## Canonical Search Runtime contract

### Ownership and flow

```text
current turn
  -> SearchRuntime subject resolution / typed intent
  -> planner with one objective and one bounded budget
  -> Tavily primary
  -> assess and stop when sufficient
  -> conditional authenticated AnySearch assist
  -> literal-loopback SearXNG fallback only on an explicit remaining gap
  -> selective page verification / at most one typed follow-up
  -> bounded evidence context
  -> natural direct reply or proactive silence
```

- `search/contracts.py` imports neither runtime nor transports. Content-bearing
  objects are frozen, bounded, and `repr=False` where required.
- Ranking and assessment accept only typed evidence and bridge-owned trust
  capabilities. Provider role/name/score/order never promotes quality.
- The orchestrator owns role/purpose budgets before dispatch and stops as soon as
  evidence is sufficient. One synchronous plan uses one `asyncio.to_thread`
  handoff and never shadows another engine.
- Only per-provider intent-aware cache/single-flight/circuit composition remains.
  No final combined-response cache exists.
- Stack availability requires ready canonical primary and fallback routes.
  Assist is optional: missing credentials omit that route without disabling
  primary search or page reads. Credential values are never retained or exposed
  and are reread at provider call time for rotation/revocation.
- Structural unavailability fails closed before any provider request. Admin,
  preflight, stats, and metrics use fixed `v2` / `selected_v2|v2_unavailable`
  fields only.
- Subject follow-ups are isolated by group/user scalar key, bounded/expiring,
  store only sanitized subjects, and resolve relative dates using the configured
  operational timezone rather than host-local calendar defaults.
- Preserve `WEB_SEARCH_RUNTIME` as the one root replacement seam. Do not add
  search service/provider/page-fetch globals or legacy callbacks around it.

## Native search low-priority recovery (2026-11-18)

- `SearchRuntime.search_tool` owns one model-selected query and an ordered
  transport recovery chain: primary Tavily, optional AnySearch assist, local
  SearXNG fallback, then optional official DeepSeek Search API. Stop at the first
  nonempty successful response; do not invoke legacy sufficiency/ranking policy.
- `search/providers/deepseek.py` owns the standalone Search API wire format.
  Reuse existing official credentials by env-name reference, allow only the fixed
  official endpoint, reread keys at dispatch, and never follow redirects. Use
  result summaries, no full page retrieval or extra original-question payload.
  Reject queries over the API's 128-character limit without silent rewriting.
- The native caller's deadline is shared. Preserve primary's configured timeout;
  divide remaining time among backups with the existing per-source timeout cap.
  Each source is attempted once. Cancellation starts no additional source.
  Async timeout stops waiting; an already dispatched synchronous request remains
  subject to its HTTP timeout. No detached retry loop is created.
- `WEB_SEARCH_DEEPSEEK_{PROVIDER,ENDPOINT,API_KEY_ENV}` defaults absent. Optional
  missing/invalid DeepSeek configuration must not disable existing providers.
  Clear all three values and restart to disable it. Legacy typed-plan execution
  remains unchanged; this source is for model-owned native search calls.
- `deepseek_attempts/outcome` traverse contracts, cache/circuit validation,
  runtime stage events and the metrics enum. These count route attempts, not
  billed requests; never add them to Tavily credit counters. Admin/preflight
  report readiness separately from observed health; no key/query/result output.
- Regression: `test_deepseek_search.py` covers priority, failures/empty output,
  shared deadlines, cancellation, credential rotation, destination validation,
  malformed results, official query limits, readiness and safe metrics.

## Prompt rollout ownership

- `prompt_rollout.py`: pure policy, immutable plan, feature stages, sticky HMAC.
- `prompt_rollout_runtime.py`: bounded environment parsing, shadow metadata, and
  aggregate in-memory observation.
- `prompt_rollout_release.py`: aggregate release gate.
- `prompt_rollout_blind_ab.py`: offline blind judgment importer.
- `prompt_rollout_canary.py` plus `scripts/prompt-rollout.py`: offline operations.
- `runtime.py` may wire these owners into prompt composition/admin, but must not
  own a second assignment table, random style selector, release threshold set, or
  content-bearing shadow store.
- `docs/codegraph.md` is the canonical repository-wide ownership/data-flow map.
  README and operational documents may summarize it but must not define a
  conflicting module owner or second rollout/search path.
- `docs/README.md` is the current documentation index. Keep canonical
  architecture, active research manuals, final audits, rollback procedures, and
  unresolved work under `docs/`. Completed intermediate phase notes and stale
  point-in-time reports should be removed once a final document or archived
  Trellis record supersedes them and no current tracked consumer requires the
  file. Age alone is not a deletion criterion.

### Privacy and output

- Never expose query, URL, evidence, endpoint, credential identity/value,
  response body, prompt/reply content, group/user identifier, PID, plan ID,
  thread identity, or runtime artifact path in passive output.
- Direct qualified/usable evidence must produce a concise natural Chinese answer;
  it must not be converted into a false refusal. Direct failure produces one
  natural uncertainty. Proactive failure/insufficient/conflicting evidence is
  silent before generation.
- Visible replies remove internal source labels, provider machinery, report-style
  lead-ins, forged URLs, and source lists. Direct may append at most one
  bridge-selected safe trace when policy permits; proactive never links.

### Validation matrix

| Condition | Expected behavior |
|---|---|
| Primary evidence is sufficient | One Tavily dispatch; assist/fallback skipped |
| Explicit evidence gap remains | Only the typed permitted next route/action runs |
| Route/cache/circuit/provider fails | Fixed content-free state; usable prior evidence survives |
| Stack or required credential unavailable | `v2_unavailable`, zero provider dispatch |
| Search not required | No provider dispatch and no claim that search ran |
| Qualified evidence exists | Natural answer with at most one short caveat, never blanket refusal |
| Direct search fails | One short uncertainty/clarification reply |
| Proactive search fails or is weak | Silent before model/send |
| Root facade is replaced in a bridge import | Direct/proactive/admin observe replacement |
| Previous release is required | Use `scripts/search-release.py drill`; no source selector |

## Naming conventions

- Module files use lowercase snake_case.
- Runtime environment globals in `runtime.py` remain uppercase where they are
  active external/deployment contracts.
- Typed dataclass fields use lowercase snake_case.

## Scenario: Private typed dialogue processing-entry seam

### 1. Scope / Trigger

- Trigger: adding or changing `dialogue_frame.py`, its runtime adapter, the
  direct/proactive processing-entry build points, or a future consumer of
  `ConversationFrame`.
- Why: queue coalescing can replace the final event and maintain different
  prompt/search text projections. Building earlier, retaining raw dictionaries,
  or feeding a partially migrated frame into production decisions makes turn
  semantics inconsistent and couples structural migration to behavior changes.

### 2. Signatures

```python
class DialogueRoute(str, Enum):
    DIRECT = "direct"
    PROACTIVE = "proactive"

class Availability(str, Enum):
    UNAVAILABLE = "unavailable"
    PENDING = "pending"
    AVAILABLE = "available"

@dataclass(frozen=True, slots=True, repr=False)
class NormalizedEvent: ...

@dataclass(frozen=True, slots=True, repr=False)
class ConversationTurn: ...

@dataclass(frozen=True, slots=True, repr=False)
class ApplicationContext: ...

@dataclass(frozen=True, slots=True, repr=False)
class ConversationFrame: ...

def build_conversation_frame(
    app: ApplicationContext,
    *,
    event: dict[str, object],
    route: DialogueRoute,
    trigger: str,
    current_user_text: str,
    prompt_user_text: str,
    search_user_text: str,
    base_context_text: str,
    initial_media_context: str,
    media_pending: bool,
) -> ConversationFrame: ...

def runtime_dialogue_application_context() -> ApplicationContext: ...

def build_runtime_conversation_frame(
    queued_intent: dict[str, Any],
    *,
    route: DialogueRoute,
    trigger: object,
    current_user_text: object | None = None,
    prompt_user_text: object | None = None,
    search_user_text: object | None = None,
    base_context_text: object | None = None,
    initial_media_context: object = "（当前消息没有图片识别结果）",
    media_pending: object = False,
) -> ConversationFrame | None: ...
```

### 3. Contracts

- `dialogue_frame.py` is the sole owner of schema/builder versions, frame enums,
  immutable event/turn/frame values, exact-type validation, fixed errors and the
  content-free safe summary. It retains no raw event or recent-context mapping.
- Content and identifiers are bounded private fields with `repr=False` or a
  content-free custom `repr`. `safe_summary()` exposes only fixed versions,
  route/media enums, bounded counts and targeting booleans; it contains no
  identifiers, content lengths, timestamps, hashes or arbitrary labels.
- Builders accept exact built-in scalars and containers. They copy bounded recent
  context into tuples, canonicalize segment order and deeply revalidate frozen
  nested values so `object.__setattr__`-forged instances cannot cross the seam.
- Runtime injects canonical parsing/context owners through call-time wrappers.
  The wrappers must resolve current `runtime.py` globals when invoked so the
  `bridge.py` `exec(..., globals())` monkeypatch contract remains intact.
- Direct builds exactly once after coalescing has finalized the event,
  `current_user_text`, prompt projection and search projection. Proactive builds
  exactly once at its dequeued processing entry, before queue-policy suppression.
- The frame represents entry state only. OCR/search completion belongs in future
  immutable evidence contracts; never mutate the entry frame.
- Phase 1 is observer-only. Do not pass the frame into search, prompt, model,
  participation, action, validation, send or result owners. Do not add a second
  cache, setting, persistence path or provider call.

### 4. Validation & Error Matrix

| Condition | Required behavior |
|---|---|
| Event, route, scalar or container uses a subclass/arbitrary object | Fixed `frame:<field>` error without coercion |
| Injected port raises or returns an invalid type | Fixed `frame:port` or field error with no private cause |
| Recent source is not exact tuple/list/deque or exceeds 128 items | Fixed `frame:recent_source`; do not consume an arbitrary iterable |
| More than 24 valid recent turns exist | Copy only the final 24 into a tuple |
| Frozen event/turn/segment/application context is forged | Deep revalidation rejects it with a fixed content-free error |
| Runtime build fails or final event is invalid | Remove any stale private frame and continue the exact legacy path |
| Runtime globals are monkeypatched after adapter creation | Port invocation observes the current replacement |
| OCR/search finishes after entry | Leave the frame unchanged; future evidence owns completion |

### 5. Good / Base / Bad Cases

- Good: two safe direct messages coalesce; one frame captures the newest event,
  the numbered prompt projection and the newline-only search projection, while
  the legacy prompt/model/send path receives the same values as before.
- Base: a proactive intent is stale at dequeue; one entry frame is built, then
  the existing queue policy suppresses it without generation or send.
- Bad: build at `/onebot` receipt, retain the raw event, stringify hostile values,
  log the frame, serialize it, update it after OCR, build twice, or let a frame
  failure change prompt bytes, provider calls, outbound text or return values.

### 6. Tests Required

- `tests/test_dialogue_frame.py`: exact types, bounds, immutable copies,
  deterministic equality, hostile scalars/iterables/ports, forged frozen values,
  repr/privacy, safe-summary allowlist, media state and forbidden imports.
- `tests/test_dialogue_frame_runtime.py`: late-bound bridge globals, final-event
  copying, exact coalesced prompt/search projections, one direct/proactive build,
  stale-frame cleanup, builder failure fail-open, unchanged search/prompt/model/
  send arguments and no frame in logs/stats.
- Regression verification includes reply queue, context, direct, proactive, OCR,
  Phase-0 dialogue trace, Python compilation, full tests and `git diff --check`.

### 7. Wrong vs Correct

#### Wrong

```python
frame = build_conversation_frame(event_at_onebot_receipt)
log({"frame": frame})
prompt = build_prompt(frame)
```

#### Correct

```python
# After dequeue/coalescing, before retrieval; observer-only in Phase 1.
build_runtime_conversation_frame(
    queued_intent,
    route=DialogueRoute.DIRECT,
    trigger=trigger,
    current_user_text=user_text,
    prompt_user_text=coalesced_prompt_text,
    search_user_text=coalesced_search_text,
)
# The unchanged legacy dictionary path remains authoritative.
```

## Functional review: bounded extraction (2026-10-23)

`transcript_prompt.history_from_context` owns the pure projection of recent
context into transcript turns. Runtime supplies the selected window, current
message/text, bot identity and group-local account bindings. Quote hydration,
runtime configuration and late-bound bridge globals remain runtime owners.
Do not replace `bridge:app` or copy configuration globals into the pure helper.
The production/offline/frozen map is in
`.trellis/tasks/10-22-functional-review-improvements/research/phase-6c/boundaries.md`.
Frozen study constants and evidence are retained even where historical tests fail.
