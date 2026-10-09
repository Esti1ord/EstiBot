# Stable account identity across direct dialogue and memory

## Goal
Fix self-mention and participant attribution failures by connecting platform IDs
to one group-scoped identity representation across current messages, recent
history, quoted authors, history search and image provenance.

## Requirements
- Reproduce the reported self-mention mismatch from authorized local records.
- Reuse platform account facts and the existing episodic HMAC speaker key; no
  additional model call, persistent identity database or inferred account merging.
- Self mentions render as @me and are explicitly distinguishable from other bots.
- Same account with renamed/same-name displays has the same canonical label;
  different accounts and groups remain distinct. Stored nicknames are historical
  names, not proof of real-person identity or account ownership.
- Quoted author, current sender, actual mention target and discussed person stay
  separate. Retain all current detail/latency and disabled private/proactive limits.
- Memory speaker filters accept the same canonical account label, including old
  names; reread source eligibility/deletion every call. Do not retroactively bind
  unattributed summary subjects to their source authors.

## Acceptance
- [x] Current self mention survives real structured and CQ-string ingestion.
- [x] Transcript current/history/quotes and verified memory use identical labels.
- [x] Same-name/different-ID and renamed/same-ID synthetic regressions pass.
- [x] Another bot is not rendered as self; forged display strings cannot override
      the platform ID mapping; unknown accounts remain explicitly unknown.
- [x] Memory label filtering and image provenance work without bypassing deletion
      or group isolation. No new provider request, raw-ID diagnostics or QQ tests.
- [x] Focus/compression, transport, memory and quote regressions pass; selective
      commit, exact rollback and safe bridge-only reload recorded.

## Scope
Identity representation only. No schema migration, provider/model switch, fixed
answer length, participation change, proactive/private activation or history replay.
Existing unrelated work is preserved. No unresolved user preference or blocker.
