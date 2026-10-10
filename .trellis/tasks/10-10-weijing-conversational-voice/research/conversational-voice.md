# WeiJing conversational voice and Esti's current prompt path

## Scope and source baseline

2026-10-10. Research-only response to the user's report of overly formal speech
and weak bot character. The causal target for a later change is final language
realization, with participation, addressee, factual evidence and identity mapping
fixed. No production prompt, model, route or participation setting changes here.

Public fork HEAD was checked via public repository metadata:
`fdca9715f31f11cae19c2ccbabec1d8da948d7c5`, commit date 2026-09-11.
The retained 2026-10-08 snapshot matches that reference. Esti code baseline is
`2d36ec7`, deployed account-attribution fix, with later documentation commits.
Existing unrelated worktree changes remain untouched.

Reference files: `config/personas/default.yaml.example`,
`config/prompts/tone_rules.txt`, `tone_reply_note.txt`, `reply_final.txt`,
`qqbot/core/prompt.py`, `engine.py`, `output.py`.
The public persona is an example; private deployed persona files are excluded
from that repository. Therefore this is a design comparison, not a claim to know
the exact character settings behind another bot's actual messages.

## What WeiJing explicitly designs

1. The persona defines membership in a QQ group, conversational equality and
   avoidance of assistant/customer-service manner. Aliases and owner relations
   are configurable, while per-group fixed knowledge can supply true background,
   running jokes and terminology. These do not establish a hard-coded universal
   sarcastic or cute personality.
2. Its example gives executable voice behavior: colloquial speech and particles,
   no honorific address, ordinary prose for ordinary chat, lists only for genuine
   multi-item material, no routine repetition/paraphrase, no forced ending question
   and no continual joking with its own name. Uncertainty stays honest.
3. `tone_rules` teaches pragmatic interpretation: exaggerated claims, banter and
   roleplay are common; friendly insults are not automatically a quarrel;
   unintelligible absurdity does not demand an explanation; reactions from other
   members help distinguish jokes from serious claims.
4. `tone_reply_note` describes the response action after recognizing a joke:
   follow its conversational play rather than perform a factual correction;
   unclear nonsense may be briefly passed over. This is more concrete than a
   generic instruction to sound natural.
5. `build_system` includes tone rules, the reply note and the full configured
   `persona.system_prompt` in the same system message. `build_tail` puts only
   the current task/time/final-answer note near the answer. Other users' old
   instructions must not dictate the current reply.
6. The inspected `reply_once` uses generated text, deterministic `clean_reply`
   and sending. The output layer strips markup and internal transcript markers;
   there is no separate model voice-rewriting pass in that final path.

The public example also proposes one/two sentences and a 50-character ceiling,
and prohibits code blocks/tables. Those settings conflict with this user's
explicit model-decided detail preference and technical-answer needs. Do not
copy them. Voice ownership and conversational behavior are independently reusable.

## Confirmed Esti differences

`qq_hermes_bridge/base_persona.md` contains three broad statements about being
a familiar conversational partner, honesty and answering in Chinese as needed.
It does not define a similarly concrete voice. The active `transcript_v1` system
has detailed source/identity rules; its colloquial directions are broad.
`answer_agent.POLICY` and the current-task reminder emphasize relevant conclusions,
support, conditions and focus. Those requirements fix answer quality but do not
by themselves provide a distinctive conversational voice.

`_social_persona_parts` separates tracked base identity from group-admin preference.
The transcript places base identity in system and group preference in a user-role
section (up to 1000 characters) that may be evicted under context pressure.
The four currently cached groups have preference lengths 13, 63, 63 and 289:
none exceeds that per-section limit. Thus truncation is a possible consistency
boundary, not an observed cause in those configuration files. One group's
configuration contains a teasing preference; do not infer that every group has
an established equally specific personality.

`runtime.compress_direct_reply` calls `reply_compression.compress(question, draft,
config=..., accept=...)`. The editing model receives `question`, `draft`, and
the editing task, with a generic editor policy. It receives no dedicated Esti
voice/persona or relevant conversational-tone context. It is instructed to
preserve meaning and focus, but not explicitly to preserve the bot's character,
banter stance or colloquial expression.

This establishes a missing voice input/contract at the editing boundary. It does
not prove the editor alone causes formal speech: no paired pre-edit/post-edit
evaluation was performed in this investigation. Generic generation instructions
and inherited long assistant history remain other plausible contributors.

## Content-safe descriptive observation

Read-only inspection of the local recent-context cache found 19 own-account
recent replies; nine contain list-like lines, none contain heading/bold markers
or the selected stereotypical formal transition phrases. These are descriptive
counts only: genuine comparison/steps may need lists, and vocabulary alone does
not measure social naturalness. No private message text, names, platform IDs or
runtime prompt contents are stored here. Existing group configuration and
compression are active; no provider or QQ test call was made for this research.

## Recommended focused follow-up

Define one compact conversational-voice contract alongside the existing base
identity. Preserve the actual configured Esti character; use independent
examples to make behavior actionable instead of inventing biographical traits.
Reuse that contract in generation and the already-existing editing pass. If
group-specific style is included, project only authorized style preferences,
not unrelated profiles, memories or relationship facts into editor input.

The contract should let Esti participate as a peer, recognize and answer banter
with proportionate banter, express its own view when supported, and explain
serious questions in ordinary language. Preserve facts, uncertainty and identity
attribution. Do not demand constant slang, constant jokes, aggressive teasing,
an artificial catchphrase or repeated self-name branding. Routine chat should
not acquire a report layout solely from an answer template. Genuine instructions,
code and complex comparisons retain the structure and detail they require.

Keep the user's existing no-target-length rule. Add no persona-generation call,
new rewriting stage or broader-history retrieval. The current editor retains
its one-call, eight-second timeout and accepted-draft failure fallback. Additional
prompt tokens may affect latency; unchanged call count alone is not a measured
latency guarantee.

## Evaluation and next gate

Research is complete; production implementation is not part of this request.
A later experiment should vary only this shared language/voice contract while
holding account mapping, tools, facts, model, participation and editor call count
fixed. Use invented casual banter, uncertain identity, emotional comments,
follow-up correction, serious factual questions and full technical instructions.
Humans must assess whether the speech fits the interaction and retains Esti's
character. Also check fact/attribution/detail preservation, no extra calls and
timings. Do not declare naturalness from model self-rating or lexical scores.
An implementation would need a separate rollback point and controlled validation.
