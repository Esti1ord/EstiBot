# Translate Main Delta Report to Chinese

## Goal

Translate `docs/main-delta-31cc126-to-3025017.md` completely into natural,
precise Chinese without changing its evidence, comparison boundary, metrics,
deployment claims, limitations, commands, or file ledger.

## Requirements

- Translate all English prose, headings, table labels, and explanatory text.
- Preserve commit hashes, paths, schema names, metric values, test results,
  code literals, commands, rollback targets, and commit-summary meaning.
- Keep the distinction between offline-only A5 research and runtime direct-reply
  recovery explicit.
- Keep statistical limitations prominent; do not strengthen causal or
  deployment claims during translation.
- Do not expose private paths, credentials, identifiers, prompts, chat content,
  URLs, or environment values.
- Add a task-local research record describing the translation and validation.

## Acceptance criteria

- [x] No substantive English prose remains outside code, paths, technical names,
  schema/role identifiers, and unavoidable technical names.
- [x] All original sections, metrics, limitations, file entries, and commands
  remain represented.
- [x] Markdown tables and fenced blocks remain valid.
- [x] Documentation consistency, link scan, privacy scan, and diff checks pass.
- [x] The translated report and Trellis record are committed and archived.

## Out of scope

- Changing product behavior or research conclusions.
- Re-running live services, search, model, OneBot, or QQ traffic.
- Editing the three gitignored research drafts.
