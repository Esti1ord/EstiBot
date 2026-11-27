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
        +-- offline participation ----> participation.py / participation_eval.py / participation_*_study.py
        +-- media/OCR --------------> media.py / media_fetch.py / vision.py / image_preprocess.py / local_ocr.py / ocr_dispatch_shadow.py / ocr_background_confidence_shadow.py / ocr_local_empty_shadow.py / ocr_scheduler.py
        +-- offline OCR research ----> ocr_payload_*.py / ocr_output_budget_benchmark.py / ocr_model_benchmark.py / ocr_prompt_benchmark.py / ocr_local_angle_benchmark.py / ocr_local_det_side_benchmark.py / ocr_local_two_tile_benchmark.py / runtime_stat_snapshot.py / ocr_background_confidence_gate.py / ocr_direct_visual_grace_gate.py / ocr_direct_ambiguous_grace_gate.py / ocr_direct_local_inclusion_gate.py / ocr_local_empty_gate.py
        +-- search -------------------> search/runtime.py
        +-- prompt rollout -----------> prompt_rollout*.py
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
              it has no runtime return path and rollout reuses existing config
              optional empty-stage Shadow observes the same filter call only;
              no second OCR call and no result/routing return path
         -> unchanged route-aware semantic provider admission exactly once
              direct may use local text; later semantic result may enrich context
         -> optional default-off direct semantic-skip policy Shadow
              transient request/local signal + later semantic comparison
              fixed direct aggregates only; cannot control provider/prompt/context/send
         -> first background image may run progressive local OCR
              optional independent background redundancy Shadow
              optional paired 0.80/0.60 confidence-expansion Shadow
              fixed separate aggregates only; semantic task/result stays control
              persistent sanitized stats -> offline cross-restart gate evaluator
              aggregate sample/span/Wilson/error/pairing evidence only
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
  -> prompt_rollout.resolve
       current Stage 0: pinned legacy live control
                        + social_v2 metadata-only shadow
  -> group/user/session snapshot reads at most once
  -> live prompt compile
  -> optional local shadow compile; candidate text discarded
  -> one text-model generation budget
  -> deterministic naturalness guard
       accept, or at most one targeted direct repair
  -> search-backed visible cleanup / one safe trace at most
  -> per-group rate-limited OneBot send
  -> success-only feedback registration and context update
```

Shadow never invokes search, OCR, model generation, output judgment, feedback,
context mutation, cache mutation, or send. A shadow compiler failure cannot
change the live control prompt or outbound result.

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
  -> resolve live rollout plan
       reply_brief treatment -> conversation_state proactive decision
                                no insertion point -> silence before model
       legacy control/rollback -> frozen legacy speech decision
  -> same rollout resolver and prompt/style/session owners as direct
  -> one live prompt + optional metadata-only shadow compile
  -> one model generation
  -> naturalness / repetition / silence suppression
  -> one OneBot send at most
  -> success-only context and feedback update
```

Proactive uses group-scope rollout assignment even if a later direct experiment
uses user scope. Search capability never makes proactive speech more aggressive.

## 3.1 Offline participation research graph

