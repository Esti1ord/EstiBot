# Answer quality phase 1: preserve direct answer detail

## Goal and scope

The user approved a phased WeiJing-inspired answer-quality improvement on
2026-10-08. This first phase removes deterministic compression of directly
requested answers. Detail and layout are chosen by the answering model within
the existing output budget. No Trellis skill or task ceremony was used, following
the user's standing preference.

Baseline repository HEAD: `9f8b296f1d91ac6e30189c70d6ca36194c732fbc`, plus the
pre-existing local working tree. The existing local work is retained and is not
part of this phase's change. No private runtime content is stored here.

## Baseline evidence and hypothesis

Read-only production statistics for October 6–8 contained 110 direct attempts.
There were 37 first-pass paragraph violations, 12 detail violations and eight
list violations: 57 style-triggered retries, about 52% of direct attempts.
These aggregate counts establish unnecessary rewriting, not factual correctness
of the original candidates or a measured post-change accuracy gain.

Hypothesis: retaining a usable first answer avoids dropping necessary conditions
and steps during a style-only rewrite, and avoids the associated provider call.
The single behavior variable is direct answer detail preservation, including
layout through finalization. Prompt contents, models, thinking, token/character
caps, tool planners, context windows and all participation policies are held.

## Implementation

- `model_output.assess_naturalness()` applies list, paragraph and detail limits
  only to proactive output. Direct output still undergoes the existing empty,
  meta/control, framing, disclaimer, repetition and stance checks.
- `text_utils.finalize_reply()` accepts `preserve_paragraphs`; runtime's direct
  finalizer enables it. Other callers retain their previous normalization.
- No keyword list is enlarged to decide which questions deserve explanations.
- The current replay is a new standalone synthetic fixture. The old 24-case
  fixture is byte-preserved. It honestly reports a 0.7 failure-detection rate
  under the new policy, because three obsolete direct-style expectations no
  longer apply. The replacement covers those same layouts on both routes.

## Boundaries

Configured provider/token/character limits and the two-attempt direct budget
remain. Existing CQ, transcript, tool-tail and reasoning-block cleanup remains.
Group isolation, credentials, effective deletion and spending boundaries remain.
No historical chat or private image is replayed to a provider. Tests use invented
text, mocked providers/sends and disabled private persistence. Private messages
and proactive speech are not enabled.

The existing hard character cap can still cut an answer; it is explicitly the
next budget phase's variable, not evidence of fully solved completeness.
Non-layout naturalness checks can still request one bounded retry.

## Verification

The relevant regression suite passed **411 tests**. Commands:

```bash
./venv/bin/python -m pytest -q tests/test_direct_answer_preservation.py \
  tests/test_naturalness_guard_module.py tests/test_naturalness_guard_replay.py \
  tests/test_direct_reply_inflight.py tests/test_reply_output.py \
  tests/test_reply_templates.py tests/test_text_transport_http.py \
  tests/test_proactive_speaking.py tests/test_persona_and_commands.py \
  tests/test_generation_service_module.py tests/test_model_output_module.py \
  tests/test_search_reply_module.py tests/test_chat_naturalness_eval.py \
  tests/test_runtime_stats_module.py tests/test_admin_routes.py \
  tests/test_bridge_feedback_learning.py
./venv/bin/python -m qq_hermes_bridge.naturalness_guard_eval
./venv/bin/python -m qq_hermes_bridge.naturalness_guard_eval \
  tests/fixtures/naturalness_guard_replay.json
```

The new 31-case replay initially passed with normal acceptance 1.0, required
failure detection 1.0 and normal repair rate 0. The legacy replay intentionally
returns exit 1 with exactly three changed style cases and the detection gate.
An isolated import of the pre-change `model_output.py` scored the exact same
31-case fixture: control accepted 14/21 normal cases, treatment accepted 21/21;
both detected 10/10 required failures. All seven expanded direct samples changed
from a style retry to acceptance. Runtime tests across four prompt renderers
preserved three synthetic explanations byte-for-byte with one mocked generation,
and a mocked inbound/send/history test preserved a five-paragraph derivation.
`git diff --check` passed. This is mechanical validation, not a blind human
quality result or a measured gain on private production conversations.

Initial verification retained two failures: a new test imported its event helper
from the wrong test module, and an existing HTTP send-error test inherited the
deployment's reverse-WebSocket transport. The helper import was corrected and
the HTTP-specific test now explicitly selects its mocked transport. No production
transport change was made.

## Rollback and next gate

Implementation commit: `4a1c3e2` (`fix: preserve detail and paragraphs in direct
answers`). Runtime was staged using only the five-line phase delta, leaving the
pre-existing runtime edits unstaged. The old replay fixture is unchanged.

Production activation completed on 2026-10-09. The bridge was reloaded once with
its NapCat-restarting ExecStartPost temporarily cleared by a runtime drop-in.
The override was removed and the original hook restored afterwards. Verification
confirmed active service, changed bridge PID, healthy endpoint and a connected
reverse WebSocket. NapCat's start time, private environment, model routing,
limits, memory configuration and routing flags were unchanged. Private messages
and proactive speech remain disabled. No QQ test message or provider replay was
sent.

The first connection verification used the bridge token on a status endpoint
that requires the OneBot token, yielding 401 and an unsuccessful verification
flag. The read-only check was corrected to that endpoint's credential contract;
the connection was confirmed without another restart. No credential value was
printed or stored in this document.

A reverse-apply check passed against the actual dirty working tree for the three
runtime files. To roll back only production behavior:

```bash
git diff 4a1c3e2^ 4a1c3e2 -- qq_hermes_bridge/model_output.py \
  qq_hermes_bridge/text_utils.py qq_hermes_bridge/runtime.py \
  > /tmp/direct-answer-preservation.patch
git apply --reverse --check /tmp/direct-answer-preservation.patch
git apply --reverse /tmp/direct-answer-preservation.patch
```

Then reload only the bridge with the same temporary hook suppression. This does
not reset the repository or overwrite private configuration; do not use a whole
tree reset in this working tree. If the reverse check fails after later changes,
reconcile only these phase hunks before reloading.

At this checkpoint, review natural direct answers for required-condition/step
coverage, correctness, unnecessary verbosity, repair frequency and latency.
Use aggregate production observations without logging source content. This phase
does not claim that longer answers are correct. Token budget/thinking and a shared
tool conversation are separate later variables, introduced after review.
