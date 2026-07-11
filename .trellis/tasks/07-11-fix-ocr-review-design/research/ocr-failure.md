# OCR Failure Research

## Evidence

- Targeted OCR, media-fetch, vision, and config tests initially passed: 75 tests.
- Runtime stats repeatedly showed image fetch success followed by primary and
  fallback Hermes failures with `returncode:1` and roughly 12 seconds per
  attempt.
- Reproduction with the runtime-built provider showed that Hermes wrote a
  missing-provider-credential diagnostic to stdout and left stderr empty.
- Running the same OCR model without forcing the text provider reached the
  model's own configured provider; the request then failed with a temporary
  upstream availability error instead of a credential-routing error.

## Design Conclusion

`OCR_PROVIDER=hermes` selects the bridge adapter (Hermes CLI). It must not also
mean "reuse the text generation inference provider." The underlying inference
provider should be auto-resolved from the OCR model unless a dedicated OCR
Hermes provider override is explicitly configured.

## Privacy Constraint

Diagnostics and tests must store only normalized error categories and lengths.
They must not store raw stdout/stderr, model output, image URLs, API-key env
names or values, provider base URLs, or full provider responses.
