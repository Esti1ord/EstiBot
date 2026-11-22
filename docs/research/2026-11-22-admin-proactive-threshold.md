# Administrator control of the existing observation threshold

## Scope and implementation

The user requested a proactive-speech parameter in stat and model-owned adjustment
on an administrator's request. Expose the existing 0..100 observation threshold,
not a second frequency policy. Current defaults remain 70 and no live group value
is changed during deployment.

Both stat entrances display the current group's enabled state and threshold.
The user subsequently removed explanatory wording from the public status and
confirmation; both now show only state/value. The native tool description still
explains the parameter direction so the model can choose values correctly.

set_proactive_threshold is visible only to existing bot operators and execution
checks the authenticated event again. The model supplies only an integer; the
host supplies group/path and reuses existing action-tool receipts and idempotency.
Write a small private atmosphere.json under the existing group directory, with
atomic replacement. Observer and stat share a live reader, so settings survive
restart and apply without reconstructing the observer. No new database, global
config writer, slash command or broad backend-management authority is added.

Saved group preference takes precedence over environment group/global values.
Missing/invalid/unreadable preferences use existing defaults; failed replacement
preserves the prior file and reports failure. Real @ and direct invitations
bypass the threshold as before. Zero still requires an actual positive candidate;
100 requires urge 100, rather than disabling the feature.

## Validation

172 tests passed in 38.16 seconds across proactive-threshold, stat, action-tools,
observer, observer-runtime, unified-admission and moderation suites. After the
requested public wording adjustment, the threshold/stat suites passed again:
49 tests in 18.40 seconds. Python compilation and scoped diff whitespace checks
passed. These are mocked provider/QQ tests with temporary group directories;
no synthetic real-group message, model call or production threshold change was
performed for testing.

## Boundaries and rollback

No credentials, private group identifiers or source messages are recorded here.
The stored file contains only a threshold; existing group deletion removes it
with the group directory. Remove a group's preference to restore its environment
default. Revert the scoped implementation commit and restart to remove the new
tool/card row while retaining the previous unified observation implementation.
No human naturalness improvement is claimed from adding this control.
