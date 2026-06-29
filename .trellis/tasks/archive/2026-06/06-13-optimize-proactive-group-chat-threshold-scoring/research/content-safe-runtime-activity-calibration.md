# Content-safe runtime activity calibration

## Source

Analyzed `/home/roxy/qq-hermes/logs/runtime_stats.jsonl` using only content-safe fields already emitted by `runtime_stats`: timestamps, stat names, group IDs, user hashes, text length buckets, segment type counts, route decisions, proactive reply status, scores, and reason labels. Raw message text, replies, prompts, tokens, URLs, and secrets were not read or printed.

## High-level counts

* Allowed group inbound events: 16,502.
* Route decisions: ignored 15,163; direct 2,033; proactive 377; command 168.
* Proactive reply results: 373 total; 141 sent; 232 skipped.
* Proactive result reasons: `burst` 324, `multi_user` 317, `media` 69, `question` 45. Keyword/name reasons were much rarer.

## Group activity patterns

* Two active groups in the sample:
  * Group `781423661`: 12,215 allowed inbound events, 34 hashed users, 6,002 non-text events, 1,002 at-bot events.
  * Group `975805598`: 4,287 allowed inbound events, 32 hashed users, 2,325 non-text events, 767 at-bot events.
* Text length is mostly short:
  * `1-20` bucket: 12,371 events.
  * `21-80` bucket: 3,746 events.
  * `81-200+` buckets are uncommon.

## Rolling-window findings

120 seconds matches the existing `PROACTIVE_BURST_WINDOW_SECONDS` and is a reasonable calibration window:

* Rolling 120s windows with at least 2 messages:
  * Message count p50/p75/p90/p95/p99/max: 7 / 13 / 19 / 23 / 30 / 41.
  * Unique speaker count p50/p75/p90/p95/p99/max: 3 / 5 / 6 / 7 / 9 / 12.
  * Dominant-user share p50/p75/p90/p95: 0.44 / 0.56 / 0.71 / 1.00.
  * `n>=4 && users>=2`: 11,734 windows.
  * `n>=6 && users>=3`: 8,588 windows.
  * `n>=4 && users==1`: 91 windows.

Other windows:

* 60s windows are also active: p50 5 messages / 3 users; `n>=6 && users>=3` appears in 5,434 windows.
* 180s/300s windows broaden context but may make old heat linger longer.

## Scoring implications

* The logs show real group chat often has 3+ speakers in a 120s window, so a strict “3 users only” gate would still trigger frequently in active periods.
* Single-user spam windows exist but are rare in the sample; still worth damping because current score adds at least `1.0` for every eligible message.
* Proactive scores in reply results have a very high tail: median about 33.5, p75 about 51.4, p90 above 1000. This suggests scores can accumulate far beyond the default threshold during busy/blocked/cooldown periods. Adaptive scoring should likely cap or compress stored heat, not only change additive bonuses.
* Because `burst` and `multi_user` appear in most proactive results, replacing those step-function reasons with graded activity reasons should be covered by tests and reflected in diagnostics.

## Recommended default direction

* Keep the 120s recent-activity window as the primary calibration window.
* Compute a graded activity multiplier/bonus from:
  * recent message count density,
  * unique speaker count,
  * dominant speaker share,
  * consecutive same-speaker run length.
* Give 3+ balanced speakers the strongest boost.
* Give 2-speaker back-and-forth a moderate boost only when there is enough message density.
* Damp or cap single-speaker bursts.
* Cap or compress accumulated score so cooldown periods cannot leave runaway scores far above the trigger threshold.

## 20-second window calibration

Additional calibration for the requested short bounded heat window:

* Rolling 20s windows with at least 2 messages:
  * Message count p50/p75/p90/p95/p99/max: 3 / 4 / 5 / 6 / 9 / 26.
  * Unique speaker count p50/p75/p90/p95/p99/max: 2 / 3 / 4 / 4 / 6 / 8.
  * Dominant-user share p50/p75/p90/p95: 0.50 / 0.67 / 1.00 / 1.00.
  * `n>=3 && users>=2`: 6,132 windows.
  * `n>=4 && users>=2`: 3,673 windows.
  * `n>=5 && users>=3`: 1,764 windows.
  * `n>=6 && users>=3`: 995 windows.
  * `n>=4 && users==1`: 98 windows.
  * `n>=5 && dominant_user_share<=0.67`: 1,937 windows.

Implication: for a 20s bounded heat score, a reasonable high-heat target is around 5+ messages, 3+ users, and no dominant speaker above roughly two-thirds of the window. A moderate 2-user back-and-forth can count, but should need either higher density or a stronger insertability signal.
