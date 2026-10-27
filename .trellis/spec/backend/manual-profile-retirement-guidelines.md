# Retired handwritten member profiles

## 1. Scope / trigger

The user retired handwritten group member profiles on 2026-10-27 in favor of
model-owned, correctable group memory. This applies to every live renderer and
group, independently of the single-group conversation-controller rollout.

## 2. Signatures

- `runtime.message_to_text(message, include_at=True)` uses platform segment names
  or raw account IDs; it no longer loads a global Markdown alias directory.
- `runtime.mentioned_people_labels(event, *, accounts=None)` uses the supplied
  group account roster or `account_roster_for_event(event)`.
- `group_files.persona_file_for_prompt(group_id, *, target_group_id, persona_file,
  default_persona_file, persona_file_for_group_fn)` has no people-file arguments.
- Group registration creates only missing `persona.md` and `knowledge.md` files;
  new registrations report two defaults, or fewer if already present.

## 3. Contracts

`profiles.py`, its runtime readers/matchers, QQ Docs synchronization scripts and
systemd unit templates are retired. `PEOPLE_FILE`, `RELATED_PROFILE_*` and
`QQ_DOCS_PEOPLE_*` settings have no live reader. A stale people setting must not
change persona selection. Do not recreate matching by account, alias, or topic.

Live prompting passes empty legacy profile fields. The pure prompt builder keeps
explicit fields for archived replay callers, but omits empty `group_profile`
sections; runtime, admin overview and synthetic preview supply no profile data.
This compatibility is not permission to add a new live profile input.

Display names come from current platform segments/quotes and same-group recent
messages. IDs, not names or model summaries, bind identity. Unknown names remain
unknown. Current group isolation and platform real-@ obligations remain intact.

Existing private `people.md`, backups and documents are not deleted, rewritten,
read into prompts, or silently migrated into automatic memory. Registration and
removal leave those bytes untouched. Existing model-owned memory and its
correction/deletion controls remain the owners of learned information.

## 4. Validation / error matrix

| Condition | Result |
| --- | --- |
| Matching old account/alias/topic file exists | No file read or prompt injection |
| Old file missing/unreadable | No runtime dependency or new failure |
| Automatic memory result is deleted | No handwritten fallback |
| Unknown display name | Account-bound unknown name, no cross-group alias lookup |
| Old people setting points elsewhere | No effect on explicit persona override |
| New group | Two defaults; no new people file |
| Existing group has a people file | Preserve it without reading or overwriting |
| Legacy sync cron exists | Back up privately and remove only the matching entry |

## 5. Good / base / bad cases

Good: same-group observed account names plus source-backed automatic memory.
Base: no stored facts; answer from available chat or preserve uncertainty.
Bad: re-importing handwritten claims into automatic memory to retain obsolete
behavior, or confusing automatic style preference records with this retired file.

## 6. Required tests

`test_manual_profile_retirement.py` blocks reads from poisoned old files across
four renderers and two groups, preserves source bytes, checks automatic-memory
removal and platform-only identity, and rejects obsolete admin sections.
Updated legacy profile, registration, shell onboarding, identity and prompt
regressions must assert non-injection and preservation. Pure tests for removed
parsers/sync code retire with their implementation; frozen research evidence is
not edited. Keep full-suite results separate from the frozen failure inventory.

## 7. Wrong versus correct

Wrong: stop prompt injection but continue filling people files on every group
registration or periodically synchronize them with browser credentials.
Correct: retire input, identity fallback, matching, scaffolding, sync and active
scheduler together; preserve existing private data and unrelated scheduled jobs.
