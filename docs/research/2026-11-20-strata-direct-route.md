# Strata direct-reply deployment

The user authorized switching direct replies to the tested local Strata model and restarting the bridge. The previous generic thinking-disabled payload was accepted by Strata but still returned reasoning tokens.

Both plain-text and native-tool clients now pass their endpoint into the shared thinking override. When TEXT_MODEL_THINKING_DISABLED is enabled and the normalized endpoint matches STRATA_BASE_URL, requests use reasoning_effort=none. Other endpoints retain their previous payloads. The endpoint is deployment configuration, not a hardcoded address or a model-name heuristic.

Deployment sets both direct model aliases and a dedicated local API-key variable. Background model tasks, image/OCR, drawing, group configuration and the ordered fallback chain retain their previous settings. No test group messages were sent.

Validation: 109 focused tests passed, covering both transports, endpoint/port/path isolation, disabled and enabled settings, original DeepSeek behavior, and ordered failure/timeout recovery. Live synthetic requests using the deployment configuration passed plain text, native tool calling and tool-result continuation; both tool responses reported zero reasoning characters. The restarted process loaded the requested direct route, returned HTTP 200 with ok=true from /health, and remained active without restarts. This validates deployment and transport compatibility, not long-term group-chat quality or concurrent throughput.

Rollback: private snapshots of .env, model_client.py and native_chat.py were saved before the change. Restoring the direct-route environment keys and restarting qq-bot.service restores the previous direct model; the endpoint-specific code is inert when STRATA_BASE_URL is unset. Existing unrelated worktree modifications were preserved. No commit was created.
