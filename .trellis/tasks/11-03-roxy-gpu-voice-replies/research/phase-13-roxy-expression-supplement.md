# Phase 13 — Group-local Roxy expression supplement

## Goal, baseline and scope

The operator requested extracting useful role-expression principles from a public
Roxy skill into the existing Roxy group. Baseline is the existing complete local
role with the phase-12 voice behavior (commit 0c93337). This is an authorized
role-configuration refinement, not a change to participation, social targeting,
model routing, memory, tools or speech processing. No new runtime engine or skill
loader is needed: existing per-group persona loading serves text and voice.

## Selected material and decisions

Newly written deployment guidance distills professional confidence with humility,
self-respect and concise refusal, context-dependent teaching, relationship-sensitive
warmth, and natural rhythm in both Chinese and Japanese. Short invented examples
illustrate praise, teasing, curiosity and celebration; they are not historical
chat or original-novel quotations. Existing identity, knowledge boundaries,
relationship rules and ordinary brevity remain authoritative.

The public source was reviewed at revision 4dc09150351deae8d914ee5e18a3f64798629340.
The deployment README carries its public attribution separately from the runtime
role. Do not ingest the source dialogue corpus: it mixes speakers and narration.
Do not import lexical scoring, mandatory pronouns, periodic reference rereads,
original-story relationships or uncertain character chronology. No default
reassurance, teaching sequence, catchphrase quota or role classifier is added.

## Implementation and privacy

`deploy/personas/roxy-expression.md` is a reviewed administrator supplement,
appended once to the resolved private role of the designated group. The public
fragment is not automatically loaded globally. Original private role and a
pre-change manifest are backed up in ignored runtime diagnostic storage. Only
the designated role may differ after installation; global base and other-group
role bytes must remain unchanged. No group identifiers, private role contents,
raw model prompts, generated chat or credentials are copied into this record.

The existing loader rereads roles for subsequent turns, with an immutable voice
snapshot for generation/editing. Active turns retain their old snapshot. Existing
voice-only Japanese, 30-second measured cap, Chinese translation and queue remain
unchanged. No extra model calls are introduced in production. No test chat is
sent and no restart is needed for this configuration-only change.

## Verification and known limits

119 existing role/persona/speak tests passed in 12.07 seconds, covering role
selection, group isolation, compilation/editing, private persona management and
voice command behavior. This change adds no implementation-mirroring string tests.
A no-send diagnostic verifies the full candidate survives prompt compilation and
reaches the custom-role voice snapshot. Expected text must account for existing
angle-bracket neutralization of administrator quote examples. Initial diagnostic
attempts stopped locally before model submission while fixing a missing builder
argument and that assertion; neither was a production failure.

Three fixed invented cases cover accepting praise, responding to status-based
criticism, and a Japanese voice response with matching Chinese. Actual outcomes
and installation checks are recorded below once complete. Small-sample human
inspection establishes basic wiring and plausibility, not a measured superiority
to the baseline or guaranteed character fidelity in every conversation.

## Rollback and next checkpoint

Remove exactly the installed supplement to restore the previous role, preserving
any concurrent administrator edits; the private backup can restore the original
only if there were no later edits. Public fragment and records are versioned in
this document's introducing commit. Next checkpoint is user evaluation of normal
Roxy-group conversation and /speak; do not expand to other groups or add another
personality mechanism without a new request.

## Completed validation and deployment

All three live no-send cases passed generation with the complete custom role
present in the voice snapshot. Generation took 21.959, 21.172 and 15.868 seconds
respectively. Manual inspection found natural acceptance of praise, a clear
stance against unsupported seniority-based criticism, and a polite Japanese
response whose Chinese translation preserved its meaning. The final voice was
12.620 seconds, below the existing 30-second cap. This was not a controlled
quality comparison, and the generated responses remain local diagnostic data.

The 1160-character supplement was appended once; the complete deployed file is
4943 characters. Installation checked the original file against its backup,
used an atomic private-file replacement, then confirmed the existing runtime
loader returned the candidate and selected the complete-role branch. A manifest
comparison confirmed exactly one group role changed and all other role/base
files stayed byte-identical. Both bridge and speech services remained active,
and the existing reverse-WebSocket status remained online. No restart, external
skill execution or group test message was needed. Whitespace checks passed.
