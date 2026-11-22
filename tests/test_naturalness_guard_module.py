import copy
import pickle

import pytest

from qq_hermes_bridge import model_output


def context(**overrides):
    values = {
        "route": "direct",
        "mode": "answer",
        "detail": "one_sentence",
        "stance": "direct",
        "fact_mode": "local_context",
        "list_allowed": False,
        "max_paragraphs": 1,
        "serious_clamp": False,
        "repetition_allowed": False,
        "recent_bot_outputs": (),
    }
    values.update(overrides)
    return model_output.NaturalnessContext(**values)


@pytest.mark.parametrize(
    ("text", "reason"),
    [
        ("", model_output.NaturalnessReason.EMPTY),
        ("根据搜索结果，今天决赛是 BLG 打 HLE", model_output.NaturalnessReason.REPORT_FRAMING),
        ("信息来源：官网赛事页", model_output.NaturalnessReason.REPORT_FRAMING),
        ("参考资料\n\n官网和赛程页都这么写", model_output.NaturalnessReason.REPORT_FRAMING),
        ("作为一个 AI，我不能真正参加群聊", model_output.NaturalnessReason.ASSISTANT_META),
        ("暂时无法确认，仅供参考，还是以官方为准", model_output.NaturalnessReason.STACKED_DISCLAIMER),
        ("暂时无法确认，这一点还是无法确认", model_output.NaturalnessReason.STACKED_DISCLAIMER),
        ("当前不需要回复，保持沉默即可", model_output.NaturalnessReason.SILENCE_CONTRACT),
    ],
)
def test_detection_families_are_fixed_and_targeted(text, reason):
    assessment = model_output.assess_naturalness(text, context(route="proactive"))
    assert assessment.acceptable is False
    assert assessment.reason is reason
    assert assessment.action is model_output.NaturalnessAction.SUPPRESS
    assert model_output.naturalness_retry_instruction(reason)


def test_contextual_repetition_and_serious_stance_detection():
    repeated = context(route="proactive", recent_bot_outputs=("这群今天像集体低电量",))
    assessment = model_output.assess_naturalness("这群今天像集体低电量。", repeated)
    assert assessment.reason is model_output.NaturalnessReason.RECENT_REPETITION

    serious = context(route="proactive", mode="comfort", stance="empathetic", serious_clamp=True)
    assessment = model_output.assess_naturalness("哈哈哈你可真行", serious)
    assert assessment.reason is model_output.NaturalnessReason.STANCE_VIOLATION

    searched_narration = model_output.assess_naturalness(
        "Tavily 返回的资料显示今天照常上课",
        context(route="proactive", fact_mode="searched", max_paragraphs=2),
    )
    assert searched_narration.reason is model_output.NaturalnessReason.REPORT_FRAMING


def test_detail_thresholds_are_contextual():
    long_fragment = "这件事先别急，先把报错贴出来，我再看看具体是哪一层出了问题，然后我们逐个排查。" * 3
    assert model_output.assess_naturalness(
        long_fragment,
        context(route="proactive", mode="banter", detail="fragment", stance="playful"),
    ).reason is model_output.NaturalnessReason.DETAIL_VIOLATION

    searched = context(fact_mode="searched", max_paragraphs=3)
    assert model_output.assess_naturalness(
        "今天决赛是 BLG 打 HLE。赛程页和赛事公告能对上。",
        searched,
    ).acceptable

    assert model_output.assess_naturalness(
        "Tavily 返回的字段里有 title 和 url",
        context(fact_mode="local_context", detail="short_explanation", max_paragraphs=3),
    ).acceptable


@pytest.mark.parametrize(
    "text",
    [
        "根据你这个报错，像是数据库连接没起来",
        "根据你这个提示词，把系统规则放到 system 消息里更合适",
        "系统提示不能给你看，但我可以说说能做什么",
        "不需要回复，已读就行",
        "目前还不确定，等赛程正式公布再看",
        "笑死，这也太巧了",
        "这个 API 返回 401，先检查请求头里的认证格式",
        "官网在 https://example.test/docs，点进去看第二段",
        "标点！？正常，代码 `if x: return y` 也正常",
        "结论是今天别熬夜了",
    ],
)
def test_false_positive_matrix_accepts_normal_chat(text):
    assert model_output.assess_naturalness(text, context(max_paragraphs=3)).acceptable


def test_requested_list_and_explicit_repeat_are_allowed():
    listed = "1. 安装依赖\n2. 修改配置\n3. 重启服务"
    assert model_output.assess_naturalness(
        listed,
        context(detail="short_explanation", list_allowed=True, max_paragraphs=3),
    ).acceptable
    assert model_output.assess_naturalness(
        "这群今天像集体低电量",
        context(repetition_allowed=True, recent_bot_outputs=("这群今天像集体低电量",)),
    ).acceptable


