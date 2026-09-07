# Phase 01 — Read-Only Contextual Reference Curation

## Goal, Authority and Scope

The user deferred the OCR review for seven days and explicitly requested a new
bounded activity: analyze accumulated group chat and record useful references.
This document and the companion cards are a separate curation phase. OCR
collection remains running; its gates, samples, route and configuration are
unchanged. Seven elapsed days alone will not satisfy its sample or reliability
requirements. No automatic reminder or future autonomous execution was configured.

Baseline: `fd41b92`. There is no treatment, generated candidate comparison,
provider call or runtime variable in this task. The hypothesis is merely that
context-conditioned actions are more reusable than a collection of catchphrases;
this curation does not test that hypothesis causally.

## Archive Inventory and Selection

Read only canonical daily JSONL in the three user-authorized groups, resolving
the configured archive root from the running user service. Ignore legacy monthly
files and retained migration backups to avoid counting a second copy. Files were
checked as regular, current-owner, single-link, non-symlink sources before reads.
No source was modified. No log, prompt, image, provider or sealed fixture was used
as a conversation source.

The inventory contains **21,415 records across 54 daily files**:

| Anonymous group | Daily files | Inbound | Our outbound | Total | Media-bearing |
|---|---:|---:|---:|---:|---:|
| A | 32 | 12,348 | 1,660 | 14,008 | 1,253 |
| B | 7 | 17 | 17 | 34 | 0 |
| C | 15 | 7,217 | 156 | 7,373 | 969 |

The user's nominated peer name matched one sender identity in group A, with
1,735 inbound records. This is archive attribution, not independent verification
of model identity or ownership. Name aliases were masked for inspection; source
text itself remained unmodified. Inbound does not mean human: it includes the
nominated peer and may include other unidentified automation.

An initial preview inspected 45 recent peer messages, followed by **48 context
windows**, not a full semantic reading of all 21,415 records:

- 12 evenly spaced windows in the ordered eligible peer-message sequence;
- 8 evenly spaced windows around our outbound messages, four per larger group,
  plus one small-group tail window;
- 6 targeted expansions around technical follow-ups, correction, preference
  update, tone objection, persona inconsistency and playful criticism;
- 8 length-bounded ordinary-sender windows, four per larger group;
- 8 peer windows selected by uncertainty/conditional cues;
- 5 reply-marked ordinary-sender windows with explanatory/supportive cues.

Initial peer centers were 9–219 characters and excluded obvious agreement,
ranking, budget, profile and ornate-roast markers. Ordinary-sender centers were
21–109 characters, excluded media/mention segments and slash commands. Additional
peer centers were 13–179 characters with uncertainty/conditional cues; human-
candidate reply centers were 13–99 characters with a reply marker and explanatory
or supportive cues. These filters selected inspection centers, not automatic
positive labels. Surrounding turns were still reviewed and could contain excluded
material. Most initial windows had three preceding and two following turns;
targeted expansions were wider. Windows overlap and are not independent trials.

Inspection used bounded text views with URLs, long numeric identifiers and known
sender names replaced. This masking is not sufficient to anonymize every personal
detail, so no displayed text was copied into the tracked deliverables. All saved
cards were manually rewritten as semantic descriptions without identities.

The local session-memory command was unavailable (`unknown command`); existing
research documents supplied historical design context instead. This did not
prevent reading the authorized chat archive.

## Results and Interpretation

Saved **20 cards** in [reference-cards.md](reference-cards.md):
10 conditionally useful components, six counterexamples and four exclusions.
Each useful card records the situation, observation, interpretation, transfer
condition, prohibited generalization and outcome limit. A private source index
links every card to exact original lines with content-integrity digests, without
duplicating their raw contents. Source locators and digests are not tracked.

The strongest actionable observations for later design are:

- Narrow with the follow-up instead of restarting a topic (R01).
- Let newly explicit constraints determine the recommendation (R02), while
  recognizing that a later generic shortlist can still fail (N04).
- For clearly playful turns, a single topical, self-directed move may be enough
  (R03–R06); these examples do not justify mandatory jokes or a copied persona.
- Separate uncertainty from dismissiveness, and correction from invented
  diagnosis (R07–R08, N01, N05).
- Small requests can receive small acknowledgments, but inferred intimacy and
  exaggerated empathy must not become automatic (R09, X04).

There are explicit adverse reactions in the selected tone and recommendation
examples. These justify keeping the failures visible, not estimating population
failure rates. Further questions, laughter, topic changes and absence of objection
were not scored as preference, satisfaction or success. The peer also supplies
counterexamples; it is not treated as a gold teacher.

## Safety, Reproducibility and Limitations

- Documentation only; no prompts, models, decisions, memory stores, environment,
  service configuration or archive contents were changed. No QQ message was sent.
- The private source index lives in the existing ignored archive area, under a
  private directory with a `0600` file. It contains source coordinates and
  integrity digests, not copies of conversations. Do not force-add it to Git.
- To recheck a card, read its private group mapping and relative daily file,
  verify the recorded line's canonical JSON SHA-256, and inspect adjacent turns
  read-only. A mismatch requires re-curation, not silent source substitution.
- This was a qualitative, non-random, single-analyst convenience sample biased
  toward the nominated peer and text that can be understood without media.
- The smaller group cannot support broad generalization. Unknown bot identities,
  same-account consecutive messages and interleaved conversations limit labels.
- Reply and mention targets are flattened into archive placeholders. Adjacency
  does not establish the addressee, dispatch reason, latency, silence decision
  or causal effect. No exact source timing or identity is published.
- Technical facts, biographies, system mechanisms and satirical claims were not
  independently verified. None becomes a background fact or a confidence score.
- These observed examples are exposed development material, not held-out data;
  they must not enter frozen evaluation fixtures or support an A/B win claim.

## Verification, Rollback and Next Gate

Verify all 20 private source mappings against current read-only archive lines,
card/index ID parity, JSON validity, permissions and Git exclusion. Check tracked
documents for private identifiers, source coordinates, URLs, credentials and raw
chat reuse; run scoped whitespace checks. Runtime test suites, lint and typecheck
are not applicable to this document-only change; no broad discovery is run.

Spec review: no executable contract changed. Preserve these observational findings
in this task rather than promoting them into a runtime rule or rewriting existing
research gates. Rollback is removal of this batch's reference documents/index only;
original archives and production are untouched. No removal was performed.

Before a later behavior change, select one observed failure and freeze the relevant
participation, action, addressee and fact conditions. These cards can motivate that
design but cannot authorize production changes on their own. Resume the OCR
read-only gate review after the user's requested interval; do not presume a pass.
The broader root goal remains incomplete.

### Executed Verification

All 20 card IDs match the private index; all 120 references across 13 source files
matched their canonical JSON digests. The private directory/file modes and Git
exclusion passed. Tracked text contained no mapped group IDs, source file
coordinates, source digests, selected service credentials, URLs or complete raw
messages of at least 32 characters. This mechanical scan supplements, rather than
replaces, manual anonymization review. Task context validation passed; no runtime
test or service restart was needed.

The commit containing this new standalone record and its companion cards is the
batch checkpoint; resolve it with `git log -1 --format=%H --` followed by this
document's repository-relative path. No root-goal completion is implied.
