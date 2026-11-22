# QQ face rendering at the reply boundary

## Cause and scope

Private runtime inspection confirmed both final prose and send_text emitted
readable QQ-face labels. The shared sender accepted the reply successfully but
wrapped the entire body in a text segment. This is a transport representation
bug, not a provider/NapCat failure or a reason to change persona or speech policy.
No private source identifiers or message bodies are retained here.

## Implementation

Reverse the existing message_content.FACE_NAMES table in outbound.text_segments
and render known labels as native face segments. Add the standard face-covering
entry (264) to the existing table. reply_actions.segments uses that helper for
both main-model final prose and send_text, including quote-rejection fallback.
Long-reply forward cards preserve faces and dedup keys now include their IDs.
Unknown labels remain readable text; arbitrary CQ text is not executed.
Original accepted prose remains in context and receipts. No prompt changes,
provider calls, new switches or message resends are introduced.

## Verification

140 tests passed in 19.96 seconds:

```sh
LD_PRELOAD=/home/roxy/qq-hermes/deploy/sqlite/.runtime/libsqlite3.so.0 \
venv/bin/python -m pytest -q --tb=short tests/test_outbound_faces.py \
  tests/test_outbound_module.py tests/test_reply_actions.py \
  tests/test_text_sending.py tests/test_long_reply_forward.py
```

New regression coverage exercises native segment payloads for final/tool replies,
short/forwarded output, history preservation, quote fallback, distinct face dedup,
adjacent/unknown labels and literal CQ. All QQ/model I/O is mocked; no synthetic
message was sent to a real group. Actual QQ client rendering still awaits natural
traffic after deployment. Existing unknown names are not guessed or discarded.

## Rollback

The scoped implementation commit can be reverted and the bot service restarted.
This restores literal-body delivery without changing configuration or stored
history. Do not revert unrelated working-tree changes.
