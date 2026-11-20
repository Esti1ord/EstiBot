# Long model replies as forward cards

Current threshold: **200 characters**, lowered from 800 at the user's explicit
request after the initial rollout. Exactly 200 stays ordinary; 201 is forwarded.
The original implementation and validation record below retains its historical
800-character setting. The new boundary reuses the same sender and tests.

The user requested a simple all-group implementation and deployment after the
reply-protocol simplification. Baseline: `2c9cf39`. At inspection, the installed
NapCat v4.18.13 bundle implements `send_group_forward_msg`, takes `group_id` and
`messages`, and returns a message ID. Node fields include sender user ID,
nickname and content. No runtime API discovery or new dependency is introduced.

## Implementation

After existing finalization, accepted model text exceeding 800 characters is
wrapped in a single node attributed to the bot's current account. All original
text, paragraphs and chosen reply/@ segments remain inside. The same shared path
handles ordinary final responses and `send_text`. Short text, error notices,
commands and media remain unchanged. No model instruction, summary, waiting
queue or extra provider request is added.

The existing outbound sender selects the forward action for both HTTP and
reverse WebSocket. It retains the same rate lock, cancellation/source checks,
deduplication, quote-rejection handling and send counters. Content-based keys
recurse into nodes so different long answers are not mistakenly duplicates.
Archive the original inner message under the confirmed card ID; recent context
and model-tool receipts still use the full accepted body. Missing message IDs
are unconfirmed delivery; no blind resend or false success. Rejected-quote
fallback remains forwarded after removing the rejected quote/@ envelope.

## Verification and limits

The first focused run passed 56 tests across long replies, outbound transport and
text sending. Coverage includes the 800/801 boundary, byte-preserved content,
real bot identity, HTTP/WS payloads, distinct dedup keys, failed/missing receipts,
ordinary final and tool paths, context retention and uncertain-delivery behavior.
All network/model/send I/O is mocked. No synthetic group message was sent, so QQ
client rendering is not claimed as visually verified. The interface was checked
against the installed NapCat implementation. A larger targeted combined check,
commit and idle deployment verification are recorded below after completion.

Rollback is a scoped revert and idle service restart. The threshold is one
constant in `outbound.py`; source content, memory, model routing and permissions
are unchanged. Unrelated pre-existing runtime/watchdog and provider edits are
excluded from this commit.

Combined verification passed 313 tests with zero failures/errors/skips and
matching JUnit totals, recorded by `scripts/verify-tests.py` under
`/tmp/qq-reply-simplify-forward-20261120-v3`. The initial combined run exposed two
old finalization assertions expecting a plain bubble; these now verify the full
unchanged body inside the node and still require no editor call and unchanged
context text. Compilation and whitespace checks passed.

Implementation commit: `b615e50`. Activated with recipient simplification on
2026-11-20 after an idle queue check. The new service invocation was connected,
online and receiving heartbeats, with zero startup error lines. No real group
test message was sent; QQ-client rendering awaits subsequent natural traffic.
