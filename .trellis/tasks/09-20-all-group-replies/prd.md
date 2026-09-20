# All joined groups may trigger replies

## Goal
Replace deployment reply allowlisting with opt-in all-group admission, while
keeping private messages and proactive speech disabled.

## Requirements
- Current and future groups use existing direct trigger rules and model defaults.
- Automatically initialize missing per-group files without overwriting content.
- Preserve independent episodic-memory and experimental enrollment scopes.
- No unsolicited test messages, provider calls, or NapCat restart.

## Acceptance criteria
- Unknown valid group messages pass in all-group mode; legacy mode still filters.
- Private messages, including ones carrying a group ID, never initialize or reply.
- Registration failure does not block default group dialogue.
- Existing group files survive registration unchanged; repeated messages are idempotent.
- Focused offline tests and live connection/configuration checks pass.

## Decision
Use GROUP_ALLOW_ALL as a rollback switch, default false for existing deployments.
Enable it locally. Reuse the existing registration owner at first group message;
the existing ID set becomes discovered groups, not an admission requirement.
Keep all memory/Shadow scope settings unchanged.

## Out of scope
OCR research, language changes, new memory consent, AstrBot redesign, QQ sends.
