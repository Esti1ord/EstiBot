# Deployment follow-up: admin-state responsiveness

The first restart passed health/QQ checks after 93 seconds. A later admin/state
request timed out and subsequent health requests also timed out, while systemd
remained running without restarts and no traceback/ERROR appeared. The release
was held for this reproducible responsiveness problem; earlier positive checks
were retained rather than overwritten.

Source inspection confirms the async admin/state route calls the synchronous
state builder directly. The builder opens storage and obtains diagnostics; any
slow or blocked callback therefore occupies the event-loop thread. The exact
slow production subcall has not been identified. Attaching gdb was rejected by
automatic approval review because it could pause production/expose memory; no
debugger or alternative process-memory inspection was used.

Repair: reuse _run_phase9_operation, the existing capped admin worker owner,
per-group lock and five-second timeout. No new executor, config or unlimited
retry. A slow callback returns a fixed 503 timeout/busy while its real worker
keeps capacity until completion. Authorization still precedes scheduling and
results remain bound to the requested group. The shared completion callback now
retrieves late exceptions even without a completion side effect.

Event-controlled regressions hold a diagnostic worker, check health remains
responsive before/after timeout, confirm another group is busy at the existing
global limit, and verify capacity releases only on actual completion. A late
failure test observes no unhandled task error. Existing admin permissions, JSON
shape/redaction, mutation/cancellation, boot and lifecycle checks all pass:
56 tests, no failures/errors (10.04s). Python compilation and scoped diff check
passed. No real provider/search/QQ probe.

Command: GROUP_IDS=101,202 TARGET_GROUP_ID=101 ./venv/bin/python -m pytest
tests/test_admin_state_responsiveness.py tests/test_admin_routes.py
tests/test_boot_deployment.py tests/test_reply_lifecycle_observability.py
-q --tb=short --junitxml=/tmp/qq-hermes-admin-hotfix.xml

Rollback: admin-responsiveness.patch is relative to c0175f7. Reversing it restores
the known synchronous diagnostic blocking risk; retain this negative evidence.
This deployment follow-up is distinct from the original completed stage audit.
