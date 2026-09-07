# Focus repair: empty recent context

Baseline 787c929 includes the first three live changes. Code review found that
social_v2 emitted FOCUS_RULE only inside the nonempty recent-section branch.
An empty snapshot could retain the current-turn data while losing its trusted
interpretation rule. This is a missing boundary case, not negative model evidence.

Move policy admission to the presence of the typed focus, independently of
optional history content. Disabled behavior and all source sections stay fixed.
Clarify that request-local relationship labels are never visible reply content.
Add one invented empty-history regression. The earlier six-route configuration
smoke had nonempty history and therefore could not detect this case.

Prevention: when a required policy interprets an optional data section, key its
presence to the feature contract, not that section's nonempty/truncation state.
Check empty and budget-omitted context as separate boundaries. Syntax and a pure
empty-context compiler smoke precede direct deployment; no provider/send probe,
private content, or separate model effects gate. Disable focus to roll back.
