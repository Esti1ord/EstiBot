# Fix OCR and Review Project Design

## Background

OCR/image recognition is enabled in the deployed bridge, and image downloads
succeed, but every Hermes-backed recognition attempt exits with code 1. Existing
unit tests cover the happy path with mocks and provider construction in
isolation, so they do not catch the deployed provider-routing failure.

## Confirmed Failure

- Runtime statistics show successful image fetches followed by primary and
  fallback Hermes OCR failures (`returncode:1`).
- A local diagnostic reproduces the failure. The Hermes CLI reports that its
  forced provider has no API key.
- `build_ocr_provider()` and `build_ocr_fallback_provider()` pass the text
  generation setting `HERMES_PROVIDER` into every Hermes OCR invocation.
- OCR models have their own provider routing. Reusing the text provider couples
  unrelated configuration and prevents Hermes from resolving the OCR model's
  configured provider automatically.
- Hermes may write actionable nonzero-exit diagnostics to stdout, while
  `HermesVisionProvider` currently preserves only stderr for failed commands.

## Goals

1. Make Hermes-backed OCR use OCR-specific provider routing and default to
   Hermes model-based auto resolution instead of the text provider.
2. Preserve compatibility for deployments that explicitly need to force a
   Hermes inference provider for OCR.
3. Return a content-safe, low-cardinality failure reason when Hermes exits
   nonzero, including common missing-credential and temporary provider outage
   cases reported on stdout.
4. Ensure primary failure can reach a correctly configured fallback provider.
5. Add regression tests for runtime provider wiring and stdout-only Hermes
   failures.
6. Update configuration documentation and examples so preferred aliases do not
   silently defeat documented compatibility settings.
7. Review the project for unreasonable design choices and report prioritized,
   evidence-backed findings. Fix additional issues only when they are tightly
   coupled to the OCR fault and low risk.

## Non-Goals

- Changing real API keys, provider URLs, or committed secret material.
- Replacing the OCR subsystem or adding a new OCR vendor SDK.
- Broad refactoring unrelated to the confirmed OCR failure.
- Persisting raw OCR text or provider response bodies in logs or metrics.

## Acceptance Criteria

- Hermes OCR does not inherit `HERMES_PROVIDER` unless an explicit OCR Hermes
  provider override is configured.
- Primary and fallback OCR can select independent Hermes inference providers.
- A Hermes nonzero exit with an actionable stdout-only message produces a safe
  structured error category without exposing the raw response.
- Existing OCR privacy contracts remain intact.
- Targeted OCR/config tests and the full test suite pass.
- README and `.env.example` describe the new OCR Hermes provider override and
  consistent alias precedence.
- The final report lists design findings by severity with file references and
  distinguishes fixed items from recommendations.
