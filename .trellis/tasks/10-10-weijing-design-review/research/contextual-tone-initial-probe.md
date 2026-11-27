# Contextual tone: initial paired probe and retained negative evidence

Date: 2026-10-12
Status: initial draft evaluated, not deployed; negative evidence retained.

## Goal, baseline and conditions

The user approved implementing contextual tone understanding inspired by the
WeiJing fork's tone rules. This probe tests the first expression-policy draft
against the previously deployed plain-text/shared-voice baseline. It is a
language-realization policy bundle, not a single-clause causal ablation: shared
reading/expression rules, current-intent reminders, editor affect preservation
and the approved default conversational persona wording differ together.

Baseline files are preserved at `/tmp/esti-tone-before-zymw0wkh`. Six invented
scenarios cover celebration, genuine frustration, friendly banter, switching
from banter to code, uncertain dates and a requested formal document. Alternate
arm order, one generation plus one existing editor per arm, same configured
official DeepSeek text route, reasoning settings and resource bounds. No tools,
fallback, retries, real group history or QQ sends are involved. The model
receives the configured base persona, with the proposed language clause only in
treatment. There is no fixed answer-length target.

Script: `/tmp/esti-tone-probe.py`. Frozen output directory:
`/tmp/esti-tone-probe-ymh8xhn5`. The scratch outputs include invented conversations
and candidate bodies and are not copied into this record. The script was later
extended to accept a different dataset; original results remain intact.

## Results and limitations

All 12 generations completed without truncation; all 12 editing attempts
completed. Baseline total-latency median: 2.4365 seconds; treatment: 2.3745
seconds. This small controlled probe is not a statistically powered production
latency comparison or a human naturalness score.

Manual inspection found a material negative example: a treatment celebration
reply replaced celebration with suspicion and invented a more specific earlier
failure than the supplied context supported. Its editor preserved that claim and
added a dampening phrase. This directly demonstrates that generic permission to
express emotion is insufficient when the persona emphasizes roasting.

Other treatment replies recognized genuine frustration, kept the supplied
uncertainty and used a strict less-than condition in requested code. A requested
formal document stayed formal in both arms, but both made customary assumptions
beyond the sparse supplied notice facts. Do not count style retention as proof
of unrestricted factual fidelity. No blanket winner is declared.

## Follow-up, rollback and gate

Revise contextual expression to receive good news positively, take genuine
distress seriously and use roasting according to the occasion. Explicitly keep
fictional failures/experiences out of emotion realization. Check the revision
on a fresh invented dataset; do not repeat the initial cases until a favorable
output appears or conceal the negative result.

No production change occurred in this probe, so no runtime rollback is needed.
The baseline source snapshot remains the rollback point for future deployment.
The next confirmation must preserve facts/code/formal requests, retain editor
affect and add no production model call; naturalness remains a human judgment.
