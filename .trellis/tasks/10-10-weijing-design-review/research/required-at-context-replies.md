# Required self-mention responses and contextual reply focus

Date: 2026-10-14

## Goal, baseline and scope

The user requested a behavioral change: every real outer QQ mention of Esti
must receive a response, including a message with no additional body. The prior
baseline admitted mentions as candidates, allowed the answering model to skip
them and retained a legacy unclear-mention filter. Context priority was chiefly
current-message anchoring followed by chronological history eviction.

This is a user-directed production rule, not a new participation research
ablation. The paired change clarifies how the same model resolves what to say
when the summons omits content. No provider, persona, search service, proactive
admission or additional generation stage is introduced.

## Implementation and design

- `onebot.is_at_me` reuses actual outer mention targets. An @all segment cannot
  mask a separately present self mention. Quoted/forwarded inner mentions and
  handwritten names do not establish the required signal.
- `handlers.direct_action_for_event` bypasses the unclear-message filter for a
  real self mention; other direct candidates retain their existing behavior.
- `reply_actions.Targets.reply_required` freezes that requirement with the
  platform-bound send snapshot. Control schemas exclude `skip_reply`, legacy
  action schemas exclude silence and resolution rejects silent completion.
- `answer_agent.run` carries an explicit runtime requirement even when delivery
  controls are disabled. It adds shared context priority instructions once,
  rejects forbidden silent controls before mixed retrieval and uses the existing
  bounded control repair. Empty-output repair cannot suggest silence in this mode.
- Current content/media and explicit quote establish the request. Omitted
  content is clarified by related recent requester/self exchanges, then current
  group conversation. Older memories provide supporting background. The model
  must not invent a thread from adjacency, author equality or stale summaries.
- Required transcript eviction removes optional background, then older ambient
  history, then recent ambient history, then requester/self anchors. The anchors
  are the requester's last two turns, latest self reply and latest four general
  history units; all remain evictable to meet the existing input budget. Account
  labels identify authors across renamed/duplicate displays. Complete turns and
  their platform notes remain chronological and are evicted together.
- The existing single editor receives the requirement in delivery context and
  preserves a meaningful contextual reply to bare @. No fixed output length or
  attention percentage is claimed or imposed.
- Both generated PNG/SVG pipeline illustrations and the public reply-rule
  documentation were updated to reflect required real-mention responses.

## Verification

First focused suite: 146 passed. Extended related suite: 315 passed, covering
required @, discretionary silence, delivery controls, native generation, role
transport, queue/coalescing, reply editing, identity, budget/preservation and
historical search provenance. The command used:

```bash
venv/bin/python -m pytest -q tests/test_required_at_reply.py tests/test_reply_actions.py tests/test_answer_agent.py tests/test_transcript_prompt.py tests/test_handlers_module.py tests/test_dialogue_memory_context_repair.py tests/test_name_trigger_boundaries.py tests/test_reply_mechanism.py tests/test_direct_reply_inflight.py tests/test_reply_queue_module.py tests/test_reply_compression.py tests/test_account_identity.py tests/test_direct_answer_preservation.py tests/test_direct_answer_budget.py tests/test_search_answer_provenance.py
```

The extended run exposed an outdated identity-test assertion: it counted an
account label across the whole serialized history response, including echoed
filter conditions. The assertion now checks exactly two result rows with the
expected account, preserving the actual renamed-person/duplicate-name contract.
No history retrieval behavior was changed for this issue.

After tightening the relative eviction ordering of requester anchors versus
recent ambient history, the required-reply, transcript and identity tests were
rerun. Runtime was reloaded by restarting only `qq-bot.service`. A transient
offline reading immediately after the initial restart was rechecked with the
authenticated status owner: connected and online were true. The subsequent
status script reported OK=4, WARN=0, FAIL=0. No test QQ messages or live model
probes were sent; test archives and model responses were synthetic/isolated.

## Boundaries, limitations and rollback

Provider/time/token/queue/platform failures retain their existing reporting;
required response does not guarantee delivery through an unavailable service.
Recall and duplicate handling remain active. Group separation and credential
protection remain intact. The administrator's persona file was not modified.

Tests establish routing, control and retention behavior; they do not establish
human-rated quality for naturally ambiguous summons or actual model latency.
There is no extra normal-case model request, but forbidden silent output may
consume the existing bounded repair round.

No standalone implementation commit was made: the workspace already contains
uncommitted earlier user-directed work. For rollback, reverse only this record's
required-at additions to the six listed runtime modules and associated tests,
restore discretionary skip schemas/controls and chronological eviction, and
restart the bridge. Do not reset whole dirty files or remove pre-existing work.
The native NapCat login configuration is separate and was not altered.

Next quality check: observe normal user-initiated empty and contextual @ calls
through existing traces, verifying which current topic is selected. Improve
referent resolution only if actual misassociation appears; do not reinstate
silence for a verified real self mention or add a fixed reply-length quota.
