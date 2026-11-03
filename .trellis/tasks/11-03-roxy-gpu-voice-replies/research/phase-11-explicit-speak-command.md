# Phase 11: Explicit /speak command and scoped deployment — 2026-11-03

## Goal and approved change
The operator rejected automatic/paired voice selection and requested an independent
/speak command analogous to existing utility commands. The model should choose
what to say from group context and generate Japanese speech. Interpret the queue
requirement as one globally active request plus at most one waiting request; any
further request gets a quoted retry-later notice. The operator explicitly authorized
deployment followed by one greeting voice message in the originally designated
legacy group. The newer controller group is not enrolled.

Baseline implementation is 62d0bd8; phase 10 was design only. Preserve accepted
gain 16 dB with peak limiting, speed 0.85 and 0.3-second lead-in. No combined
text/voice response or automatic voice selection is introduced.

## Implementation
- speak_command owns exact normalized /speak detection, content policy and a
  single global FIFO owner with one waiting slot. Duplicate active/waiting IDs
  are rejected without another generation; upstream event dedup remains in place.
- handlers routes commands before ordinary participation, OCR and learning. Bare
  /speak needs no @. Private prechecks still reject private conversation. Learning
  filters also recognize the command if invoked independently of event routing.
- The worker hydrates the current quote, uses the existing group prompt builder
  and native answer agent with existing model/fallback/tools, and asks the model
  to choose natural Japanese content for this requester and context. Explicit
  command participation bypasses invitation/lottery reasoning without changing
  ordinary-message participation. The model does not read a supplied fixed script.
- Ordinary turns no longer receive the voice schema even in enrolled groups.
  /stat reports command enrollment through the same settings.
- Only the validated Japanese script, unchanged by final cleanup and addressed
  to the requester without model quote/@ directives, reaches TTS. Existing output
  guards and secret checks remain; the command does not run an additional
  translation/classification model. Failure produces a short quoted notice, not
  the unsent ordinary text draft or a stale spoken draft.
- A request owns its slot through model work, synthesis and send. Processing has
  a 120-second deadline, waiting work expires after 150 seconds, and shutdown
  cancels queued/active work. Server single-flight still retains actual GPU work
  after client cancellation; the bridge cannot start overlapping GPU inference.
- Group access/enrollment/source epoch checks apply before provider work and
  after synthesis, plus again under the unified send lock. Recall removes waiting
  requests for that group and invalidates the active result. Uncertain send or
  missing receipt never causes a replacement send. Explicit rejection produces
  one failure notice. Confirmed audio uses existing archive transcript binding
  and stores actual spoken text plus the real message ID in recent context.

## Operator greeting
A small loopback-only bearer-authenticated preparation route sends one fixed
Japanese greeting WAV through the existing group send owner. The local private
configuration fixes the recipient; request parameters cannot choose destination,
content or files. Current group enrollment/access is checked again at dispatch.
An exclusive private receipt marker is persisted before sending and blocks all
subsequent attempts, including uncertain outcomes and process restarts. The
configuration is removed after the authorized send. This is not proactive speech
or an inbound user-message simulation, and does not forge a human chat message.

## Validation
- 272 focused tests pass across command admission, queue, group greeting, private
  probe, voice output, status, reply controls, answer agent, existing command
  routing, inflight replies and archive behavior.
- Another 57-test targeted run passes for command/greeting, existing send/queue
  modules and the pre-existing workspace watchdog. These overlap the prior run;
  do not sum them as independent coverage.
- Covered boundaries include one active plus one waiting globally, overflow quote,
  duplicate request, timeout, expiry, shutdown, recall, disable, changed script,
  private exclusion, no ordinary learning, successful transcript ownership,
  explicit rejection versus uncertain/missing receipt, operator authentication
  and durable greeting suppression.
- Compilation, diff whitespace and systemd unit verification pass.
- Actual native-agent no-send check with the designated group's existing context
  returns a valid 32-character Japanese script in 12.847 seconds. The existing
  configured fallback was exercised after the primary request timed out. The
  response used the existing role/context prompt and two model rounds, no data
  tool calls; no message was sent by this check.
- Resident GPU HTTP synthesis of that script took 1.680 seconds for 6.66 seconds
  of valid audio. Preparing the authorized greeting took 2.894 seconds for 13.74
  seconds of audio. These are single observations, not latency percentiles.

## Deployment and rollback
The existing esti-voice.service template was installed/enabled as a user service;
health reported ready=true and busy=false with zero restarts. Local bridge flags
enroll only the originally designated legacy group. The prior local environment
was backed up in private ignored diagnostic storage before editing. No credentials,
raw history, runtime scripts, recipient identifiers or receipts are committed.

Rollback: disable VOICE_OUTPUT_ENABLED or remove the enrolled group, reload the
bridge, and stop/disable esti-voice.service if GPU resources should be released.
Queue state is deliberately transient and is not replayed after restart. Keep
the successful/uncertain operator receipt; never erase it to retry automatically.
The modified runtime contains unrelated pre-existing watchdog work; that work
is preserved in the working tree and excluded from this phase's commit.

Live reload completed, the bridge and speech services are active, and the existing
reverse connection reports online. The authorized 13.74-second greeting returned
a successful message receipt. Its outbound archive row contains a record segment
and synthesis transcript without binary audio. The local greeting config was then
removed, disabling the operator route; the private durable receipt is retained.
The old bridge process waited in application shutdown until the existing 90-second
systemd stop timeout and was killed before restart; the new process initialized
normally. This exposes a pre-existing background-shutdown limitation and is not
reported as a clean graceful stop. No unrelated shutdown redesign was attempted.
Further natural /speak quality/latency feedback remains an observation checkpoint,
not permission to expand groups or proactive behavior.
