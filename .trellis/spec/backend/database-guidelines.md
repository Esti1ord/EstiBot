# Database Guidelines

> Database patterns and conventions for this project.

---

## Overview

Not applicable at this time. The QQ Hermes bridge does not use an ORM,
relational database migrations, or a database-backed persistence layer.

Project state is currently stored in Python runtime memory and local files such
as JSON/JSONL logs, group configuration, context caches, and gitignored runtime
data. File-backed runtime behavior belongs in backend runtime, logging, error
handling, or quality specs depending on the feature.

---

## Query Patterns

No database query patterns exist. Do not add SQL/ORM abstractions for current
backend tasks unless a future PRD explicitly introduces a database.

---

## Migrations

No migration framework is configured. Changes to local JSON/JSONL file formats
must include backward-compatible readers or safe fallback behavior and should be
documented in the relevant backend spec.

---

## Naming Conventions

No table, column, or index naming conventions exist because there are no database
schemas.

---

## Common Mistakes

- Do not assume local JSON/JSONL runtime files are database tables.
- Do not make core command behavior depend solely on gitignored local data files;
  see `quality-guidelines.md` for the clean-checkout command contract.
- Do not commit private runtime data from `groups/`, `logs/`, external model home state, or local
  secret/config paths while documenting persistence behavior.
