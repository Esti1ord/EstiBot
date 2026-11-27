# Group-specific voice: design proposal

Date: 2026-10-12
Status: deferred by the user on 2026-10-12; do not implement or activate this
proposal without a renewed request. No runtime changes or group preference writes.

## Goal and hypothesis

Let the same Esti character express itself differently in each group while
preserving answer focus, factual completeness and the user-approved participation
and delivery mechanism. Explicit, scenario-aware administrator preferences with
contrastive examples should be more effective than broad adjectives or forced
slang. The administrator defines character and group-specific taste; the system
provides a consistent loading, rendering, editing and evaluation path.

This proposal directly serves language realization. It does not introduce another
participation classifier, a waiting state, tool-use policy or automatic answer
length rule.

## Existing implementation and gaps

- `group_files.py` already resolves each group's `persona.md`, separately from
  `base_persona.md`, with legacy target-group override support.
- `prompt_service._social_persona_parts` splits base identity and group preference.
  `transcript_prompt.render` sends the base as fixed persona and the local
  preference as a labelled administrator-configured section.
- `conversation_voice.VoiceContext` and `transcript_prompt.voice_for_editor`
  propagate the effective persona and group preference into the existing model
  editor. The editor therefore already has a voice-preservation mechanism.
- `PersonaService` already supports scoped atomic replacement/reset and admin
  summaries; the style-preview endpoint is an existing potential integration
  point. Its preview renderer must be checked against the production transcript
  renderer before its results are treated as representative.
- Native transcript group preference is currently clipped to 1,000 characters
  and can be evicted under context pressure. Other renderers have separate persona
  budgets; learned group style has separate validation limits. The admin write
  limit is 8,000 bytes. Storage acceptance is not proof that all content reaches
  generation. Any change must audit all relevant layers rather than increase just
  the visible limit.
- Learned group/user style cards are feature- and renderer-dependent. They are
  not a substitute for a verified administrator-preference path in the current
  native transcript mechanism.

A read-only operational check found the current plain-body protocol and model
editor active. Some group preference files are absent or very small. No private
identifiers or their contents are reproduced here; no model test was conducted.

## Recommended configuration and precedence

Reuse `groups/<group>/persona.md` as the administrator's group voice file. Avoid
introducing a competing `tone.md`, another database or another prompt override
owner. Provide a Markdown template separating atmosphere, default voice,
scenario-specific behavior, preferred/avoided expressions and illustrative pairs.
Do not require every field, numeric style sliders or canned character presets.

Keep base identity, personality and common voice principles in the existing base
file. Put local cultural conventions and local examples in the group's file.
Facts, relationships, person-to-account associations and past events retain their
existing owners; style examples do not establish them.

Establish interpretation explicitly in the existing system-message owner:

1. Factual fidelity, actual addressee and selected platform delivery remain fixed
   while realizing language.
2. The current request's format and necessary detail take precedence over default
   stylistic preferences. A request for code, a formal notice or a full derivation
   receives that format and content.
3. Explicit applicable member preferences and the immediate situation adapt the
   default group voice. A casual group can receive a serious answer when needed.
4. Administrator group preferences refine the common character. Learned style
   signals, if independently enabled, only fill unspecified preferences.

This precedence applies to expression, not to rewriting identity or authorizing
historical messages to override the current task. No preset answer length,
paragraph quota, mandatory joke, fixed catchphrase or intimacy assumption is added.

## Prompt and editing design

Resolve the exact event group once. Load the group preference once for the reply
transaction and reuse the effective voice snapshot for generation, repairs and
the existing editor. A mid-reply edit must not produce one style in the draft and
another in the final body. An absent local configuration falls back to common
voice, never another group's file.

Within the same existing preference owner, separate core voice instructions from
optional examples for budget handling. Prefer evicting examples and old optional
background before core voice. Report omitted/truncated configuration in the admin
view, and pass only the effective rendered voice to the editor. Resource limits
govern prompt cost; they must not become answer-length limits. Audit configuration,
loading, parsing, renderer budgets, editor projection and diagnostics together.

Teach use of defaults rather than obligatory enactment: casual exchanges can use
local banter; serious help stays direct and accurate; complex explanations retain
necessary structure. Positive and negative example pairs should contrast tone on
the same factual content. Include an example of a necessary detailed answer so
the model does not learn that natural speech means omitting information.

No extra model request is needed per incoming message. The original answer and
existing editor consume the same local preference. Added prompt tokens may affect
latency slightly; no significant speed claim should precede measurement.

## Admin experience

Reuse the existing group selector and persona service. Expose a clearly labelled
group-voice editor with save, disable/reset, effective-version status and a view of
omission diagnostics. Keep draft changes separate from saved configuration.
Extend the existing preview facility to compare default and configured voice on
user-entered or invented messages through the actual production renderer/editor.
Preview must never send QQ messages. Preview model requests happen only on an
explicit preview action and show their duration.

Keep a simple reversible previous-file snapshot or existing atomic-write backup
strategy. Do not add a complex configuration history system. Trace diagnostics
can indicate whether a group preference and editor were used, plus version and
timing, without expanding ordinary logs into raw prompt storage.

## Evaluation and implementation sequence

The administrator fills the template for one chosen group first. In parallel,
implementation can prepare loading/interpretation, effective voice consistency,
admin editing/preview and omission reporting without inventing group personas.

Compare common voice versus configured voice on the same invented conversations
with frozen facts, participants and delivery. Cover casual remarks, jokes, serious
help, a short follow-up, correction, uncertainty, a long necessary explanation,
code and a requested formal answer. Human judgement should assess suitability to
the group, continuity of character, absence of forced slang and answer focus;
model self-grading alone cannot establish success.

Required regression checks include cross-group isolation and fallback, live config
reload and per-reply snapshot consistency, editor voice retention, unchanged
recipient/quote/mention, illustrative JSON as data, factual details and necessary
long/code output, visible budget omissions and preview without QQ sending.

Measure answer-round count, total model calls and generation/editor/end-to-end
duration. The group-voice path should not acquire an additional automatic call.
Automatic tests verify contracts; naturalness claims require human review and
later natural traffic. Broader rollout follows that first group's review.

## Artifacts and rollback boundary

Editable user template: `docs/group-voice-template.md`. This design and template
are the only changes in this step; no production configuration, user-written base
persona or deployed behavior was altered. No code tests are warranted for these
documentation-only artifacts. Future implementation should create its own record
with precise patch/rollback point, validation and deployment results.
