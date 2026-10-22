# Phase 2B / M1: request-owned reply markers

Entry control reproduces the tail-only removal failure after a human turn.
Goal: every legacy direct reply removes its own marker after any terminal path,
without removing a newer request's marker or recording an unsent answer.

A runtime wrapper allocates an ephemeral UUID and owns finally cleanup. Marker
creation, successful replacement and failure handling use that identity. The
context owner scans both existing deques, preserving order and deque bounds.
Compatibility calls without an ID can only remove an unowned legacy marker.
Model-action decisions still create no marker. No model/send call is added.

Markers are transient: omit them from persisted cache, discard old cached markers
on load and exclude evicted markers before scheduling summaries. No transcript
or durable schema is added. Other requests and groups retain their context.

Event-driven tests cover success, generation failure, suppression, rejected
send, raised send exception, generation/send cancellation, concurrent owner
markers, new human turns, asymmetric eviction from dual caches, repeat cleanup,
cache reload and compaction. Failure notice keeps its body, annotation and sent
message ID; unsent bodies are absent. 157 targeted regressions pass, including
facts, context, direct reply, memory pipeline and reply-action suites. All work
is local with synthetic data and mocked providers; no deployment or live calls.

See verification.json and implementation.patch for the stage-entry rollback.
Reverse-check, compilation and scoped diff checks pass. No commit was created.
Existing summaries already persisted by older code are not rewritten. Remaining
stages and final full-suite audit stay active.