```text
tracked synthetic candidate window
  -> participation.candidate_eligibility
  -> participation.build_snapshot
       A0 current-message signals
       A1 bounded recent-turn signals
       A2 turn-taking structure
       A3 addressing and continuity
       A4 agent occupancy and timing
       A5 current social role + recent bot rejection
  -> participation.decide
       B0 always silent
       B1 always speak
       B2 frozen current heuristic adapter
       A0-A4 cumulative risk-sensitive ablations
  -> participation_eval.py
       schema-v1/v2/v3 aggregate classification/action metrics
       schema-v4/v5 structural validation with fixed unopened results
       fixed failure taxonomy and latency bucket
  -> hash-pinned participation study manifest
       complete train/calibration/test group + nested-session assignment
       no group/session leakage
  -> participation_study.py
       calibration-only A4 threshold selection
       held-out test metrics and risk-coverage
       deterministic group/session cluster-bootstrap intervals
  -> schema-v2 independent synthetic role challenge
       frozen threshold 16, development/test group isolation
  -> participation_role_study.py
       paired A4/A5 metrics and clustered delta intervals
  -> participation_factorial_study.py
       A4 control + role-only + rejection-only + full A5
       five conditional contrasts and clustered attribution intervals
  -> participation_expanded_fixture.py
       deterministic 270-case schema-v3 dataset + pinned manifest
       structure-only freeze before any policy evaluation
  -> participation_expanded_study.py
       exact dataset/manifest hash verification before decisions
       fixed threshold 16 + four conditions + five contrasts
       split metrics + factor patterns + family diagnostics
       held-out group/session clustered attribution intervals
  -> participation_final_fixture.py
       deterministic 180-case schema-v4 untouched final fixture
       ten groups + thirty nested sessions + balanced labels/families
       A4-only threshold-16 eligibility check for rejection/observer targets
       frozen six-condition/four-contrast manifest; no final blind open yet
  -> participation_role_robustness_study.py
       exact schema-v3 hash + train/calibration byte-prefix decode only
       six legacy/revised/rejection conditions + calibration advancement gate
       held-out assignment/candidate fails before snapshot or decision
  -> participation_final_study.py
       exact schema-v4 dataset/manifest hash before parsing or decision
       six conditions + four contrasts + family/factor/parity gates
       paired group/session intervals; Phase-09C result now read-only
  -> participation_probability_fixture.py
       deterministic 900-case schema-v5 four-partition freeze
       train 300 + calibration-fit 150 + selection 150 + final 300
       30 disjoint groups + 90 globally unique nested sessions
       distinct template banks and input-only semantic fingerprints
       structure/hash authoring only; no decide/fit/predict/calibrate output
  -> participation_probability_phase10b_protocol.json
       exact 75-feature primitive order + fold-train-only normalization
       C0/C1/C4 resolution + 82,944 C7 and 9-pair C4 grid decomposition
       risk-coverage/bootstrap/tie rules + two-commit parameter protocol
       exact development allowlist; no model execution or final access
  -> participation_probability.py
       exact 75-feature extractor + immutable probability/model contracts
       stable logistic/softmax fitting + calibration + metrics/actions/bootstrap
       canonical extended parameter serialization and reload/recompute helpers
  -> participation_probability_study.py
       verify manifest/amendment/development partition hashes before decoding
       allowlisted train/calibration-fit/selection only; C0-C7 orchestration
       no import-time fitting/selection; two tracked attempts retained
       explicit run_selection(source_commit, output_paths?) only
       cached probabilities -> 82,944 C7 actions -> 9 C4 floors
       final metrics/contrasts/gates/diagnostics/bootstrap after selection
       12-digit canonical pipeline before selection + exact reload/recompute
       canonical status selection_failed; three preregistered gates failed
  -> participation_probability_final_study.py
       AUTHORITATIVE_PARAMETER_HASH remains unpinned
       Phase-10C blocked; parameter_unpinned before any final filesystem probe
  -> participation_risk_construct_fixture.py
       deterministic schema-v6 Phase-11A four-partition freeze
       864 cases + 36 groups + 108 nested sessions + 432 matched pairs
       six structural axes + 12 exact axis/scenario intervention contracts
       disjoint observation owners + zero synthetic normative labels
       structure/hash authoring only; no measurement/condition/final evaluator
       freeze commit 41347ce1813fd27b6d4fc31d978fa063090f5945
       at the Phase-11A freeze boundary, Phase-11B could begin; final was unopened
  -> participation_risk_construct_phase11b_protocol.json
       configuration-only pre-implementation measurement freeze
       exact six-channel formulas/order + R0-R6 + ordinal tiers
       aggregate metrics + paired group/nested-session bootstrap + 12 gates
       development/calibration/selection future allowlist
       lexical final rejection before every filesystem probe
       no owner import, partition read, measurement/probability output or runtime
       freeze commit 50997b7a1d2e6193cde032b38be34f7afb6ab710
  -> participation_risk_construct.py
       immutable six-channel evidence + ordinal structural hazard only
       R0-R6 typed disabled/observed outputs; normative harm stays unknown
       no probability, action, model, runtime or final input
  -> participation_risk_construct_study.py
       exact five-path lexical allowlist before every filesystem probe
       source_commit must equal repository HEAD before tracked input access
       pair-complete metrics + six contrasts + reusable group/session draws
       exact contrast topology + self-verifying canonical result evidence
       explicit tracked runner and optional 0600 output
       one tracked selection passed all 12 synthetic construct gates
  -> participation_risk_construct_selection_result.json
       source 8094b7d3afca736d6b8a83c8efc76eacfea14262
       result 9eac42275bb89df1eda38155e5e99f2178e26a30042189df7c390429c4d58c2f
       replay 30392f929e48fe4dc3cd806a236b8acfd126a72a47071d246945ad3ac42605b0
       R0-R6 0,1/6,...,1; all 12 gates true; final_accessed=false
  -> participation_risk_construct_final_study.py
       committed selection hash + source-HEAD pre-probe gate
       selection -> protocol -> manifest -> final exact loader order
       final-aware 12 gates + canonical signed aggregate + 0600 output
       one tracked synthetic final passed from source 9fae23b9bd55fb7f0f616bad3b014350602d0381
  -> participation_risk_construct_final_result.json
       288 cases + 144 pairs + 12 groups + 36 nested sessions
       all 12 final gates true; R6 direction/coverage/invariant all 1
       result 5ee7b08e7a7cd0033e8e408d38e19892852295ceca93c925dea9f3bc2747eb73
       replay 045cd922c8ad73c21437f458d4e26988ab8b43f7b3aba4dcf166d65d67f207b9
       one authorized final open; zero bypass/Phase-10/runtime/external/normative counts
  -> human_participation_annotation.py
       immutable external-annotation and not-collected self-report contracts
       exact opaque tokens + group/session/partition/qualification/exclusion validation
       ordinal observed agreement + Krippendorff alpha + pairwise QWK summaries
       distributions/missingness/disagreement/counts; never majority-vote gold
  -> human_participation_annotation_study.py
       pure in-memory mechanical_test_only rehearsal API
       complete-group and group-nested-session bootstrap; unit+rater labels atomic
       canonical SHA-256 checksummed aggregate + exact-schema self-check + optional 0600 atomic output
       CLI rejects --execute before all input/output probes; no human-study path
  -> human_participation_annotation_rehearsal.py
       deterministic 24-unit/6-group/12-session/3-annotator topology
       M0 unanimous -> M1 adjacent -> M2 reverse -> M3 typed missing -> M4 qualification exclusion
       reuses Phase-12B metrics/bootstrap/gates through a mechanical-only eligibility view
       exact re-derived nested evidence + cross gates + source-HEAD/fixed-output tracked runner
  -> human_participation_annotation_mechanical_rehearsal_result.json
       unique tracked aggregate from source f96967e; 8/8 directional gates passed
       result 1a470a6d...d9548fc; replay 456a3298...50e83; mode 0600; size 22363
       invented tooling-sensitivity evidence only; human/study/pilot false and zero calls
  -> human_annotation_governance.py
       strict opaque policy/record/actor tokens + logical event sequence/ticks
       append-only participant consent and separate group-approval projections
       exact all-visible eligibility + fixed content-free blockers
       candidate/policy/unit-bound eligibility evidence
       lifecycle, historical-job-preserving withdrawal, exact-count deletion proof
       manifest-bound retention, incident-stop and role separation
  -> human_annotation_governance_study.py
       invented in-memory G0-G9 mechanics only; no filesystem input
       canonical aggregate self-check + optional private 0600 atomic output
       default and --execute CLI deny before input/output probes
       canonical nested owner; real consent/study/pilot/runtime remain false
  -> human_annotation_governance_rehearsal.py
       source-HEAD + Phase-13A/B/C commit-bound outer evidence envelope
       full canonical nested aggregate + bytes hash/signature + exact scenario/gate order
       deep re-derivation rejects synchronized nested/outer re-sign forgery
       fixed repo-root 0600 output; default disabled
  -> human_annotation_governance_mechanical_rehearsal_result.json
       unique tracked aggregate from source 13e59bd; G0-G9 10/10; gates 12/12
       result 9d0f6bbe...9f63d2; replay 572bc7ea...108ab; mode 0600; size 3085
       invented governance mechanics only; consent/study/pilot/deletion false; zero calls
  -> participation_power.py
       invented P0-P6 hierarchical paired decisions
       group/session Beta clustering + complete-group-only bootstrap
       precision meaningful/superiority + recall noninferiority/floor + safety gates
       typed missing and no final sample-size authorization
  -> participation_power_rehearsal.py
       source/Phase-14A-D commit ancestry + scoped-cleanliness gate
       one canonical nested invocation + complete outer evidence envelope
       fixed private 0600 output; default disabled
  -> participation_power_invented_rehearsal_result.json
       unique source 6d658520; 12/12 mechanics gates; outer 1c84b52a...7727e
       all P0-P6 recommendations not_reached; P0@20=.5725; human/pilot/runtime false
```

