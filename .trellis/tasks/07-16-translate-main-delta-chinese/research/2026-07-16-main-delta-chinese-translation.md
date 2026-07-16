# Main Delta Chinese Translation Record — 2026-07-16

## Scope

Translated `docs/main-delta-31cc126-to-3025017.md` from mixed Chinese/English to
a fully Chinese report. The source revision was the committed file at main
revision `c654870`.

Source file properties:

- SHA-256: `a97683ec883fa8963aca51cee0ec8516c07c3e1e8d27a943455ccdde9cdd23fd`
- Lines: 624

Translated file properties before commit:

- SHA-256: `7dcee02a52000ba110119a28518fdb3b7391bb56dc97a146d94de5e8adedf79c`
- Lines: 591

The lower line count is caused by denser Chinese prose and line wrapping, not by
removing sections or evidence.

## Translation method

- Preserved the 12 numbered report sections and the initial conclusion summary.
- Translated headings, prose, table labels, file-purpose descriptions, behavior
  matrices, limitations, and rollback explanations.
- Kept code identifiers, role/schema literals, paths, hashes, metrics, commands,
  test-result tokens, and technical names unchanged where translation would
  damage auditability.
- Translated the meanings of the six commit summaries without replacing their
  hashes or changing commit order.
- Kept the distinction between offline-only A5 research and runtime direct-reply
  behavior explicit throughout the report.
- Preserved the warning that the A5 held-out improvement is driven by one error,
  has intervals containing zero, and is not production or generalization
  evidence.

## Structural equivalence checks

The committed source and translated working file have identical counts for:

- Markdown headings: 46 / 46;
- fenced-code delimiters: 10 / 10;
- Markdown table rows: 147 / 147.

All source hash literals and Markdown code-path literals are present with exact
multiset equality. Every numeric token present in the source remains present in
the translated file. A few additional integer tokens appear because Chinese
sentences use digits where the English source spelled a count as a word; no
source metric or identifier is missing.

## Language review

A targeted scan found no remaining substantive English sentence openings or
paragraphs. Remaining Latin text is limited to auditable technical material,
including code/path literals, Git/Trellis/Pytest names, schema and role values,
metric abbreviations, commands, and established terms such as bootstrap.

## Validation

- `git diff --check`: passed.
- Trellis context validation: passed.
- Documentation consistency tests: `6 passed`.
- SHA-256 hash-literal comparison: exact.
- Markdown code-path literal comparison: exact.
- Original numeric-token preservation: passed.
- Privacy scan for URLs, local absolute paths, known identifiers, provider-key
  names, and credential terms: no findings.
- English-prose residual scan: no findings outside allowed technical material.
- No runtime, service, configuration, search, model, OneBot, QQ, or persistence
  action was performed.
- The three gitignored research drafts were not edited or staged.

## Rollback

Revert the translation commit to restore the previous mixed-language report. No
service restart or data migration is required.
