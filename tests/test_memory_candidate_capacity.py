from qq_hermes_bridge.episodic_memory_service import EpisodicMemoryService, EpisodicMemoryPolicy


def test_configured_four_thousand_character_candidate_reaches_contract(tmp_path):
    service = EpisodicMemoryService(tmp_path, key_secret=b"invented-capacity-secret",
                                   policy=EpisodicMemoryPolicy(max_candidate_chars=4000))
    args = dict(group_id=101, turn_id="invented", user_id=22,
                speaker_label="虚构甲", observed_at=1800000000.0)
    candidate = service.candidate(**args, text="虚构记忆" * 1000)
    assert candidate is not None and len(candidate.text) == 4000
    assert service.candidate(**args, text="虚构记忆" * 1000 + "超") is None


def test_default_policy_still_respects_its_explicit_lower_limit(tmp_path):
    service = EpisodicMemoryService(tmp_path, key_secret=b"invented-capacity-secret")
    assert service.candidate(group_id=101, turn_id="invented", user_id=22,
        speaker_label="虚构甲", observed_at=1800000000.0, text="字" * 1201) is None
