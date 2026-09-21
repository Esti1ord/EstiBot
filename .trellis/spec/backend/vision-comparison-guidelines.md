# Synthetic vision route comparison

## Scope

Standalone user-authorized route screening, not production model selection.

## Signature

`PYTHONPATH=. venv/bin/python scripts/compare_vision_value.py --live`.
Without `--live`, reject without model calls. Never import runtime.

## Contract

Freeze invented PNGs, expected structured fields, route list, order, repetitions,
deadline and output budget before inference. Keep endpoint credentials separate.
The isolated runner tolerates operator-supplied literal keys in reference fields;
the production environment contract does not change. Never log either form.

## Error matrix

Missing key: zero calls. HTTP 401/403/404: retire route. Empty, malformed, capped
or timed-out answer: record failure, no automatic retry or budget change. Report
unknown relay prices as unknown; never substitute official currency prices.

## Good / Base / Bad

Good: shared images, rotating order, all failures retained. Base: small synthetic
screen with explicit limits. Bad: raising a budget mid-run to hide failed trials.

## Tests

Verify generated fixtures, strict typed scoring, absent keys versus explicit null,
fixed request caps and no raw output/credential in observations.

## Wrong versus correct

Wrong: `result.get(key) == None` awards a missing answer. Correct: require key
membership, exact expected type and value. A relay model alias does not certify
upstream identity; small synthetic accuracy is not production accuracy.
