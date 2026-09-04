import itertools

import pytest

from qq_hermes_bridge import dialogue_turn_trace, runtime_stats


def test_unbounded_stage_iterable_is_rejected_after_fixed_prefix():
    queue = dialogue_turn_trace.TurnStageObservation.normalized("queue", "ok", 1)

    with pytest.raises(ValueError, match="invalid_trace"):
        dialogue_turn_trace.finalize_turn_trace(
            interaction_id="3" * 20,
            validate_interaction_id=runtime_stats.validated_interaction_hash,
            route="direct",
            observations=itertools.repeat(queue),
            outcome="replied",
        )

