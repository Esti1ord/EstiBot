# Phase 03: conservative proactive contribution floor

## Goal, baseline and variable

Baseline a69c505 has focus/evidence enabled. Existing output owners already
suppress fallback/SILENT/meta content and substantial repetition, but very short
generic assent survives the repetition minimum. Do not duplicate its similarity
algorithm or broadly classify all advice/jokes as bad.

Single variable: suppress an unsolicited proactive output only when its entire
bounded normalized text matches a small fixed empty-assent/moderation lexicon.
Direct replies are never filtered. Questions, direct addressing, explicit
acknowledgement/repetition requests remain exempt. Emotional support and actual
content-bearing disagreement/advice are outside the lexicon, not guessed away.

## Implementation and boundaries

Extend the existing pure model_output owner; reuse matching normalization.
Runtime applies the default-off value switch plus identity group/rollout gate
after normal finalization and before the existing repeat check. No rewriting,
retry, generation call, pre-search participation score or frozen planner change.
Return through the existing empty proactive output path. Log only a fixed event
type, without content, identifiers, hashes, scores or arbitrary reasons.

## Verification, rollback and limits

Direct rollout is authorized; syntax and bounded pure helper configuration
checks plus live health are sufficient deployment checks, not effect evaluation.
Invented regression coverage preserves ordinary content, explicit acknowledgement,
hostile types, punctuation equivalence and max-input bounds. No artificial QQ
messages. Disable the value switch/restart to retain all previous behavior.

This is a narrow contribution floor, not full social judgment, a semantic
redundancy detector or a ban on short/group-friendly speech. It saves visible
noise, not the already spent model call. Natural suppression rates and missed
useful contributions remain to be observed, with negative evidence retained.

## Results

Implemented in the existing model_output owner and the proactive generation
validation boundary. Static compilation and bounded pure helper smoke passed;
the smoke covered empty assent, requested acknowledgement, content-bearing
disagreement and emotional support. Invented regressions added, not run as a
separate pytest phase. No model or QQ send call was made by these checks.

Enabled the private value switch and restarted. Running flags showed identity,
focus, evidence and value true, realization false. Bridge and OneBot online/good
checks passed. Only a fixed suppression event type is logged when triggered;
no claim of actual suppression count or improved naturalness is made yet.
Previous evidence checkpoint is a69c505; the next record anchors this commit.
