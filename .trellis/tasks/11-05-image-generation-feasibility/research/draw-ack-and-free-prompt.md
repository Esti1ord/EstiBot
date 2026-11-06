# Draw acknowledgment and model-chosen prompts

Date: 2026-11-06. Baseline implementation: `a2f962c`; deployment record: `ccb481e`.
The user requested an immediate receipt and image generation for empty `/draw`.

## Scope and implementation

After synchronous single-flight admission, the worker replies to the originating
message with `任务收到，生成中。` before quote lookup or model calls. The acknowledgment
has a five-second deadline; timeout or explicit send failure does not discard an
accepted job. Recheck source validity after acknowledgment. Busy/duplicate requests
and explicit resend do not receive a misleading generation acknowledgment.

An empty command now follows normal admission. The existing refinement model
chooses a concrete image subject, setting, style and composition. Its output goes
directly to the image API. Failure to invent a prompt produces the normal short
failure notice without an image request. Described requests retain their original
requirements and original-description fallback. No extra model calls, waiting
slots, model/credential changes, history loading or automatic paid retries.

## Safety and rollback

Existing source epochs, group/user isolation, secret checks, byte/pixel bounds,
retention expiry and guarded outbound sending remain in force. A recall during
the acknowledgment prevents subsequent model calls. Revert this document's
implementation commit for the earlier behavior, or disable `DRAW_ENABLED` for
full feature rollback. No private runtime material is included in this record.

## Verification

129 tests passed in 9.15 seconds:

```sh
LD_PRELOAD="$PWD/deploy/sqlite/.runtime/libsqlite3.so.0" ./venv/bin/python -m pytest -q \
  tests/test_draw_command.py tests/test_handlers_module.py tests/test_outbound_module.py \
  tests/test_speak_command.py tests/test_stat_command.py
```

Invented/mock-only fixtures prove notice ordering and request binding, empty prompt
creation, rewrite failure without image generation, busy-drop/duplicate behavior,
acknowledgment rejection/timeout, recall during acknowledgment, and existing
image delivery/manual resend. Compileall and diff whitespace checks pass. No paid
provider call or synthetic QQ send was needed for this change. Creative quality
and actual acknowledgment delivery remain observable through real user requests.

## Deployment

Implementation commit: `cdf297f`. Deployed at 2026-11-06 13:14:19 CST after
confirming no active/queued chat request, active image request, retained image or
pending transport call. Post-restart admin state is healthy; image generation is
enabled and idle, waiting=0. QQ is connected and confirmed online with a fresh
heartbeat, zero event errors and zero pending calls. The service is active with
NRestarts=0. No synthetic group message was sent during verification.
