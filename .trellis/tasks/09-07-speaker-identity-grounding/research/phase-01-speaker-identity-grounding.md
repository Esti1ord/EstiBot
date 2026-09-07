# Phase 01: explicit self identity and statement ownership

## Authorization and baseline

On September 7 the user approved the ordered dialogue repair priorities and
authorized read-only reference to a designated peer bot's local conversations.
This supersedes OCR as the immediate work priority, without changing any OCR
experiment or the frozen relation-aware planner. Baseline HEAD: `17e2191`.
Existing uncommitted episodic-memory/search/runtime work is not this experiment.

## Reference observations (not evaluation labels)

The designated account was matched by its archive display name, then selected by
its account key in memory. September 6-7 contained 82 peer records. A systematic
every-fourth-record sample yielded 21 context windows, including command replies
that are excluded from language judgments. No private source text or identities
are reproduced here or in tests.

Useful observed mechanics: keep self distinct from a member when asked about
that member's life; distinguish participants sharing a display name; answer the
current requested slot; acknowledge an unknown abbreviation without blocking
known portions; join a joke through a short relevant turn rather than a lecture.
Counterexamples include unsupported factual certainty and confrontational
phrasing. The peer is a qualitative reference, not ground truth or a persona to
copy. It is not automatically admitted to fact/style learning. This sample is
not a blinded preference study, paired model comparison or error-rate estimate.

## Code-backed gap and chosen single variable

`proactive.normalize_name_triggers` already owns canonical configured self aliases
for direct/proactive routing. `runtime.build_prompt` and `build_proactive_prompt`
do not carry that identity mapping to `prompt_service`. The canonical persona
contains only the primary name. Existing context rows retain author names, IDs
and bot-history annotations, but lack an explicit shared self/first-person
ownership contract at the generation boundary.

Compare unchanged prompts against the same prompts with one bounded identity
grounding unit: the configured self-alias data plus its interpretation/ownership
instruction. No semantic classifier, alternate author guess, or output regex is
added. This repairs a verified input omission; it cannot guarantee model obedience.

Alternatives considered: persona-only alias text would drift from routing;
enabling the frozen planner would bypass its unresolved human/runtime gates;
rebuilding all context and memory would combine several variables. Select a
shared immutable alias snapshot consumed by all three existing compilers.

## Frozen implementation scope

- Default-off `SPEAKER_IDENTITY_PROMPT_ENABLED` plus explicit
  `SPEAKER_IDENTITY_PROMPT_GROUP_IDS`, intersected with normal allowed groups.
- Preserve pinned rollout control and rollback groups: identity injection is
  available only when the existing rollout uses current configuration. Do not
  alter an enrolled experiment's frozen live or shadow prompts.
- Read aliases through the canonical normalizer at prompt time, not a second
  environment alias setting. Snapshot is bounded, immutable, repr-hidden and
  revalidated against forged fields. Malformed configuration gives no injection.
- Alias names are neutralized untrusted data, never instructions. A fixed trusted
  instruction maps self references while preserving multi-target/quotation
  ambiguity and ownership of each author's first-person statements.
- Do not infer another account is self from its display name or fluent output.
- Direct/proactive current content, quote/recent data, briefs, model calls,
  generation budgets, search, OCR, participation and sends remain owned by their
  existing code. No persistence or remote call is added.
- Keep the new unit bounded and preserve the direct no-SILENT / proactive
  exactly-one-SILENT output contract and exact disabled rollback.

## Validation and release boundary

Before a visible experiment: invented exact-type/forgery/privacy/alias tests,
six compiler-route combinations, unchanged other prompt sections/briefs,
budget boundaries, runtime late-bound aliases, disabled/unlisted/disallowed and
pinned-rollout equivalence. The positive test-file allowlist will be recorded
before execution; no broad discovery or sealed language fixture readers.

This checkpoint implements and verifies the input contract only. No model-output
accuracy, human preference, actual misattribution reduction, or live deployment
may be inferred from passing string/unit tests. Production remains disabled.
After checkpoint review, a separate invented paired generation comparison must
hold model, task, context and decoding fixed; zero new severe identity/ownership
errors is a hard floor before an independently recorded small visible canary.
Do not start the next semantic variable before reviewing this checkpoint.

## Rollback

Disable the public identity switch; no data migration is needed. Existing
compiler selection and pinned rollback remain byte-identical when disabled.
Implementation commit, commands, results and limitations will be recorded below.

## Positive verification allowlist (before execution)

Initial command: `./venv/bin/python -m pytest -q tests/test_speaker_identity.py`.
This new file constructs invented values only and imports pure prompt, command,
alias and canonical routing-normalization owners; it has no research-input,
archive, model, network, publisher or sealed-fixture reader.
Shared `tests/conftest.py` disables live persistence before runtime imports.
No broad test root or negative-ignore discovery is authorized by this record.

Additional reviewed allowlist: `tests/test_speaker_identity_runtime.py`,
`tests/test_prompt_service_module.py`, `tests/test_social_prompt_compiler.py`,
`tests/test_prompt_envelope_module.py`. The first uses invented events and
temporary module state, disables all live persistence through shared conftest,
stubs private prompt-data providers/logging and makes external calls fail. The
other three import pure prompt/command owners and contain no filesystem research
readers. No historical fixture/evaluator/publication suite is collected.

## Implementation and verification results

- Added `speaker_identity.py`, optional snapshot propagation through commands and
  prompt service, and a shared default-off group-gated runtime adapter. Existing
  context content and classifier decisions are unchanged. This is not a full
  participant registry, thread resolver, or automatic ownership proof.
- Initial pure suite: 43 passed. Initial five-file run: 123 passed and 21 setup
  errors because the new runtime test named a nonexistent statistics stub. Fixed
  the test to stub the actual `emit_perf_stat` boundary; no production behavior
  or expected assertion was relaxed. Runtime-only recheck: 21 passed.
- Added explicit frozen Shadow-candidate byte-equality and duplicate-policy
  checks. Final five-file command: **145 passed** in 3.57 seconds.
- No standalone lint/type-check configuration exists at the usual project roots;
  named Python compilation and diff/Trellis checks supplement the tests below.
- Named six-file `py_compile`, `git diff --check`, and
  `task.py validate .trellis/tasks/09-07-speaker-identity-grounding` all passed.
- Production switch remains absent/off. No service restart, visible send, remote
  generation, peer-text learning, archive write or sealed-fixture access was part
  of the verification. Generated-reply effectiveness remains unmeasured.

## Checkpoint and next step

Implementation: `306fe35` (`feat: add opt-in speaker identity grounding`). The
shared runtime, example environment and pytest config were staged using only
the owned additions against HEAD; pre-existing work remains uncommitted and
untouched. Tests describe the current working-tree verification, not a clean
whole-release certification. Disable the switch for exact behavioral rollback;
the prior code baseline is `17e2191`.

This is the first bounded slice of priority 1, not completion of identity
resolution or the full ordered roadmap. In particular, nickname collision
resolution and model compliance are not implemented/proven by an alias card.
Keep this task active at checkpoint review. Next: separately freeze and run an
invented paired generation check of this exact candidate before any visible
activation. Only then assess remaining identity/author failures; do not jump to
thread, factuality, participation or style changes merely because tests passed.
