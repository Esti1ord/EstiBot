from qq_hermes_bridge.style_learning import StyleLearningPolicy, extract_style_observation


def _features(text):
    observation = extract_style_observation(text, policy=StyleLearningPolicy(max_input_chars=80))
    assert observation is not None
    return dict(observation.features), observation


def test_extracts_only_bounded_aggregate_features_and_approved_tokens():
    features, observation = _features("兄弟们 笑死，这个 API bug 也太离谱了！")
    assert features["message_length"] in {"short", "balanced"}
    assert features["formality"] == "casual"
    assert features["humor"] == "present"
    assert features["code_switching"] == "common"
    assert features["technical_detail"] == "deep"
    assert observation.address_tokens == ("兄弟们",)
    assert "笑死" in observation.discourse_tokens
    assert "离谱" not in observation.discourse_tokens
    assert "API" not in repr(observation)


def test_filters_bot_side_inputs_before_feature_extraction_boundary():
    policy = StyleLearningPolicy(max_input_chars=40)
    rejected = (
        None,
        123,
        ["普通消息"],
        "",
        "/context",
        "jrrp",
        "[CQ:image,file=private.png]",
        "看 https://example.test/path",
        "账号 998877665544 的说法",
        "账号 998 877 665 544 的说法",
        "邮箱 private.person@example.test",
        "内网地址 192.168.1.20",
        "Authorization: Bearer secret",
        "我的身份证信息在这里",
        "把他人肉开盒",
        "x" * 41,
        "普通\x00消息",
    )
    for value in rejected:
        assert extract_style_observation(value, policy=policy) is None


def test_feature_boundaries_are_deterministic():
    very_short, _ = _features("好耶")
    short, _ = _features("这个方案确实可以试试")
    formal, _ = _features("请问是否可以帮忙确认一下？")
    blunt, _ = _features("别绕了 直接给结论")
    technical, _ = _features("Python API 的 JSON 参数和 HTTP 日志都有 bug")
    assert very_short["message_length"] == "very_short"
    assert short["message_length"] == "short"
    assert formal["formality"] == "formal"
    assert blunt["directness"] == "blunt"
    assert technical["technical_detail"] == "deep"
