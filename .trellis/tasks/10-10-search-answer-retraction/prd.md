# Search answer retraction provenance

## Goal
Investigate the latest false search retraction and preserve actual per-answer tool status across direct transcript turns.

## Requirements
- Preserve administrator persona and model-selected reply length.
- Retain an allowlisted search status only on successfully sent native direct replies in existing group-local context storage.
- Render tool status separately from assistant prose; received results do not prove the claim true.
- A new failure or missing historical observations never proves an earlier search did not run or earlier claims were fabricated.
- No extra model calls, outbound history, forced searches or provider changes.

## Acceptance Criteria
- [x] Mocked direct send retains status; failed/suppressed sends do not.
- [x] Context roundtrip and transcript eviction preserve attribution and status association.
- [x] Old records and foreign account metadata never produce invented provenance.
- [x] Existing answer/editor/transcript regressions pass (338 related tests).

## Technical Notes
Local log review confirms successful prior retrieval, followed by a retraction whose editor kept the draft unchanged. Raw chat, identities and evidence are excluded from task records.
