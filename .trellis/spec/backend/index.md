# Backend Development Guidelines

> Best practices for backend development in this project.

---

## Overview

This directory captures executable backend contracts for the QQ Hermes bridge.
The most important current contracts are runtime module organization,
content-safe observability, and command fallback quality.

---

## Pre-Development Checklist

Before changing backend runtime, configuration, logging, or metrics:

1. Read [Directory Structure](./directory-structure.md) if touching `bridge.py`,
   `qq_hermes_bridge/runtime.py`, module layout, or deployment imports.
2. Read [Logging Guidelines](./logging-guidelines.md) if touching runtime stats,
   content analysis logs, `/metrics`, or observability env vars.
3. Read [Quality Guidelines](./quality-guidelines.md) for testing expectations
   once populated.
4. Read [Prompt Guidelines](./prompt-guidelines.md) if touching direct/proactive
   prompt construction, search-use rules, factuality, or metric-estimation behavior.
5. Read [Chat Archive Guidelines](./chat-archive-guidelines.md) if touching
   local chat archiving, archive configuration, storage, or runtime archive hooks.
6. Read [Participation Shadow Guidelines](./participation-shadow-guidelines.md)
   if touching A4/A5 runtime observation, structured callbacks, social-action
   projection, role-action reconciliation, or their aggregate admin/metrics state.
7. Read [Dialogue Planner Shadow Guidelines](./dialogue-planner-shadow-guidelines.md)
   if touching same-frame ambiguity/reference planning, its frozen challenge,
   runtime observer/stat wiring, or cross-restart gate.
8. Read [Background Facts Guidelines](./background-facts-guidelines.md) if
   touching automatic group facts, their SQLite store, extraction queue,
   EvidenceBundle retrieval, prompt consumption, or admin lifecycle operations.
9. Always read shared guides in `.trellis/spec/guides/index.md`.

---

## Guidelines Index

| Guide | Description | Status |
|-------|-------------|--------|
| [Atmosphere Observer](./atmosphere-observer-guidelines.md) | Group-local ShanghaiTech background understanding and thresholded opportunities; no sends | Observation-only |
| [Group Moderation](./group-moderation-guidelines.md) | Bot operators, group-local ignored senders and drawing quota exemptions | Active |
| [Group Fun Commands](./group-fun-guidelines.md) | Manual daily posters, PJSK stickers, bounded jobs and source lifetime | Active |
| [Directory Structure](./directory-structure.md) | Module organization, runtime split, `bridge:app` compatibility contract | Active |
| [Database Guidelines](./database-guidelines.md) | Database and migration conventions | Not applicable |
| [Primary Chat Congestion](./primary-chat-congestion-guidelines.md) | Foreground concurrency, cooldown and demand-driven recovery | Active |
| [Ordered Text Fallback](./ordered-text-fallback-guidelines.md) | Optional third text route, request pinning and independent drawing credentials | Active |
| [Error Handling](./error-handling.md) | Error types, handling strategies, model provider fallback contracts | Active |
| [Speech Intent Guidelines](./speech-intent-guidelines.md) | Request-local proposals, sources and offline review | Active |
| [Quality Guidelines](./quality-guidelines.md) | Code standards, forbidden patterns | Active |
| [GLM Chat Evaluation](./glm-chat-evaluation-guidelines.md) | Current-model live behavior suite, local tool fixtures and independent review | Active |
| [Logging Guidelines](./logging-guidelines.md) | JSONL runtime stats and Prometheus `/metrics` contracts | Active |
| [Prompt Guidelines](./prompt-guidelines.md) | Direct/proactive prompts, address/quote and knowledge/expression boundaries, search factuality and metric evidence gates | Active |
| [Transcript Prompt Guidelines](./transcript-prompt-guidelines.md) | Source-separated role turns, quote hydration and current-question anchoring | Active |
| [Conversation View Guidelines](./conversation-view-guidelines.md) | A1 same-material, single-test-group source projection | Active |
| [Conversation Controller Guidelines](./conversation-controller-guidelines.md) | B single-loop reading, plan boundary, shared budgets and scoped release | Active |
| [Conversation Social Plan Guidelines](./conversation-social-plan-guidelines.md) | C offline action/addressee planning with fixed participation and content | Active |
| [Conversation Expression Guidelines](./conversation-expression-guidelines.md) | Scoped C2/D/E candidates, exact final body and bounded delta redecision | Active |
| [Conversation Context Replay](./conversation-context-replay-guidelines.md) | Authorized real-source validation, shared plans and blind C2 review | Active |
| [Image Recovery Guidelines](./image-recovery-guidelines.md) | OneBot image-link refresh, shared deadline and acquisition boundaries | Active |
| [Draw Command Guidelines](./draw-command-guidelines.md) | Explicit text-to-image, global single flight, no waiting, guarded image delivery | Implemented |
| [Voice Output Guidelines](./voice-output-guidelines.md) | Default-off group-scoped GPU synthesis, delivery, fallback and transcript ownership | Implemented; live validation pending |
| [Vision Comparison Guidelines](./vision-comparison-guidelines.md) | Authorized synthetic route screening, fixed budgets and unknown relay pricing | Active |
| [Chat Archive Guidelines](./chat-archive-guidelines.md) | Private archives, source-bound lexical history indexes, filesystem safety, privacy and rollback | Active |
| [Participation Shadow Guidelines](./participation-shadow-guidelines.md) | Default-off A4/A5, fixed-speak ReplyBrief, and role-action Shadow contracts | Active |
| [Dialogue Planner Shadow Guidelines](./dialogue-planner-shadow-guidelines.md) | Same-frame ambiguity/reference treatment, aggregate-only runtime Shadow and frozen gates | Active |
| [Background Facts Guidelines](./background-facts-guidelines.md) | Group-isolated automatic facts, confidence/lifecycle gates, retrieval, prompts, observability, and admin contracts | Active |
| [Episodic Recall Guidelines](./episodic-recall-guidelines.md) | Small-group direct recall, existing scope/switches, prompt consumption and rollback | Active |
| [Image Memory Guidelines](./image-memory-guidelines.md) | Bounded image observations and source/time/uploader/topic joint retrieval | Active |
| [Group Admission Guidelines](./group-admission-guidelines.md) | All-group discovery, private-message rejection, independent memory scope | Active |
| [Manual Profile Retirement](./manual-profile-retirement-guidelines.md) | Removal of handwritten member data, alias matching and synchronization | Active |
| [Action Tools](./action-tools-guidelines.md) | Model-selected replacements for group commands and confirmed-output completion | Active |
| [Text Sending Guidelines](./text-sending-guidelines.md) | All-group model-owned immediate text delivery, receipts and same-turn completion | Active |
| [Subagent Guidelines](./subagent-guidelines.md) | Default-off single text worker, shared request budget, source leases and parent-owned sending | Active (D1 runtime; D2 offline evaluation) |

---

**Language**: All documentation should be written in **English**.


## Planning references (not implemented contracts)

[General Esti subagent design](../../../docs/esti-subagent-design.md) is the
reviewed D0 baseline. [Implementation plan](../../../docs/esti-subagent-implementation-plan.md)
tracks D1 through D5. D1's single-worker protocol and D2 offline comparison/diagnostic runners are
implemented; use the executable contracts above. Successful worker execution is
not evidence of quality gains. Human quality validation and live rollout remain
conditional on the documented gates.
