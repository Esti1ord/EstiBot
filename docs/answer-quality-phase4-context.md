# Answer quality phase 4: context and evidence capacity

2026-10-09. Hypothesis: independent ingestion, subject resolution, typed evidence,
page extraction and rendering caps discard details needed for complete answers.
Phase 1 preserved direct answer structure; phases 2/3 budget and native tools are
held while these context limits are corrected. No Trellis ceremony was used.

## Implementation and bounds

Recent history defaults to at most 90 messages, 4000 characters each. Direct current
questions have a 12000-character budget (16000 ceiling), with 48000 total prompt
characters (100000 ceiling). Oversized individual context keeps setup and tail with
an omission notice. Transcript retains whole-turn attribution when evicting old
turns; current question and quote remain stronger than background. Other direct
renderers admit 32000 recent, 12000 quote/search, 8000 image and 9000 memory characters.
Old already-clipped cache content cannot be reconstructed by raising these values.

The subject resolver's 200-character result is no longer substituted for an actual
long native question. The public-only researcher receives up to 12000 sanitized
characters, preserves final requirements, and scans original input for credentials
before truncation can hide a credential label. Public queries still have the old
200-character outbound bound. Native mode uses model-owned subject handling even
when the independent planner switch is off; no keyword sufficiency veto is added.

Pages default to 8000 readable characters per read (12000 ceiling) through config,
fetch normalization, extraction, typed page evidence and native tool observation.
Readable mode keeps document order, including div/span-only pages and paragraphs
longer than the old 4000-character parser slice, and bypasses paragraph scoring.
`offset` continues later text; `find` locates literal text locally without sending
it to a site or to the public-query model. Public page links become new source IDs.
Download remains 5 MB by default, 10 MB ceiling; readable parsing caps at 500000
visible characters. Offset/total/next metadata and byte/parser truncation are honest.
DNS-pinned SSRF/redirect/encoding protections remain; no proxies/private URLs.

Original history now shows up to 4000 characters near actual matched words, rather
than the first 1800, within a 12000-character tool result with retained names/times/
aliases and omission notices. Existing digest verification, eligibility rereads and
effective deletion are unchanged. No archive learning cap or consent is expanded.
Native final character truncation discloses omission. Explicit source requests can
attach a revalidated link from an actually read page without inventing a sufficiency
score; unread links never receive that privilege. Ordinary privacy/output cleanup
and paragraph preservation remain. Content-safe admin metadata exposes agent mode
and budgets. Native failover retains observations only when both routes validate as
official DeepSeek HTTPS, exact hostname, default/443 port and no user-info, irrespective
of memory switches. An initial broader proposal was rejected by automatic review;
the scoped implementation passed review and has negative endpoint tests.

## Validation and limitations

Final relevant matrix: 554 tests (command is the 29-module direct/model/config,
transcript/context/prompt/envelope, page/search, memory/vision, transport/output and
proactive suite). Additional tests cover long final requirements, 90 short turns,
late page/history matches, local locator data boundaries, credential-label clipping,
history deletion, source attribution, public question projection, runtime send-once,
and official-only failover. Source whitespace checks (excluding stored diff patches)
and Python compilation pass. Stored patches retain required blank-context prefixes.

Real configured-provider checks use only invented/public questions, never replay
private history or send QQ messages. Phase 2 math: 1335 characters, correct equation,
equilibrium and stability, 8.42 s. Phase 3 native lookup: two rounds, one tool, correct
calculation, 535 tokens, 3.62 s. A public documentation question under the still-old
1200 page setting first missed requested details; a second run covered them but
needed nine tools/37.76 s. With the final 8000 setting and local locator: four rounds,
four tools, 2843 tokens, 2358 answer characters, 22.03 s, all requested topic slots
covered. Four key example results were independently checked using local Python.
These are compatibility/completeness checks, not blind human grading, a controlled
accuracy A/B result, or proof that every subsequent real answer is correct.

An exploratory full suite had 4110 passed/43 failed/1 skipped. It overlapped late
implementation edits, causing stale-module failures; relevant tests were rerun in
fresh final-version processes. The remaining legacy checks are not claimed green:
11 environment/HTTP-WS/old architecture failures reproduced in the phase-1 working
baseline (that overlay had 12 failures total), and 18 unchanged frozen-study checks
still fail on outdated lock assumptions/missing old artifacts. No archived evidence
or old research gates were rewritten to make them pass. The final relevant matrix
is green and distinct from that exploratory result.

## Activation and rollback

Deployment settings and aggregate health verification are recorded separately in
`answer-quality-rollout.md`. Models, memory permissions, private/proactive switches
and unrelated private settings are preserved. New defaults affect future context;
there is no historical content reconstruction or unapproved historical replay.

Exact authored working-tree delta: `answer-quality-phase4-rollback.patch`.
Disable `DIRECT_ANSWER_AGENT_ENABLED` first; reverse this patch before phase 3 then
phase 2 patches, always with `git apply --reverse --check`, preserving existing work.
The prerequisite checkpoint records already-deployed owners and is not reversed
as an authored behavior change. Config rollback restores only the listed settings
from the protected pre-deployment snapshot, preserving subsequent unrelated edits.
Implementation/rollback points are available in git; no root research goal is ended.
