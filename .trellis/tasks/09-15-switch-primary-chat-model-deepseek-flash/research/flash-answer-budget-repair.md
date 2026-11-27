# Flash answer-budget repair and vision credential audit

## Goal and scope

Repair repeated text-generation failures in the current model call chain and
audit the configured vision route. Keep the canonical environment loader,
structured messages, total deadlines, bounded fallback, and answer-only parser.
No production conversation or private image is replayed.

## Reproduced cause

The official Flash endpoint enables thinking by default. A fixed invented
arithmetic request with a 64-token budget returned HTTP 200, finish reason
length, zero answer characters, and 176 reasoning characters. The identical
request with thinking disabled returned 204 answer characters and zero reasoning
characters. Thus a successful trivial probe did not establish compatibility
with the bridge's short output budget. The earlier fallback-recovery record
does not establish the cause of all user-visible failures.

## Implementation

The text client explicitly requests thinking disabled for deepseek-flash and
deepseek-v4-pro on the exact official hostname. Other endpoints and models keep
their existing payload. This applies to direct, proactive, summary and background
calls through the same client. Token limits, deadlines and fallback attempt
budgets stay unchanged. The parser never promotes reasoning_content to an answer.

## Vision finding and blocker

The primary vision model is configured as gpt-5.5. Both vision credential
references point to a missing historical environment variable. This is a separate
configuration failure, not evidence that Flash supports images. The operator must
supply the credential for the configured vision provider before authenticated
invented-image verification and image rollout can be completed. Never send the
DeepSeek credential to a different provider to guess compatibility.

## Verification and rollback

78 focused tests passed across text policy, model client, text HTTP integration,
vision and configuration. New tests cover exact endpoint/model scoping, unchanged
token budget and call count, and reasoning-only privacy. Synthetic live validation
uses fixed invented text and reports only lengths, status and elapsed time.
Rollback removes the scoped thinking override from model_client.py and restarts
the actual qq-bot.service. This record makes no claim of completed vision repair
or proven end-to-end QQ delivery.
