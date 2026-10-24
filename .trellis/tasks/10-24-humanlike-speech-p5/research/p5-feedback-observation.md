# P5: passive, content-free feedback observations

## Goal, hypothesis and scope

On P4 baseline 6fe3be9, collect bounded recent feedback metadata for human review.
The sole variable is passive observation. No policy, probability, generation,
send, learning, memory or participation decision consumes these observations.
REACTION_EVENT_PROBE_ENABLED defaults false and gates collection, including short
feedback and sent-message registration. No production switch is enabled here.

## Conditions and implementation

- onebot.reaction_counts parses the explicit NapCat group_msg_emoji_like notice
  shape with likes[{emoji_id,count}]. Up to 32 numeric emoji IDs and nonnegative
  reported totals are accepted; unknown/malformed shapes return no observations.
  This is a supported parser contract, not proof that the installed live NapCat
  emits it. No network fetch, API discovery request or reaction send is added.
- Per-message reported emoji totals replace previous totals; zero removes an
  entry. Repeated snapshots do not add votes. QQ face 76 and Unicode 128077 map
  to like; other valid numeric emoji IDs map to other, never negative sentiment.
- Only successfully sent, locally registered bot message IDs can receive
  feedback. Native replies, existing proactive replies and immediate command
  replies register under the probe switch. Optional misses/failures do not.
  Real-@/command replies support reaction association but are excluded from the
  spontaneous-speech sample. Legacy proactive stance remains unknown.
- Native intent's accepted stance enum is propagated transiently after success;
  the point, proposal, body and source records are not copied to the probe.
- A six-entry exact short-word map records positive/negative/unclear categories.
  It is not injected into prompts or used for learning. Explicit replies bind to
  the corresponding same-group bot message; unquoted words bind only to the
  first subsequent group message. The window is 300 seconds. Other text breaks
  the implicit association; inbound deduplication remains the existing owner.
- The Probe retains at most 200 sent records and 200 notice observations across
  groups, for a displayed 24-hour window, without persistence. Its small lock
  supports the existing threaded admin state reader. No I/O runs under it.
  Old samples may be evicted; this is a bounded recent review, not a lifetime
  census. Unknown stance is explicit, not imputed from the message body.

## Privacy, safety, observability and rollback

Only opaque same-group keys are retained for matching. The read-only output
contains group hash, time, stance categories and fixed feedback/reaction counts;
no body, point, raw identifiers, names, prompts, queries or evidence. The probe
uses no model, network, disk, QQ action or external review transfer. Any recall
purges that group's transient observations, including source-message feedback;
other groups remain intact. Existing anonymous historical aggregate statistics
are not semantic training data.

GET /admin/speech-feedback?group_id=<selected>&limit=20 reuses local-only admin
authentication and group validation; limit must be 1..200. It returns only recent
spontaneous samples plus aggregate metadata. /admin/state includes the same
content-free report. reaction_status distinguishes disabled, no_events (reaction
无事件), unmatched and observed. No cause or sentiment is inferred from absence.
Passive observer exceptions increment a fixed error counter and cannot interrupt
message routing or an otherwise successful send.

Rollback: REACTION_EVENT_PROBE_ENABLED=false, or revert this independent phase
commit. Off-mode collects nothing and displays no samples. Process restart also
clears the entire transient store. No service restart or real QQ send occurred.

## Tests and evidence

The parser/store/runtime tests were installed first and initially failed
collection because the module was absent (/tmp/qq-hermes-p5-red.log). After
implementation 26 checks passed in 1.97 seconds. Broader coverage then reached
**101 passes in 10.18 seconds**, including speech-intent, opportunity and send
boundaries (/tmp/qq-hermes-p5-final-target.log). Compilation and whitespace checks
pass. Full prescribed regression is running.

Fixtures are invented. Provider completions and QQ sends are mocked. Tests cover
parser bounds, counter replacement/removal, exact short words, explicit/immediate
association, expiry/capacity, group isolation, recall, endpoint authentication and
limits, no-event/disabled visibility, successful-send-only registration, duplicate
feedback, observer faults and content-free fields. A fixed-time native-loop
comparison proves identical complete model message/schema sequences and outbound
content with the probe off/on, while the enabled review retains only the final
banter stance.

## Limitations and next gate

The supported NapCat notice shape, emoji category mapping, sample availability
and human usefulness remain unverified live. Metadata counts are not point
accuracy, silence reasonableness, a human flavor score, unique raters or measured
satisfaction. The first-following-message association is an observation heuristic;
explicit replies provide stronger attribution. Neither route permits automatic
behavior adjustment.

P6 remains pending explicit test group(s), human thresholds/minimum sample size,
group-scoped activation and actual human/live review. Global gate activation
alone is not a scoped experiment: setting other groups' p to zero would silence
old candidates rather than preserve their baseline. Resolve scope in P6 before
activation. Code validation cannot complete these human gates. The independent
commit owning this record is the P5 checkpoint; 6fe3be9 is the exact rollback
baseline.

## Final P5 checkpoint

Full prescribed regression: **5611 passed, exactly 18 frozen failures, 1 skipped**
in 678.97 seconds, exit 1. Same-run classification has zero unexpected failures
or errors and matching totals; all Python source fingerprints are unchanged.
Evidence: /tmp/qq-hermes-speech-p5-full.log, .xml, -result.json and -manifest.json.
Required compilation and git diff --check pass. P5 implementation is complete,
default-off; no live reaction, human evaluation or P6 acceptance is claimed.
