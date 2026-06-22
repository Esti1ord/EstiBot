# Fix Direct Reply Purpose Compatibility

## Goal

Eliminate the historical `direct_reply_error TypeError` pattern caused by direct-reply tests or monkeypatch callers that do not accept the newer `purpose` keyword when `run_hermes_raw` is invoked. The direct reply path should remain robust, content-safe, and observable without turning test/helper signature mismatches into user-visible failure notices.

## Requirements

- Preserve the production `run_hermes_raw(prompt, group_id=None, use_group_session=True, purpose="...")` contract.
- Keep direct reply generation passing `purpose="direct_reply"` and retry passing `purpose="direct_reply_retry"` where supported.
- Handle legacy monkeypatch/test callables that do not accept `purpose` without logging `direct_reply_error` or sending the visible failure notice.
- Avoid masking unrelated `TypeError`s raised inside a compatible callable.
- Add or update focused tests so the historical 12-error pattern cannot recur.
- Keep all logs content-safe: do not include raw prompt, chat text, model output, OCR text, URLs, provider responses, tokens, or API key/env values.

## Acceptance Criteria

- [ ] Legacy `run_hermes_raw` replacement without a `purpose` parameter can complete a direct reply successfully.
- [ ] Direct empty-output retry also works with legacy `run_hermes_raw` replacement and does not surface `direct_reply_error TypeError`.
- [ ] Existing direct reply queue/inflight behavior remains unchanged.
- [ ] Tests cover the compatibility behavior explicitly.
- [ ] `./venv/bin/python -m py_compile bridge.py qq_hermes_bridge/*.py` passes.
- [ ] Focused direct reply tests pass.

## Definition of Done

- Scoped code/test change only; no unrelated user changes overwritten.
- No prompt/logging/metrics raw content exposure added.
- Root `bridge.py` compatibility remains intact.
- No commit unless requested separately.

## Technical Approach

Prefer a small helper around direct generation's `run_hermes_raw` invocation that detects whether the current callable supports the `purpose` keyword before calling it. This avoids relying on catching a generic `TypeError` from inside the callable, and prevents historical test monkeypatch signature mismatches from becoming direct reply failures.

A robust approach is to inspect the current callable signature and omit `purpose` only when the callable clearly lacks a `purpose` parameter and does not accept `**kwargs`. If signature inspection is unavailable, keep the current safe fallback behavior for compatibility.

## Out of Scope

- Changing provider/Hermes CLI behavior.
- Changing direct reply prompt content.
- Changing OCR/media error handling.
- Cleaning historical log files.

## Technical Notes

- Historical log pattern: 12 `direct_reply_error` events on 2026-06-05 with `TypeError: ... got an unexpected keyword argument 'purpose'` from test fake functions.
- Current likely file: `qq_hermes_bridge/runtime.py` around `run_direct_hermes_raw()` and `generate_direct_reply()`.
- Current likely tests: `tests/test_direct_reply_inflight.py` and/or OCR direct reply tests with monkeypatched `run_hermes_raw`.
