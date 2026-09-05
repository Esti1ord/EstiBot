# Stage B: Offline Extractor

## Goal and hypothesis

Convert bounded invented group turns into strictly typed candidate facts while treating all model output as hostile input.

## Baseline and variable

The baseline is no automatic semantic fact extraction. The only variable is a synchronous extractor port intended to run outside the event loop.

## Implementation

The extractor accepts at most twelve turns and 4,000 input characters, requires one exact JSON schema, rejects duplicate keys, Markdown wrappers, extra fields, invalid enums, excessive output, and authentication credentials. `source_ref` and `subject_ref` are distinct so a third-party speaker cannot silently become the claimed subject.

## Safety and rollback

The model proposes observations only. It cannot choose group scope, final confidence, lifecycle, deletion state, or prompt eligibility. Credentials are filtered before extraction and again before observation persistence.

## Evidence and limitations

Invented tests cover valid self-claims, third-party claims, malformed JSON, duplicate keys, secrets, source/subject mapping, provider errors, and private repr. No raw model result is retained in passive evidence.

## Commit and rollback point

The implementation is frozen at `e76e3c9145b7442c43b0036e018fd6d3d4ebae76`; the initial standalone research record is frozen at `e6e9f8b4a5710a9ee6f29b6812f3264c9f46f243`. Disabling learning removes the extractor from the runtime path; the implementation commit is the code rollback reference.

## Next gate

Proceed when malformed and credential fixtures fail closed and local confidence remains authoritative.
