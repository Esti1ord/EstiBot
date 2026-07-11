# Switch primary text and OCR models

## Goal

Update the active `.env` model selections so direct HTTP text generation uses `gpt-5.6-sol` and primary OCR uses `gpt-5.5`.

## Requirements

- Set `PRIMARY_MODEL=gpt-5.6-sol`.
- Set `PRIMARY_IMAGE_MODEL=gpt-5.5`.
- Preserve all providers, URLs, API credentials, fallback models, and unrelated settings.
- Restart `qq-hermes-bridge.service` after the change.
- Verify `/admin/state` reports the requested primary text and OCR models.
- Attempt a minimal primary text API request and record any upstream availability limitation.

## Acceptance Criteria

- [x] The running service reports primary text model `gpt-5.6-sol`.
- [x] The running service reports OCR model `gpt-5.5`.
- [x] Direct HTTP primary status remains configured and ready.
- [x] A minimal primary text API request is attempted and its availability result is reported accurately.
- [x] Service remains active on port `18765`.

## Out of Scope

- Changing providers, URLs, API credentials, fallback models, or application code.
- Changing OCR transport or testing OCR against a real user image.

## Rollback

Restore the previous two model values and restart the user service.

## Verification Results

- `.env` resolves primary text to `gpt-5.6-sol` and primary OCR to `gpt-5.5`.
- A minimal direct HTTP request succeeded with HTTP 200 and response model
  `gpt-5.6-sol`.
- The restarted `/admin/state` reports both requested values; primary and
  fallback HTTP configuration readiness remain true.
- The service is active, `/health` returns HTTP 200, and port `18765` is listening.
