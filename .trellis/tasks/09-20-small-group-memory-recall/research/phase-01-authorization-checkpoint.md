# Authorization checkpoint

The execution approval reviewer rejected the proposed runtime/prompt integration
because it could transmit retrieved private group-history excerpts to the
configured external model provider without specific consent for that transfer.
The patch did not execute. No alternate execution path was attempted.

Completed unaffected work: a local-only episodic_recall adapter and tests using
invented temporary SQLite stores. No runtime import or wiring, live private
history reads, external provider calls, group sends, configuration changes or
service restarts were performed for this phase.

Validation: `./venv/bin/python -m pytest tests/test_episodic_recall.py -q` returned
14 passed. Cases cover recall versus ordinary chat, actual repository evidence,
dates, identifier omission, missing-store read-only behavior, group isolation,
disabled episodes and ambiguous competing events. This is not an end-to-end
memory acceptance result and does not establish improved live recall.

The user must explicitly authorize sending minimal relevant history excerpts
from the new test group to the currently configured official DeepSeek service
before integrating/enabling the consumer. Resume the same task after that
decision; do not claim memory is deployed or the program is complete. No commit
was made because the implementation is incomplete. Existing unrelated WIP is
preserved.
