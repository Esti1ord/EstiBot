# State Management

> Frontend state management for this project.

---

## Overview

Not applicable at this time. This repository has no frontend application and no
frontend state-management library.

Backend/runtime state is handled by Python modules, JSON/JSONL files, group
configuration, and process memory. Those patterns are documented in backend
specs, not here.

---

## State Categories

No frontend local/global/server/URL state categories exist yet.

---

## When to Use Global State

Not applicable. Do not introduce a global frontend state library unless a future
frontend task establishes a real need and documents it here.

---

## Server State

Not applicable for frontend code. Provider responses, context caches, runtime
metrics, and command state are backend concerns.

---

## Common Mistakes

- Do not treat backend runtime globals as frontend state-management patterns.
- Do not add speculative state libraries or cache layers before a frontend
  package exists.
