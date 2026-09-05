# Stage A: Contracts and Repository

## Goal and hypothesis

Define immutable provenance/lifecycle contracts and a private per-group transactional store. The hypothesis is that deterministic local consolidation can enforce the exact 0.60 eligibility boundary without trusting a provider score.

## Baseline and variable

The baseline has no unified learned-fact owner. The only variable is the new contracts/repository path; runtime, prompts, models, OCR, search, participation, and sending are unchanged.

## Implementation

The stage adds exact enums and bounded DTOs, SQLite schema v1, WAL transactions, idempotent observations, support and contradiction edges, supersession, tombstones, local confidence recomputation, lexical indexing, private diagnostics, export, backup, rebuild, and reset. One third-party observation remains strictly below 0.60; independent support or a direct self-claim can qualify.

## Safety and rollback

Stores are group-isolated and private. Historical, expired, contradicted, disabled, deleted, and superseded rows never bypass retrieval gates. Rollback is removal-only: disable all runtime switches and leave or explicitly delete the inert databases.

## Evidence and limitations

Invented tests cover 0.599999/0.60, nonfinite values, permissions, future schema rejection, idempotency, contradiction, correction, expiry, deletion, and group isolation. This stage does not prove semantic extraction quality on real chat.

## Next gate

Proceed only when repository tests and content-safe repr checks pass.
