# Bot operator and group blocking — 2026-11-10

The user designated one bot operator account (configured privately in `.env`) and
confirmed current-group blocking with an undo command. This implements those
controls directly in the host, with no new model or moderation-model call.

- `/屏蔽 @用户`: operator-only, persistently ignore that sender in this group.
- `/取消屏蔽 @用户`: operator-only, allow new messages again in this group.
- Use a real QQ mention, one account per command. Group owners/admins receive no
  extra rights unless explicitly configured as bot operators.
- The operator may draw beyond five images per day. Content review still applies;
  ordinary account limits, reset time and queue behavior are unchanged.
- Incoming blocked messages do not trigger responses, commands, OCR, local
  archives, new context or learning. Existing histories/memories are not deleted.
- Pending/in-flight replies and media check access again before sending. Access
  revisions prevent block/unblock from reviving older requests. Work already
  handed to an external provider may finish; revoked output is suppressed.
- Blocks survive restart in a private atomic local JSON store. Confirm success
  only after persistence; never reset a corrupt file to an empty list.

No account IDs or private chat samples are copied into this tracked report.
Tests use synthetic identities, mocked provider/QQ interfaces and temporary stores.
Deployment is authorized by the feature request and uses an idle restart, with
counts/health checks and no unsolicited QQ test messages.

Baseline/rollback code commit: `0cf3e32`. To remove an individual block use the undo
command. Full code rollback stops enforcement but retains the local list for later
restoration; never delete group memories or draw usage as part of rollback.

Validation: 374 related regressions passed in 53.36 seconds. After adding the
passive status and cancellation-during-write checks, a focused 80-test suite
passed in 17.17 seconds (overlaps the first run). Compilation and whitespace
checks passed. No paid image/voice calls or live QQ command probes were made.
Deployment evidence: logs/admin-group-blocking-deployment-2026-11-10.json.
