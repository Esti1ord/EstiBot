# Phase 2: Private playback preparation — 2026-11-03

## Goal and changed scope
The operator completed driver installation, deferred reboot and selected one
private conversation as the playback test destination. Group rollout is deferred.
This phase prepares the manual probe only; it makes no synthesis/voice-quality claim.
The baseline is default-off group voice with ordinary private events rejected.
The only new capability is operator-triggered delivery of a fixed local test WAV
to one locally configured private peer, followed by receipt-bound recall.

## Design and implementation
The existing NapCat reverse connection is online; its old local HTTP endpoint
does not accept connections. Reuse ReverseOneBot through a narrow bridge router
instead of adding a NapCat listener, container port or second event consumer.
The CLI defaults to GET status. Explicit send/recall commands accept only three
fixed sample names. Recipient configuration stays in ignored local runtime data.
An authenticated loopback-only route validates the existing WAV bounds and sends
one record segment. It does not invoke the model, synthesize from history or
enable private conversational replies.

## Safety, state and rollback
The private per-sample marker is written and fsynced before dispatch. Only a
successful receipt records the nonzero message ID; ambiguous outcomes remain
uncertain. No retries, replacement messages or automatic recall. A second command
or restarted process cannot resend the same sample. Recall requires the saved
message ID and matching configured peer. Public responses omit identities,
audio, token, paths and exception text. Remove the local peer config to disable
the probe. Production group settings remain off. No service restart/reboot or
external message was performed during preparation.

## Validation and limits
- Focused probe, voice and reverse-WebSocket tests: 40 passed, one existing
  Starlette/httpx deprecation warning.
- Existing group-admission/private-rejection regressions: 15 passed. Python
  compilation and git diff whitespace checks passed.
- Read-only live status: reverse connection enabled, connected, online and fresh.
- Actual bot service is enabled and active with its original start timestamp.
- Local recipient config is prepared; all three GPU output samples remain absent.
- CLI status reports bridge_reload_pending, as expected before the updated bridge
  is loaded. The running service was deliberately not restarted.
- GPU synthesis, human listening, actual private delivery/playback, QQ recall and
  NapCat temporary-file retention remain untested. Private transport testing also
  does not establish end-to-end group model selection or history correctness.

## Reproduction and next checkpoint
After the operator reboots/enrolls MOK, verify NVIDIA and CUDA execution, then run
the dedicated local smoke and listen. Check the probe status, explicitly send one
short sample, collect human playback feedback, then explicitly recall it. Commands
are in deploy/voice/README.md. Keep group enrollment deferred. Existing phase-1
evidence remains unchanged. Repository baseline is 56dbcec; implementation commit
is 76e1148. It contains the default-off voice integration and this manual probe;
pre-existing watchdog and other unrelated changes were excluded. Removing the
local probe configuration disables the test entry without reverting group code.
Deployment, GPU and playback acceptance remain pending; the task stays in progress.
