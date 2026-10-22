# Phase 5A / M2: one-shot redirect recovery

Entry downloader rejected 302/307 and recovery excluded that fixed failure. Add
these two observed recoverable statuses to the existing resolver eligibility.
Keep one initial GET, one opaque-file get_image and at most one new GET under
the same asyncio download timeout and scheduler fetch slot. Never follow or even
consume Location. New URL goes through the same scheme/size/type/auth owner.

153 regressions pass including 302/307 success, cross-origin auth isolation,
malicious Location ignored, second redirect termination, protocol failures,
unchanged/missing URL, opaque-ID/path guard, deadline/cancel, HTTP/WS resolution,
runtime OCR, scheduler, download and preprocessing. Other redirect statuses
retain their old result pending evidence. No semantic model/threshold/grace,
cache scope, prompt or proactive change. No live requests or deployment/commit.
See verification.json and reverse-checked implementation.patch.
