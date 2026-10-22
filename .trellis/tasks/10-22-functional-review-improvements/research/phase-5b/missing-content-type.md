# Phase 5B.1: missing image type header

Synthetic valid PNG/JPEG/GIF/WebP bytes reproduce the missing-header refusal.
After the unchanged bounded byte read, infer only these fixed image signatures
when the response omitted Content-Type. Apply the same operator allowlist to the
inferred type. Explicit non-image headers, unknown bytes and declared/streaming
size excess still fail without exposing bytes. Existing downstream image decode
and preprocessing remain responsible for actual image validity and pixel bounds.
No sniffing override for an explicit header or arbitrary MIME/URL acceptance.

Four valid image fixtures plus rejection/type/size tests pass within the 158-test
media/local/vision/preprocessing/recovery set. No live requests or deployment.
See shared verification.json and implementation.patch; this subitem's diff is
media_fetch.py and test_media_missing_content_type.py only.
