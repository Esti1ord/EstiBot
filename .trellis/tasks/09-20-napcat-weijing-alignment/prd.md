# NapCat and reverse OneBot alignment

Match WeiJingBot's pinned v4.18.13 NapCat image, persisted QQ session, ACCOUNT
quick login, unless-stopped restart, log rotation, loopback WebUI and reverse
OneBot WebSocket (array messages, no self reports, 30s heartbeat, 5s reconnect).
The local bridge runs on the host, so adapt the destination host/port and retain
existing authentication instead of copying an unauthenticated compose hostname.
Add a bounded native reverse WebSocket adapter with correlated API responses and
disconnect cleanup. Preserve the existing HTTP mode as rollback. Do not change
model routes or enable proactive speech. Back up local state before migration;
retain the old container for rollback. Validate the adapter offline and check
live login/connection without sending test messages. Expired QQ sessions may
require operator QR login; do not claim successful login from container health.