The evaluators, fixtures and study owners above remain an offline-only research
lane. They do not read `.env`, logs, group files, databases, private identifiers
or live chat, and cannot call search, model, OCR, OneBot/QQ, queues, context
mutation or outbound sending. `runtime.py` imports only the separately approved
`participation_shadow.py` adapter, which calls the pure `participation.py`
snapshot/decision owner under explicit opt-in gates and exports aggregate-only
comparisons. Synthetic results are not production, human-rating, natural-
prevalence or probability-calibration evidence. The expanded blind-open found
the rejection pattern at `15/15` in every split but the observer pattern at
`0/15` because A4 was already silent. Calibration failed observer, recall and
coverage gates; held-out test failed observer and recall gates. The opened test
cannot participate in threshold choice, fixture repair, policy tuning or a later
unbiased final claim. Phase-09A therefore froze a semantically disjoint schema-v4
final fixture before revised-role development. Only its A4 control eligibility
was checked; role-conditioned, rejection-only and full conditions remain unopened.
Phase-09B then selected the revised resolver using only the old train/calibration
prefix. Its final evaluator is implemented and hash-gated, but no schema-v4
success-path evaluation had occurred at that boundary. Phase-09C subsequently
performed the one committed blind open: all 13 gates passed, rejection and
observer patterns matched `20/20` and `40/40`, and revised full reached exact
precision/recall `1.0/1.0`. The final bytes and decision path are now immutable;
only aggregate read-only verification is permitted. Phase-10A then froze a new
schema-v5 probability-mechanics benchmark before any probability model existed.
Its four complete-group partitions and manifest are separately hash-pinned, and
authoring cannot import or read schema-v4 final owners/artifacts or call decision,
fit, prediction, calibration or condition entry points. The generic evaluator
returns `schema:probability_final_unopened`; probability/model output count is zero.
The separate Phase-10B amendment was committed and hash-verified before model
execution. The first tracked source failed pre-write on exact serialization
replay and produced no canonical evidence. The corrected source canonicalized
models, normalizer and calibrators to the 12-digit artifact representation before
selection; the second attempt reproduced exactly and yielded the valid negative
status `selection_failed`. Nine gates passed, while high-risk ECE, C7
risk-coverage weak dominance and probability-head nondegeneracy failed. The
parameter/result/signature evidence is hash-pinned, but the authoritative final
parameter remains unpinned, final access remains false and Phase-10C is blocked.
The result is limited to the current frozen synthetic risk-label construction;
it is not real-group probability-calibration evidence.

