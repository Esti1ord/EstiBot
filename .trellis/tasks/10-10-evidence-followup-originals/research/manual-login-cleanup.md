# Manual NapCat login cleanup

## Goal and scope

The user explicitly requested removal of all configured automatic login mechanisms while keeping basic native NapCat login. This is an operational cleanup, not a new model or group-behavior experiment. Baseline: QQ was online after manual QR confirmation; both Docker ACCOUNT and WebUI autoLoginAccount were populated. The previously identified bridge post-start container restart hook was already removed.

## Changes

- Removed automatic account injection from both launcher paths, the Compose service, the deployed environment and the environment example. Retained bot identity and OneBot/WebUI authentication credentials.
- Cleared the saved automatic account with the authenticated native SetQuickLoginQQ API using an empty account. Verified both API in-memory state and the persisted WebUI configuration.
- Removed the existing container entrypoint's ACCOUNT/-q branch, retaining the native no-account QQ invocation. Docker environment metadata is immutable and still contains its old unused ACCOUNT value; the entrypoint no longer reads it, and the inspected backend does not read ACCOUNT. Recreated containers receive no ACCOUNT from the updated launch configurations. No container recreation or restart was performed, preserving the current session. No quick-account or fallback-password environment overrides are configured in the existing container.
- Removed the bounded temporary local QR refresh script and temporary WebUI credential handoff file. No helper process is running. Retained the previously requested local manual QR images; these are passive artifacts, not login mechanisms.
- Confirmed the native WebUI frontend matches its original pre-repair snapshot. Retained native manual QR/account login APIs, WebUI authentication, QQ session/device storage and ordinary Docker process recovery. Native optional features remain shipped by NapCat; none are configured by this project to log the account in automatically.
- Documented the native manual login entry point in README. The earlier blank-page report is not claimed fixed by this cleanup.

## Verification and limitations

Passed bash syntax validation and Docker Compose JSON configuration validation. Verified no automatic account/password keys in launcher configuration and no account dispatch in the current entrypoint. Native saved auto-login account is empty. Account status: logged in, not offline. Bridge health is OK, service active, OneBot reverse transport connected and online, zero pending calls. The bridge post-start restart hook remains absent. No QQ test message or model request was sent.

Startup behavior was checked through configuration and entrypoint inspection, not an actual restart; the current already-running QQ process still has its original launch arguments until it exits. This cleanup disables subsequent automatic login attempts without logging out the current account. Optional automatic login could be enabled again by a future explicit operator setting in native NapCat.

## Rollback and records

Pre-change snapshots of the affected startup files, environment, README, WebUI config and current entrypoint are in /tmp/napcat-manual-login-b2bjckcj (private directory). Restore only this change's files or inverse edits to avoid overwriting concurrent work; a saved automatic account must be restored through the native API as well if deliberately rolling back. Do not restart the bridge to restore login. The pre-existing dirty worktree was preserved; no commit was created for this operational cleanup. No credentials, account identifiers, QR payloads or chat contents are recorded here.
