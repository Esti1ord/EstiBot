# Legacy direct prompt compatibility repair

## Goal and scope
Repair the user-reported direct reply failure after all-group deployment.
This is a compatibility repair, not a new research variable or consent expansion.

## Evidence and baseline
Runtime counters showed TypeError during planning, generation not reached, and
successful delivery of the failure notice. Background model calls still worked.
The runtime always supplies episodic_context, including an empty string. The
canonical prompt service accepted it, but the legacy commands wrapper did not.
Prior tests covered canonical renderers but only one actual runtime renderer.

## Reproduction and change
Parameterizing the existing real build_prompt test across legacy, envelope and
social_v2 produced one failure and two passes before the fix. Legacy raised
unexpected keyword argument episodic_context. Add the optional keyword to the
commands wrapper and forward it unchanged to the canonical builder.
Empty and non-empty wrapper output must equal canonical output.

## Boundaries
No model/route change, memory scope expansion, prompt wording change, new retry,
QQ test send or NapCat restart. Tests use invented temporary memory stores.
Existing unrelated transport and memory changes remain uncommitted.

## Validation
`./venv/bin/python -m pytest -q tests/test_episodic_recall.py
tests/test_episodic_recall_runtime.py tests/test_prompt_service_module.py
tests/test_commands_module.py tests/test_all_group_admission.py`: 73 passed.
Commands module compilation and git diff whitespace checks passed.
Deployment reloaded only the bridge using a temporary ExecStartPost override,
removed immediately afterwards. NapCat StartedAt was unchanged and OneBot was
connected and online. Admission remained all-group, private and proactive off.
One `/test` call used an invented group absent from both registry and filesystem,
not any real group or historical chat. It returned HTTP 200, ok=true and the
exact requested answer. Zero QQ messages were sent by this probe.

## Rollback and follow-up
The repair is an additive optional keyword, preserving calls that omit it.
Reverting it alone would restore the known legacy failure; do not use reverting
the all-group setting as a workaround. Keep runtime renderer coverage for every
future direct-prompt keyword. Commit is the isolated fix(commands) change for
this record; no private environment or group data is part of it.