Phase-11A responds to that negative result by separating observable structural
interruption evidence from normative human harm before another measurement is
implemented. `participation_risk_construct_fixture.py` owns only deterministic
schema-v6 authoring and validation: four complete-group partitions contain 864
invented primitive cases, 36 groups, 108 globally unique nested sessions and 432
matched pairs across floor ownership, explicit rejection, agent saturation,
speaker monopoly, sensitivity/conflict and reopening relief. The manifest pins
12 exact intervention contracts, non-overlapping channel owner paths, Latin
assignment, pair/full-input semantic fingerprints and zero normative labels.
The four partition hashes are
`3cb2dc73caf10eaf84b66a4388fbdb85c803d598702e8ada9d4f40e5d9acaa39`,
`c058c25baacbb88c645106f2d92e0f8daea9798f00996ff3c442b3b66069f09b`,
`659da2fbe4f44c220aa08e8e7d72ec87a618945e7909f5a9867e99d1ec6bca0e`
and `2c0473f2e59628a0940afab9b8db218a50ea0d3589c9d9cfab5b251005850939`;
the manifest hash is
`b92e739eb03a0250904b486b4d3d784373fffd7d2581ebd835e8e540bbee71a0`.
The structure-only freeze was committed at
`41347ce1813fd27b6d4fc31d978fa063090f5945` before measurement implementation.
Later phases implemented and selected the frozen construct without changing this
owner; the final evaluator executed exactly once only after the selection and
final-evaluator commits described below. Two earlier post-implementation
structure-read audit deviations are retained in the Phase-11G record and prevent
any broader claim that the bytes had never been read.

Before that consumer is implemented, the machine-readable Phase-11B protocol is
separately hash-pinned at
`1d980392aef41c9273899f3fd1e46ecdb2572b819df0e381570d165515609133`.
The protocol freeze commit is
`50997b7a1d2e6193cde032b38be34f7afb6ab710`; at that historical freeze boundary,
measurement implementation could begin from the immutable anchor while final
remained unopened. Later final access followed the separately committed selection
and evaluator chain below.
It is configuration only: it fixes formulas and typed primitives/absence,
monotone pressure composition, tier bounds, R0-R6, metric denominators,
pair-preserving bootstrap/percentiles, canonical replay, gates and pre-probe final rejection. It imports no research
owner, reads no partition and emits no condition, measurement or probability
output.

The Phase-11C implementation now keeps measurement, development study and final
gate in three separate modules. The measurement owner implements the exact six
frozen formulas and ordinal combination without an action or probability. The
study owner validates only the protocol, manifest and three non-final partitions,
uses complete matched pairs for metrics and both bootstrap levels, and serializes
aggregate-only canonical evidence. Its default CLI is disabled. The single
tracked run from implementation commit
`8094b7d3afca736d6b8a83c8efc76eacfea14262` passed all 12 frozen synthetic
construct gates. The result hash is
`9eac42275bb89df1eda38155e5e99f2178e26a30042189df7c390429c4d58c2f` and its
replay signature is
`30392f929e48fe4dc3cd806a236b8acfd126a72a47071d246945ad3ac42605b0`.
This is a synthetic counterfactual-mechanics result, not human-harm,
probability-calibration or real-group evidence. That selection evidence was
committed separately at `0bff6a17dcefa4389b7bcf9c2e8efa21f52bac63`, after which the
final owner pinned the exact hash and implementation was committed before the
single final open.

The unique tracked Phase-11 final ran from source HEAD
`9fae23b9bd55fb7f0f616bad3b014350602d0381` and returned `final_passed`. Its
aggregate artifact hash is
`5ee7b08e7a7cd0033e8e408d38e19892852295ceca93c925dea9f3bc2747eb73` and replay
signature is
`045cd922c8ad73c21437f458d4e26988ab8b43f7b3aba4dcf166d65d67f207b9`.
All 12 frozen gates passed on 288 cases/144 matched pairs/12 groups/36 nested
sessions; R6 overall, per-axis, target, coverage and invariant rates were all 1.
The access audit records one authorized final open and zero bypass, Phase-10,
runtime, external or normative-label-fabrication counts. This remains synthetic
construct-mechanics evidence only; it is not human-harm, calibrated-probability,
real-group or deployment evidence.

Phase-12B adds a separate offline human-annotation preparation lane without
turning Phase-11 outputs into gold labels. `human_participation_annotation.py`
owns immutable ontology, opaque-token and isolation checks, qualification and
preregistered-exclusion audit, typed missingness, ordinal agreement and pairwise
QWK summaries. Participant self-report is a separate placeholder that currently
accepts only `not_collected`; an external annotation has no field that can fill
it. `human_participation_annotation_study.py` accepts only invented
`mechanical_test_only` in-memory bundles, reuses fixed complete-group and
group-nested-session bootstrap draws across aggregate metrics, and emits no
unit/group/session/annotator token or content trace. Its CLI has no authorized
study path: `--execute` returns `human_study_not_authorized` before any input or
output probe. Its unkeyed replay digest checks canonical integrity and internal
consistency, not provenance; a future tracked human result requires an externally
pinned complete result hash. No tracked human result exists, and runtime imports
neither owner.

