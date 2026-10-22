# Stage 0: align demonstrated product contracts

Goal: separate original baseline failures from functional regressions without
relaxing frozen research gates. Baseline: 4915 passed, 41 failed, 1 skipped.
No production code or configuration is changed in this stage.

Profile file fixtures explicitly bind their intended default group. Group event
fixtures include the required message type, accept valid newly discovered groups
and reject private/invalid events. Proactive routing tests enable only their
isolated fixture and fix night scaling; production proactive stays unchanged.
Role prompts assert administrator role priority. Session-rhythm and feedback tests
assert the current global switch, ignoring deprecated per-group overrides.
Catalog assertions use visible history ranges and preserve unshown previews.
The shared-message fake snapshots the incoming session, decodes the catalog JSON
prefix, and makes assertions outside the transport callback, so a fixture failure
cannot masquerade as a provider error. Compression mocks check pending request ID.

Runtime independence follows conservative local imports from runtime.py (including
function-level imports), bans subprocess in that closure and old Hermes access
across package sources, while permitting authorized local SQLite and independent
offline publication/release tools. Existing HTTP-only/import isolation tests stay.

Verification: 14 modules, 125 passed with each of TARGET_GROUP_ID=101 and
975688631, GROUP_IDS=101,202. Commands and the complete failure comparison are
in ../final-audit/. All data is invented; no real provider or QQ call.

The 18 frozen language-mechanics/factorial failures remain unchanged, including
missing historical evidence and locked-source mismatches. No hashes, receipts,
thresholds or study code are updated to pass them.

Rollback: implementation.patch is relative to the pre-alignment workspace,
not HEAD; reverse only this patch after checking current hunks. No commit or
deployment. Future research-history restoration needs its own evidence and scope.
