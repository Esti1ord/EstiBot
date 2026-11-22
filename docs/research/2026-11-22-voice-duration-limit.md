# Voice duration relaxation and failure classification

The user reported a voice limit failure and requested relaxation. The latest
observed synthesis failure at 15:35:06 returned unavailable after 6547 ms, not
a request timeout. The local service discards stdout/stderr and formerly folded
engine exceptions into failed, which the client then folded into unavailable.
Existing evidence therefore cannot prove duration was this failure's cause.

The actual duration cap was 30 seconds. Raise it to 60 and the WAV byte limit
from 8 to 16 MiB, accommodating a full utterance at all supported sample rates.
Reuse the same constants at engine generation, service validation and bridge
download/validation. Prompt descriptions share the duration constant. Preserve
concise speech guidance, language parameters, queueing, client timeouts and the
Chinese-only proactive setting; no replay of private speech or real QQ test send.

Separate duration from size at the engine and WAV checks, and preserve only fixed
error statuses across local HTTP. Unknown engine exceptions retain failed and
never expose raw exception content. This repairs diagnosis without enabling
content-bearing service logs or adding retry loops.

250 tests passed in 18.29 seconds across test_voice_output, test_speak_tool,
test_speak_command, test_voice_all_groups and test_reply_actions, with deployment
SQLite preload. New and updated fixtures cover 30+ / 45 / 60 seconds, boundary
failure, multi-span/lead-in aggregation, 8/32/96 kHz byte compatibility, and HTTP
error classification. Compilation and whitespace checks passed. Audio/model/QQ
tests are mocked; no subjective quality or historical-cause proof is claimed.

Deploy by restarting both services while reply/media jobs and the GPU are idle.
Rollback the scoped commit and restart both services to restore prior limits.
No configuration changes or private identifiers are included in this report.
