# Group-local operator moderation

> 2026-11-14: Group-chat command entrypoints are retired. See
> [Action Tools](./action-tools-guidelines.md) for the current model-selected
> interface and all-group confirmed-output completion; underlying owners remain.

## 1. Scope

The user authorized operator accounts, operator-only `/屏蔽 @用户` and
`/取消屏蔽 @用户`, with blocking confined to the command's group. An operator is
exempt from drawing's daily account quota, not content review, group single-flight
or transport/source limits. QQ group owners/admins are not automatically bot operators.

## 2. Signatures

- `BOT_ADMIN_IDS`: comma-separated platform account IDs; default empty.
- `GROUP_MODERATION_FILE`: private JSON file, default `logs/group_moderation.json`.
- `group_moderation.command(event) -> (block|unblock, target|None) | None`.
- `Store.ready()`, `Store.change(group_id, user_id, blocked=...)`,
  `Store.blocked(...)`, `Store.revision(...)`.
- Runtime `bot_admin(event)`, `sender_access_permitted(event)`,
  `process_moderation_command(event, command)`.

## 3. Contracts

Trust authenticated OneBot `event.user_id`, never nickname, quoted sender, group
role or model arguments. Parse only the current top-level command and one actual
at segment. A leading bot mention and reply header are allowed; nested forwards,
plain-text handles, @all, multiple targets and extra prose cannot mutate state.
Protect bot/operator accounts from blocking. Private messages stay disabled.

At group-message ingress, load the local store before any discovery, logging,
archiving, context, OCR, learning or command work. Blocked senders return silently,
including real mentions, /draw, /speak, /stat, /jrrp, daily reports and stickers.
Management commands are deduplicated and handled separately before ordinary
context/model processing, with fixed short result/permission/usage notices.
This is prospective message admission, not deletion of existing history/memories
or a filter on another user's legitimate quotations/history queries.

Capture a per-group/per-user access revision on incoming events. The same admission
helper is checked by media/tool availability and final sends. Direct queue entries
are checked at processing entry and final send; immediate commands check under the
send lock. Block/unblock changes invalidate old captured revisions, so unblocking
allows new requests without reviving older work. Existing external requests are
not guaranteed to be physically cancelled; suppress their later output. Already
generated images follow existing successful-generation quota charging.

Persist only version=1 and group-to-account-list mappings. Load/write off the event
loop, serialize updates, fsync a mode-0600 temporary file then atomically replace.
Publish state/revision after successful persistence; cancellation waits for the
writer and publishes committed state before propagating. Failed saves preserve
old state; corrupt input is never reset. Unavailable storage rejects incoming group
processing rather than silently forgetting blocks. Credentials and raw chat are
not part of this store. Admin status exposes counts/flags only.

Operator drawings skip quota reservation/completion and use `(管理员，不限次数)`
in the successful image suffix; both command/tool entrances share the exemption.
Ordinary accounts retain five daily images across groups and the 08:00 refresh.

## 4. Validation matrix

| Input | Result |
| --- | --- |
| Authorized operator, one valid target | Persist current-group block/unblock; short confirmation |
| Same operation repeated | Idempotent state; clear already-blocked/not-blocked message |
| Ordinary user, even QQ owner/admin | Permission notice; no mutation |
| Invalid target or nested command | Usage notice or ordinary noncommand handling; no mutation |
| Blocked user's direct @ or command | Ignore before content/model processing |
| Same user in another group | Normal existing route |
| Restart | Reload saved blocks |
| Failure during save | No success confirmation, preserve previous state |
| Operator's sixth drawing | Same review/generation pipeline, no quota charge |
| Operator content rejected | No generation despite quota exemption |

## 5. Examples

Good: authorize a fixed platform account and persist block state only in group A.
Base: an empty operator list grants nobody these rights. Bad: accept a nickname,
group role or `@123` text as authority/target, or clear the store on parse failure.

## 6. Tests

`test_group_moderation.py` covers parsing, authority spoofing, isolation, restart,
errors, early blocked exit, revoked queued/in-flight sends, voice/fun guards,
operator quota bypass on both entrances and preserved review. Shared conftest
uses a temporary store and empty admin list so tests never read production blocks.
Retain command, drawing, voice, conversation and group-admission regressions.

## 7. Wrong versus correct

Wrong: add the admin's account to a model prompt and let the model enforce blocks.
Correct: authenticate and persist deterministic admission decisions in the host,
while leaving normal model content decisions unchanged.
