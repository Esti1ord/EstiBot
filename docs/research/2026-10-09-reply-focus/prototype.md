# Reply focus: policy-only prototype (negative evidence)

2026-10-09. Baseline: e8f24e11338bb6a7aca8c87aadb523b632f635d1.
Goal: remove unrelated branches while preserving required details, with no extra
provider calls or answer-length target. The first treatment added current-intent
instructions, a final-task reminder and moved tool metadata before the question.

The fixed invented editor cases and generated cases are in evaluate.py. The first
exploratory generation used reasoning off, unlike production low reasoning, so it
is not a production latency comparison. Deadline was eight seconds, no tools or
retries. prototype-report.json preserves all 20 observations. Editing still
retained buying advice for a reaction, mishandled explicitly excluded fictional
recommendations, and rewrote required code. A generated recommendation also
pulled in another speaker's unrelated question. This was not deployed.

The gate for the next protocol was to distinguish editing from fresh answering,
using a fixed task field rather than additional history or another provider call.
No private chat was replayed, no QQ message sent, no speech scope changed.
