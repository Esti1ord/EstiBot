# Real-context development review handoff

Date: 2026-10-26. Supersedes the immediate filling request in
`conversation-loop-human-review-handoff.md`; preserves all earlier synthetic
fixtures, generated answers, negative results and C/C1 metrics.

## Reason and scope

The user found the synthetic review conversations too simple and unlike the
test group's interactions, and explicitly requested selection from locally
saved real conversations. This authorizes local inspection and preparation of
human review material. No new external model requests, replay, deployment or
group messages were made.

This is a development-material correction, not a new controller treatment or
an accepted behavior improvement. Real scenes do not replace the inputs of
the already completed synthetic C/C1 comparison. Historical bot outputs are
not newly generated candidate/control answers.

## Selection and artifacts

Inspected the configured speech-test group's recent daily archives and their
source-bound relationship supplements. Selected 24 scenes across three days:
ordinary reactions, humor and opinions, direct invitations, references to the
bot in third-person discussion, multi-person topic changes, identity and quote
resolution, emotional conversations, requests to stop, and information-dependent
follow-ups. Selection is purposeful, not random or prevalence-representative.
Some scenes share an episode; they are not independent statistical trials.

- Each scene retains 9–73 preceding messages, 585 context rows across cases
  including overlaps, plus the focal original message.
- All focal mention relationships are available; 13 are verified platform
  mentions of the bot. Names alone are not elevated to an obligation.
- Earlier quoted originals are supplied separately when available. One missing
  reference occurs in two related scenes and remains explicitly unavailable.
- 21 scenes include a later archived bot utterance for optional historical
  review; three do not specify an output. No output is not a model-silence label.
- Messages arriving after the focal turn are separated from predecision input.
  Archive order alone does not prove dispatch or causal reply binding.

Local ignored directory: `reports/conversation-real-context-review/`.

| File | Purpose |
| --- | --- |
| `review.md` | Readable source conversations; historical continuation in collapsible sections |
| `review.json` | Sole editable human-label entry, keyed by case ID; no conversation duplication in the form |
| `README.md` | Chinese reading and filling instructions |
| `cases.json` | Machine-readable original context, focal turn, quote metadata and separate historical observation |
| `source-manifest.json` | Local original-file, line and fingerprint provenance |
| `build.py` | Local projection only; preserves existing human fields on a compatible rebuild |

The earlier synthetic review directory now points to this filling entry without
overwriting its evidence. No human judgments, acceptable actions, known facts,
naturalness scores or preferred utterances have been filled by the assistant.
Topic headings are navigation labels, not correctness annotations.

## Boundaries and limitations

Only one group's sources are used. The export checks recalled IDs and the
existing episodic deleted/disabled-turn overlay, uses fingerprint-bound details,
and applies the existing authentication-secret detector. Private artifacts have
0600 file permissions under a 0700 directory and remain Git-ignored. This report
contains no raw chat, names, account/message identifiers or runtime URLs.

Images/video bodies, past search/OCR results, memory inputs and the original
model's complete prompt state were not replayed. Their absence is visible;
human reviewers may mark insufficient context rather than infer contents or
trust a historical claim of tool use. Metadata completeness is not proof of
visual availability or factual correctness.

These are temporary manual exports, not automatically subscribed to runtime
deletion. Before any later reuse, revalidate original fingerprints, recalls and
forget/disable state; invalidate affected exports and content-bearing comments
when sources become ineligible. Never restore missing source text from these
files or treat them as an irrevocable benchmark copy.

## Validation

Executed the local projection and independent read-back checks:

- 24 distinct focal message IDs and matching case IDs across material, form and
  provenance; all human fields empty;
- all exported originals belong to the selected group and match the current
  archive row fingerprints and text (full supplement text retains archive text);
- earlier context and quote timestamps do not exceed the focal time;
- original failures/odd utterances are not repaired or rewritten;
- JSON parsing, script compilation, private permissions and Git ignore checks pass.

No runtime code changed; the full runtime test suite was not rerun for this
local review-material export. No ordinary-group version, switch, model or
service lifecycle changed.

## Next dependency and rollback

The user can now judge whether each scene addresses the bot, whether to speak,
acceptable actions/addressees, information needs and suitable tone. Reviewing
historical outputs is separate and optional. These real development labels
will inform the next isolated improvement; they do not imply C acceptance,
new candidate wins, a complete fresh confirmation set or rollout approval.
Reading the historical outputs also means these scenes cannot later be claimed
as unseen confirmation material.

Rollback removes this new local projection and its handoff note while retaining
earlier synthetic evidence. Do not discard human work once filled; preserve it
subject to source deletion semantics. Existing implementation rollback remains
`1cae33a5bf219778f6d25a303bf51faeb2e84535` as documented in the C1 report.
