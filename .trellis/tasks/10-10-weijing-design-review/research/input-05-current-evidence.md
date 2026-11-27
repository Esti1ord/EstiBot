# Input optimization 5: expandable current tool evidence

## Goal and baseline

Reduce repeated large current search/page results without destroying the evidence
or forcing another network request to recover omitted text.

## Implementation

PublicResearch retains original successful observations and source captures. Only
the model-facing view shortens long text: search previews at most 1,200 characters,
page previews at most 2,400, sharing an 8,000-character JSON-encoded preview-text allowance
across results. Source/title/date/status remain structured. Projection marks give
the source and saved size. A different already-read page never silently replaces
the snippet promised by a local expansion selector.

`read_evidence(source)` reads this session's saved current result locally;
`previous` continues to select group-bound historical records. Offset and find
work on the saved excerpt, explicitly distinct from remote page offsets. Optional
limit allows 200–12,000 characters; defaults are 2,400 for current and the unchanged
800 for historical. Thus the model can request a complete available excerpt rather
than being forced through tiny pages. Remote page reading remains available.

Local expansions account for JSON escaping before the existing native observation
cap, returning valid JSON and an exact continuation even for quote-heavy text.
No past assistant/tool pairs or reasoning carry-over are erased or rewritten.
Local expansion makes no external fetch or inference-model summarization call;
using the tool still consumes a normal bounded answering round. The original
historical capsule limits and persistent archive format remain unchanged.

## Validation and limitations

New tests recover an omitted negative condition and the complete saved result,
keep originals unchanged, verify no refetch, reject invalid/foreign selectors,
retain an earlier success after a failed recheck, and preserve the historical
storage cap. Current captures are local to one answer session and are not a
promise that the entire remote page was downloaded.

For the invented long-page fixture, the 6,317-character original result remains
available while the default text projection is 2,400 characters. Saved metadata
adds some overhead. Extra local expansions may increase rounds/latency when the
question requires full detail; measure actual requests rather than promising
universal savings. No query veto, tool permission split or relevance score exists.

## Next gate

Check real tool rounds, input bytes/tokens, continuation correctness and retained
negative qualifiers. A request needing full detail must still be satisfiable.

## Shared verification and rollback

Task-entry source snapshots live in the ignored private directory
`backups/input-optimization-20261017-171511`. No source commit was created over
existing user edits. Restore only this phase's changed blocks from that snapshot,
then restart the bot when no reply or nightly work is in flight. Preserve later
unrelated edits and do not restore an entire old environment.

The shared regression run covers generation, editing, participation, account
binding, tools, source attribution, image/forward continuity, transport and UI.
Mocked replies prove transport/invariant preservation, not human naturalness or
real answer accuracy. No raw group messages were replayed to external services,
no QQ test message was sent, and administrator persona files were not changed.

Final combined regression: 645 passed in 33.94 seconds. The guarded bridge
restart and live online/editor/routing checks passed. See
[input-optimization-rollout.md](input-optimization-rollout.md) for the exact
reproduction command, aggregate measurements and the retained upstream limitation.
