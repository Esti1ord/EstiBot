# OpenCode integration and API monitor review

## Scope and baseline

Review the user-authorized OpenCode integration, passive API monitor, native
fallback compatibility change and temporary quota recovery as one operational
chain. Preserve the current verified official primary route. Do not re-enable
anonymous-primary traffic, reset quotas, change participation/memory semantics,
or send test messages to QQ.

The repository HEAD at review start is `df8b33e`. The working tree already
contains substantial independent memory, search, dashboard and accounting work.
The original integration and monitoring work is also uncommitted. This review
does not treat a whole-file diff from HEAD as belonging to this incident.

## Findings and adjustments

1. **Transport-dependent false success.** The initial presence classifier counted
   tool-only output as usable for every caller and did not enforce the native
   parser's tool-call bounds. Plain text/image clients cannot consume a tool-only
   answer, while native sessions reject malformed, duplicate or oversized calls,
   including when text is present. Plain observations now require readable text,
   including legacy text responses accepted by the actual extractor. Native
   observations reuse `native_chat.parse_turn` through a content-free classifier.
   Each actual HTTP attempt is still recorded exactly once. A classifier exception
   leaves response evidence unknown and never interrupts the provider response.
2. **Stale green card after state refresh failure.** API refresh depends on
   successful runtime-state loading. If that preceding load failed, the previous
   API card could remain green. Both failure paths now mark API refresh failed,
   retain the old table with an explicit warning and abort any pending API read
   that could incorrectly replace the warning.
3. **Fallback capability ambiguity.** The quota workaround makes official Pro
   primary and anonymous OpenCode ordinary-text fallback. Native sessions permit
   only official DeepSeek fallback destinations. The API report now exposes a
   safe boolean and the backup row explains when it is ordinary-text-only.
   The routing policy itself is preserved. HTTP 5xx labels now refer to the
   interface or upstream, since a local proxy can generate the error itself.
4. **Deployment reproducibility.** The original gateway unit and configuration
   were outside Git. Add a secret-free config template, matching systemd user
   unit and operations guide. The pinned release and digest, generated private
   local credential, synthetic verification, quota handling, route promotion
   and rollback are documented. No binary or live configuration is copied into
   the repository.
5. **Browser verification reproducibility.** Replace a temporary, machine-bound
   probe with `scripts/check-api-dashboard.py`. It uses invented local fixtures,
   ephemeral ports, a temporary browser profile and an optional artifact directory.
   It covers source/status rendering, tool-fallback scope, API/state refresh
   failure, stale records, 429, group-change races, safe text and mobile layout.

## Boundaries and retained limitations

The monitor is passive and records no prompts, tool arguments, response bodies,
provider error text or credentials. Source labels remain sanitized. Shared
endpoint/model observations aggregate all callers/groups and credential identities;
they are service observations rather than per-account or per-group guarantees.
Latest-call status is a five-minute observation, not continuous reachability,
successful tool execution, answer correctness or QQ delivery. The fifteen-minute
window intentionally ages out failures without deleting historical ledger rows.

The known anonymous quota failure remains an upstream limitation. The supplied
retry interval does not promise recovery, and account login alone does not
populate upstream keys. The current official primary uses the previously
configured paid fallback. The free backup does not provide native failover.

Existing accounting history and explicit free-route pricing remain unchanged.
No live environment, gateway key, account key, private backup or model response
belongs in the Git patch. No new inference or QQ call was needed for this review.

## Validation

- Final focused API/accounting/admin, text/native transport, thinking policy,
  answer-agent budget, runtime-stat/metrics and image suite: **299 passed**.
- Offline Chromium fixture check passed desktop/mobile, XSS, API/state refresh
  failure, fallback scope and request-race checks, with no model or QQ requests.
- Python compilation, JavaScript syntax, shell syntax, example JSON parsing,
  systemd unit verification and `git diff --check` passed.
- Search and feedback evaluators passed; both participation evaluators completed
  successfully. They use the existing offline fixtures.
- Exact live credential-value scans of the relevant source/example/document
  files and exported patch found no matches, without printing secret values.
- Before deploying the fix, the admin state reported no queued or in-flight
  replies. Only the bridge was restarted. Health and the live API report passed;
  the official primary was available, the free fallback was unverified after its
  recent records aged out, and native fallback support for it was false.

The full suite completed in 652.44 seconds: **4747 passed, 47 failed, 1 skipped**
and one warning. All 47 failing node IDs were rerun with the changed Python
owners and bridge runtime loaded from the saved pre-review sources; all 47
failed again in 16.33 seconds. This comparison used isolated in-memory import
loaders and did not replace deployed files. The final focused suite also covers
the classifier-observer-error adjustment made while the full run was underway.

Failures concern existing history/profile/session/group assumptions, commands,
context summarization, feedback storage, name participation, frozen research
artifacts and runtime independence checks. This establishes that those failing
cases precede this review; it does not certify the earlier uncommitted feature or
turn the entire pending working tree into a passing release. No unrelated
behavior or locked research artifact was changed to make the suite green.

## Git preparation and rollback

Keep the original work in separately reviewable layers:

1. Land the pre-existing accounting/dashboard owners and their tests as their
   own prerequisite work. `model_usage.py`, `admin_dashboard.html` and earlier
   dashboard documentation are currently untracked, so omitting them creates an
   incomplete feature. Include their real dependencies rather than adding only
   imports to the tracked runtime.
2. Stage only the OpenCode thinking override, native relay-to-official fallback,
   API observation/report/UI hunks and their matching tests/docs. The tracked
   runtime, environment example, admin helpers and several tests also contain
   unrelated changes; do not stage those whole files blindly.
3. Add this review's parser alignment, refresh-failure fix, backup capability
   explanation, reproducible browser script and gateway templates/guide.
   Suggested title: `fix: align API monitoring with usable model responses`.

An incremental review patch is exported to the ignored
`reports/opencode-api-review.patch` with a matching manifest. It applies to the
working-tree state immediately before this review, which already includes the
uncommitted feature. It is **not** a standalone patch against HEAD. Forward and
reverse application checks validate that boundary without modifying live files.
No unrelated files are staged, no commit is created and nothing is pushed.

Rollback only the files/hunks in that incremental patch and restart the bridge;
do not reset the whole mixed working tree. The previous known working routing
configuration remains untouched. Keep both historical observations and private
operational backups. After prerequisite work is separated, validate the actual
staged commit in a clean checkout before treating it as a reproducible release.
