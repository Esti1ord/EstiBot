# Directory Structure

> Frontend source organization for this project.

---

## Overview

Not applicable at this time. The repository does not currently contain a
frontend application or frontend source tree.

Current source layout is backend/service oriented:

```text
qq_hermes_bridge/   # Python bridge runtime modules
bridge.py           # Compatibility shim for legacy bridge:app imports
tests/              # Python pytest suite
scripts/            # Local helper scripts
groups/             # Local group configuration and runtime data
.trellis/           # Trellis tasks, specs, and workflow metadata
```

---

## Directory Layout

There is no `src/`, `app/`, `web/`, `frontend/`, or package-managed frontend
directory. Do not invent one in Trellis specs unless a task explicitly adds a
real frontend.

---

## Module Organization

Not applicable. New application behavior should follow the backend specs unless
a future task introduces a separate frontend package.

---

## Naming Conventions

Not applicable for frontend files. If frontend code is added later, document its
actual naming conventions after the first real modules exist.

---

## Examples

No frontend examples exist in this repository yet.
