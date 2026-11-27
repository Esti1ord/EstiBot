# Login recovery after bridge reload

## Trigger, evidence and scope
The user reported that the bot could not reply and requested a QQ login check. Bridge health and its service were active, but authenticated reverse-OneBot status reported disconnected/offline. The deployment uses reverse WebSocket, so absence of the legacy HTTP listener was not itself evidence of the fault. The QQ client container was running but repeatedly reported login failures and QR authorization prompts; the cached QR had expired.

## Root cause and correction
The bridge's user systemd unit had an ExecStartPost command that restarted the QQ client after every bridge health check during startup. Thus the previous bridge reload indirectly restarted the client despite the handoff saying it did not. This was acknowledged to the user, and both phase records preserve the correction. Running process health does not establish QQ login or inbound/outbound transport availability.

The single restart hook was removed after asserting its exact purpose and backing up the unit to `/tmp/qq-login-unit-zsx3_coe/qq-bot.service.before` with private permissions. User-unit daemon-reload activated the configuration change without restarting the healthy bridge. No login credentials, network endpoint settings, persona or reply behavior were changed. Since QQ was already disconnected, one explicit client restart refreshed its login flow and QR. Mobile scan/confirmation was requested from the user; no messages were sent.

## Verification and rollback
User service remains active, and its ExecStartPost is absent after daemon-reload. The container started successfully and generated a fresh QR. QQ recovery must be confirmed by reverse connection plus online heartbeat after mobile confirmation; do not infer login from container running or bridge health alone.

Rollback of the unit modification is the private pre-change backup followed by user systemd daemon-reload. This restores the prior client-restart coupling and should only be used if needed for a specific diagnosed transport issue. Source-change rollback remains the independently recorded incremental patch. No commit created. Account identifiers, raw chat logs, login URLs, QR content and credentials are excluded from this record.

## Confirmed recovery after mobile scan

After the user reported mobile scan and confirmation, the authenticated QQ status API returned success with logged-in=true and offline=false. The reverse-OneBot status reported enabled=true, connected=true, online=true and zero pending calls. Bridge health returned ok=true and its user service remained active. The removed post-start client-restart hook is still absent. The bounded QR refresher detected login and exited. These checks confirm account and transport recovery; no synthetic QQ message or generated-reply test was sent.
