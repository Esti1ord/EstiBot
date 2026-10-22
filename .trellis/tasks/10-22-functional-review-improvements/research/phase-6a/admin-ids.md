# Phase 6A.3: stable legacy admin memory IDs

Entry generated IDs include list index; deletion or background retention changes
a surviving row's ID. The existing JSON store can already preserve IDs. Assign
missing IDs using the exact old derivation before any load-side trim/delete,
and persist them on the next existing atomic write. Existing valid IDs remain
unchanged. New records get IDs at the same owner's save boundary. Listing remains
read-only; there is no second database, eager rewrite or separate migration job.

Legacy manual/sample tests copy IDs, delete the first row, strengthen the survivor,
reload, retain an existing ID, and verify foreign-group isolation. Background
capacity trimming preserves a copied ID. The disabled-sample test now asserts
unchanged full stored record including its stable ID rather than assuming no
additive ID field. 105 stage regressions pass. Reinforcement arithmetic is not
changed: its product semantics remain unapproved. Older code reads the additive
ID field, so rollback retains IDs and compatible data. No deployment/commit.
Rollback admin-ids.patch (self_learning.py and related tests), or aggregate patch.