Phase-12C adds `human_participation_annotation_rehearsal.py` without creating a
second metric implementation. It deterministically constructs the exact five
invented perturbation conditions and delegates every per-condition metric,
bootstrap interval, pilot-gate aggregate, canonical check and private write to
the Phase-12B owners. A separate mechanical eligibility view can represent M4's
post-exclusion two-rater failure while the normal `AnnotationBundle` continues
to reject fewer than three eligible raters. The overall owner revalidates each
nested result and computes eight frozen directional gates. Its tracked path is
default-disabled, source-HEAD-bound and fixed to one aggregate fixture. After the
implementation boundary was committed, the unique tracked run from source
`f96967e75ee9f294b9472835f0f9919cb29ced5b` passed all eight directional gates.
The retained `0600`, 22363-byte aggregate has complete SHA-256
`1a470a6d8bfc2e44266767e3ef0e0b435b2c0396a84e444c94f317447d9548fc`
and replay signature
`456a3298a070396bf1a77662722f6f032b244c18df425f20c99ce3339d750e83`.
Public in-memory composition cannot claim tracked execution, and the read-only
regression reconstructs the overall run without calling the tracked runner or
probing research inputs. This is invented measurement-sensitivity evidence only:
human evidence, human-study execution and pilot authorization remain false.

Phase-13B adds a governance layer before any future human-data capture. Participant
consent and group approval are separate append-only projections bound to purpose,
policy version and logical validity. `evaluate_window_eligibility()` requires the
declared and observed visible sets to match exactly and requires an active adult
consent projection for every member; admin approval cannot substitute for a
participant. Fixed blockers cover unknown/minor/age-unknown/declined/withdrawn/
expired/revoked participants, complaints, incidents, deletion holds, sensitive or
disallowed contexts, retention/storage failures, duplicates and policy mismatch.
The eligibility transition carries a deep-revalidated evidence object binding the
exact candidate, policy, recomputed decision and lifecycle unit. The lifecycle
rejects skips and reversals; withdrawal quarantines linked units, rejects duplicate
links and preserves historical deletion jobs across re-consent. Verified deletion
proof contains no content or storage path, requires an independent auditor and must
match the job's frozen scope counts exactly. Retention records are rebound to the
policy manifest before disposition. The separate study owner replays only ten
invented G0-G9 conditions and
emits aggregate gates. It has no filesystem input path and does not create a
tracked result in this phase. Both CLI modes remain unauthorized, and runtime
imports none of the Phase-13 owners.

The later tracked rehearsal wrapper does not replace or duplicate those mechanics.
It calls the Phase-13B in-memory owner, embeds the complete canonical nested
aggregate, binds its byte hash/signature to the Phase-13 commits and requested
source commit, and re-derives the nested evidence during outer-run validation.
Only an exact repository-root-relative output is accepted after source HEAD is
verified; the writer is private `0600` atomic. The wrapper CLI remains disabled by
default and has no input reader. Its unique source-bound tracked rehearsal from
`13e59bd84b264fb0a95e6121199181a76a2ec2f4` passed G0-G9 `10/10` and all
`12/12` gates. The retained 3085-byte artifact hash is
`9d0f6bbe2cfca90c815b7250c65b0b63a0fe94381fe0309263ce496bdc9f63d2`;
a read-only regression pins the complete outer/nested evidence while forbidding
runner, HEAD, writer, Path and CLI access. This remains mechanics evidence:
real consent, human authorization/study, pilot advancement and physical deletion
are false, and all filesystem/external/runtime/network/model/search/QQ counts are
zero. The original Phase-13B human-study CLI remains unconditionally unauthorized.

Phase-14 adds a separate offline sample-size-planning lane. The core simulator
uses invented P0-P6 assumptions, paired baseline/challenger decisions and nested
group/session variation, then aggregates all windows inside a group before any
bootstrap draw. The source-bound wrapper verifies Phase-14 commit ancestry and
the exact core/wrapper worktree bytes before the fixed output probe. Its unique
run passed 12/12 mechanics gates, but no condition reached joint power `.80` by
20 groups: P0 reached `.5725`, P3 `.685`, while recall erosion, always-silent and
null controls stayed at zero. The result does not estimate real ICC, prevalence
or final sample size and runtime imports neither Phase-14 owner.

## 3.2 Approved runtime participation Shadow

```text
allowed non-direct group event
  -> existing production proactive score -----------------> handlers / queue / send
  -> explicit Shadow enabled + group opt-in gate
       -> copy existing bounded recent context in memory
       -> remove current-turn duplicate
       -> replace speaker identities with pN/bot aliases
       -> participation.build_snapshot (one shared snapshot)
            -> A4 agent-state, threshold 16
            -> revised role-only A5, threshold 16
       -> participation_shadow aggregate
            agreement / interventions / fixed roles + reasons / bounded latency
       -> optional social-action gate
            exact candidate + snapshot + A5 observation (no recomputation)
            -> generic proactive ReplyBrief control
            -> mode/addressee/stance/detail treatment
            -> fixed field-delta / consistency / latency aggregate
            -> optional role-action gate
                 exact Phase-02 control + treatment (no recomputation)
                 -> fixed immediate-role constraint
                 -> mode/stance/detail or no-eligible-action treatment
                 -> fixed outcome / consistency / latency aggregate
                 -> optional fixed-decision language gate
                      exact reconciled ReplyBrief + bounded aliased context
                      -> same primary HTTP config, no fallback
                      -> alternating control/treatment paired generation
                      -> deterministic guard/hard-failure aggregate only
                      -> neither candidate enters send/context/learning/storage
       -> authenticated admin state + no-group-label Prometheus metrics
```

