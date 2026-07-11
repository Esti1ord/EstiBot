# Group migration inventory

- `.env` does not contain either group number; active allowlisting comes from `groups/groups.txt`.
- `groups/781423661/` contains persona, people, knowledge, self-learning, sync state, and backups.
- `groups/1079839771/` does not yet exist.
- The tracked group-specific QQ Docs wrapper hard-codes the old target/state/backup directory.
- User crontab invokes the old wrapper twice per hour and writes a group-numbered log.
- Production Python does not hard-code the old group number; tracked occurrences are the operations wrapper, examples, and test fixtures.
- Test occurrences should migrate because this number consistently represents the deployed secondary group, not a deliberately arbitrary boundary value.
