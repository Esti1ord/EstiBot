# Speaker, mention and memory account attribution

## Goal, baseline and evidence

2026-10-09. This phase directly improves answers about who spoke, who was
mentioned, and whose memory was retrieved. Baseline code: `885e0e4`, after the
reply-focus improvement. Authorized local record inspection confirmed that a
self mention was treated as an unknown account, multiple bot mentions were
confused with human alternate accounts, and recalled names lacked account joins.
No private content or identifiers are copied into this record.

All four currently cached production groups use `transcript_v1` with rollout
disabled and `use_current_configuration=True`. The generic admin rollout label
does not itself establish the active compiler.

The single behavior variable is account attribution across source boundaries.
The earlier transcript numbered members independently of memory's person and
uploader numbering, omitted the alias identity section and self from extra
mentions, and classified any generic bot role as assistant. These representations
could not prove equality between current accounts and remembered speakers.

## Reference and design

WeiJing reference commit: `fdca9715f31f11cae19c2ccbabec1d8da948d7c5`.
Its state retains platform user IDs and bot roles, the pipeline passes self ID to
mention parsing, and own mentions become `@我`. Its name/identity rules distinguish
accounts, changing names and real people, and keep confirmed historical/manual
names separate from inferred impressions. It primarily renders names; the shared
HMAC label below is our adaptation, not a claim about WeiJing's exact prompt.

`speaker_identity.GroupAccounts` projects local platform IDs through the existing
group-scoped episodic speaker HMAC. Current sender, actual mentions, quoted
authors, history, retrieved original speech and image provenance share one
canonical 24-hex account label. The mapping is per prompt, not persisted.
The active transcript marks self by actual platform self ID, restores configured
self aliases, and preserves other bots as user turns. Quote hydration retains
the author's display name and resolves self mentions in quote bodies.

Memory speaker filters accept the canonical label across renames and can hash a
caller-supplied numeric selector locally. Nickname filtering is still historical
display-name filtering. Eligibility, source reread, deletion and group isolation
are preserved. Profile-name fallback only matches a group-local header's exact
digit-bounded ID, never an occurrence in another person's profile prose.

No platform-ID bindings are added to model prompt metadata. An attempted patch
with extra raw identity metadata was rejected by automatic approval review for
expanding sensitive disclosure; it was not executed. The implemented alternative
uses local account matching and opaque labels. Private/missing-group roster
calls cannot read group data. Missing memory keys retain deterministic current
group labels, without claiming a join to unavailable memory.

The account policy distinguishes sender, mentioned account, quoted author and
discussed person. Unattributed summary subjects cannot become source-author
identities by inference. The existing one-pass reply editor now asks for natural
names/relationships rather than exposing full or truncated internal codes.

## Verification and invented provider comparison

Focused regression after numeric-selector support: **334 passed**, 27.83 seconds.
Earlier expanded matrix: **336 passed, 3 deselected**, 27.39 seconds. The three
profile failures were also reproduced with the saved pre-task runtime in an
isolated process: two `test_profiles.py` profile-source cases and
`test_mentioned_profiles.py::test_prompt_includes_profile_for_mentioned_qq`.
They patch global profile/persona sources while current group configuration uses
different sources/renderer. They are baseline failures, not a fully green suite.
Final matrix and compile/diff checks are recorded below once complete.

The checked-in `evaluate_identity.py --live` explicitly enables a one-shot
comparison on six invented cases, alternating baseline/treatment order, using
the configured official direct provider, low reasoning, 8192 output-token budget
and 30-second measurement deadline. It made twelve generation calls without
tools, retries, actual history/persona data or QQ messages. These are evaluation
calls, not new runtime calls. Content-safe statistics are retained separately.

Cases: self mention, self plus another bot, quoted author, duplicate names,
renamed memory, author versus discussed subject. Manual review found:

- Self treatment knows the mention is itself; asking what to evaluate remains
  legitimate when no subject was supplied.
- Two-bot treatment states which is self; baseline gives a conditional guess.
- Renamed-memory baseline hallucinates matching temporary member labels despite
  different source numbering. Treatment relies on actual shared account equality.