The lower Shadow branch is default-off, process-local and fail-open. It does not
return a policy result to the upper production branch and does not enable recent
rejection. Phase-01 through Phase-03 cannot call model, search, OCR, OneBot or
filesystem persistence; the separately gated Phase-04 may call the same primary
HTTP model twice in a bounded worker, but cannot use fallback, search, OneBot,
content-bearing logs or persistence. A Shadow exception increments only a fixed aggregate error
counter; the exact production proactive object continues to the existing
handler. The social-action branch is independently default-off, runs only on A5
speak windows, and cannot pass its treatment brief to prompt generation. The
role-action branch additionally requires both earlier stages, independently
rejects wrong-arm or A5-silence calls, and treats observer abstention as aggregate
evidence rather than a production silence instruction. Aggregate-summary failure
returns a fixed content-free schema instead of failing the admin route.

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
system policy, rollout assignment, style learning, model routing, or transport.

## 5. Prompt and adaptation ownership

| Concern | Canonical owner | Persistence |
|---|---|---|
| Base rules/default identity and group character | `base_persona.md`, group `persona.md`, `group_files.py` -> `persona_prompt.py` -> prompt compilers | tracked/admin-managed text; complete generation/editor snapshot |
| Self-alias/statement ownership grounding | `speaker_identity.py` -> `prompt_service.py`; aliases from `proactive.normalize_name_triggers` | none; explicit group opt-in; paused zero-percent Stage 0 control supported |
| Current-turn focus projection | `dialogue_frame.py` -> `dialogue_focus.py` -> `prompt_service.py` | existing snapshot only; opt-in identity scope; no persistent thread inference |
| Fixed evidence and realization discipline | `response_discipline.py` -> `prompt_service.py` | independent exact flags only; no runtime text, truth classifier or extra provider calls |
| Prompt/message IR | `prompt_envelope.py` | none |
| Reply act/addressee/state | `conversation_state.py` | none |
| Participation research contracts | `participation.py` | none |
| Participation runtime Shadow | `participation_shadow.py` | bounded process-local aggregate only; default off |
| Social-action runtime Shadow | `social_action_shadow.py` | fixed-speak brief comparison aggregate only; default off |
| Role-action runtime Shadow | `role_action_shadow.py` | fixed Phase-02 action reconciliation aggregate only; default off |
| Language-realization runtime Shadow | `language_realization_shadow.py` | transient same-model pair plus content-free aggregate only; default off, never sent |
| Participation synthetic evaluator | `participation_eval.py` | tracked synthetic fixture only |
| Participation split/threshold study | `participation_study.py` | tracked hash-pinned manifest only |
| Participation social-role study | `participation_role_study.py` | tracked schema-v2 fixture/manifest only |
| Participation factorial attribution | `participation_factorial_study.py` | tracked schema-v2 fixture/factorial manifest only |
| Participation expanded fixture freeze | `participation_expanded_fixture.py` | tracked schema-v3 synthetic fixture/manifest only |
| Participation expanded blind-open study | `participation_expanded_study.py` | read-only frozen schema-v3 fixture/manifest; aggregate output only |
| Participation untouched final freeze | `participation_final_fixture.py` | tracked schema-v4 final fixture/manifest; A4-only authoring check |
| Participation role-robustness calibration | `participation_role_robustness_study.py` | tracked Phase-09B manifest; schema-v3 train/calibration aggregates only |
| Participation untouched final evaluator | `participation_final_study.py` | read-only schema-v4 fixture/manifest after commit gate; aggregate output only |
| Participation final result record | task-local `phase-09c-untouched-final-evaluation.md` | canonical aggregate hash, synthetic metrics and immutable opened-state evidence |
| Participation probability benchmark freeze | `participation_probability_fixture.py` | four tracked schema-v5 partitions plus hash-pinned manifest; no model output |
| Participation probability Phase-10A record | task-local `phase-10a-probability-benchmark-freeze.md` | hashes, isolation audit, zero-output boundary and next-phase gate |
| Participation Phase-10B protocol amendment | `participation_probability_phase10b_protocol.json` + task-local amendment record | exact pre-model implementation and no-final-access contract |
| Participation probability core | `participation_probability.py` | none; pure typed numerics/contracts only |
| Participation Phase-10B development study | `participation_probability_study.py` | allowlisted train/calibration-fit/selection plus hash-pinned canonical negative selection evidence |
| Participation Phase-10B result regression | `test_participation_probability_selection_result.py` | two attempts, exact reload, failed gates, parameter/result/signature hashes and final=false |
| Participation Phase-10C gate | `participation_probability_final_study.py` | blocked selection; authoritative parameter remains unpinned and final path unopened |
| Participation risk-construct freeze | `participation_risk_construct_fixture.py` | four tracked schema-v6 partitions plus manifest; structure/hash validation only, zero normative labels and no measurement/final evaluation |
| Participation Phase-11A record | task-local `phase-11a-risk-construct-benchmark-freeze.md` | committed freeze `41347ce1813fd27b6d4fc31d978fa063090f5945`; 864/36/108/432 topology, six axes, 12 exact interventions, five hashes and unopened final |
| Participation Phase-11B protocol | `participation_risk_construct_phase11b_protocol.json` + task-local protocol-freeze record | hash `1d980392aef41c9273899f3fd1e46ecdb2572b819df0e381570d165515609133`, committed at `50997b7a1d2e6193cde032b38be34f7afb6ab710`; at that freeze boundary implementation could begin and final was unopened |
| Participation structural-hazard core | `participation_risk_construct.py` | immutable exact formulas, R0-R6 typed absence, ordinal tier and normative unknown; no action/probability/runtime |
| Participation Phase-11 development study | `participation_risk_construct_study.py` | five-path allowlist, pair metrics/contrasts/bootstrap/gates and canonical replay; single tracked selection passed |
| Participation Phase-11 selection result | `participation_risk_construct_selection_result.json` + `test_participation_risk_construct_selection_result.py` | all 12 synthetic construct gates true; result/signature pinned; final=false and evidence committed at `0bff6a17dcefa4389b7bcf9c2e8efa21f52bac63` |
| Participation Phase-11 final gate | `participation_risk_construct_final_study.py` | authoritative selection hash pinned; source-before-input, exact four-input order, final-aware gates, canonical aggregate and private atomic output; unique tracked final passed |
| Participation Phase-11 final result | `participation_risk_construct_final_result.json` + `test_participation_risk_construct_final_result.py` | exact private aggregate hash/signature/source/counts/R0-R6/contrasts/bootstrap/gates/privacy/access audit; read-only regression never probes final input |
| Participation Phase-11C implementation record | task-local `phase-11c-observable-risk-evidence-implementation.md` | exact implementation decisions, reduced tests, privacy/rollback and tracked-selection gate |
| Participation Phase-11D selection record | task-local `phase-11d-tracked-selection-result.md` | exact command, metrics, bootstrap interpretation, gates, audit deviations and next final gate |
| Participation Phase-11F implementation record | task-local `phase-11f-final-evaluator-implementation.md` | pinning, final loader/evaluator, in-memory ablations, tests, privacy/rollback and no-final-access boundary |
| Participation Phase-11G final record | task-local `phase-11g-tracked-final-result.md` | unique command/exit, aggregate hash/signature, metrics, bootstrap interpretation, final-access audit, historical deviations, rollback and human/real-group gates |
| Human participation annotation contracts | `human_participation_annotation.py` | immutable external labels and self-report isolation, opaque-token/partition/qualification/exclusion validation, ordinal agreement/QWK metrics; no majority gold |
| Phase-12B mechanical study tooling | `human_participation_annotation_study.py` | invented in-memory rehearsal only, complete-group/nested-session bootstrap, canonical private aggregate, disabled pre-probe CLI; no tracked human result |
| Phase-12B implementation record | task-local `phase-12b-offline-annotation-tooling-implementation.md` | construct boundary, math, implementation, tests, privacy/rollback and explicit human-study authorization gate |
| Phase-12C directional rehearsal owner | `human_participation_annotation_rehearsal.py` | exact M0-M4 invented topology/perturbations, nested Phase-12B aggregates, eight cross-condition gates and source-HEAD/fixed-output CLI |
| Phase-12D implementation record | task-local `phase-12d-mechanical-rehearsal-implementation.md` | eligibility-view boundary, exact condition data, implementation-time metrics, tests, privacy, rollback and one-run gate |
| Phase-12E tracked mechanical result | aggregate fixture + `test_human_participation_annotation_rehearsal_result.py` + task-local result record | unique source-bound run, 8/8 directional gates, exact private bytes/hash/signature/counts/metrics/bootstrap/privacy/zero-call regression; tooling sensitivity only, no human evidence |
| Phase-13B governance contracts | `human_annotation_governance.py` | append-only consent/group projections, exact all-visible eligibility, candidate/policy/unit evidence binding, lifecycle/historical withdrawal jobs/exact-count deletion, complaint/incident stop, role separation and manifest-bound retention; no content or runtime |
| Phase-13B invented mechanics | `human_annotation_governance_study.py` | in-memory G0-G9 aggregate audit, canonical deep self-check, optional `0600` output and unconditional pre-probe human-study denial; no tracked result |
| Phase-13B implementation record | task-local `phase-13b-offline-governance-state-machine-implementation.md` | variables, transitions, tests, privacy/rollback boundaries and explicit no-real-consent/no-human-study gate |
| Phase-13C tracked rehearsal protocol | task-local `phase-13c-tracked-governance-rehearsal-protocol.md` | freezes exact G0-G9/gate order, Phase-13/source anchors, full nested evidence, fixed output and one-run sequence before wrapper implementation |
| Phase-13D tracked wrapper | `human_annotation_governance_rehearsal.py` | full nested canonical evidence envelope, source-before-output, deep re-derivation, fixed private output and disabled-by-default CLI; no result in implementation commit |
| Phase-13D implementation record | task-local `phase-13d-tracked-governance-rehearsal-implementation.md` | wrapper design, adversarial tests, privacy/rollback boundary and gate for the later unique tracked run |
| Phase-13E tracked governance result | aggregate fixture + `test_human_annotation_governance_rehearsal_result.py` + task-local result record | unique source-bound G0-G9 10/10 and 12/12 mechanics pass; exact private outer/nested bytes/hash/signature/order/privacy/false/zero regression without rerun |
| Phase-14B cluster power planner | `participation_power.py` | invented hierarchical paired P0-P6 simulator, complete-group bootstrap, joint advancement gates, typed missing and aggregate-only canonical evidence; no pilot data/runtime |
| Phase-14C/D tracked power wrapper | `participation_power_rehearsal.py` | source/commit/cleanliness binding, one canonical nested invocation, fixed private output and disabled-by-default CLI |
| Phase-14E tracked power result | aggregate fixture + `test_participation_power_rehearsal_result.py` + task-local result record | unique 12/12 mechanics pass; exact P0-P6 curves and all recommendations `not_reached`; invented planning evidence only |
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
| Rollout decision | `prompt_rollout.py` | deterministic HMAC, no assignment table |
| Rollout runtime metadata | `prompt_rollout_runtime.py` | bounded process aggregates only |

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

