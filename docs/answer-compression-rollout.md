# Model reply compression: prepared activation

2026-10-09. Implementation checkpoint: `99c7b05`.

The user requested model compression after every answer and explicitly rejected
preset answer lengths. The implementation edits every successful direct model
draft before delivery when enabled. It imposes no word/character/paragraph target
or fixed compression ratio; necessary long answers and concise answers can stay
unchanged. Enabled mode bypasses the old direct 3000-character presentation cap
through draft finalization, search output and CQ envelope. Existing generation
token/time resource bounds remain. Ordinary editor failures retain the original.

## Verification

- 371 related tests passed in 30.86 seconds; Python compilation and source
  whitespace checks passed.
- Official-provider invented examples: concise 12→12 characters (0.55 s),
  conditional explanation 341→110 (0.87 s), full code 567→482 (1.29 s).
- Conditions/units/scope/uncertainty were checked and the resulting invented code
  executed locally against example and parameter-boundary assertions.
- Only invented questions/drafts were used for those provider calls; no private
  history was replayed and no QQ test messages were sent.
- The exact authored rollback patch reverse-checks successfully, preserving
  unrelated pre-existing workspace work.

Detailed protocol, cases, test commands and limits:
`.trellis/tasks/10-09-model-reply-compression/research/implementation.md`.

## Activation status: waiting for explicit destination consent

Automatic approval review rejected the proposed action to persistently enable
compression and reload the bridge. Its stated reason: the extra editing request
would send each real active question and generated draft, potentially containing
group information, to the official DeepSeek destination; the current authorization
did not explicitly cover this additional disclosure to that specific destination.
The action was not executed, and no workaround/retry activation was attempted.

A subsequent read-only check confirmed service health OK, the previously enabled
native answer agent still active, and compression disabled both in private
configuration and in the running service. The inactive deployment script was
prepared/compiled only; it has not run. Therefore this record does not claim
production activation or real-traffic improvement.

## Concrete activation after consent

The prepared script `/tmp/qq-hermes-compression-deploy.py` changes only:

```text
DIRECT_REPLY_COMPRESSION_ENABLED=true
DIRECT_REPLY_COMPRESSION_TIMEOUT_SECONDS=12
```

It preserves all other model/credential/group/history/speech/search/vision settings.
The editor sends the active question and already-generated draft only, to the same
configured official direct DeepSeek endpoint. It sends neither the full history
nor the original tools/evidence session and adds no provider fallback. One extra
reasoning-off model call per successful answer is bounded by the existing 8192
output-token limit and the 12-second editing deadline. No answer length is specified.

The script waits for no active reply work, makes a mode-0600 pre-change environment
backup, atomically updates only those keys, and restarts only the bridge. It clears
the service's existing NapCat-restart post hook with an exclusive temporary runtime
drop-in, restores it in cleanup, and verifies health, WS connectivity, effective
editor mode, zero character cap, unchanged NapCat start time and unchanged other
settings. A content-safe report is written only after successful activation.

Consent must specifically cover this additional sending of active questions and
drafts to the official configured DeepSeek API. After consent, run the prepared
script and append aggregate actual results here; before consent do not enable or
reload to activate the editor.

## Rollback

Disable `DIRECT_REPLY_COMPRESSION_ENABLED` and reload with the same hook protection.
That removes the editor call and restores the existing direct character cap.
Restore only the two changed configuration keys from the protected snapshot,
preserving subsequent unrelated edits. For code rollback, first run:

```bash
git apply --reverse --check docs/answer-compression-rollback.patch
```

Then reverse that exact patch if needed; do not reset/revert entire dirty modules.
The new draft/edit data is transient and does not create a new history store.
