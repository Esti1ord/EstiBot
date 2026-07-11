# Current Model Configuration Findings

## Effective Routing

- Primary text is currently selected by `PRIMARY_CHAT_MODEL`, which shadows
  `HERMES_MODEL`.
- Fallback text is currently selected by `VICE_CHAT_MODEL`.
- Primary OCR is currently selected by `PRIMARY_OCR_MODEL`, which shadows both
  `IMAGE_MODEL` and `OCR_MODEL`.
- Fallback OCR is currently selected by `VICE_OCR_MODEL`.

## Problem

The same routing data is parsed independently in `runtime.py` and `config.py`,
and local configuration mixes canonical, compatibility, and legacy alias
families. Editing a visually plausible variable therefore may not change the
actual runtime model.

## Chosen Convention

Use `PRIMARY_MODEL`, `VICE_MODEL`, `PRIMARY_IMAGE_MODEL`, and
`VICE_IMAGE_MODEL` as the only recommended daily model switches. Keep legacy
aliases supported but empty in maintained environment templates and the local
deployment configuration.

No URL, API-key name, API-key value, or provider response is recorded here.
