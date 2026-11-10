# All-group daily reports and stickers

## Scope and baseline

The user explicitly requested deploying both tested features to all groups.
Baseline/rollback source: `0385d12`. This authorizes the existing report feature
with its bounded same-group model excerpts and local sticker rendering in each
group; it does not merge histories or enable private/proactive/scheduled messages.

## Implementation

Add independent default-false `FUN_COMMAND_ALL_GROUPS` and
`STICKER_COMMAND_ALL_GROUPS`. One feature-scope helper serves command admission
and the final source/send check. Valid newly discovered groups need no static
registration-list update. Existing group lists remain fallback scope and allow
rollback by disabling both all-group flags. Status exposes both mode booleans.

No provider, rendering, job-capacity, cooldown or history-sampling changes.
Reports remain at most160 samples /300 characters each, bound to the requesting
group's existing model route and output destination. Private admission stays off.
Existing recall/deletion and uncertain-delivery behavior is retained.

## Validation

95 focused tests passed in14.83s, including new-group admission, independent
switches, private denial, final disable/recall gates, report snapshot/provider
scope and routing.744 unchanged asset-render cases were deselected because
this rollout does not change any image resource, command syntax or renderer;
the previous release verified all of them. Python compilation and diff checks
are performed before deployment. No QQ test broadcast or live history/model
probe is necessary. Final deployment checks are recorded below.

## Deployment

Both ignored deployment all-group flags are true; fallback lists remain intact.
The restarted local admin state confirms both all-group modes,359 sticker assets,
daily model enabled and scheduled reports disabled. The transport is connected
and heartbeat-confirmed online, without stale heartbeat or event errors.
No unsolicited group messages were sent. The commit containing this record is
the new source checkpoint. Set both flags false and restart for scoped rollback.
