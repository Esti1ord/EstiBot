<!-- TRELLIS:START -->
# Trellis Instructions

These instructions are for AI assistants working in this project.

This project is managed by Trellis. The working knowledge you need lives under `.trellis/`:

- `.trellis/workflow.md` — development phases, when to create tasks, skill routing
- `.trellis/spec/` — package- and layer-scoped coding guidelines (read before writing code in a given layer)
- `.trellis/workspace/` — per-developer journals and session traces
- `.trellis/tasks/` — active and archived tasks (PRDs, research, jsonl context)

If a Trellis command is available on your platform (e.g. `/trellis:finish-work`, `/trellis:continue`), prefer it over manual steps. Not every platform exposes every command.

If you're using Codex or another agent-capable tool, additional project-scoped helpers may live in:
- `.agents/skills/` — reusable Trellis skills
- `.codex/agents/` — optional custom subagents

Managed by Trellis. Edits outside this block are preserved; edits inside may be overwritten by a future `trellis update`.

<!-- TRELLIS:END -->

## Research Implementation Records

For this research program and future research-oriented implementation work,
every implementation phase or materially distinct experiment must create a new,
standalone research document. Do not record multiple phases only by appending to
an earlier document.

Each document must describe, in enough detail to reproduce and audit the work:

- the phase goal, hypothesis, and scope;
- the baseline, variables, feature groups, and experimental conditions;
- the implementation changes and important design decisions;
- privacy, safety, observability, and rollback boundaries;
- tests, commands, datasets or fixtures, results, and known limitations;
- the exact commit or rollback point once available;
- follow-up questions and the gate for the next phase.

Store these documents with the active Trellis task under its `research/`
directory unless the task defines a stricter location. Never include secrets,
private identifiers, raw chat content, prompts, search evidence, URLs, or other
sensitive runtime data in them.
