# New account configuration migration

## Scope and authorization

The user requested copying the previous account's NapCat configuration to the
newly logged-in account, then testing in its sole group. This is a bounded
deployment repair, not an OCR or participation experiment.

## Verified baseline and changes

- Authenticated local WebUI OneBot queries confirmed a different account and
  exactly one group before any restart. No group messages were sent.
- Copied all three account-specific configurations: OneBot, NapCat core and
  protocol. Parsed JSON equality with the old account was verified for all
  three. A byte-equality check initially failed because of trailing-newline
  normalization; semantic configuration equality passed.
- Both existing reverse WebSocket clients, Hermes and AstrBot, were preserved.
- Updated private BOT_QQ, NAPCAT_ACCOUNT, TARGET_GROUP_ID and GROUP_IDS to the
  verified new account and group. PROACTIVE_ENABLED remains false.
- Set WebUI quick-login target to the new account; the old account is not the
  startup target. Shared settings and old-account files were retained.
- Backed up the previous environment, WebUI settings and new-account config
  files in the ignored, mode-0700 new-account-migration backup directory.
- Recreated NapCat using the existing compose deployment and restarted the
  user qq-bot service. Its post-start hook also restarts NapCat.

## Results and limitation

The bridge health endpoint returned HTTP 200 with ok=true and the service is
active. However, NapCat rejected the new account's saved fast-login state with
an expired-login-state error after restart and fell back to QR login. WebUI
reported isLogin=false and isOffline=false. The Hermes reverse socket is not
connected. This is not a completed end-to-end migration acceptance test.

The proposed local model test was rejected by the execution approval reviewer
because its prompt construction might transmit private group metadata to the
configured external model provider. It was not executed or retried through an
alternate path. No model success or group send success is claimed.

## Next step and rollback boundary

The user must scan the current QR code again. Do not restart NapCat after that
login merely to test. Reconfirm account identity, unique group membership and
both connections, then perform only the authorized bounded group test. Resolve
approval for external-model metadata before a model-generation test.

Private backups allow restoring configuration, but restoring an expired QQ
session cannot guarantee login. Do not copy old-account identity/session data
onto the new account. No public record includes account/group identifiers,
tokens, QR URLs, private chat content or credentials. No commit was made; this
checkpoint consists of ignored deployment state and this research record.

## Post-login acceptance

The user logged in again and explicitly authorized model testing. No further
restart occurred. WebUI confirmed login and account identity; exactly one group
matched the configured target. Hermes reported connected=true, online=true and
event_errors=0. Both Hermes and AstrBot listener ports had established
connections. Proactive speech remains disabled.

The local model test returned HTTP 200 and the requested fixed success phrase.
An initial request failed locally due to an empty Bearer header; omitting that
header when no inbound token is configured allowed the actual test to run.
Exactly one deployment-test message containing the model result was sent through
the authenticated NapCat OneBot debug API. A returned message ID and get_msg
confirmed the target group and new-account sender.

Generation and sending were tested separately. Real-member mention routing,
native Hermes reverse-WebSocket sending, AstrBot model replies, durable login
persistence and freedom from platform risk controls remain unproven. No source
code changed in this acceptance step. The earlier approval block was resolved
by explicit authorization; the model and group-send tests now passed.
