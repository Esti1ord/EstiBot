# D2d: identify protocol rejection shapes (2026-10-28)

D2c failed with controller_protocol after real tool proposals. Its aggregate
trace does not distinguish body-plus-tool from schema errors. Run the four same
requested probes once with the unpromoted workflow candidate and read-only
transport-shape observations: nonempty content, truncated flag, offered tool
names, parse/schema validity, and fixed known argument-field validity. Do not
record body, argument values, hidden reasoning, secrets or raw provider errors.
This is diagnosis, not a rerun to replace failed scores or promote selection.

Freeze all imported source hashes, driver, inputs/settings/role and policy before
calls in a new private directory. Maximum four arms, 44 real attempts, same
request budgets; no retries or QQ traffic. Output-directory creation is exclusive
and each arm has a started marker. Source check at completion. No human labels.

Use the result to reproduce a specific failure with mocked tools before changing
behavior. Any behavioral repair needs its own preregistered comparison, retaining
D2c/D2d negative evidence.

## Result

All four requests completed workers and parent replies in this diagnostic. It did
not reproduce D2c's parent rejection, so no relaxed controller validation is
justified. Worker read calls sometimes included ordinary prose; that is already
allowed internally and never becomes a parent reply. The D2c failure remains a
failure; these four diagnostic results do not override its frozen stage gate.

Code inspection found a separate deterministic handoff defect: Task.preview
included all captured source text, then omitted the entire report above 6000
characters. Reading section=report also returned all raw source text. Thus long
evidence hid a short valid report and forced parent source paging. A new repair
stage will separate the report projection from per-evidence source expansion.

Implementation checkpoint: `f00f141` (consolidated final candidate). Earlier
intermediate experiment code is retained in each run's private frozen-source
snapshot; this commit does not relabel those runs as the final version. Behavior
rollback: keep `SUBAGENT_ENABLED=false`; code rollback is a selective revert of
`f00f141`, preserving unrelated work. No database migration.
