# Prompt prefix, delivery pointers and saved evidence

Goal: reduce duplicate input and improve reusable prefixes, preserving current
question, quote, participation, role and source attribution. Baseline is the
task-entry working tree; its exact module copies are in the ignored local
quota rollback directory, based on HEAD `df8b33e` with prior user changes.
No source-control commit created during this task.

Separate reversible variables: dynamic account/profile/selected memory blocks
move after chronological history; exact retained human-history message IDs can
replace duplicate delivery previews; historical evidence projects 220-character
source excerpts while the complete stored capsule remains locally expandable.
Unnumbered assistant bodies and clipped/evicted turns retain previews. Long
unmapped previews expose local archive IDs rather than assert unseen text is
visible. Full custom-role history remains reported data, ordinary assistant
history remains unwrapped assistant text. Body acceptance and mandatory outer
@/explicit candidate boolean decisions do not change.

`read_evidence` uses only this session's retained group-bound snapshot. It
preserves retrieval time, original truncation, offset/continuation and find
semantics; it does not call a provider or mark a fresh search. `read_url` still
fetches public pages. Original capsules, archive texts and credentials are not
rewritten. Dropping/deleting a history unit removes it from new sessions'
expansion records. Existing in-flight snapshot/deletion handling is unchanged.

Invented 30-turn/six-finding fixture measured transcript 22210→18160 characters,
catalogue 5440→3144, same-history/changed-account common prefix 1989→11133.
These numbers exclude billing claims; actual hit ratios depend on provider
cache behavior, trigger-specific rules, time, eviction and traffic.

Tests cover stable prefix content, actual body/pointer agreement, clipped and
missing previews, immutable transport/pickle, group isolation, retained-record
eviction, complete local pagination and no fresh-retrieval claims. Existing
quote/short-followup/custom-role, native-answer and provenance tests pass in
the focused regression runs. Full commands are recorded in the deployment note.
No extra summary model, content veto, group permissions or output cutoff added.

Rollback modules together to the local snapshot. Next gate: comparable live
cache/uncached-input/estimated-cost samples plus attribution and followup
quality, before consolidating more current-tool observations or style rules.
