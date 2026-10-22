# Phase 5B.3: ellipsis inside output bound

Entry clip_result sliced max_chars then appended an ellipsis, producing one
excess character. Reserve its one character inside the same positive limit.
Budgets 1/2/8/20, short text and zero/unbounded behavior are covered in the
158-test passing set. No model/provider call, new setting, deployment or commit.
Diff: vision.py and test_vision_clip_budget.py; shared reverse-checked patch.
