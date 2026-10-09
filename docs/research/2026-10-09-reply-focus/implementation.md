# Current-intent reply editing and addressed-turn anchoring

2026-10-09. Baseline: e8f24e11338bb6a7aca8c87aadb523b632f635d1.
This work directly addresses the user's current reply-focus and excessive-detail
complaints; it does not change participation or speech eligibility.

## Diagnosis and reference

Authorized local same-group question/context/reply inspection found reactions
expanded into tutorials, recommendations repeating explicitly excluded options,
unrelated old-topic material inserted into image banter, and direct results buried
in broad classifications or background. Actual post-activation successful editor
events numbered 18, with median 1539.5 ms and maximum 2340 ms. Many made only small
lexical reductions; one long analysis was unchanged. This is a local snapshot,
not a representative traffic benchmark or a factuality audit. No raw chats, group
identifiers, runtime prompts or private evidence are recorded here.

WeiJing reference commit fdca9715f31f11cae19c2ccbabec1d8da948d7c5: inspect
qqbot/core/prompt.py build_tail/build_history, config/prompts/reply_final.txt,
tone_rules.txt, tone_reply_note.txt and config/personas/default.yaml.example.
Transferable patterns are a final addressed-message anchor, background-only
history, preserving actual role turns, interpreting banter in context, and
stopping after satisfying the message. The example persona also has a fixed
length and formatting policy; those are deliberately not adopted because the
user requires model-selected detail. The reference is source design, not proof
of another deployment's settings or output quality.

## Implementation

- Native answer policy selects the current need, gives the requested result first,
  retains necessary support, adds only new/corrected follow-up content and respects
  excluded recommendations. It avoids a mandatory background/analysis/summary/
  closing-question template and preserves genuinely detailed responses.
- Merge native policy into the existing first system message without mutating the
  caller's messages. Place auxiliary image/link/tool metadata before the current
  task on structured and compatibility paths. Transcript tail reinforces current
  intent without rewriting history or dropping quote attribution.
- The existing one-pass editor now selects focus before reply inside one JSON
  response. Question and draft remain the only runtime input data; task is a fixed
  bridge instruction. No history, quotes, tool evidence or image bytes are added.
  The focus is a description of the current need, not a reasoning trace. It is
  transient, never logged, guarded, stored or sent; only the extracted reply goes
  through existing guards, finalization and delivery.
- Validate exact focus/reply keys and types. Malformed, fenced, empty, truncated,
  unsafe or failed edits keep the accepted draft. A reply containing the whole
  keep marker reuses the draft. A legacy whole-response marker is also safe; other
  plain output is rejected to prevent internal intent leaking into chat.

No response word/character/paragraph target, shortening ratio, deterministic
intent classifier or extra planner/provider call is introduced. Official endpoint,
reasoning-off editor, eight-second deadline, no retries, no new fallback, generation
resource limits, group isolation, deletion and credentials boundaries remain.
Private and proactive speech remain disabled. Deployment changes no environment
values and reloads only the bridge with its NapCat-restart hook temporarily cleared
and restored. No QQ test messages or private provider replay are performed.

## Validation and negative evidence

Separate prototype.md and task-framing.md retain failed/mixed protocols and their
reports. Final focus-envelope-report.json records a single confirmation of ten
fixed invented drafts: six editor cases and four previously generated drafts.
All narrow final checks passed, including exclusion/irrelevant-branch removal,
quantities/conditions/unknowns, byte-identical complete code/data, quoted referent
and detailed cost formula/choice. Manual review checked actual content too.
Checks are fixture-specific, not a model self-score or universal quality proof.

Editor observations were 0.709–2.254 seconds, with no timeout/retry. This was not
a concurrent paired traffic benchmark. In the preceding production-reasoning
generation comparison, three of four treatments were 0.613–1.425 seconds slower,
and one was 0.491 seconds faster. There is no claim of a universal latency gain.
No new call is added; existing editing network waiting remains bounded at eight
seconds, then the original is retained. Some necessary prose can still be verbose;
model-selected focus is not a proof of minimality or factual correctness.

Final regression command (232 passed in 20.25 seconds):

```bash
./venv/bin/python -m pytest -q tests/test_reply_focus.py tests/test_reply_compression.py tests/test_transcript_prompt.py tests/test_answer_agent.py tests/test_direct_answer_budget.py tests/test_direct_answer_preservation.py tests/test_dialogue_memory_context_repair.py tests/test_direct_reply_inflight.py tests/test_search_reply_module.py tests/test_admin_routes.py tests/test_proactive_module.py
```

Compilation and scoped whitespace checks also passed. The wider repository has
pre-existing dirty changes and known unrelated failures; it is not claimed green.
The fixed invented cases and authorized-only provider reproduction live in
evaluate.py. Run it explicitly with --live; it fixes the pre-change source commit,
uses eight-second editor/30-second generation measurement deadlines, production
generation reasoning and writes content-safe aggregate reports plus invented
outputs to a fresh temporary directory. No live comparison is run on import.
Earlier protocol results are preserved rather than retuned or relabeled.

## Rollback and follow-up

The exact authored change patch is docs/reply-focus-rollback.patch. First use
git apply --reverse --check, then reverse only this patch and reload the bridge
with NapCat hook protection. It preserves pre-existing workspace edits and does
not toggle existing compression activation. Runtime staging applies only the
authored delta against the saved worktree baseline, not the whole dirty file.

Follow-up gate: inspect new real same-group question/reply pairs for current-need
coverage, irrelevant branches, repeated excluded recommendations, required detail
retention and actual generation/editor durations. Do not infer production success
from these invented examples or introduce another planner call without evidence.
Deployment and commit evidence are appended below once available.

## Deployment checkpoint

Implementation commit: 6846fe6. The bridge was reloaded after confirming empty
reply queues/workers and no inflight direct/proactive work. The content-safe
report at /tmp/qq-hermes-reply-focus-deployment/report.json confirms health OK,
reverse OneBot WS connected, environment and answer-agent/editor settings exactly
unchanged, private/proactive disabled, NapCat start unchanged, temporary runtime
override removed and original post hook restored. No live QA message was sent.

The reproduction script also completed an offline smoke with 28 mocked provider
requests, no environment reads and zero real provider requests. Final strict
parser checks and rollback reverse-check passed. Diff whitespace checks exclude
the rollback patch's required blank context lines; source/spec/tests/other records
passed. Existing unrelated workspace changes remain untouched. No new real-traffic
quality or latency claim is made at this deployment checkpoint.
