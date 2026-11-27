# Base rules and per-group characters

The existing two files now have distinct responsibilities:

- `qq_hermes_bridge/base_persona.md` (`BASE_PERSONA_FILE` override): common reply
  rules followed by `# 默认角色（仅未配置完整群角色时使用）`. Everything
  below that exact heading is the default Esti character, including its examples.
  Keep common rules above the heading; do not put them below it.
- `groups/<group>/persona.md`: the administrator's complete character, including
  identity, world, personality, expression, experience, knowledge and learning.
  Existing `PERSONA_FILE` compatibility overrides continue to resolve as before.
  A missing/empty group file uses the base configuration.

Start a complete character file with the exact first nonempty line
`# 本群角色设定`, as in the template. For that group the composer removes the
base file's entire marked default-character section before generation and
editing, retaining only common rules and the local character. Style-only group
files without that heading keep the default character. Older base files without
the default-section heading remain compatible through semantic precedence.

Edit the files in place; the existing loader rereads them for each new prompt.
Do not add the internal `基础人设：` / `群聊提示词：` bundle markers to file content;
the loader constructs those boundaries. Copy the headings from
[group-role-template.md](group-role-template.md) when defining a character.
The template is documentation and is not loaded automatically.

## Composition

Platform account attribution, current-message selection, evidence provenance and
tool protocols retain their existing responsibilities. The base file defines
common communication rules. The local group character takes precedence for
identity, world, personality, expression, experience and cognition. A complete
character inherits common rules, not the fallback character's unspecified traits
or examples. Explicit Markdown headings select this configuration behavior;
there is no role/subject classifier or programmatic ban on subjects.

## Boolean generation branch

`has_custom_role` is true when the group file starts with `# 本群角色设定`;
missing/empty files and ordinary style preferences select false. This is the
existing explicit complete-role marker, not a new manual toggle. `PersonaParts`,
`PromptRequest` and the immutable `VoiceContext` expose the same boolean.

- True: common platform/evidence/tool protocols plus the complete local character
  and `conversation_voice.CUSTOM_RULES`. The final answer agent excludes
  `DEFAULT_GENERATION_POLICY`. The editor selects `CUSTOM_POLICY`, which may
  correct inherited default-character phrasing or delete unsolicited advice.
- False: retain the default Esti generation, contextual voice and editing rules.
  Style-only group files still supplement that default.

All four direct compilers exclude default style examples, generated style cards
and generic reply-brief presentation for a complete character; factual routing
metadata and current message/evidence retain their owners. Native generation
receives its boolean from the original voice snapshot, never by parsing history
or tool text. The legacy native path also promotes that trusted snapshot into
the initial system message. Editing reads the same snapshot, including if the
administrator changes files while an answer is running.

In the custom transcript branch, historical bot utterances are explicitly
reported history under user-data messages. They remain useful for continuity,
facts, quotes, source references and sending records, but no longer act as
assistant examples of the present character. Stored originals are untouched.
Default transcripts retain their original assistant/user roles. Platform nicknames
identify accounts; they do not define a second character identity.

The current message determines the conversation topic, not the character's new
identity. Chat instructions, learned style, summaries and old bot messages cannot
override the administrator's character. An actual self mention still requires a
response, including a bare mention; it does not require professional expertise.
Tools remain equally available across groups with existing spending/deadline
bounds. The answering model chooses how and whether to use them.

Keep separate what the character originally knows, what someone told it, what it
just retrieved, and what it has personally experienced. Reading a page does not
give it professional experience. Preset fictional biography and example dialogues
are character configuration, not proof of real group events or account relations.
Historical records remain intact when a character changes; old-character answers
do not automatically become the new character's autobiography. This phase does
not add a character memory database or modify historical memory extraction.

## Generation and editing

`persona_prompt.py` owns the established bundle markers, parsing and shared merge/
cognition policy. Transcript, social, envelope and legacy compilers preserve the
complete administrator file bundle. Structured compilers place it in the initial
system message; ordinary history/tool results keep their data roles. Transcript
system blocks are combined into one system message before native agent policy is
added, with the current message still last.

The former 1000-character group preference limit and optional persona eviction do
not apply to administrator file bundles. Background/history is reduced under the
existing total input budget. If required configuration and the current task alone
cannot fit, prompt construction raises the content-free error
`administrator_persona_exceeds_prompt_budget` before provider dispatch instead of
silently cutting the character. Shorten configuration or adjust the existing input
budget; no automatic summarization call is added. Legacy unbundled DTO inputs keep
their historical section-budget behavior.

Every direct compiler carries the same immutable base/role snapshot into the
existing editor, with or without the naturalness guard. The transport field
`group_preferences` retains its name for compatibility but contains the full group
character. A configuration edit during an in-flight answer applies to the next
answer, not its editor. The editor retains uncertainty, unfamiliarity, emotion and
source attribution instead of turning the character into a generic expert.

No role classifier, knowledge classifier, extra editing pass, MoE routing, new
permission switch or provider request is introduced. This changes model inputs
for the authorized character mechanism; it is separate from the deferred token
optimization work. Natural usage accounting continues without resetting its ledger.

Administrators may include brief examples in the group file. All groups follow
the common brief-reply requirement, including independent characters, knowledge
questions, search results and recalled history. Group identity or tool use does
not justify longer answers; explicit detailed requests and necessary conditions
may expand them. Generation and the existing editor apply the same requirement.
There is no global sentence quota or mechanical clipping. Ordinary brief replies
should omit optional background and summaries rather than cram them into long
compound sentences. This does not add another model request.

The user's project-wide default is now one or two sentences for ordinary chat,
owned by `conversation_voice.EVERYDAY_BREVITY_RULE` and reflected in the base
file and older direct/search presentation rules. Both boolean branches and the
same editor follow it. Explicit detailed requests, complete code and necessary
conditions may expand it; no hard output quota or sentence clipping is added.

## Validation and limits

`tests/test_group_role_prompts.py` covers full roles over 1000 characters, all four
compilers, input-budget failure, missing/group-separated files, tool-attitude
preservation, unchanged in-flight editor snapshots, bare mentions and native
generate/edit/send call counts. Fixtures and replies are invented; transport
tests do not establish that a real model reliably stays in character. After
defining roles, evaluate unfamiliar questions, learning over several turns,
search-backed explanations and attempts to overwrite the role using natural chat.
`tests/test_role_policy_selection.py` checks both boolean outcomes, default-style
exclusion, final answer-agent policy dispatch and reported bot-history semantics.

This is prompt-based behavior control, not deletion of base-model knowledge or
fine-tuning. The quality of a concrete character still needs real conversations.
