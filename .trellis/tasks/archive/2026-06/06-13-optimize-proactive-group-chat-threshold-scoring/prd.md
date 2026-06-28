# Optimize proactive group chat threshold scoring

## Goal

Improve the QQ group bot's proactive-speaking trigger score so it better matches real group-chat dynamics: speak when the group is active and there is a natural opening, stay quiet during low-signal chatter, cooldowns, sensitive topics, or stale context.

## What I already know

* User request: “优化群聊机器人主动发言的阈值分数计算方式，结合实际群聊发言情况”.
* Current proactive scoring is in `qq_hermes_bridge/proactive.py` and bridged through `qq_hermes_bridge/runtime.py`.
* Current default threshold is `PROACTIVE_TRIGGER_THRESHOLD=16`; per-group overrides are supported by `PROACTIVE_TRIGGER_THRESHOLDS_BY_GROUP`.
* Current base message score starts at `1.0` per eligible message, then adds fixed keyword/question/media weights.
* Current group-activity boost uses recent activity window size (`burst`) and unique speaker count (`multi_user`) with fixed additive weights.
* Current score decays by `PROACTIVE_DECAY_PER_MINUTE`, is reset after proactive replies, and is reduced after skipped model output.
* Existing tests cover proactive score accumulation, decay, cooldown/rate-limit behavior, proactive prompt construction, duplicate suppression, name-trigger routing, and rate limiting.

## Assumptions (temporary)

* The desired improvement is mostly heuristic/scoring logic, not a new ML model or external analytics service.
* We should avoid raw chat-content logging and keep diagnostics content-safe.
* Backward-compatible environment variables should keep working unless explicitly replaced.
* The MVP should tune the trigger calculation itself before changing persona/prompt wording.

## Open Questions

* What exact default weights should the implementation use? (AI chooses during implementation based on the 0–100 scale and log calibration.)

## Research References

* [`research/content-safe-runtime-activity-calibration.md`](research/content-safe-runtime-activity-calibration.md) — actual content-safe runtime stats show 120s windows often have 3+ speakers, single-user bursts are rare but possible, and proactive scores can accumulate far above threshold.

## Requirements (evolving)

* Use adaptive multi-user hot-chat scoring: compute a bounded heat value from a short sliding window (target: 20 seconds) using recent message density, speaker count, and speaker distribution.
* The heat value should continuously update as the sliding window moves and remain within a predictable range because only messages inside the short window count.
* Use the bounded heat value instead of allowing long-running accumulated proactive score to grow unbounded.
* 2-person and 3+ person conversations can both contribute, but 3+ balanced participation should receive the strongest boost.
* Penalize or dampen single-user consecutive chatter so it cannot easily accumulate enough score by itself.
* Require at least one natural insertability signal in addition to bounded heat; the bot should not speak just because the group is active.
* Treat repeated meme/template chains as an important insertability signal when multiple users contribute compatible pattern-like messages, e.g. `00年成都男，可以找到有深圳房子的本地人吗?!` → `00港大男，可以找到六段实习吗?` → `00江西男，可以找到0彩礼小仙女吗?`, where an ideal proactive reply can continue the pattern: `00年AI男 可以找到不骂我的群友吗?`.
* Recognize a text-only set of broader natural openings: meme/template chains, open questions/help requests, debate/vote/opinion prompts, and shared complaint or agreement bursts.
* Do not add separate image/emote-cluster recognition in MVP; existing OCR/image-description context can convert relevant image content into text context for downstream prompt usage.
* Keep natural-opening recognition heuristic and content-safe in the scorer; detailed wording decisions remain in the proactive LLM prompt, which may still choose `<SILENT>`.
* Use the bounded 20s sliding-window score as a direct replacement for the old long-running `state["score"] += add` accumulation model.
* Use a 0–100 bounded heat/final-score scale. Exact default weights/thresholds are implementation details chosen by AI from log calibration, but scores should be interpretable as a current-window heat score.
* Update default threshold/config documentation for the new scale; preserve per-group threshold overrides semantically on the 0–100 scale.
* Assign numeric weights to text natural-opening signals rather than separate categorical thresholds; stronger signals such as meme-chain/open-question receive higher signal scores, weaker shared-reaction signals receive lower scores.
* Use a unified trigger threshold that combines bounded heat and numeric insertability signal contributions, so signal strength affects the final score without separate trigger rules.
* Keep proactive generation free to choose `<SILENT>` if the heat is high but no good continuation/joke/helpful opening exists.
* Preserve existing proactive eligibility gates: enabled flag, allowed group, non-@ messages, cooldown, daily limit, sensitive cooldown, and rate limit.
* Preserve per-group threshold override support.
* Keep proactive scoring testable in the dependency-light `qq_hermes_bridge/proactive.py` helper module where possible.
* Read available content-safe Prometheus/runtime logs where possible to calibrate defaults against actual group-chat activity patterns.

## Acceptance Criteria (evolving)

* [x] The score calculation accounts for actual recent group activity beyond a simple message count threshold.
* [x] Low-signal single-user chatter is less likely to trigger proactive replies than multi-user/high-engagement conversation.
* [x] Existing proactive speaking tests continue to pass.
* [x] New tests cover the chosen real-chat patterns and edge cases.
* [x] Environment/config documentation is updated if new knobs are introduced.

## Definition of Done (team quality bar)

* Tests added/updated (unit/integration where appropriate)
* `./venv/bin/python -m pytest tests -q` green, or any failures reported honestly
* `./venv/bin/python -m py_compile bridge.py qq_hermes_bridge/*.py` green
* Docs/notes updated if behavior/config changes
* Rollout/rollback considered if risky

## Out of Scope (explicit)

* Training or deploying an ML classifier.
* Storing or printing raw group-chat messages for analytics.
* Changing direct @/reply command behavior.
* Reworking the proactive prompt/persona unless needed for scoring diagnostics.

## Technical Notes

* Inspected with codegraph:
  * `qq_hermes_bridge/proactive.py`: `message_score()`, `update_score_core()`, `decay_score()`, recent-activity helpers.
  * `qq_hermes_bridge/runtime.py`: proactive env config, `update_proactive_score()`, cooldown/rate-limit integration.
  * `tests/test_proactive_speaking.py`: existing proactive behavior coverage.
* Current implementation risks:
  * Every eligible message adds at least `1.0`, so repeated low-signal chatter can eventually accumulate.
  * Burst/multi-user boosts are step functions; once thresholds are crossed, they do not distinguish “barely active” from “very active”.
  * The current scorer does not explicitly consider repeated same-speaker runs, message length/signal, or whether recent messages are questions/openings vs casual fillers.

## Expansion Sweep

### Future evolution

* Per-group scoring profiles could tune defaults without code changes.
* Content-safe runtime stats could help calibrate thresholds after deployment.

### Related scenarios

* Direct replies/name mentions must remain separate from proactive speaking.
* Existing context weighting in proactive prompts should stay consistent with any activity score reason labels.

### Failure & edge cases

* Avoid triggering on sensitive topics, late-night low-quality chatter, repeated same-user spam, or stale accumulated score.
* Avoid making the bot completely silent in small but meaningful conversations.
