# Ordered dialogue improvements: deployed checkpoint

User authorization: September 7, continuous direct rollout without a separate
offline effects phase or approval pause at each checkpoint. Prior identity
grounding remains enabled. Three authorized groups retain their previous live
renderers and reply strategies; the old compiler Shadow remains paused.

| Slice | Implementation checkpoint | Immediate rollback switch |
|---|---|---|
| Current-turn focus and conservative author/quote/ambient separation | 156796f | DIALOGUE_FOCUS_PROMPT_ENABLED=false |
| Evidence discipline in local as well as searched dialogue | a69c505 | DIALOGUE_EVIDENCE_PROMPT_ENABLED=false |
| Whole-output empty proactive contribution floor | 787c929 | DIALOGUE_VALUE_GUARD_ENABLED=false |
| Empty-history focus-policy repair | aea006a, spec b0d0b1f | Same focus switch |
| Contextual realization, without hard brevity limits | 184878e | DIALOGUE_REALIZATION_PROMPT_ENABLED=false |

After changing any private switch, restart `qq-bot.service`. Switches are
independent within the existing enabled identity group/rollout scope. Turning
identity off also disables these dependent adaptations. No data migration,
deletion, model/provider change, OCR experiment change or additional generation
call was introduced. Realization/evidence are instructions, not output validators.

## Deployment verification

- All five flags (including identity) are true in the actual running process.
- Bridge health and OneBot online/good passed after each rollout; final service
  is active/running with zero automatic restarts at the recorded check.
- Effective-config adapter smoke executed the exact runtime adapter functions
  extracted from source with the running process environment: three allowed
  groups, six direct/proactive combinations admitted for focus/evidence/
  realization, original renderer/strategy pairs preserved, mismatched frame
  rejected. Events were invented and in-memory; zero provider/send calls.
- Named syntax compilation, bounded pure compiler/helper configuration smokes,
  staged/working diff checks and Trellis context validation passed. New invented
  regressions are committed but were not run as a separate pytest phase.
- Only owned hunks were staged in shared runtime, example environment and test
  bootstrap files. Existing episodic-memory/search/other WIP was preserved.
  Production loads the worktree; this is not a clean artifact certification.

## Live evidence boundary

The corrected bridge-log reader unwraps the logger's `event` object and emits
only fixed event counts. The inspected bounded tail includes old prompt/render/
send records, but no focus/discipline section records or contribution suppressions.
The newest prompt record predates the final running process; no new prompt record
after that process start was found in the bounded tail. Thus these observations
do not establish end-to-end natural reply use or dialogue-effect improvement.

All four agreed bounded code improvements are deployed. Perfect topic splitting,
factual calibration, useful participation and human-rated naturalness are not
claimed. Keep the broader goal and natural-flow review open. Subsequent work
should follow concrete remaining failures, not repeat old experiments or expand
infrastructure merely because natural traffic has not yet exercised a branch.
