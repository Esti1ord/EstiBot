# Phase 2B / M8: bounded frame query

Goal: preserve local background retrieval when the selected frame text exceeds
its existing 1200-character query contract. The entry adapter passed the whole
text; the contract rejects 1201 characters and runtime returned no background.
Only the retrieval text projection changes. After the existing direct/proactive
source selection and empty fallback, clip to shared MAX_QUERY_CHARS before
lexical matching. The compatibility path now uses that same constant. No larger
contract, provider calls, routing or group-permission change is introduced.

Synthetic boundary cases cover 1200, 1201 and 12000 characters across direct,
proactive and non-frame routes. They execute real existing-owner lexical
retrieval and context rendering and verify the exact selected prefix, group and
one retrieval. Existing frame/group mismatch and participant tests remain in the
157-test passing target suite. No live traffic or private store is used.

This deliberately preserves the existing prefix projection; text past its bound
is not claimed to participate in retrieval. See verification.json, baseline.json
and the stage-entry-relative implementation.patch. Reverse-check and compilation
passed. No commit or deployment was made. Next gate: independent search repair.
