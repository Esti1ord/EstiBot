# Phase 4: Group Culture Style Profiles

## Objective

Add a local, Hermes-independent, confidence-scored and decaying group-culture
style-learning repository. Collect only bounded sanitized features, keep
production injection observe-only until the gate passes, and compile a short
positive style card for social_v2 without copying raw group messages.

## Storage and contracts

1. Add a pure typed `style_learning` package with immutable feature/profile/card
   contracts and no runtime/provider/model/OneBot/Hermes imports.
2. Define a `StyleProfileRepository` interface and a local SQLite implementation
   using Python stdlib. Prefer one database per group under the private group
   directory for isolation, transactional updates, concurrent safety, migration,
   reset, and backup.
3. Preserve read/migration compatibility with current `self_learning.json` v1.
   Legacy automatic samples have unknown speaker diversity and enter only as
   low-confidence coarse signals; manual/pinned/disabled entries preserve their
   intent without exposing raw content to prompts or diagnostics.
4. Store aggregate features and bounded approved tokens, not raw group messages by
   default. Any optional raw retention must be explicit, bounded, disabled by
   default, private, and unnecessary for normal operation.

## Learned group features

- message and sentence length distributions;
- formality/directness bands;
- humor and mild-teasing frequency;
- emoji/laughter and punctuation density;
- code-switching frequency;
- technical-detail preference;
- approved address forms and discourse markers only.

Every feature/token has bounded `sample_count`, `distinct_speaker_count`,
`confidence`, `first_seen`, `last_seen`, `decay`, `source`, and enabled/pinned
state where applicable.

## Runtime requirements

1. Add a bounded extractor invoked after canonical message sanitization. Runtime
   supplies a per-group one-way speaker key; raw QQ/user identifiers never enter
   the database, prompt, logs, metrics, admin output, or cross-group state.
2. Require minimum samples, multiple distinct speakers, and confidence thresholds
   before a learned feature can affect generation. Single-speaker repetition
   cannot become group culture.
3. Apply deterministic time decay and caps. Rare, stale, disabled, or unsafe
   signals disappear or remain inactive.
4. Filter secrets, URLs, CQ/commands, identifiers, sensitive/private content,
   harassment, unsafe tokens, and bot messages before extraction.
5. Compile only an abstract positive style card; never inject statistics,
   confidence/provenance, file names, stored raw messages, or learning explanations.
6. Integrate the card into social_v2's `group_style` part. Current message and
   ReplyBrief override it; stable identity and hard invariants remain unchanged.
7. Add modes `disabled`, `observe`, and `inject`, with production default
   `observe`. Collection and injection can be controlled globally and per group.
8. Learning failures are swallowed into fixed metadata-only counters and never
   block message handling or generation.
9. Reuse/bridge existing admin manual self-learning controls during migration;
   do not create competing manual-memory stores.

## Tests and gates

- Schema creation/migration/versioning, v1 JSON migration idempotence, corruption
  fallback, transaction rollback, concurrent updates, and backup/reset.
- Exact group isolation and no cross-group/speaker correlation.
- Filters for bot, command, URL, CQ, IDs, secrets, private/sensitive/harassment,
  hostile types/iterables, oversized input, and disabled samples.
- Feature extraction boundaries, distinct-speaker threshold, confidence, decay,
  caps, pin/disable/allow/deny precedence, and deterministic card rendering.
- No raw content in SQLite default schema/rows, repr/errors/logs/admin/metrics or
  prompt; database and private paths are not exposed.
- Observe mode changes no prompt. Inject mode uses only qualified features and
  improves style-card fixture fit without changing factual/search decisions.
- Naturalness baseline, strict search evaluator, prompt-size branch gates, full
  suite, compile, shell, diff, and static privacy checks pass.

## Rollback

Switch to `observe` or `disabled` without deleting data. Social_v2 falls back to
its built-in neutral style card. Migration keeps backups and reset is per group.

## Non-goals

- Do not add per-user interaction profiles (Phase 5).
- Do not add ephemeral session rhythm (Phase 6).
- Do not learn from reply outcomes yet (Phase 8).

