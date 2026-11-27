# Search retraction provenance repair

## Goal and hypothesis
Separate actual retrieval use from answer correctness when a prior direct answer is challenged. The local incident showed a successful retrieval-backed answer followed by an unsupported claim that retrieval never happened. This directly improves evidence-based correction rather than automatic agreement.

## Baseline and scope
The baseline retained sent assistant prose but discarded its tool status across turns. Native turn metadata correctly described only the current turn, yet the model generalized it to previous turns. The existing editor retained the incident retraction unchanged, so the retraction was generated before editing. Aggregate local review found three successful retrieval observations on the earlier answering turn; the subsequent turn attempted one native tool and ran the public-query model without any subsequent provider-result event. Actual provider payloads were not retained, so successful retrieval alone does not independently prove all answer claims correct.

The sole state variable is per-answer native retrieval provenance. Supporting instructions distinguish search use, missing observations and claim correctness. Search decisions, public query projection, models, deadlines, administrator persona, reply length and participation remain unchanged.

## Implementation
- The canonical search provenance module admits three fixed states from native owner outcomes only. It never parses model prose or treats a received source as proof of truth.
- Successful direct delivery stores the state alongside the existing bot context record. Failed, suppressed and failed-generation deliveries do not. Cache reload normalizes states; legacy records stay unknown.
- Transcript rendering creates separate platform notes for actual self-account answers only. The note shares its answer's eviction key and aggregated diagnostic, preserving assistant bodies, current-question position and the 128-message transport bound.
- Native answer and editor instructions prohibit inventing tool-use history or widening a current retrieval failure into an unsupported retraction of prior claims.

## Boundaries and limitations
Only fixed status strings are newly persisted, in existing group-local recent context. No raw evidence, queries, URLs, identifiers, profiles or extra tool/model requests are introduced by this metadata. Old records are not retroactively annotated from ambiguous logs. Existing private/proactive switches, configured credentials, history scope and persona are preserved.

These are deterministic state/transport tests, not proof that the model will never retract incorrectly. The existing public-query projection still receives only the current public question and current public observations, so elliptical challenges can lack a searchable topic. Missing evidence should now remain unknown rather than become a fabricated admission. Source validity and each disputed date/number still need separate verification. Extra platform text may affect input latency; no live latency comparison or external evaluation was performed.

## Verification
Focused regressions: 91 passed. Expanded related regression matrix: 338 passed in 42.83 seconds. Tests include actual send outcome paths, cache roundtrip, group and foreign-account isolation, legacy/invalid/empty states, two distinct retrieval states, paired eviction, maximum-history transport, native tool failures, answer preservation, editor, attribution, context summarization and direct queue behavior.

Initial new capacity tests exposed duplicate per-note diagnostics, and the old minimum-budget test exposed excessive policy overhead. Both were repaired by aggregating diagnostic units and replacing redundant policy prose; the subsequent focused and expanded matrices passed. Named modules compile and scoped diff checks pass. No real QQ messages or provider replays were used.

## Deployment and rollback
Bridge service was reloaded after checks; systemd reports active and the local health endpoint reports healthy. NapCat was not restarted. Code remains uncommitted in the existing dirty worktree; unrelated edits and the administrator's updated persona were preserved.

The exact incremental code/test patch is /tmp/search-answer-retraction-authored.patch, reverse-checked successfully before reload. The five pre-task affected source files are backed up under /tmp/qq-search-retraction-6wsysjp6. Roll back only this delta and reload bridge; do not restore the entire dirty runtime from HEAD. The added cache field is optional and older code ignores it.

## Follow-up gate
Review naturally occurring challenged answers for accurate tool status, independently supported correction and response latency. Do not claim success from prompt inspection or model self-evaluation, and do not expand public-history export or introduce additional evaluator calls in this repair.
