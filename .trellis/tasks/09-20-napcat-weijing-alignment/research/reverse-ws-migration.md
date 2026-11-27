# WeiJingBot login and OneBot alignment

## Frozen reference and scope

Reference: Esti1ord/WeiJingBot commit
fdca9715f31f11cae19c2ccbabec1d8da948d7c5. Its compose pins NapCat
v4.18.13, ACCOUNT, persistent QQ/config volumes, unless-stopped, 20m x 3 logs,
2g memory and loopback WebUI. Its OneBot template uses reverse WS only,
array messages, no self reports, 30000 ms heartbeat and 5000 ms reconnect.

## Necessary local adaptations

The current bot is a host systemd service, not the reference's compose bot
service. The target URL therefore uses host.docker.internal on port 18765 with
the same /onebot/v11/ws path. Existing nonempty authentication is retained:
the bridge is host-bound rather than isolated inside the reference's compose
network. Both credentials and expected self ID are required on upgrade.
Persist existing session paths instead of moving or deleting account data.

## Implementation

onebot_reverse_ws owns one authenticated connection, 64 bounded pending RPCs,
128 queued events, random echo correlation, total RPC deadlines, disconnect
cleanup and sequential event processing separate from the reader. This separation
allows event handlers to await an API response without deadlocking reception.
No payload or exception text is logged. Transport status is token-protected.
ONEBOT_REVERSE_WS_ENABLED defaults false; enabling routes sends through WS.
Both HTTP and WS events use the same existing processing owner. OCR downloads
continue to use image-segment URLs, not the removed NapCat HTTP API.

## Deployment status and rollback

NOT DEPLOYED. Docker Hub pull of the exact reference image timed out; IPv6
connectivity also failed. The official build workflow publishes to Docker Hub
and no official alternative registry was established. Existing NapCat container,
login data and live configuration were not modified or restarted. Deployment
templates are staged only, not automatically applied by start scripts.

Before rollout: obtain the exact official image, stop NapCat for a consistent
private backup of QQ/config and .env, retain the old container under a rollback
name with automatic restart disabled, substitute the existing token in the
private OneBot file, set ACCOUNT and ONEBOT_REVERSE_WS_ENABLED=true, restart
qq-bot and create the new container. Verify bridge health, authenticated WS
status, heartbeat online status and a read-only OneBot API exchange. A revoked
session may require operator QR login; process health alone cannot prove login.
Do not use the old start-napcat-docker.sh unchanged after migration: its pinned
old image and HTTP port setup would undo the new deployment.

Rollback: stop the new container, restore the private configuration/environment
and consistent QQ backup, restore the retained container name/restart policy,
disable reverse WS and restart the bot. Never run both account containers at once.

## Verification

Final focused suite: 26 tests passed (reverse WS, runtime sending, inbound
authentication, outbound HTTP compatibility and media fetch). Covers auth/identity
rejection, shared socket event/RPC flow, replacement connections, heartbeat state,
deadlines, cancellation, capacity and malformed JSON cleanup. Compose config,
Python compilation and git diff whitespace checks passed.
Live login and delivery remain unverified until the image can be obtained.
