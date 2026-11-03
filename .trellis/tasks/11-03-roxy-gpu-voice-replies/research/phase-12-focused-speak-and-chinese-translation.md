# Phase 12 — Focused speech requests and Chinese translation

## Goal and baseline

User requested attached command content as the primary question, a 30-second
maximum utterance and Chinese content after each voice. Baseline is commit
5246a1d: contextual bare /speak, Japanese only, one running plus one waiting,
60-second audio cap, record-only delivery. This is an explicitly requested
feature extension, not a participation or quality ablation. No quality gain is
claimed from mocked tests.

## Implementation and contracts

- Match /speak at a whitespace boundary, preserving argument case/newlines.
  Bare command keeps contextual choice; arguments become the current question
  throughout target selection, prompt assembly and answer/tool execution.
- The existing answering model generates voice_script plus voice_translation in
  one turn. Translation is the complete Chinese meaning of the final Japanese
  utterance, not an independent answer or the unsent ordinary draft. Script
  revision without an updated translation is rejected. Changing to text clears
  both fields. Existing bounded control repair remains available.
- Prompt aims at about 20 seconds, usually 60–90 Japanese characters. Client WAV
  validation and actual GPU PCM accumulation share MAX_AUDIO_SECONDS=30,
  including the existing leading silence. Overlength work fails with a short
  notice; no truncation, speed change or extra shortening model loop.
- Check both script and translation before synthesis. Following a confirmed
  voice receipt, send the Chinese translation quoting that voice ID through
  the existing sender. Each actually confirmed message has its own history ID.
  Reset the synthesis transcript context before text dispatch.
- Preserve Japanese-only speech, gain, pacing, allowlist/controller exclusion,
  private/proactive switches and global one-active/one-waiting capacity. The
  job owns both sends. Existing group epoch/access/recall guards apply again to
  translation. Failed or uncertain text dispatch never replays voice or retries
  text. No extra group broadcast or repeat deployment greeting is authorized.

## Verification

321 focused tests passed (29.46 seconds): speak, voice/service/client, reply
control/answer loop, stat, greeting/private probe, commands, direct inflight,
archive/outbound/queue/watchdog. New cases exercise command arguments reaching
all current-question owners; empty/bare/multiline/boundary parsing; required and
revision-paired translation; 29.999/30/30.001-second client/service boundaries;
ordered voice/text receipts; transcript context reset; failed/uncertain/missing
translation receipts; recall after voice and under the translation send guard.
A further 52 voice tests passed after adding actual engine PCM accumulation
boundaries, including a 30-second body rejected when leading silence pushes it
over the cap (325 distinct relevant tests across focused runs, including native mention arguments). Compile/diff
checks and a no-send real model/GPU check are recorded below. Tests use invented content and do not establish translation fidelity
or naturalness for all live group conversations.

## Privacy, rollout and rollback

Only existing current-group context and configured model routing are used.
Japanese alone reaches loopback GPU TTS. Chinese translation intentionally
becomes a visible same-group message after voice. No raw chat, prompts, IDs,
credentials or generated private content belong in this record. Diagnostic
artifacts remain in ignored local runtime storage.

Restart speech and bridge services for rollout; existing enrollment is reused.
Disable VOICE_OUTPUT_ENABLED and restart bridge for immediate feature rollback.
Reverting this phase returns the prior command without undoing unrelated local
changes. Commit identifier is available from this document's introducing commit.

## Limits and next gate

Actual duration is guaranteed by rejecting overlength audio, not estimated from
character count. Japanese language and Chinese equivalence rely on the answering
model. Two platform sends cannot be atomic: a confirmed voice may lack text if
recall/access changes, timeout or transport failure interrupts the second send.
No automatic resend is attempted after uncertain delivery. Human testing of
focused replies and translation remains the next quality checkpoint.

## No-send live check and rollout

One invented focused request used the current group context and configured
answering model: generation 11.670 seconds, 72 Japanese characters and a
47-character Chinese translation. GPU synthesis took 3.424 seconds; measured
WAV duration was 15.060 seconds. Manual inspection found the request was
answered and the Chinese meaning matched the Japanese. This single sample
establishes wiring, not population-level semantic quality. No chat message was
sent by the diagnostic. Compile and whitespace checks passed. The service was
restarted with the shared 30-second bound; bridge rollout completed with a clean shutdown/start and confirmed NapCat
reverse-WebSocket reconnection. Both user services are active; loopback speech
health reports ready=true, busy=false. The one-time greeting remains disabled.
