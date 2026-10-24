# P4: post-rate-limit send lottery

## Goal, hypothesis and scope

On P3 baseline 4e5e179, wire the second deterministic lottery for accepted
ordinary speech. Suppressing a fixed fraction of point-bearing optional answers
creates natural silence controls without changing understanding, point selection,
model choice, delivery control, budgets or probability defaults. Real platform @
requires speech and is exempt; it does not prescribe topic or addressee.

## Variable and implementation

The only new decision is speech_gate.send_gate immediately before QQ, under the
existing send lock after rate-limit waiting. Gate activation still requires the
P3 switches and native intent/actions pipeline. The before_send callback added
in P3 composes source/switch revalidation with this draw. A request caches its
GateDecision so rejected-quote fallback cannot redraw or double-count. Real @
returns p=1, seed empty without metadata/draw; failure notices retain their old
required path. Invalid optional metadata suppresses locally.

A miss returns successful silence with ignored=speech_gate_send, not a duplicate,
send failure or failure notice. It creates no bot history, send-cache entry,
user cooldown or successful-send timestamp. Turn trace records SILENT/OK and a
skipped send stage. Existing anonymous gate audit records pass=0 controls, pass=1
and obligation exemption; admin state adds send counters and frozen defaults.
Off-mode does not pass a callback or perform a draw. P3 opportunity tests pin
p_send=1 only to isolate their original routing variable.

## Privacy, safety and rollback

Reuse the P3 group-hash/kind/passed/p/seed audit; no point, body, prompt, URL or raw
identifier is logged by this phase. Existing QQ duplicate protection, credentials,
SSRF, group isolation, source revocation and rate bounds remain. No external
calls, service restart, feature activation or real sends are part of validation.
Rollback is SPEECH_GATE_ENABLED=false or reverting this independent phase commit;
P3 rollback revalidation also cancels already queued optional requests.

## Verification

Tests were written before implementation: six expected failures and one disabled
baseline pass (/tmp/qq-hermes-p4-red.log). After wiring, 171 gate/opportunity/intent/
reply-action/queue tests passed in 17.51 seconds. Additional trace verification
exposed the old fallback FAILED classification for intentional silence; the
explicit SILENT/OK mapping fixed it (/tmp/qq-hermes-p4-trace-red.log). The final
P3/P4 route modules pass all 31 checks in 5.33 seconds. Python compilation and
git diff --check pass. Full prescribed regression is running.

Cases cover p=0/1, group override, obligation exemption, required failure notice,
off-mode parity, rate-before-draw ordering, unchanged cooldown on silence,
quote retry reuse, and correct silent trace. All completions/sends are mocked;
these results do not establish real latency, frequency or human preference.

## Next gates

P5 may add default-off passive feedback observations only. P6 still needs the
user's explicit test group(s), human thresholds and actual human/live review.
Do not interpret either lottery's unit distribution as human approval or rollout
permission. The independent commit owning this record is the P4 checkpoint;
4e5e179 is its precise code rollback baseline.

## Final checkpoint

Full prescribed regression: **5580 passed, exactly 18 frozen failures, 1 skipped**
in 686.14 seconds, exit 1. Same-invocation JUnit classification has no unexpected
failures/errors and matching totals; source hashes are unchanged during the run.
Evidence: /tmp/qq-hermes-speech-p4-full.log, .xml, -result.json and -manifest.json.
Required compilation and whitespace checks pass. P4 code is complete and remains
default-off; P5/P6 and human/live acceptance are not implied by this checkpoint.
