# NapCat shared-message reading

## Goal and hypothesis

Improve Esti's ability to answer questions about received cards, shared links,
forwarded conversations and quoted rich messages. Previously these were reduced
to format markers, losing actual titles, links and original authors. Exposing
received structure and read-only NapCat retrieval to the existing answer session
should recover relevant evidence without adding an independent planner or eager
media/model calls. This is a distinct implementation record from web-search repair.

## Baseline and reference

The baseline is the already deployed native query/URL answering session.
onebot.message_to_text formerly emitted generic markers for most rich segments;
quote hydration kept flattened text but not rich originals. WeiJing's segment
parser retains inline forward node authors/times, JSON card text and Markdown.
NapCatQQ's GetMsg and GoCQHTTP GetForwardMsg actions and message type schemas were
inspected, together with the running container's compiled implementation. Native
schemas confirm the deployed APIs accept message IDs/resource handles and return
forward messages/nodes, including inline nested content.

## Implementation and decisions

- message_content.py owns array/single-segment/CQ decoding, card title/summary/link
  extraction, multimsg resource IDs, XML parsing and group-bound snapshots.
  It performs no network requests; DTD/entity input is rejected.
- onebot.py retains ordinary text/mention/image semantics and adds rich previews.
  Routing uses the original rich-free surface so card titles or nested mentions
  do not summon the bot or execute commands.
- shared_messages.py owns numbered received records and read_shared_message.
  The model chooses which current/quoted/recent record to read, then uses local
  offset/find continuation. Complete expanded contents are cached only in that
  answer session. No second model reconstructs the request.
- Inline forward bodies avoid redundant RPC. Received unresolved handles invoke
  get_forward_msg. Old format-only context rows use known retained IDs with get_msg;
  group, message ID and private-message exclusion are validated before expansion.
- Keep original node names/times and nested boundaries as unverified source labels,
  never as the current sharer's own assertions or verified local membership.
  continued_authors preserves authorship when pagination/find starts inside a node.
- Recent context retains only received group-bound snapshots in its existing cache.
  Quote hydration preserves the validated rich original. Reload validates snapshots;
  source availability is checked before/after RPC and cached reads. Recall removes
  the corresponding retained row independently of feedback switches.
- Forwarded images become numbered references for the existing open_images tool.
  No automatic paid OCR is added, and observations are not persisted as direct
  uploads by the current speaker. File, voice and video bodies remain explicitly
  unread/untranscribed; article links use the existing public-page reader.

The model owns reading and completion. Existing answer time/request/token fuses
remain, with local parsing bounds and honest partial results. Tool pages are
10,000 characters; expansion bounds cover 2,000 cumulative entries/segments,
200,000 characters, depth 8 and 16 read RPCs. These are structural resource bounds,
not a prescribed answer length. Failed nested reads preserve successful siblings.

## Authorization and operational boundaries

The user requested implementation and previously waived repeated project-local
data-flow permission prompts. No new approval flow is imposed. Credentials,
group binding, deletion and existing SSRF protections remain. Platform IDs are
selected locally from received messages, not arbitrary model arguments. External
share authors can be fictional; their claims never rewrite the account roster.
No private/proactive speech, automatic QQ login or new persistent store is enabled.
No raw chat, private IDs, prompts, runtime URLs, credentials or retrieved evidence
are recorded in this document or new diagnostics. Live validation uses read-only
native APIs; no synthetic QQ message is sent.

## Validation

Final affected regression command: venv/bin/python -m pytest with shared-message
unit/runtime tests plus native answer, direct web input, public evidence, Tavily,
search provenance/runtime/policy/cache/contracts, reply focus/editor, episode
originals, account identity, direct budget/preservation, generation, transcript,
context capacity, quote repair, media, reverse WebSocket, recent/bot context,
name-trigger and direct inflight suites, using -q.

Result: 486 passed in 21.78 seconds. One existing Starlette/httpx deprecation
warning was reported. Touched modules compile and git diff --check passes.
The invented fixtures exercise JSON objects/strings, miniapps, XML and escaped CQ
cards, share/Markdown, legacy and modern node shapes, nested records, retained
successful content after failed reads, malformed input, XML entities, cycles,
timeouts/cancellation, long-page continuation/late find, stable source binding,
recall, cache/group validation and actual native image handoff without rearchiving.

Read-only live validation restored four existing old-marker records: two cards
with article links and two forwards with original author labels. All returned
complete readable content. Card lookups took about 0.00-0.01 seconds; forward
lookups about 0.11-0.12 seconds. A separate native get_forward_msg call on a handle
from a validated message recovered the same larger forward successfully. This
checks the real API, not just mocked shapes; access used native authenticated
WebUI debug calls because deployment uses reverse WebSocket rather than HTTP RPC.
No network-adapter configuration or QQ-login settings were changed.

An official-model functional probe used invented conversation and mocked received
forward content. The model selected read_shared_message once, resolved the final
correction and its original author, and finished in two rounds in 2.39 seconds.
This isolated test did not invoke production reply compression. These smoke
measurements are not a before/after full-pipeline latency benchmark or broad
accuracy evaluation.

## Deployment and rollback

Deployed by restarting qq-bot.service only after asserting the NapCat restart hook
is absent. The service is active and bridge health is OK. Authenticated OneBot is
connected and online, with zero pending calls and zero event errors. NapCat's
container start time is unchanged, confirming it was not restarted.

Pre-feature backup: /tmp/esti-rich-message-before-01o1dfj5. No commit is created;
preserve the older dirty worktree. Revert only this phase's hunks and new modules,
schemas and tests, retaining earlier native search and manual-login changes.

## Limitations and next verification

Expired or recalled platform resources may be unavailable. Extremely large or
deeply nested input has explicit partial-reading limits. Article bodies still
depend on site accessibility; media recognition is selected separately. The smoke
results do not establish robust interpretation of every vendor card or every
fabricated forward identity. Observe natural questions about received shares and
corrections before broadening formats or resource bounds. The most relevant checks
are evidence recovery, original-author attribution and extra elapsed time.
