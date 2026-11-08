# All-group bilingual voice and independent group queues

## Goal and baseline

The user authorized opening voice to all groups, choosing Chinese or Japanese,
and using Chinese when no language is requested. During implementation the user
also requested independent group voice queues like drawing. Baseline `02ab632`
exposed a Japanese-only speak tool to one enrolled legacy group, with a global
running-plus-waiting queue.

## Resulting flow

Both tool and /speak support Chinese by default and Japanese on request. The
model receives concise language instructions. The tool takes text, optional
language (zh/ja, default zh), and a Chinese translation required for Japanese.
Script parsing and /speak completion follow the same default. Chinese sends only
voice; Japanese sends voice and then its Chinese translation. Confirmed spoken
text still enters same-group history with the actual audio message ID.

VOICE_OUTPUT_ALL_GROUPS=true opens admitted groups under the existing voice
master switch. Controller groups now expose speak normally; /speak bypasses only
the ordinary controller protocol, retaining its established dedicated voice
completion and current group context. Private/proactive behavior is unchanged.

Every group has its own admission owner, with **one active speech task and no
waiting request**. Commands and tools share that slot. Another request in the
same group receives a busy result, while another group can independently prepare
its response. Existing per-message dedup prevents a later model round retrying a
busy or already completed request. Recall and retained keys remain group-scoped.

The single local GPU model is still serialized. Admitted jobs wait for its client
lock; availability is rechecked before synthesis. The existing 120-second job
budget includes generation and GPU waiting; the existing TTS transport timeout
starts when the resource is acquired. The service continues to hold its worker
until real completion even if a client cancels. This is independent admission,
not parallel GPU inference or unlimited resource waiting.

## Implementation owners

- voice_output.py: shared zh/ja parser/default, conditional translation predicate,
  all-group setting and serialized TTS transport with a source recheck.
- voice_service.py: existing all_zh/all_ja engine routing, Chinese warm-up.
- reply_actions.py / answer_agent.py: schema and completion conditions; ordinary
  model-controlled tool choice remains intact.
- speak_command.py: GroupQueues and one admitted request per group.
- runtime.py: eligible-group checks, controller command compatibility, conditional
  translation sending, group owner and admin voice status.

No new model, external audio provider or extra translation call is added. Audio
limits, group data isolation, source guards, no automatic resend after uncertain
transport, and actual-send transcript ownership are retained. Tests use invented
text and mocked QQ; a local bilingual synthesis probe is planned after deployment
without sending any QQ messages.

## Rollback and verification

Set VOICE_OUTPUT_ALL_GROUPS=false to restore configured group enrollment; set
VOICE_OUTPUT_ENABLED=false for a master disable. Revert this implementation commit
and restart bridge plus TTS to restore the Japanese-only baseline, after active
voice/image/reply work drains. Leave unrelated workspace edits untouched.

Verification results and local synthesis timing are recorded after checks.
Perceived pronunciation and natural model use still require real listening;
WAV validation alone does not establish perceptual quality.

Automated validation: **599 passed in 46.82 seconds** across voice all-group/tool/
command/output/private-smoke/greeting, drawing tools, answering, reply actions,
speech intent, understanding, controller and candidate runtimes, subagents,
admin routes and /stat. Changed modules compile and `git diff --check` passes.
Deployment and local bilingual WAV results are recorded separately in the ignored
`logs/voice-bilingual-deployment-2026-11-08.json` so runtime observations do not
enter version-controlled fixtures.
