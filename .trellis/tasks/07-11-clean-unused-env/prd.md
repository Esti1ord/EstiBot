# Remove Unused Local Environment Variables

## Goal

Reduce the gitignored local `.env` to variables that currently affect bridge,
script, NapCat, Hermes, or external-provider behavior, without changing the
effective runtime configuration.

## Requirements

- Remove empty compatibility aliases and empty optional variables.
- Remove non-empty values that parse to no effect.
- Remove explicit values equal to stable code defaults when omission produces
  identical behavior.
- Remove OCR HTTP URL/API settings that are ignored while the active OCR adapter
  is `hermes`.
- Preserve every active model/provider route, OneBot setting, behavior override,
  and external Hermes/search credential variable.
- Do not print, commit, or copy secret values.
- Restart the bridge and prove the effective runtime behavior digest is
  unchanged.

## Acceptance Criteria

- `.env` contains no empty assignments.
- The four canonical model slots remain present and non-empty.
- Active provider/URL/API routes remain semantically unchanged.
- Runtime behavior fields match the pre-cleanup digest.
- Bridge service restarts and `/health` returns OK.
- `.env` remains gitignored and no tracked file contains secrets.

## Definition of Done

- Local `.env` is compact and behavior-preserving.
- Focused configuration tests pass.
- Service is healthy after restart.

## Technical Approach

Classify keys using runtime/parser references, active provider mode, parsed
values, defaults, script usage, and indirect API-key references. Delete only
keys with a demonstrated no-op reason. Preserve unknown non-empty integration
variables conservatively.

## Decision (ADR-lite)

**Context**: Repository string search alone cannot identify variables consumed
by Hermes or indirect `*_API_KEY_ENV` references.

**Decision**: Treat non-empty integration/credential variables as used unless
their active route demonstrably ignores them. Empty aliases, invalid parsed
values, and exact-default overrides may be removed.

**Consequences**: The file becomes much smaller without risking external tool
breakage. Future provider changes may require adding provider-specific URL/API
variables again.

## Out of Scope

- Rotating exposed credentials automatically.
- Changing model, provider, OCR, proactive, or context behavior.
- Editing `.env.example` or application code.
