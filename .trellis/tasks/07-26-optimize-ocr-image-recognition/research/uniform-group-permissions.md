# Uniform connected-group capabilities

## Goal and baseline
The user explicitly requires identical permissions in all connected groups and
removal of group capability allowlists. This directly resolves the live vision
and memory availability gap; it introduces no new model or planner.
The baseline is the working tree after pending all-group image access, preserved
in a scoped local backup. Existing uncommitted speech/search/memory work is kept.

## Implementation
Authenticated valid group messages are always admitted. GROUP_ALLOW_ALL=false
is deprecated and ignored; configured group IDs are discovery/data-owner records.
Global feature switches control all groups equally. Old memory, OCR, self-learning,
content-analysis and identity lists cannot deny a valid group's capabilities.
Memory learning, reconciliation and projection coordinators independently ignore
legacy lists and false all-group arguments. Storage and recall remain group-local.
Style/user/feedback and rhythm use global modes; configured or restored durable
group modes are ignored. The retired per-group mode API returns 410 rather than
pretending to change a group's permissions. Profiles and per-item lifecycle remain
separate data state, not capability permissions. Search has no group allowlist.
Model routing preferences and frozen research cohort configuration are not product
permission lists; historical offline research evidence remains unchanged.
Pending recent-image directory, original-message restoration and image observation
reuse are included in the intended deployment. No failure taxonomy is introduced.

## Boundaries and observability
No group histories are combined. Private messaging and proactive sending remain
governed by their existing global switches, currently off. Credential values,
provider routes, request deadlines and cost bounds are preserved. No QQ test
message is sent. The runtime reports group_permissions=uniform and group_allow_all.
Tests use temporary group discovery storage; matching synthetic defaults from the
initial pre-isolation run were copied to the backup and removed from the live
registry. No real group files were removed.

## Verification and rollout
Invented fixtures verify stale lists/false flags, future group admission,
coordinator admission, uniform style/log/identity/rhythm access and separate stores.
Final regression and deployment results will be recorded below after completion.
The preexisting three failures in the separate group-isolation test module were
confirmed against the pre-vision baseline; they concern obsolete profile rendering
and proactive route expectations, not memory crossing groups.

No commit is created because the repository contains extensive prior changes.
Rollback: restore only the files in the scoped backup manifest and private
configuration backup, then reload only the bridge. Preserve newly collected data.
Follow-up: inspect ordinary live replies for missing image handles or inconsistent
capability access; do not add a new group enrollment layer.

## Final results
758 related regressions passed in 55.87 seconds, with one existing Starlette
deprecation warning. Python compilation, diff whitespace validation and scoped
reverse-apply validation passed. No real-provider probe or QQ test message ran.

At the first rollout attempt, deployment was not executed: automatic approval
again required destination-specific
trusted authorization for all-group image egress to the existing two vision
providers. A precise confirmation request was issued. At that checkpoint the private
environment remained byte-identical to the backup and the running bridge had
not loaded this change. Health and QQ transport were checked read-only.

## Authorized production deployment
The user explicitly confirmed the pending destination-specific authorization.
The prepared deployment then succeeded. Only the bridge service was restarted;
NapCat startup time was unchanged. Service active/running, exit status zero,
restart count zero, health OK, reverse transport connected and QQ online were
verified. Transport event errors and trace errors were both zero.

The live runtime reports uniform group permissions. Both memory owners report
all_groups=true and allowlist_count=0. Image memory and model-owned deep vision
report all_connected_groups; recent image slots are selectable and the deep
provider is ready. Deprecated group permission keys were removed. All other
configuration values, including provider routes and credentials, were verified
unchanged against the scoped backup. Private and proactive global switches are
still off. No live QQ test message or real-provider replay was sent.
