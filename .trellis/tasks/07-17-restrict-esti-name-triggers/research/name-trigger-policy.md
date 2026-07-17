# Research Record: Esti-only Textual Name Trigger Policy

## Goal, hypothesis, and scope

Goal: reduce accidental direct replies caused by people discussing bots or
robots generically, without changing explicit addressing or calibrated proactive
participation.

Hypothesis: generic identity words have low precision as addressee signals in a
multi-person group. Esti-specific aliases are materially stronger evidence that
the message addresses this agent.

This phase changes only textual name-trigger configuration and normalization.
OneBot at-segments, reply chains, commands, proactive non-name features, scoring
thresholds, and generation remain outside scope.

## Baseline and variables

Baseline aliases include `Esti`, `Estilord`, `Esti1ord`, `小E`,
`机器人`, and `bot`. The deployment file also contains mixed delimiter and
case variants.

Treatment removes exact generic labels while preserving Esti-specific aliases.
Independent conditions are plain generic text, Esti alias text, explicit QQ at,
reply-to-bot, open-question proactive input, mixed delimiters, duplicate casing,
and explicitly empty configuration.

## Implementation design

- Put normalization in the proactive policy module rather than duplicating
  filters at direct and score call sites.
- Split each configured item on ASCII and Chinese commas.
- Trim, reject exact `机器人` and case-folded `bot`, and deduplicate using
  case-folded keys.
- Feed the one normalized list to both `is_name_mention()` and proactive name
  scoring.
- Keep matching and routing primitives unchanged.

## Safety, observability, and rollback

- No chat content, identifiers, prompts, URLs, credentials, or private paths are
  added to logs or documents.
- Existing low-cardinality reason names remain unchanged.
- Rollback is the implementation commit parent plus restoration of the prior
  private trigger line if explicitly desired.
- The local `.env` edit is configuration-only, untracked, and limited to the
  single non-secret trigger line.

## Planned verification

- Pure normalization tests for delimiters, casing, duplicates, blocked terms,
  custom aliases, and empty input.
- Runtime tests proving generic text is not a name mention/name-score reason.
- Runtime tests proving Esti aliases still trigger.
- Existing direct QQ-at, reply-to-bot, and proactive behavior tests.
- Full pytest, compile, diff check, restart, health, and live runtime trigger-list
  inspection.

## Results, commit, and next gate

Implemented one production policy owner in `proactive.py`. It accepts a string
or iterable, splits ASCII/Chinese commas inside every configured item, trims,
filters exact `机器人` and case-folded exact `bot`, and deduplicates with
case-folded keys while preserving first spelling/order. Runtime initialization,
plain-text direct detection, and proactive name scoring all use this owner. An
old or dynamically replaced runtime list is therefore filtered at both live
consumers rather than only at process startup.

Independent-check hardening constrains that boundary to exact built-in strings:
an exact `str` root is one item, while bytes, bytearray, mappings, string
subclasses, and non-iterable scalars fail closed. Other iterables are fully
materialized through a bounded `islice` of at most 129 source items before
processing. A generator that raises or produces more than the declared
128-item limit fails closed, so infinite input returns promptly and cannot leave
a partially accepted policy. Non-exact-string elements are skipped without
calling their `str()` or `casefold()` methods. This prevents hostile
configuration objects from executing conversion hooks, consuming unbounded
memory/time, or partially mutating the trigger list.

The tracked runtime default, `.env.example`, README, test setup, and backend
quality contract now use `Esti,Estilord,Esti1ord,小E`. The ignored local `.env`
was changed only on its single `PROACTIVE_NAME_TRIGGERS` line to the same value;
no other private configuration was read into the research record or emitted by
verification. Conversation-state bot terminology, role/context labels, prompts,
QQ at/reply primitives, and all non-name proactive configuration remain intact.

Focused synthetic tests cover mixed delimiters, trimming, case-insensitive
deduplication, custom aliases containing `bot`, empty input, rejected unsafe
root/item types, conversion-hook avoidance, failing and infinite generators,
the exact 128-item boundary, generic label filtering, Esti case variants,
direct text routing, real QQ at routing, reply-to-bot precedence, and
open-question scores. Verification results:

```text
proportional independent regression suite
95 passed

python -m pytest tests -q
1652 passed

python -m py_compile bridge.py qq_hermes_bridge/*.py
git diff --check
Trellis task validate
passed
```

The service restart replaced PID `4188729` with PID `264361`; the user service
was active and its health endpoint returned healthy afterward. A content-safe,
no-send runtime import using the current ignored local configuration reported
the exact trigger list `[Esti, Estilord, Esti1ord, 小E]`. Fixed boolean probes
reported `robot=false`, `bot=false`, `esti=true`, `esti1ord=true`, and
`xiaoe=true`. The probe performed no model generation or outbound QQ send and
emitted no private configuration values, chat content, prompts, URLs, or
group/user identifiers.

No external network, model, OneBot send, QQ send, OCR, or private chat data was
used. The known limitation is deliberate substring matching for permitted
aliases: a configured custom alias can match inside longer text exactly as
before. Only the two exact generic configured aliases are removed; words such as
`CustomBot` remain valid.

No implementation commit exists yet. Until the parent task creates one, the
rollback point is the current tracked diff plus restoration of the previous
single local trigger line. The next gate is the implementation commit, revision
record update, and Trellis task archive.
