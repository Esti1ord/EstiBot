# Phase 5: Per-user Interaction Profiles

## Objective

Add bounded group-scoped per-user interaction preferences for conversations with
Esti, without creating personal surveillance, sensitive-trait inference, raw-ID
storage, or cross-group correlation.

## Allowed preference scope

- preferred answer detail: fragment, one sentence, or short explanation;
- directness: soft, neutral, or direct;
- mild teasing: disabled, neutral, or familiar;
- emoji density: none, low, or normal;
- code-switching: rare or familiar;
- one explicitly requested, safety-approved nickname.

No other free-form trait/value is allowed.

## Requirements

1. Extend pure style-learning contracts/repository/service with an immutable
   `UserInteractionProfile` and compact `UserStyleCard`.
2. Store profiles under the existing per-group private SQLite boundary keyed only
   by the group-scoped HMAC speaker digest. The same QQ account remains unlinkable
   across groups; raw IDs never enter storage or passive output.
3. Learn only from direct interactions with Esti: direct mentions/questions,
   replies to Esti, and explicit preference statements. Ordinary messages between
   other group members cannot change an individual's profile.
4. Use deterministic bounded explicit-signal extraction. Do not infer preference
   from silence, engagement, demographics, health, politics, sexuality, finances,
   private relationships, competence, personality, or unrelated profile facts.
5. A single implicit interaction cannot establish a persistent preference.
   Require repeated interactions across time and confidence thresholds. A current
   explicit request applies to the current turn immediately, but persistence still
   follows policy unless an administrator pins it.
6. Nicknames require explicit first-person request plus strict length/character/
   identifier/secret/harassment/sensitive filters. Never learn names from third-
   party references or ordinary mentions.
7. Resolve conflicts exactly:
   current message > current explicit request > administrator override > qualified
   per-user profile > qualified group profile > neutral defaults.
8. Add a separate social_v2 `user_preference` part for direct replies only. It is
   short and positive, contains only resolved allowed preferences, and never
   mentions learning, confidence, history, user key, source, or statistics.
9. Add `disabled`, `observe`, and `inject` modes independently from group culture;
   default is `observe` until Phase 10 rollout. New/infrequent users receive the
   neutral/group style path with no degradation.
10. Add deterministic expiry/decay, max-profile/count bounds, per-user/group reset,
    disable/pin/admin override, cache warmup/expiry, and non-blocking update paths.
11. Admin/metrics/logs expose counts, modes, freshness/qualification bands, and
    reset status only; never raw IDs, HMAC keys, nickname/preference values,
    messages, database paths, or cards.
12. Keep direct and proactive group-style code shared; proactive has no per-user
    card unless a future typed target contract explicitly supports one.

## Tests and gates

- Exact schema migration v1→v2, group/user isolation, cross-group unlinkability,
  concurrency/transaction/corruption/path safety, expiry/cap/reset/disable/pin.
- Direct/reply-to-bot eligibility and exclusion of unrelated group messages,
  bot/self, commands, URLs/CQ, IDs, secrets, sensitive and hostile content.
- Explicit brevity/detail/directness/teasing/emoji/code-switch/nickname positive and
  negative matrices, third-party rejection, repeated-interaction threshold, and
  current-turn immediate override without premature persistence.
- Conflict precedence across current/admin/user/group/default layers.
- No sensitive-trait columns/enums/fields in contracts, schema, admin, metrics, or
  prompt; no raw ID/HMAC/nickname passive leakage.
- Offline invented repeated-user replay proves qualified cards improve declared
  preferences and new users remain identical to group/default behavior.
- Naturalness baseline, group-style replay, strict search evaluator, prompt-size/
  branch gates, full suite, compile/shell/diff/static privacy checks pass.

## Rollback

Switch user-profile mode to observe/disabled independently of group culture. The
prompt immediately falls back to group style; no data deletion is required.

## Non-goals

- Do not add session rhythm (Phase 6).
- Do not infer feedback/acceptance from outcomes (Phase 8).
- Do not expose detailed user profiles in the Phase 9 admin UI yet.

