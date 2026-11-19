# Kimi relay latency and misleading TLS diagnostics (2026-11-19)

## Question and scope

The user observed relay log responses within ten seconds, conflicting with local
timeouts. Inspect existing content-free usage records and trace a few invented,
minimal requests. Do not replay private chat, generate images, send QQ messages,
or change model routing, prompts, deadlines, fallback order or concurrency.

The preceding comparison established client-observed latency, not that model
inference itself was slow. This investigation narrows that distinction.

## Controlled observations

HTTPX trace events were reduced to event names, elapsed seconds and exception
classes. Credentials, URLs, request contents and returned text are excluded.
The Kimi and GPT routes resolve to the same normalized HTTP endpoint, using
different existing credentials. Both bypass environment proxy variables as in
production. Each request has a 45-second total diagnostic deadline, a tiny answer
budget and disabled thinking. Live probes do not enter the production ledger.

| Probe | TCP complete | TLS complete | Request sent | Headers | Complete |
| --- | --- | --- | --- | --- | --- |
| Kimi, non-streaming | 0.073 s | 0.569 s | 0.569 s | none | timeout 45.044 s |
| GPT 6.1 Terra, non-streaming | 0.022 s | 0.512 s | 0.516 s | 1.915 s | 1.917 s |
| Kimi, streaming | 0.072 s | 0.528 s | 0.529 s | 33.264 s | 33.417 s |
| Kimi, explicit non-streaming | 0.022 s | 0.503 s | 0.504 s | none | timeout 45.013 s |

The final pair started at 17:45 local time. Streaming returned a successful
HTTP 200 event stream with content and its completion marker. Its body finished
about 0.15 seconds after headers. Streaming alone did not produce a sub-ten-second
response. Small samples and concurrent production traffic prevent a general
streaming-versus-non-streaming performance conclusion.

The observed delay is after sending the request and before receiving headers.
These samples exclude local prompt assembly, tool execution and slow local TLS
handshake as the cause. They cannot distinguish relay queueing, upstream wait,
internal retry, buffering or return-path delays without matched relay records.
The same-endpoint GPT control also does not prove the differently routed upstream
paths are equivalent. User relay evidence (timestamp, model and first-token versus
full-duration fields) was requested for one-to-one correlation.

## Existing production evidence

A local-day snapshot during investigation found 41 primary direct_reply_agent
calls, all timed out. Background fact extraction had 441 calls: 340 successes,
95 HTTP failures and 6 transport failures. Of those successes, 64 finished within
ten seconds; successful latency median was 50.08 seconds and p90 102.49 seconds.
These are distinct purposes with different payload sizes and time budgets;
background successes must not stand in for successful foreground chat latency.
Recent individual HTTP failures included 524 at approximately 125 seconds.
Counts are a point-in-time snapshot, not a completed-day total.

## Confirmed local bug and minimal correction

The timed-out live probe had this exception chain:
TimeoutError -> CancelledError -> SSLWantReadError. TLS had already completed.
`failure_type` formerly treated any nested SSLError subclass as a TLS failure,
misclassifying the ordinary nonblocking WANT_READ signal retained at cancellation.
It now ignores SSLWantReadError and SSLWantWriteError when walking causes, then
uses the existing outer timeout/read/connect classification. Genuine TLS and DNS
errors remain classified as before. No exception text is logged. Historical
records remain unchanged and their TLS labels alone are not reliable evidence
of failed handshakes. This correction improves diagnosis; it does not remove the
observed provider-side wait or change fallback decisions.

## Validation and rollback

170 targeted tests passed across network failures, usage recording, API status,
fallback deadlines and drawing. Tests include both TLS wait signals beneath
cancellation, typed timeouts/read failures, and a real async deadline retaining
SSLWantReadError. Existing real TLS/DNS classification is retained. Diff whitespace
and compilation checks pass.

Implementation commit: `0a80f8b`. Deployed by restarting qq-bot after the idle
check. Health and online heartbeat passed; current-invocation error lines were
zero. Revert only the classifier change to roll back. No deployment
configuration changes were needed.
The next diagnostic step is matched relay timing evidence, not a higher timeout
or an unmeasured streaming migration.

## User relay evidence follow-up

The user clarified the example is a non-streaming **complete** request, displayed
as 9 tokens/second, 44598 input / 87 output tokens, total 10.0 seconds. Thus that
example cannot be explained as first-token versus completion timing. Searching
the retained usage ledger found no exact token-pair match. Timed-out calls have
no returned usage, so absence of a match neither disproves the relay record nor
establishes another client. Timestamp and model were requested for correlation.
Do not claim that the user confused the two timing fields or that model inference
itself is the established bottleneck.
