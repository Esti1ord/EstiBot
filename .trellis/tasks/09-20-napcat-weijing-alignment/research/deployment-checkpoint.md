# Deployment checkpoint: official installer mirror and preserved session

## Source and downloaded artifact

The official NapCat Shell installation page points to NapCat-Installer.
Installer commit dc414ee6cff988b137ee8636caebdcd68288e64d lists Docker proxy
hosts, including docker.1ms.run. Pulling the pinned v4.18.13 image through that
listed proxy succeeded after direct Docker Hub connections timed out.
The image was tagged locally with the original deployment repository name.

The embedded NapCat.Shell.zip SHA-256 exactly matches the GitHub official
v4.18.13 release asset:
85bb5b889caa61a5e671bf1b07ddb27d8b0a69f5a68016a3480aeff2ae220d03.
This verifies the NapCat archive, not a signature for every image layer.
The bundled QQ version is 3.2.30-50969.

## Applied migration

The old container was stopped before a private, permission-restricted tar backup
of QQ state, NapCat config and .env was created and archive-list verified.
The old container remains stopped under a rollback name, with automatic restart
disabled. No account state was deleted. Existing persisted directories are mounted
into the new compose container. The local launch script selects compose when
reverse WS is enabled, avoiding an accidental return to the previous deployment.

Actual checks: v4.18.13 image running; unless-stopped; 2 GiB cap; 20m x 3 logs;
WebUI published only on loopback; QQ/config mounts retained; one WS client and no
HTTP servers/clients or WS servers; array messages; self reports false; heartbeat
30000 ms; reconnect 5000 ms; private token matches the bridge. Account identity
was copied from the previous container into local configuration without printing
it. Proactive speech remains disabled.

The initial bridge restart failed because its existing ExecStartPost restarts a
container named napcat while that name was temporarily absent. Creating the new
container before restarting the bridge resolved this ordering issue. The service
is active and /health returns ok.

## Validation and remaining human step

26 focused tests passed before rollout; shell syntax and diff checks passed.
At this checkpoint NapCat requests QR login. The transport status is enabled but
not connected/online; no post-migration old-version marker was observed in the
bounded log window. QR authentication is required before confirming live OneBot
heartbeat and account online state. No test message was sent to QQ. Do not equate
container health or a successful offline test with completed account login.

## Post-login confirmation

After the operator reported successful QR login, the authenticated live transport
reported enabled=true, connected=true, online=true, pending_calls=0 and
event_errors=0. Bridge health returned ok. The v4.18.13 container is running with
restart_count=0, and the actual bridge process still has proactive speech disabled.
This confirms login and the reverse WS heartbeat path. No synthetic QQ message
was sent; live outbound delivery and long-term stability are not claimed by this
point-in-time check.

## Rollback

Private backups are under the ignored napcat-data migration-backup directory.
The exact container rollback suffix matches its backup-directory suffix. Stop
the new container before any restore; restore the backup's config, environment
and QQ state; retain the new container under a different name; restore the old
container name and restart policy. Restart the bot in HTTP mode and the old
container. Never run both containers against the same account or state at once.
Restoring old software may reintroduce QQ's old-version rejection.
