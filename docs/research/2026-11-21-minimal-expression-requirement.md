# Minimal expression requirement — 2026-11-21

## User correction and scope

The operator rejected the earlier scenario-specific category/name rules and
recipe example, asking for general basic requirements without answer guidance.
This supersedes the category-granularity approach. Earlier records remain
unchanged, including their limited successes and failed probes.

## Changes

Reduce the shared scope rule to one general instruction: respond naturally and
briefly as a peer to the current utterance, then stop when enough has been said.
Reduce organization and current-intent instructions to paragraphing, necessary
information, context and factual/participant continuity. Remove question-type
branches, examples and prescribed expansion paths. Restore a neutral plan point
description, simplify legacy expression guidance and align the base-persona
bullet; remove its redundant serious-help procedural instruction.

The common rule still reaches both concise native planning/final answering and
default/custom-role generation/editing. No new model call, word limit, classifier,
post-processing or group-specific exception. Unrelated persona characteristics,
source/permission rules, tool execution and sending are retained.

## Verification and boundaries

Use existing dispatch/role/controller/transcript/editing/forward-card tests.
Remove the prior test assertion that required the rejected category-specific
plan guidance. Keep assertions that the shared rule reaches both real request
phases once and original source material is retained. No provider samples are
used to iteratively tune scenario wording in this change; no group messages sent.
Automated protocol tests cannot establish naturalness or guarantee brevity.

203 related tests passed in 13.03 seconds. Changed modules compile and
git diff --check passes. Existing multi-renderer tests now verify the common
requirement and absence of retired scenario guidance instead of demanding the
removed detailed clarification wording.

## Rollout and rollback

Commit the scoped prompt/spec/test changes and restart an idle bridge. Revert
this commit to restore the earlier wording, though that wording is now explicitly
rejected by the operator. No runtime configuration or persistent schema change.
