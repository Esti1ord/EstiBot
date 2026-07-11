# Local Environment Audit

## Safe Summary

- The local file initially contains 59 assignments.
- 18 assignments are empty compatibility or optional keys.
- One non-empty per-group threshold string contains no numeric values and parses
  to an empty mapping.
- Several explicit boolean/numeric values equal stable runtime defaults.
- Primary OCR currently uses the Hermes adapter, so its OpenAI-compatible base
  URL/API fields are not consumed by the active provider implementation.
- All other non-empty variables have bridge/script/config references or are
  external Hermes/search/provider inputs and should be preserved.

No values, URLs, tokens, or credentials are recorded in this file.

## Removed Assignments

Exactly 26 assignments were removed. The names and no-op reasons are safe to
record; their former values are intentionally omitted.

### Empty assignments

These 18 compatibility or optional assignments were empty and therefore had
the same effect as omission:

- `BOT_QQ`
- `HERMES_MODEL`
- `HERMES_PROVIDER`
- `IMAGE_MODEL`
- `IMAGE_MODEL_API_KEY`
- `IMAGE_MODEL_BASE_URL`
- `IMAGE_MODEL_PROVIDER`
- `OCR_MODEL`
- `PRIMARY_CHAT_MODEL`
- `PRIMARY_CHAT_MODEL_PROVIDER`
- `PRIMARY_OCR_MODEL`
- `PRIMARY_OCR_MODEL_PROVIDER`
- `VICE_CHAT_MODEL`
- `VICE_CHAT_MODEL_API`
- `VICE_CHAT_MODEL_PROVIDER`
- `VICE_CHAT_MODEL_URL`
- `VICE_OCR_MODEL`
- `VICE_OCR_MODEL_PROVIDER`

### Stable-default assignments

These five explicit values matched the current parser/runtime defaults, so
omission preserves the parsed behavior:

- `PROACTIVE_BURST_WINDOW_SECONDS`
- `PROACTIVE_ENABLED`
- `PROACTIVE_NIGHT_END`
- `PROACTIVE_TRIGGER_THRESHOLD`
- `PUNCTUATION_STYLE_ENABLED`

### Parsed no-op assignment

- `PROACTIVE_TRIGGER_THRESHOLDS_BY_GROUP` contained no valid numeric group
  entries and parsed to the same empty mapping produced by omission.

### Inactive-adapter assignments

The active primary image adapter is Hermes. Its builder does not consume the
OpenAI-compatible base URL or API-key fields, so these two assignments were
inactive and were removed:

- `PRIMARY_IMAGE_MODEL_BASE_URL`
- `PRIMARY_IMAGE_MODEL_API_KEY`

## Preserved Assignments and Rationale

The remaining 33 assignments are non-empty and fall into active or
conservatively preserved integration groups:

- OneBot authentication: `ONEBOT_ACCESS_TOKEN`.
- Primary text route: `PRIMARY_MODEL`, `PRIMARY_MODEL_PROVIDER`,
  `PRIMARY_MODEL_PROVIDER_URL`, and the indirectly resolved raw credential
  variable `PRIMARY_MODEL_APIKEY`.
- Fallback text route: `VICE_MODEL`, `VICE_MODEL_PROVIDER`, `VICE_MODEL_URL`,
  and the indirectly resolved raw credential variable `VICE_MODEL_API`.
- Canonical image routes: `PRIMARY_IMAGE_MODEL`,
  `PRIMARY_IMAGE_MODEL_PROVIDER`, `VICE_IMAGE_MODEL`, and
  `VICE_IMAGE_MODEL_PROVIDER`.
- Context behavior overrides: `CONTEXT_SUMMARIZE_BATCH`,
  `CONTEXT_SUMMARY_MAX_CHARS`, and `CONTEXT_PERSIST_ENABLED`.
- OCR behavior and limits: `OCR_ENABLED`, `OCR_TRIGGER_MODE`,
  `OCR_CONTEXT_GROUP_IDS`, `OCR_EXTERNAL_PROVIDER_ALLOWED`,
  `OCR_PROVIDER_TIMEOUT`, `OCR_MAX_RESULT_CHARS`, and
  `OCR_PERSIST_TEXT_IN_CONTEXT`.
- Proactive behavior overrides: `PROACTIVE_GROUP_COOLDOWN_SECONDS`,
  `PROACTIVE_DAILY_LIMIT_PER_GROUP`, `PROACTIVE_NAME_TRIGGERS`,
  `PROACTIVE_TOPIC_KEYWORDS`, `PROACTIVE_LIGHT_KEYWORDS`,
  `PROACTIVE_NIGHT_START`, and `PROACTIVE_NIGHT_SCORE_MULTIPLIER`.
- External Hermes/search inputs, preserved because repository-only reference
  search cannot prove them unused: `WEB_SEARCH_MODEL`, `WEB_SEARCH_PROVIDER`,
  and `DEEPSEEK_API_KEY`.

The four canonical daily model slots remain present and non-empty:
`PRIMARY_MODEL`, `VICE_MODEL`, `PRIMARY_IMAGE_MODEL`, and
`VICE_IMAGE_MODEL`.

## Independent Verification

- The still-running pre-cleanup process exposed exactly the 59 audited project
  variable names. The cleaned file contains 33 assignments, matching removal
  of the 26 entries documented above.
- Every retained assignment has the same value as the running pre-cleanup
  process; comparisons were performed without printing values.
- After treating primary OCR HTTP URL/API fields as irrelevant only because the
  active primary adapter is Hermes, both `ModelRoutingConfig` and the complete
  typed `Config` resolve identically before and after cleanup.
- The cleaned file has no empty assignments or duplicate keys.
- `.env` is still ignored by Git.
- Focused configuration/OCR tests pass: 78 tests.
