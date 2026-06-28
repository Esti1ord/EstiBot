# Frontend Development Guidelines

> Frontend-specific development guidance for this project.

---

## Overview

This repository currently has no frontend application. It is a Python QQ / OneBot
bridge service with runtime modules under `qq_hermes_bridge/`, operational docs,
Trellis metadata, group configuration, logs, and tests.

A repository scan found no frontend package manifests or source files such as
`package.json`, `vite.config.*`, `tsconfig.json`, `*.tsx`, `*.jsx`, `*.vue`, or
`*.svelte` in the project source tree. Frontend guidelines are therefore marked
not applicable until a real frontend is added.

---

## Guidelines Index

| Guide | Description | Status |
|-------|-------------|--------|
| [Directory Structure](./directory-structure.md) | Frontend source layout | Not applicable |
| [Component Guidelines](./component-guidelines.md) | Component patterns, props, composition | Not applicable |
| [Hook Guidelines](./hook-guidelines.md) | Custom hooks, data fetching patterns | Not applicable |
| [State Management](./state-management.md) | Local state, global state, server state | Not applicable |
| [Quality Guidelines](./quality-guidelines.md) | Frontend linting, tests, accessibility | Not applicable |
| [Type Safety](./type-safety.md) | TypeScript and runtime validation patterns | Not applicable |

---

## If a Frontend Is Added Later

Before adding frontend code, create or update a Trellis task that:

1. Documents the chosen framework and package layout here.
2. Adds real examples from the first frontend modules.
3. Updates every file in this directory from "Not applicable" to active guidance.
4. Adds the relevant lint, test, and type-check commands to the quality guide.

Do not write aspirational React/Vue/Svelte rules before matching code exists; the
spec should describe reality, not a hypothetical frontend.

---

**Language**: All documentation should be written in **English**.
