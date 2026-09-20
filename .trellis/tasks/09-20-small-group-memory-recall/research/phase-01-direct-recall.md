# Phase 01: direct episodic recall

## Frozen intent and baseline

The user explicitly reprioritized memory, search and images, in that order, and
approved implementation plus small-group simplification. This supersedes the
earlier OCR-only priority, without reopening its frozen experiments.

Baseline: existing per-group SQLite episodes and validated projections; direct
prompt assembly consumes background facts but not episodic retrieval. The new
test group is outside the episode scope, and prompt consumption is off.

Reference: Esti1ord/WeiJingBot fdca971, especially pull-only episodic recall,
separate current context and past evidence, and keeping operational rules small.

## Single behavior variable

Supply local episodic evidence for explicit conversational-history requests.
No search/model/OCR/participation changes. Existing retrieval ranking and
projection validation remain fixed. Broad policy relaxation is not mixed in.

## Design and safety

Use existing prompt switch and active group intersection. No independent Shadow
gate or confidence gate is added. Read one scoped repository; don't restrict
participants to the current speaker or introduce unrelated recent-topic terms.
Current typed frame text takes precedence over mutable compatibility inputs.
Use a dedicated untrusted prompt section; no episode identifiers in model text
or passive logs. Explicitly distinguish empty, ambiguous and unavailable results.
Failures continue ordinary generation. Preserve tombstones and source checks.

## Verification plan

Invented temporary stores exercise actual query results and deletion. Direct
runtime tests check one lookup, scope, frame, proactive exclusion and errors.
Prompt tests cover legacy/envelope/social renderers and untrusted text. Live
checks must distinguish enabled configuration from available learned memories;
no private content or IDs may be recorded here. Test-group send authorization
from earlier messages does not justify messaging any other group.

## Rollback and follow-up

Existing EPISODIC_MEMORY_PROMPT_ENABLED=false disables the consumer. Private
configuration is backed up before scope changes. Search/vision and changes to
recall ranking require separate records and user checkpoint review.
