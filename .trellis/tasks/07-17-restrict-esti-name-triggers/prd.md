# Restrict Textual Name Triggers to Esti Aliases

## Objective

Stop plain-text uses of the generic labels `机器人` and `bot` from triggering
an Esti reply. Keep Esti-specific aliases as textual name triggers while leaving
QQ `@`, reply-to-bot, commands, and every non-name proactive participation
signal unchanged.

## Scope

- Normalize `PROACTIVE_NAME_TRIGGERS` through one policy owner.
- Remove exact case-insensitive generic term `bot` and exact Chinese term
  `机器人`, including values separated by ASCII or Chinese commas.
- Preserve Esti-specific aliases such as `Esti`, `Estilord`, `Esti1ord`, and
  `小E`, plus deployment-specific aliases that are not the blocked generic
  terms.
- Deduplicate aliases case-insensitively while preserving first spelling/order.
- Update runtime defaults, local deployment configuration, `.env.example`,
  README documentation, focused tests, and the research record.

## Non-goals

- Do not change OneBot `@` detection.
- Do not change reply-to-bot detection or routing priority.
- Do not change proactive heat, open-question, topic, light-keyword, cooldown,
  rate-limit, daily-limit, session-rhythm, or silence behavior.
- Do not remove words such as `机器人` or `bot` from prompts, role labels,
  context storage, research terminology, metrics, or unrelated code.
- Do not change the bot display name or model behavior.

## Behavioral contract

- Plain `机器人`, `bot`, or `BOT` text is not a name mention and contributes
  no `name:*` proactive score reason.
- `Esti`, case variants, `Estilord`, `Esti1ord`, and `小E` remain name
  mentions.
- A real OneBot at-segment aimed at the configured bot continues to trigger a
  direct reply even if accompanying text contains no Esti alias.
- Replying to the bot continues to trigger the existing direct route.
- Open questions and all other proactive signals retain their existing scores
  and gates.
- An explicitly empty trigger configuration remains empty; normalization does
  not silently restore defaults.

## Configuration

Canonical documented default:

```text
PROACTIVE_NAME_TRIGGERS=Esti,Estilord,Esti1ord,小E
```

The runtime filters blocked generic terms even when an older private `.env`
still contains them. This makes the behavior safe across staged configuration
updates. The local deployment `.env` should also be updated to the canonical
list, but it remains untracked and must not be committed or printed with other
private configuration.

## Acceptance criteria

- Generic labels cannot cause text-name direct routing or a name score reason.
- Esti aliases still trigger case-insensitively.
- QQ `@`, reply-to-bot, and non-name proactive tests remain unchanged and pass.
- Runtime, tests, README, `.env.example`, local `.env`, backend spec, and
  research record agree on the policy.
- Focused tests, full pytest, Python compilation, `git diff --check`, service
  restart, and live configuration inspection pass.