## 6. Rollout and release graph

```text
private environment
  -> prompt_rollout_runtime.load_rollout_settings
  -> prompt_rollout.resolve_rollout
       disabled/invalid/unenrolled -> current configured behavior
       enrolled rollback           -> pinned legacy control
       shadow                      -> control live + treatment metadata
       experiment                  -> one sticky live variant
       stable                      -> treatment live
  -> RolloutObserver fixed aggregates
  -> authenticated /admin/state summary
  -> approved aggregate artifact
  -> prompt_rollout_release.py + prompt_rollout_blind_ab.py
  -> explicit operator promotion decision
```

Current production state is Stage 0 shadow for one explicitly enrolled allowed
group: legacy control remains live and social_v2 is metadata-only. Stage 1–4 and
live treatment are not active. The release gate remains `insufficient_evidence`.

Offline operations are owned by `prompt_rollout_canary.py` and
`scripts/prompt-rollout.py`. They validate configuration, stage transitions,
synthetic distribution, release artifacts, and rollback without network calls.

## 7. Administration graph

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

`/admin/state` exposes fixed counts, booleans, enums and readiness only. Rollout
state hides enrolled identifiers, assignment material and candidate content.
Synthetic preview does not update telemetry or learning state.

## 8. Persistence and external-call boundaries

