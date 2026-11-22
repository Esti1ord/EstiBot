# A1 request-local information view

`conversation_view.py` projects the final retained `transcript_prompt` entries.
It is not a second history, retrieval, fact or participation owner. No auxiliary
model, background job, database, scene cache or source-reading API is introduced.

- `CONVERSATION_VIEW_ENABLED` defaults to false. With
  `CONVERSATION_VIEW_ALL_GROUPS=true`, every admitted group is enrolled; otherwise
  exactly one valid `CONVERSATION_VIEW_TEST_GROUP_ID` is required. Empty/invalid
  test enrollment never means all groups. Only explicit group events using native answering
  and the live transcript renderer enter. Shadow compilation stays on its original
  path. Do not enable the former F5 flags as a dependency.
- Run the existing budget/quote/eviction compiler first. Wrap precisely those
  retained pieces, keeping role, order, account identity, message ID, time, source
  text, quotation and previous-evidence indices. Source selection retains the
  original character budget. The selected view may add up to 32,000 characters
  of budget headroom for wrappers, capped at 80,000 total; an explicitly larger
  baseline budget gets no additional headroom. This does not read more sources
  or enlarge the native loop's 100,000-character context/round/token/deadline
  budgets. Report the expanded budget only when actually used. If the projection
  still exceeds that budget or the original message limit, return the entire
  baseline, not fewer sources. The compact renderer preserves the selected sources and source carrier, not the original verbose wire bytes.
- `SourceRef` is bound to a host-owned `ViewContext`; aliases are local to one
  request. They are not tool selectors, file paths or durable identifiers. A1 has
  no `read_source` API. Group/source lifetime remains with existing runtime owners.
- Source metadata comes from the host call site, never source-body parsing.
  Unknown individual revision, valid time, event type and provenance remain null/
  unknown. Snapshot presence does not assert validity beyond this request.
  Historical annotations are host records but their untyped strings cannot be
  promoted to structured success/failure events by keyword matching.
- `author_is_self` is platform-account-derived, not name/body-derived. Self-event
  locators include observed own-account messages as well as host notes. Sending a
  notice and generating a valid answer are separate facts; an old message's claims
  about other actions are still unverified utterances.
- Distinguish original messages, memory, tool observations, quoted material and
  candidate interpretations. Persona stays in the unchanged system layer.
  Summaries and past bot text do not become independent facts. No scene hint is
  generated. Actual-at obligation is platform-derived, never name-derived.
- The format-neutral `source_text` travels privately through
  `RenderedPromptEnvelope` / `StructuredPromptText`, including naturalness
  attachment and copy. It is only the already selected baseline projection for
  existing OCR/image-memory deduplication. Never transmit it as an extra message,
  log it or persist it independently. Do not parse escaped prompts to recover it.
- The immutable `view_sources` tuple carries the exact retained `SourceRecord`
  objects alongside `view_refs`, through envelope, structured prompt, naturalness
  attachment and copy. It has no separate persistence or diagnostic rendering.
  Aliases must be registered and unique, all records must share a snapshot, and
  the controller must match its group/current message. Runtime also checks the
  carried epoch against the current request epoch before model dispatch. Never
  recover authoritative metadata by parsing source-body or model-supplied JSON.
- Selected-group source revocation is checked under the existing send lock after
  rate waiting, including quote-rejection retry and generation-failure notices.
  Enrollment is captured before awaits so a mid-request switch change cannot
  release revoked output. This protection must work with F5 intent/guard off.
- Admin `eligible` describes scope/native prerequisites, not proof that a request
  used the view. Actual use is the fixed `conversation_view_v1_direct` prompt
  profile; budget fallback retains `transcript_v1_direct`. No source directory,
  content, account, group, raw epoch or original projection enters passive admin.
  Deployment verification must observe the actual prompt profile/controller
  plan, since a healthy eligible process can still fall back on dense history.

Tests: `test_conversation_view.py`, `test_conversation_view_runtime.py`, existing
transcript/input-optimization and speech regressions. Mechanical parity is not
evidence of semantic improvement; report model comparison and human assessment
separately. Keep the frozen negative studies unchanged; group enrollment follows the explicit rollout switches.

## Authorized all-group rollout (2026-11-09)

The explicit all-group switch preserves per-group persona, history and source
lifetimes. Admin exposes `all_groups`; its scope count is the known registry size,
not an admission ceiling. Voice greetings reuse this scope exclusion. Turning
off the all-group switch restores the single test group without deleting data.
`test_all_group_conversation.py` covers new groups, invalid/private input, master
switches, rollback, independent personas/history and mocked controller sends.

### Validation matrix and examples

| Condition | Required outcome |
| --- | --- |
| All-groups on, valid new group | Controller eligible; own persona/history only |
| All-groups off | Only the retained test-group setting enrolls |
| Master view/agent switch off | No information-view/controller routing |
| Private or invalid group ID | No information view or worker admission |
| Controller source revoked while awaiting | Existing source guard suppresses output |
| All-groups on in admin | `all_groups=true`; count denotes known groups only |

Good: enable `CONVERSATION_VIEW_ALL_GROUPS` while keeping every retrieval bound
by the incoming group ID. Base: switch false retains the test-group enrollment.
Bad/wrong: copy the test group's persona/history to implement global routing.
Correct: call `conversation_view_scope_permits(group_id)` to select the same
pipeline, preserving its existing per-group data owners and source guards.


## Compact source rendering (2026-11-22)

`SourceRecord.prompt_text()` renders a short ref/kind header followed by its body.
Historical bodies are already JSON-encoded once by `source_event`; other bodies
are quoted JSON strings. Do not nest historical JSON inside a second content
string. `prompt_data()` remains the complete internal/handoff representation.
Keep SourceRef scope, epoch, original text, origin references and whole-source
budget eviction unchanged. Omit repeated null/version/expand fields only from
model presentation, never from the authoritative carrier. Unknown provenance is
still unknown. Tests decode actual rendered headers/bodies and compare them with
the unwrapped material, including spoofed metadata inside names/text.
