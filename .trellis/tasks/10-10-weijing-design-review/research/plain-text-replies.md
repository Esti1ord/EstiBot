# Plain-text QQ replies inspired by WeiJing

## Goal, baseline and reference
The user requested plain-text reply formatting and a direct comparison with
WeiJingBot. This is one presentation variable; model selection, search, memory,
vision, speech decisions, recipient selection and persona traits stay fixed.
The baseline is the deployed uniform-group/image-access working tree, preserved
in a scoped source and private configuration backup.

Local WeiJing reference: commit fdca971, config/prompts/reply_final.txt requires
plain text and qqbot/core/output.py strips Markdown before send. It retains
numbered and hyphen lists, unfolds links, removes headings/emphasis/fences/rules,
and distinguishes products such as 3*5*2 from italic spans. Esti already stripped
some headings/bold but lacked complete generation/editor format guidance and
coverage for other display syntax. The newly enabled traces contained 28 sends
with no detected heading/bold/fence/link/table syntax; 33 draft rounds included
one bold draft. This recent subset does not establish the earlier frequency
reported by the user or invalidate it. No raw chat data is included here.

## Implementation and decisions
One shared plain-text rule covers transcript/native, legacy/envelope/social
compilers and the existing editor. The editor can fix formatting without imposing
a word count or changing necessary detail. Genuine code/source can remain fenced
in the draft so review protects it; the last presentation step removes the fence
while retaining literal code. User-authored base persona is unchanged.

The final local converter is placed after source cleanup and editing, including
unchanged/failed-editor paths, before native/CQ wrappers and history writes.
Apply it once: a second pass could mistake Markdown source inside code for prose.
It removes common display syntax, preserves numbered/hyphen lists and paragraphs,
unfolds links with exact targets, linearizes valid tables with header/value pairs,
and protects code, arithmetic, identifiers, quoted originals and whole JSON data.
Malformed tables are kept, not reconstructed. This implementation intentionally
preserves code contents more carefully than copying the reference regex blindly.

## Boundaries, validation and rollback
No new provider/request/retry/classifier/feature-group permission is introduced.
Conversion is local; draft/editor request count is unchanged. Existing guard,
source eligibility, transport/duplicate handling and group-local storage remain
authoritative. Direct and proactive send paths plus the read-only test endpoint
use the same conversion. No proactive feature is enabled.

Invented tests cover decorative syntax, link paths/parameters, all table columns,
operators/dunder names, source/code indentation and line breaks, complete JSON,
necessary long answers and actual editor-timeout/unchanged draft handling with
one send and matching stored body. Regression and deployment results follow.

No commit is created because the repository contains extensive earlier changes.
Rollback restores only the scoped source backup then reloads only the bridge;
configuration and current group data need no change. Follow-up is ordinary reply
inspection; do not add another model formatting pass or preset length rule.

## Final verification
556 related tests passed in 45.43 seconds. Compiler/output/editor/direct/native/
proactive/source/trace/admin and uniform-group/vision modules were covered.
The small 500/650-character social prompt budgets and the 2000-character
transcript history-retention test also pass: the shared format rule was kept
compact and duplicate output phrasing consolidated rather than expanding caps.
Python compilation, git diff whitespace check and scoped reverse-apply check
passed. A 10200-character invented mixed-format input took a median 2.43 ms in
five local conversion runs; this is local timing, not a provider latency claim.
There is no new model request or live QQ probe.

## Production deployment
Only qq-bot.service was restarted after its reply queues drained. Health OK,
service active, OneBot connected and QQ online were verified; transport event
errors were zero. The live admin reports plain_text, local_conversion=true,
additional_model_calls=false. NapCat start time and private configuration bytes
are unchanged. Uniform group permissions remain active; private/proactive global
switches remain off. The scoped deployment record is retained locally.
