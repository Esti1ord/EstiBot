# Uniform brief replies

## Goal and baseline

The user requires brief replies in every group. The existing baseline already
defaults to one or two sentences, but independent-role instructions refer to
local length preferences and tool-backed questions can encourage excess detail.
This change strengthens the common editorial instruction; it does not change
identity, cognition, tools, routing or model parameters.

## Implementation

`conversation_voice.EVERYDAY_BREVITY_RULE` applies to both role branches and the
existing editor. Knowledge questions, search results and recalled history receive
the same default as ordinary conversation. Role identity, teaching style, tool
use and topic complexity do not justify expansion by themselves. Respond to the
current point and stop; remove unsolicited background, advice, repeated wording,
summaries and closing questions. The base rule and editing task agree with it.
Explicit detailed requests and essential qualifications retain necessary detail.
There is no mechanical clipping, output quota or additional model request.

## Validation and limitations

`./venv/bin/python -m pytest -q tests/test_role_policy_selection.py
tests/test_group_role_prompts.py tests/test_reply_compression.py
tests/test_conversation_voice.py`: 87 passed.

Scoped `git diff --check` passed. Before deployment all four runtime reply-pending
counters were zero. These tests verify policy transport and existing behavior,
not natural-language compliance; evaluate that from subsequent natural messages.

## Boundaries and rollback

No group data or external request is added; group isolation and usage accounting
are unchanged. The existing ledger remains intact. No isolated commit exists.
Rollback only the wording changed in `conversation_voice.py`, `base_persona.md`
and `reply_compression.py`, preserving unrelated workspace changes. Further
input-cost optimization remains deferred pending natural accounting data.