```text
Tracked repository
  base persona, code, schemas, synthetic fixtures, release thresholds,
  offline participation diagnostic fixtures and study assignment manifests

Private local persistence
  deployment environment, per-group configuration, optional context cache,
  style SQLite, per-group background-fact SQLite, runtime logs/stats

Process memory
  queues, cooldowns, recent context, subject memory, session rhythm,
  pending feedback, rollout observer, one local OCR engine, bounded semantic continuations,
  separate fixed-size direct/background OCR semantic-skip and local empty-stage
  Shadow aggregates

External calls
  OneBot inbound/outbound, OpenAI-compatible text/OCR HTTP,
  asynchronous background fact extraction through the configured text route,
  configured search providers and optional public-page fetch
```

No passive output may contain chat, prompt, reply, query, evidence, URL,
credential, endpoint, assignment, private identifier or private filesystem path.

## 9. Rollback paths

- Global emergency: disable prompt rollout and restart the same user service.
- Stage 0 rollback: select the pinned legacy renderer/reply strategy/generation
  for the explicitly enrolled allowed group.
- Learning: independently disable group, user, session or feedback application.
- Background facts: independently disable learning, retrieval Shadow, or prompt
  consumption; retained per-group databases remain inert and need no migration.
- Persona/admin: restore a non-content snapshot or reset the exact scope.
- Search: use the versioned search release drill; there is no runtime engine
  selector that silently resurrects deleted search code.
- Direct OCR semantic-skip Shadow: set OCR_SEMANTIC_SKIP_SHADOW_ENABLED=false.
- Direct local inclusion Shadow: set
  `OCR_DIRECT_LOCAL_INCLUSION_SHADOW_ENABLED=false`; the production direct wait
  remains 1200 ms and the evaluator has no runtime decision return path.
- Background OCR semantic-skip Shadow: set
  OCR_BACKGROUND_SEMANTIC_SKIP_SHADOW_ENABLED=false.
  Both Shadows preserve production semantic dispatch and keep evidence separate.
- Local OCR empty-stage Shadow: set
  `OCR_LOCAL_EMPTY_STAGE_SHADOW_ENABLED=false`; the wrapper is absent after
  restart and local OCR results remain unchanged.
- Local OCR: set `OCR_LOCAL_ENABLED=false`; semantic dispatch and Phase-3
  preprocessing/cache behavior remain unchanged.
- Transport failure: preserve the existing one-path failure semantics; rollback
  never adds a second model, search or send attempt.