- Quote author, distinct namesakes and author-versus-subject are correct in both
  arms. This does not establish improvement on every case.

The initial automated substring checks were too permissive on self and renamed
memory and missed some truncated-code exposure. Their report is preserved as
narrow checks, not a six-of-six identity accuracy claim. Some treatment drafts
exposed internal codes: this negative evidence motivated the final prose rule.
The same six saved drafts were edited once by the existing editor. All six final
replies retain correct identity conclusions on manual inspection; six-of-six
internal-code checks pass. No regeneration was used to hide failures.

Generation took 1.323–3.163 seconds for baseline and 0.719–2.021 for treatment.
Existing editor calls took 0.907–1.237 seconds. This small comparison is not a
production latency distribution. Runtime gains no new provider call, retry,
planner, identity storage, timeout increase or fixed reply-length target; its
existing editor keeps the eight-second deadline and failure fallback.

## Limits, rollback and next observation

Old archive text whose mentions were already replaced by `[提及]` has lost target
information; the change cannot reconstruct it. Summaries without attributable
subject-account evidence still require original-history searches. Account equality
does not prove real-world identity or ownership of alternate accounts. Editing
failure retains the draft, so code exposure is reduced, not formally impossible.
Other selectable legacy/social/proactive compilers retain their behavior except
the shared own-mention parser. No private/proactive enablement, consent expansion,
model switch, environment update, cross-group lookup or extra image call occurs.

Only this task's delta is staged against saved pre-task worktree files; unrelated
dirty changes, including runtime changes, remain unstaged. The rollback patch is
generated from exactly that delta and reverse-checked before committing.
Deployment uses a bridge-only idle reload while suppressing the service's NapCat
post hook temporarily, then restoring it. Exact commit, rollback and health
results are recorded after deployment. Observe ordinary subsequent user traffic
for residual ambiguity; no synthetic QQ messages or new variable is introduced.

## Final local gates

Final regression: **389 passed in 39.66 seconds**:

```bash
./venv/bin/python -m pytest -q tests/test_account_identity.py tests/test_memory_tools.py tests/test_image_memory_search.py tests/test_transcript_prompt.py tests/test_dialogue_memory_context_repair.py tests/test_reply_focus.py tests/test_reply_compression.py tests/test_answer_agent.py tests/test_direct_answer_budget.py tests/test_direct_answer_preservation.py tests/test_direct_reply_inflight.py tests/test_admin_routes.py tests/test_bridge_prompt_rollout.py tests/test_prompt_rollout_runtime.py tests/test_text_transport_http.py tests/test_inbound_auth.py tests/test_proactive_module.py tests/test_proactive_speaking.py tests/test_proactive_contribution.py
```

Named changed modules, the new test and invented evaluator pass `py_compile`.
`git diff --check` passes. No full-suite pass is claimed. Added explicit fallback,
malicious display delimiter/whitespace and private/missing-group non-read cases.

## Deployment and exact rollback point

Implementation commit: `2d36ec7`. Bridge-only reload completed after all pending
queue/worker/direct/proactive counts were zero. Health and OneBot reverse WebSocket
checks passed. NapCat start time, environment bytes, agent settings and editor
settings are unchanged. The temporary service post-hook override was removed and
the original hook restored. Private messages and proactive speech stay disabled.
No QQ test message was sent. Content-safe `deployment-report.json` records checks.

Exact authored rollback delta: `/tmp/qq-hermes-account-identity-authored.patch`.
Reverse application was checked against the worktree before commit; staged
application used the saved pre-task baseline, preserving all 67 unrelated dirty
paths. For rollback, first reverse-check that patch against the current tree,
then reverse only that delta and use the same idle bridge-only reload procedure.
Do not reset the whole runtime file or discard unrelated work. The equivalent
code/spec delta can be reconstructed from `2d36ec7^..2d36ec7` restricted to the
nine changed bridge modules, transcript spec and two changed test files.

Rollback patch SHA-256: `92f7f02693ca303748264244b031ad0c89ae50f904bf350a6254084ab510d07a`.

No follow-up variable was added after deployment. Production improvement beyond
these controlled cases must be judged from subsequent ordinary group traffic.
