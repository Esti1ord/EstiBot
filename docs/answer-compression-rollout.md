# Model reply compression: activated

2026-10-09 focus update: `6846fe6` now selects the current need before editing
in the same request, consuming a transient focus/reply envelope and sending only
the body. No new call or preset length is added; the existing eight-second editor
deadline and activation settings remain. See
`docs/research/2026-10-09-reply-focus/implementation.md` for the deployed design,
negative prototypes, final checks and independent rollback. Earlier measurements
below describe the prior wording-oriented protocol.

2026-10-09. Initial implementation: `99c7b05`; latency optimization: `e3655a8`.
The user explicitly consented and prioritized reply latency. Compression is now
enabled and effective, with an eight-second deadline, model-owned response length
and no direct character cap. Service health and reverse OneBot connection are OK;
NapCat did not restart and non-target settings are unchanged.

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
- After the keep action and eight-second budget: 170 final related tests passed
  in 18.42 seconds. These overlap the initial matrix and are not summed.
- Final quoted-data boundary regression: 26 compression tests passed in 1.81 seconds.
- Official-provider invented examples: concise 12→12 characters (0.55 s),
  conditional explanation 341→110 (0.87 s), full code 567→482 (1.29 s).
- Conditions/units/scope/uncertainty were checked and the resulting invented code
  executed locally against example and parameter-boundary assertions.
- Only invented questions/drafts were used for those provider calls; no private
  history was replayed and no QQ test messages were sent.
- The exact authored rollback patch reverse-checks successfully, preserving
  unrelated pre-existing workspace work.

Detailed protocol, cases, test commands and limits:
`.trellis/tasks/archive/2026-10/10-09-model-reply-compression/research/implementation.md`.

## Additional latency and model-selected reuse

A paired invented-case check fixed model, question/draft and a 12-second measurement
deadline, changing only the keep-action policy. Necessary code/data (4190 characters)
took 5.43 seconds with full regeneration versus 0.82 seconds when the model reused
the original. Other final-protocol observations were 0.62 seconds for concise prose,
1.06 seconds for repetitive prose and 2.75 seconds for complex steps. Fixture content
checks passed. The two edited cases were slower in this single run; this is not a
universal speedup. Four cases do not establish traffic averages or percentiles.

The extra request remains noticeable for simple chat and complex rewrites can take
longer. Production waits at most the eight-second network deadline, then sends the
accepted draft; local cleanup/scheduling may add minor overhead. No retry or tool
work is added. See the independent archived `research/latency-protocol.md` record.

## Initial activation blocker (resolved)

Automatic approval review rejected the proposed action to persistently enable
compression and reload the bridge. Its stated reason: the extra editing request
would send each real active question and generated draft, potentially containing
group information, to the official DeepSeek destination; the current authorization
did not explicitly cover this additional disclosure to that specific destination.
The initially rejected action was not executed and no workaround was attempted.
The user subsequently explicitly agreed to the extra request. Activation occurred
only after that consent, using the reduced waiting budget.

A subsequent read-only check confirmed service health OK, the previously enabled
native answer agent still active, and compression disabled both in private
configuration and in the running service. At that initial check the script had
only been prepared/compiled. Later successful activation is recorded below;
real-traffic latency/quality improvement is not inferred from invented examples.

## Completed activation after consent

The prepared script `/tmp/qq-hermes-compression-deploy.py` changes only:

```text
DIRECT_REPLY_COMPRESSION_ENABLED=true
DIRECT_REPLY_COMPRESSION_TIMEOUT_SECONDS=8
```

It preserves all other model/credential/group/history/speech/search/vision settings.
The editor sends the active question and already-generated draft only, to the same
configured official direct DeepSeek endpoint. It sends neither the full history
nor the original tools/evidence session and adds no provider fallback. One extra
reasoning-off model call per successful answer is bounded by the existing 8192
output-token limit and the eight-second editing deadline. No answer length is
specified. When no edit is needed, the model may choose a whole-output keep action
that reuses the accepted draft without regenerating the full text.

The script waits for no active reply work, makes a mode-0600 pre-change environment
backup, atomically updates only those keys, and restarts only the bridge. It clears
the service's existing NapCat-restart post hook with an exclusive temporary runtime
drop-in, restores it in cleanup, and verifies health, WS connectivity, effective
editor mode, zero character cap, unchanged NapCat start time and unchanged other
settings. A content-safe report is written only after successful activation.

Post-reload checks confirmed service active/health OK, reverse WS connected,
compression configured and effective, eight-second deadline, model-owned length,
character cap inactive, unchanged NapCat start time, temporary override removed,
original post hook restored, unchanged non-target settings, and private/proactive
speech still disabled. Content-safe report and protected pre-change snapshot:
`/tmp/qq-hermes-reply-compression-deployment/`. No QQ test message was sent.

## Rollback

Disable `DIRECT_REPLY_COMPRESSION_ENABLED` and reload with the same hook protection.
That removes the editor call and restores the existing direct character cap.
Restore only the two changed configuration keys from the protected snapshot,
preserving subsequent unrelated edits. For code rollback, first run:

```bash
git apply --reverse --check docs/answer-compression-latency-rollback.patch
# Reverse the latency patch first, then check/reverse the initial compression patch.
```

Reverse latency changes before the initial compression patch. Preserve unrelated
work; do not reset/revert entire dirty modules.
The new draft/edit data is transient and does not create a new history store.
