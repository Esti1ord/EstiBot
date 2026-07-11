# Unify Runtime Model and OCR Configuration

## Goal

Make text generation and OCR model routing easy to change from `.env` while
eliminating the duplicated model-routing parsing between production runtime and
the typed configuration loader.

## Requirements

- Introduce a focused typed `ModelRoutingConfig` as the single parser/source of
  truth for primary/fallback text and OCR routing.
- Production runtime and the existing flat `Config` must consume the same
  `ModelRoutingConfig`; they must not independently resolve model aliases.
- Recommend exactly four daily model-selection keys:
  - `PRIMARY_MODEL`
  - `VICE_MODEL`
  - `PRIMARY_IMAGE_MODEL`
  - `VICE_IMAGE_MODEL`
- Keep matching canonical provider keys adjacent to those model keys. Preserve
  current URL and API credentials without exposing them.
- Keep legacy aliases compatible, but ensure the local `.env` and
  `.env.example` do not set conflicting non-empty aliases that shadow the four
  canonical keys.
- Changing a canonical model key and restarting the service must change the
  actual primary/fallback text or OCR model used by runtime.
- Record the deferred runtime decomposition and dependency-manifest work in a
  dedicated improvement document; do not implement those items now.

## Acceptance Criteria

- Runtime model globals are populated from one `ModelRoutingConfig` instance.
- `config.load_config()` uses the same model-routing instance or loader.
- Unit tests prove each of the four canonical model keys controls the
  corresponding runtime/config field and wins over compatibility aliases.
- Existing URL/API/provider precedence and secret-handling tests pass.
- The local `.env` has one clear model-selection block with current effective
  values and no conflicting non-empty model aliases.
- README and `.env.example` document the four-key workflow.
- Full test suite passes and the restarted bridge health endpoint is OK.

## Definition of Done

- Focused and full tests pass.
- No secrets are added to tracked files or command output.
- Runtime service is restarted and healthy.
- Trellis spec is updated if the configuration contract changes.

## Technical Approach

Create a small immutable model-routing dataclass in the configuration layer.
Its loader owns alias precedence and API-env-name resolution for text and OCR.
The large historical `Config` embeds/copies these resolved values for backward
compatibility, while `runtime.py` assigns its monkeypatch-compatible globals
from the same object. This solves model configuration drift without beginning
the broader runtime/app-context refactor.

## Decision (ADR-lite)

**Context**: A full migration of all 160+ runtime globals into `Config` would
overlap the separately deferred runtime decomposition work.

**Decision**: Unify only the complete model-routing boundary now, using the
four canonical model keys and a shared typed loader.

**Consequences**: Model changes become predictable immediately. Non-model
runtime configuration remains in the legacy global path until the later
app-context refactor.

## Out of Scope

- Splitting the 4,800-line runtime module.
- Adding `pyproject.toml`, requirements locking, or CI dependency installation.
- Changing inbound authentication or internal-network deployment policy.
- Changing provider vendors, API keys, endpoints, or model values beyond
  normalizing their environment-variable family.

## Technical Notes

- Current effective text primary/fallback and OCR primary/fallback values were
  derived from the local `.env` without recording URL or credential values.
- Existing compatibility aliases remain supported for external deployments.
