# Phase 4B / M6: one chat date clock

Entry current-date context used the host local timezone while message labels used
UTC+8. The same mismatch affected the optional night window and daily proactive
counter. Use existing CHAT_TIMEZONE for the current clock and daily key; convert
explicit aware instants and interpret injected naive values as chat-local times.
Night-window epoch conversion is also UTC+8; injected aware clocks are converted.

53 tests pass, covering both UTC and Beijing midnight, a negative UTC offset,
naive injected time, message-label agreement, timezone-aware default clock and
00:30/08:30 night boundaries. Existing prompt/proactive contracts pass. Proactive
switches remain off; no send/model calls. Existing archives and historical dates
are never rewritten. See implementation.patch and verification.json; reverse
check passed. No commit/deployment. Next gate is independent answer closure.
