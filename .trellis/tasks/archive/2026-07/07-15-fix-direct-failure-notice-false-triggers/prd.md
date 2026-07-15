# Fix direct failure notice false triggers

## Problem

The exact visible notice `没有油烧了谁给我加加油` is intentionally required
when upstream text generation genuinely fails. It is currently also sent when
nonempty upstream output is rejected by the soft naturalness guard, and the
notice is persisted as ordinary bot context where later model calls can echo it.

## Objective

1. Preserve the exact notice for genuine bounded upstream generation failure.
2. Recover a safe nonempty candidate after naturalness-only failure instead of
   mapping it to upstream failure.
3. Do not persist the visible upstream failure notice as bot conversation.
4. Retry an exact successful-model echo of the fixed notice once, within the
   existing provider-attempt budget.

## Non-goals

- Do not change the fixed notice text.
- Do not redesign model routing, timeouts, proactive replies, prompts, search,
  OCR, style learning, or private persisted context.

## Acceptance criteria

- True empty/failed bounded generation still sends exactly the fixed notice.
- A safe nonempty retry rejected only by a soft naturalness rule is finalized
  and sent normally.
- An exact model echo of the fixed notice is retried and a safe second output is
  sent normally.
- A sent fixed notice is not retained as a normal recent bot reply.
- No extra model attempts are added.
- Focused tests, compilation, and `git diff --check` pass.

## Verification

```bash
./venv/bin/python -m pytest tests/test_direct_reply_inflight.py tests/test_naturalness_guard_module.py tests/test_model_output_module.py tests/test_text_transport_http.py -q
./venv/bin/python -m py_compile bridge.py qq_hermes_bridge/*.py
git diff --check
```