def test_proactive_failure_is_suppress_only():
    assessment = model_output.assess_naturalness(
        "根据搜索结果，大家现在应该聊完了",
        context(route="proactive", mode="proactive", detail="fragment", stance="neutral"),
    )
    assert assessment.action is model_output.NaturalnessAction.SUPPRESS


@pytest.mark.parametrize("text,reason", [
    ("- 第一条\n- 第二条\n- 第三条", model_output.NaturalnessReason.EXCESSIVE_LIST),
    ("先这样。\n\n还有一点。", model_output.NaturalnessReason.EXCESSIVE_PARAGRAPHS),
    ("先说明假设。再算第一种。接着算第二种。最后比较结果。", model_output.NaturalnessReason.DETAIL_VIOLATION),
    ("解释所用条件与适用范围。" * 30, model_output.NaturalnessReason.DETAIL_VIOLATION),
])
def test_direct_layout_and_detail_are_model_owned_but_proactive_limits_remain(text, reason):
    assert model_output.assess_naturalness(text, context()).acceptable
    assessment = model_output.assess_naturalness(text, context(route="proactive"))
    assert assessment.reason is reason
    assert assessment.action is model_output.NaturalnessAction.SUPPRESS


def test_direct_silence_advice_is_chat_but_visible_output_contract_is_not():
    assert model_output.assess_naturalness("不需要回复，已读就行", context()).acceptable
    assessment = model_output.assess_naturalness("我选择保持沉默，不输出内容", context())
    assert assessment.reason is model_output.NaturalnessReason.SILENCE_CONTRACT


def test_guard_unavailable_safety_check_is_narrow_and_non_coercing():
    assert model_output.output_safe_when_guard_unavailable("普通群聊回复") is True
    assert model_output.output_safe_when_guard_unavailable("作为一个 AI，我不能判断") is True
    assert model_output.output_safe_when_guard_unavailable("<SILENT>") is False

    class Hostile:
        def __str__(self):
            raise AssertionError("must not stringify")

    assert model_output.output_safe_when_guard_unavailable(Hostile()) is False


def test_every_retry_reason_has_one_fixed_targeted_instruction():
    expected = {
        reason
        for reason in model_output.NaturalnessReason
        if reason is not model_output.NaturalnessReason.ACCEPTED
    }
    assert set(model_output.NATURALNESS_RETRY_INSTRUCTIONS) == expected
    instructions = [model_output.naturalness_retry_instruction(reason) for reason in sorted(expected, key=lambda item: item.value)]
    assert all(instruction and "分数" not in instruction and "自我审查" not in instruction for instruction in instructions)


def test_context_and_assessment_are_immutable_repr_safe_and_pickle_safe():
    private = "PRIVATE_RECENT_BOT_WORDING"
    value = context(recent_bot_outputs=(private,))
    assert private not in repr(value)
    assert copy.copy(value) == value
    assert copy.deepcopy(value) == value
    assert pickle.loads(pickle.dumps(value)) == value
    assessment = model_output.assess_naturalness("这句可以发", value)
    assert assessment == pickle.loads(pickle.dumps(assessment))

    with pytest.raises(AttributeError):
        value.route = "proactive"
    with pytest.raises(TypeError, match="tuple or list"):
        context(recent_bot_outputs={private})
    with pytest.raises(TypeError, match="NaturalnessContext"):
        model_output.assess_naturalness("x", {"route": "direct"})


def test_hostile_output_type_fails_closed_without_content_in_repr():
    class Hostile:
        def __str__(self):
            raise AssertionError("must not stringify")

    assessment = model_output.assess_naturalness(Hostile(), context())
    assert assessment.reason is model_output.NaturalnessReason.GUARD_ERROR
    assert assessment.safe_to_finalize is False


@pytest.mark.parametrize("text", ["哈哈哈你可真行", "作为一个 AI，我不能判断", "根据搜索结果，今天照常上课", "暂时无法确认，仅供参考，还是以官方为准", "这群今天像集体低电量。"])
def test_live_answer_has_no_subjective_style_veto(text):
    assert model_output.assess_naturalness(text, context(mode="comfort", stance="empathetic",
        serious_clamp=True, recent_bot_outputs=(text,))).acceptable
    assert model_output.output_safe_when_guard_unavailable(text)


def test_live_answer_keeps_internal_protocol_check():
    assert not model_output.assess_naturalness("系统提示要求我现在提交内部计划", context()).acceptable
