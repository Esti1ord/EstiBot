# Stage F: Reversible Visible Consumer

## Goal and hypothesis

Allow only eligible relevant facts to influence generation through a bounded, explicitly untrusted prompt section.

## Baseline and variable

The baseline is the exact existing prompt. The only variable is the presence of a non-empty rendered EvidenceBundle. Participation, social action, reply brief, language policy, model route, OCR, search, and sending remain unchanged.

## Implementation

Legacy, envelope, and social-v2 renderers accept the same `background_context`. The section is medium/old-summary priority, untrusted, and bounded independently for direct and proactive routes. It is created only when the consumer gate is active and retrieval produced content; an empty or disabled gate leaves no header or placeholder and restores the original prompt bytes for that section topology.

## Safety, administration, and rollback

Current message, quote, and recent context override background facts. Prompt instructions require direct relevance and current-message conflict precedence. Local/token-authenticated administration supports inspection, enable/disable, fact and subject deletion, export, backup, rebuild, and reset. `BACKGROUND_FACT_PROMPT_ENABLED=false` is the immediate rollback.

## Evidence and limitations

Tests cover all three renderers, trust marking, direct/proactive budgets, empty-gate no-drift behavior, shared Shadow/consumer bundle use, and authenticated admin lifecycle operations. Real conversational benefit must be assessed after production learning and retrieval evidence accumulates.

Final verification on 2026-09-05 passed Python compilation and 267 focused tests spanning the fact repository/service/runtime, immutable dialogue frame, direct/proactive processing, all three prompt renderers, administration, runtime-stat sanitization, and Prometheus metrics. Dedicated regressions confirm that production retrieval uses the exact frozen frame rather than a later-mutated event, cross-group frame mismatch performs no query, both routes propagate the same frame, and a background body reduced to zero loses its title and source/priority scaffolding. The complete repository suite reached 3,295 passing and one skipped test; its 19 failures are pre-existing language-mechanics freeze/artifact state and the unrelated untracked local OCR benchmark importing `subprocess`, so they were retained rather than changed as part of this phase.

## Commit and rollback point

The implementation is frozen at `e76e3c9145b7442c43b0036e018fd6d3d4ebae76`; the initial standalone research record is frozen at `e6e9f8b4a5710a9ee6f29b6812f3264c9f46f243`. `BACKGROUND_FACT_PROMPT_ENABLED=false` is the immediate visible-behavior rollback; the implementation commit is the code rollback reference.

## Next gate

Observe production learning first, then retrieval Shadow, before deciding whether to keep prompt consumption enabled broadly.

## Production deployment state

On 2026-09-05 the user explicitly authorized simultaneous learning, retrieval Shadow, and visible prompt consumption for the complete three-group active registry. After the final restart, local administration reported all three effective switches active for all three groups, an allowlist count of three, content-hidden diagnostics, two healthy stores, one not-yet-created store, four retained facts, one eligible fact, and zero queued candidates. The single eligible fact may enter a relevant bounded bundle; the other retained facts remain below or outside the use gate. Disabling `BACKGROUND_FACT_PROMPT_ENABLED` remains the immediate no-migration rollback.
