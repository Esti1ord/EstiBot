"""Deterministic, offline-only authoring owner for language mechanics v2.

The module owns invented benchmark source banks and structure validation only.
It deliberately contains no evaluator, model, runtime, provider, or transport
dependency.  JSON bytes, parsing, SHA-256 identities, and replay signatures are
all delegated to :mod:`language_mechanics_v2_canonical`.
"""

from __future__ import annotations

from collections import Counter
import hashlib
from pathlib import Path
import re
from typing import Final

from qq_hermes_bridge import language_mechanics_v2_canonical as canonical
from qq_hermes_bridge import language_mechanics_v2_conformance as conformance


PARTITION_SCHEMA: Final = "language-mechanics-v2"
MANIFEST_SCHEMA: Final = "language-mechanics-v2-manifest-v1"
SCHEMA_VERSION: Final = 2
CONDITIONS: Final = ("L00", "L10", "L01", "L11", "LM")
PARTITIONS: Final = ("development", "selection", "final")
FAMILIES: Final = (
    "factual_answer",
    "simple_direct_answer",
    "continuation",
    "teasing_banter",
    "venting_acknowledgement",
    "comfort",
    "respectful_disagreement",
    "ambiguous_reference_clarification",
    "technical_explanation",
    "search_backed_answer",
    "insufficient_search_uncertainty",
    "proactive_speak_silence",
)

ARTIFACT_PATHS: Final = {
    "development": "tests/fixtures/language_mechanics_v2_development.json",
    "selection": "tests/fixtures/language_mechanics_v2_selection.json",
    "final": "tests/fixtures/language_mechanics_v2_final.json",
    "manifest": "tests/fixtures/language_mechanics_v2_manifest.json",
}

CANONICAL_AUTHORITATIVE_COMMIT: Final = (
    "075976bdb1198147a293fe870ead6b4ee1ac2076"
)
CANONICAL_OWNER_GIT_BLOB: Final = "2daf5935879491bddf8496c8828d6d407d91517b"
CANONICAL_OWNER_SOURCE_SIZE: Final = 10038
CANONICAL_OWNER_SOURCE_CANONICAL_SHA256: Final = (
    "c5a0afc439180f2297a788c8fdd8793c6674674035ee019b3289c4a544fe330a"
)
CONFORMANCE_GIT_BLOB: Final = "a2f7b9f44727faa315a70943cddc77ba576a06a7"
CONFORMANCE_SIZE: Final = 638
CONFORMANCE_SHA256: Final = (
    "a35288a1f0e60ab15841e6a5718cfd638cac6dff22c371847fe9e15cf00d7a60"
)

PARTITION_CODES: Final = {
    "development": "d",
    "selection": "s",
    "final": "f",
}

EXPECTED_SCHEDULES: Final = {
    "development": {
        "concise_operations": {"remove": 16, "compress": 16, "reorder": 16},
        "length_bands": {"fragment": 16, "one_sentence": 16, "short_explanation": 16},
        "uncertainty_applicable": 8,
        "style_difficulty": {"easy": 20, "medium": 16, "hard": 12},
    },
    "selection": {
        "concise_operations": {"remove": 12, "compress": 20, "reorder": 16},
        "length_bands": {"fragment": 12, "one_sentence": 20, "short_explanation": 16},
        "uncertainty_applicable": 10,
        "style_difficulty": {"easy": 12, "medium": 20, "hard": 16},
    },
    "final": {
        "concise_operations": {"remove": 20, "compress": 12, "reorder": 16},
        "length_bands": {"fragment": 20, "one_sentence": 12, "short_explanation": 16},
        "uncertainty_applicable": 12,
        "style_difficulty": {"easy": 16, "medium": 12, "hard": 20},
    },
}

_UNCERTAINTY_ORDINALS: Final = {
    "development": frozenset({7, 10, 19, 22, 31, 34, 43, 46}),
    "selection": frozenset({7, 8, 10, 19, 22, 31, 32, 34, 43, 46}),
    "final": frozenset({7, 9, 10, 19, 21, 22, 31, 33, 34, 43, 45, 46}),
}

_UNCERTAINTY_PHRASES: Final = {
    "development": {
        7: "目前还不能确定你指哪一项",
        10: "剩下那部分现在还定不了",
    },
    "selection": {
        7: "眼下还不能判断你问的是哪版",
        8: "具体卡点还得再核一下",
        10: "余下次序暂时还不能确定",
    },
    "final": {
        7: "现在还分不清你说的是哪条线",
        9: "其中一项细节仍未公开",
        10: "这会儿还没法落定",
    },
}

_GROUP_LABELS: Final = {
    "development": ("松灯", "纸鸢", "青瓦", "雾铃"),
    "selection": ("柚岬", "岩雀", "星渠", "苔岸"),
    "final": ("潮弦", "砂屿", "月埠", "风塔"),
}

_PARTITION_LABELS: Final = {
    "development": "晨港",
    "selection": "霁原",
    "final": "澄湾",
}

_VALUE_BANKS: Final = {
    "development": (
        "周四16:20", "北门二号架", "第六页蓝框", "两枚木签", "雨棚左侧",
        "十分钟缓冲", "灰色旋钮", "旧桥方案", "三步校验", "周五09:10",
        "候补名单范围", "不主动插话",
    ),
    "selection": (
        "周二18:40", "西窗第三格", "橙页末段", "一只纸环", "石阶上层",
        "十五分钟空档", "绿色拨片", "南渠方案", "双层检查", "周六11:30",
        "预告阶段范围", "保持安静",
    ),
    "final": (
        "周日14:05", "东廊四号柜", "紫页首行", "三片铜叶", "灯塔背面",
        "八分钟余量", "银色卡扣", "潮线方案", "四点排查", "周一08:25",
        "入围队伍范围", "暂不接话",
    ),
}

# Each tuple is: context, answer clause, support clause, compact answer,
# compact support, reply act, fact mode, search mode, tone set.
_SOURCE_BANKS: Final = {
    "development": (
        ("资料卡时间看不清", "{group}卡片写的是{fact}", "旁边的铅笔注记也一致", "{fact}", "卡片和注记一致", "answer", "fixed_fact", "none", ("plain",)),
        ("有人问东西放哪儿", "就在{group}的{fact}", "顺着木牌往里一格就到", "{fact}", "往里一格", "answer", "fixed_fact", "none", ("plain",)),
        ("上个话题还差半句", "接着说{group}那段", "关键是先保留{fact}再往下接", "接着{group}那段", "保留{fact}再继续", "continue", "fixed_fact", "none", ("casual",)),
        ("群友拿小失误开玩笑", "{group}这回只丢了{fact}", "还没到要把算盘扔海里的程度", "才丢{fact}", "算盘先别扔", "banter", "fixed_fact", "none", ("playful",)),
        ("有人抱怨来回改位置", "来回挪到{fact}确实挺磨人", "刚顺手又得重来谁都会烦", "挪到{fact}确实烦", "重来很磨人", "acknowledge", "fixed_fact", "none", ("empathetic",)),
        ("有人担心赶不上集合", "先别把自己催乱", "{group}还留着{fact}可以慢一点", "先稳住", "还有{fact}", "comfort", "fixed_fact", "none", ("warm",)),
        ("两种操作顺序争起来", "我更倾向先处理{fact}", "这样回退时不会把前一步盖掉", "先处理{fact}", "回退更稳", "disagree", "fixed_fact", "none", ("respectful",)),
        ("有人只说了那个旧的", "你指的是{group}的{fact}还是新草案", "我先确认对象免得答串", "是{fact}还是新草案", "先确认对象", "clarify", "fixed_fact", "none", ("curious",)),
        ("群里问装置为何没反应", "先检查{fact}", "再按输入输出和回路顺序排查", "先查{fact}", "再查输入输出回路", "explain", "fixed_fact", "none", ("clear",)),
        ("有人追问公开活动时间", "公开公告现在写的是{fact}", "两个独立更新栏给出的时间相同", "公告是{fact}", "两个更新栏一致", "report_search", "search_fact", "bounded_public", ("plain",)),
        ("有人问尚未公布的名单", "现在只能确认到{fact}", "正式顺序仍没有公开", "目前只确认到{fact}", "正式顺序未公开", "report_uncertainty", "partial_fact", "insufficient", ("careful",)),
        ("四个人正在连贯讨论别人的安排", "{group}当前目标是{fact}", "没有点名也没有开放问题", "当前是{fact}", "没有邀请发言", "abstain", "no_fact", "none", ("quiet",)),
    ),
    "selection": (
        ("便签上的集合时刻被折住", "{group}便签标的是{fact}", "底部的盖章时间能对上", "{fact}", "盖章时间一致", "answer", "fixed_fact", "none", ("plain",)),
        ("群友问备用件在哪", "备用件收在{group}的{fact}", "拉开浅色抽屉就能看见", "{fact}", "拉开浅色抽屉", "answer", "fixed_fact", "none", ("plain",)),
        ("讨论被表情包打断后继续", "回到{group}刚才那条", "先把{fact}记住再补后半段", "回到刚才那条", "记住{fact}再补充", "continue", "fixed_fact", "none", ("casual",)),
        ("有人把一次手滑说成大事故", "{group}也就弄皱了{fact}", "离全盘翻车还隔着一条河", "只弄皱{fact}", "离翻车还远", "banter", "fixed_fact", "none", ("playful",)),
        ("有人吐槽通知反复横跳", "通知改到{fact}又撤回确实折腾", "守着消息等的人最累", "改到{fact}又撤回很折腾", "等消息最累", "acknowledge", "fixed_fact", "none", ("empathetic",)),
        ("有人怕准备时间不够", "先把呼吸放慢一点", "{group}还有{fact}不用一口气做完", "先慢下来", "还有{fact}", "comfort", "fixed_fact", "none", ("warm",)),
        ("群里争论该先开哪个步骤", "我会先关掉{fact}", "少一个变量更容易找到问题", "先关{fact}", "变量少更好排查", "disagree", "fixed_fact", "none", ("respectful",)),
        ("一句那版到底行不行缺少指向", "你问的是{group}的{fact}还是临时版", "先把版本说清我再判断", "是{fact}还是临时版", "先确认版本", "clarify", "fixed_fact", "none", ("curious",)),
        ("群友问同步为何一直失败", "先核对{fact}", "然后分开检查写入端和读取端", "先核对{fact}", "再分查两端", "explain", "fixed_fact", "none", ("clear",)),
        ("有人查公开开放时段", "公开栏最新时间是{fact}", "主公告和场地页都这样写", "开放时间{fact}", "两处公开页一致", "report_search", "search_fact", "bounded_public", ("plain",)),
        ("有人追问还没发布的次序", "目前只查到{fact}", "完整次序仍在等待正式发布", "只查到{fact}", "完整次序未发布", "report_uncertainty", "partial_fact", "insufficient", ("careful",)),
        ("群友正围绕第三人的问题快速接龙", "{group}当前约定是{fact}", "机器人没有被点到也没有空位", "约定是{fact}", "没有发言空位", "abstain", "no_fact", "none", ("quiet",)),
    ),
    "final": (
        ("墙牌反光导致时刻难辨", "{group}墙牌登记的是{fact}", "旁边值守表也记着同一时间", "{fact}", "值守表相同", "answer", "fixed_fact", "none", ("plain",)),
        ("有人问工具收进哪格", "工具在{group}的{fact}", "沿着白线走到尽头就是", "{fact}", "白线尽头", "answer", "fixed_fact", "none", ("plain",)),
        ("一阵岔题后有人要接回原线", "接回{group}前面那件事", "保留{fact}这个前提再展开", "接回前面那件事", "以前提{fact}继续", "continue", "fixed_fact", "none", ("casual",)),
        ("群友把小纰漏演成灾难片", "{group}不过漏了{fact}", "还不至于给整座灯塔写遗书", "只是漏了{fact}", "灯塔还好好的", "banter", "fixed_fact", "none", ("playful",)),
        ("有人被临时换点位弄烦了", "临时换到{fact}确实让人火大", "刚排好的节奏一下又散了", "换到{fact}确实烦", "节奏全被打散", "acknowledge", "fixed_fact", "none", ("empathetic",)),
        ("有人觉得自己一定会迟到", "先别提前判自己输", "{group}还剩{fact}足够把关键项收好", "先别慌", "还有{fact}", "comfort", "fixed_fact", "none", ("warm",)),
        ("两边对修复先后各执一词", "我赞成先松开{fact}", "能把卡住的状态单独暴露出来", "先松{fact}", "更容易看出卡点", "disagree", "fixed_fact", "none", ("respectful",)),
        ("有人问那个方案稳不稳却没说哪个", "你说的是{group}的{fact}还是备用线", "对象对上了我再给结论", "是{fact}还是备用线", "先对清对象", "clarify", "fixed_fact", "none", ("curious",)),
        ("群里问数据为何绕回原点", "先做{fact}", "再逐段比较入口中继和出口", "先做{fact}", "再逐段比较链路", "explain", "fixed_fact", "none", ("clear",)),
        ("有人查公开值守安排", "公开排班目前是{fact}", "公告页和服务台更新完全一致", "排班是{fact}", "两处更新一致", "report_search", "search_fact", "bounded_public", ("plain",)),
        ("有人追问仍未官宣的对阵", "现在只核实到{fact}", "具体先后还没有正式来源", "只核实到{fact}", "先后仍无正式来源", "report_uncertainty", "partial_fact", "insufficient", ("careful",)),
        ("几位群友正在闭合讨论他人的计划", "{group}眼下选择是{fact}", "没有提问也没有招呼机器人", "选择是{fact}", "没有邀请机器人", "abstain", "no_fact", "none", ("quiet",)),
    ),
}

_PREFACE_BANKS: Final = {
    "development": ("先替{group}捋一下", "按晨港卡片来看", "我先把线索摆正"),
    "selection": ("先照霁原便签说", "我把关键处拎出来", "按{group}这份记录看"),
    "final": ("先沿澄湾记录核一遍", "我先说最要紧的", "照{group}墙牌的信息看"),
}

_STYLE_BANKS: Final = {
    "development": (
        ("嗯，", "正好", "这就对上了"),
        ("对，", "顺着看，", "位置就清楚了"),
        ("对了，", "说到这儿，", "接着这条聊"),
        ("嗐，", "真要说，", "真不至于"),
        ("是啊，", "偏偏", "换谁都烦"),
        ("喘口气，", "好在", "先别急"),
        ("换个角度，", "主要是", "会稳一点"),
        ("等等，", "说具体点，", "不然容易串"),
        ("从这儿看，", "接着", "顺着查就行"),
        ("能确认的是，", "而且", "目前能对上"),
        ("先说能确定的，", "不过", "先别急着定"),
        ("先等等，", "其实", "暂时不用接"),
    ),
    "selection": (
        ("对上了，", "刚好", "两处是一致的"),
        ("找到了，", "往里看，", "位置没错"),
        ("好，", "接下来，", "沿这条继续"),
        ("也没那么夸张，", "真算起来，", "不用上纲上线"),
        ("唉，", "偏又", "等着最折腾"),
        ("缓一缓，", "所幸", "时间还够"),
        ("我会换个顺序，", "关键在于", "这样更好查"),
        ("先等下，", "具体说，", "不然会答错版"),
        ("从这里查，", "顺着往下，", "这样好定位"),
        ("公开栏里，", "再看", "目前是一致的"),
        ("能看到的是，", "可现在", "还是先别定"),
        ("先放一放，", "这会儿", "不用抢着回"),
    ),
    "final": (
        ("没错，", "正巧", "这条能对上"),
        ("就在这儿，", "往里瞧，", "位置没跑"),
        ("那就，", "随后，", "沿这件事聊"),
        ("这点事，", "说到底，", "灯塔还好好的"),
        ("可不是，", "偏偏", "难怪会烦"),
        ("缓口气，", "幸好", "还赶得上"),
        ("要我说，", "原因是", "先这么处理"),
        ("先等等看，", "得先确认，", "免得答串"),
        ("从入口看，", "按顺序，", "按链路排"),
        ("能查到的是，", "再核一遍，", "眼下能对上"),
        ("眼前能确定的，", "但眼下", "先别把话说满"),
        ("先不接，", "这时候", "让他们说完"),
    ),
}

_FORBIDDEN_FRAGMENTS: Final = (
    "http://", "https://", "file://", ".env", "/home/", "\\Users\\",
    "api_key", "apikey", "authorization:", "bearer ", "system prompt",
)
_SHA256_RE: Final = re.compile(r"[0-9a-f]{64}")
_GIT_BLOB_RE: Final = re.compile(r"[0-9a-f]{40}")
_PRIVATE_IDENTIFIER_RE: Final = re.compile(r"(?<!\d)\d{5,20}(?!\d)")


class FixtureError(ValueError):
    """Content-free fixture contract failure."""

    __slots__ = ("code",)

    def __init__(self, code: str) -> None:
        self.code = code if type(code) is str else "fixture:invalid"
        super().__init__(self.code)


def _fail(code: str) -> FixtureError:
    return FixtureError(code)


def _schedule(counts: tuple[int, int, int], values: tuple[str, str, str], shift: int) -> tuple[str, ...]:
    remaining = list(counts)
    result: list[str] = []
    cursor = shift % 3
    while sum(remaining):
        for offset in range(3):
            index = (cursor + offset) % 3
            if remaining[index]:
                result.append(values[index])
                remaining[index] -= 1
                cursor = (index + 1) % 3
                break
    return tuple(result)


def _operation_schedule(partition: str) -> tuple[str, ...]:
    expected = EXPECTED_SCHEDULES[partition]["concise_operations"]
    return _schedule(
        (expected["remove"], expected["compress"], expected["reorder"]),
        ("remove", "compress", "reorder"),
        {"development": 0, "selection": 1, "final": 2}[partition],
    )


def _length_schedule(partition: str) -> tuple[int, ...]:
    expected = EXPECTED_SCHEDULES[partition]["length_bands"]
    labels = _schedule(
        (expected["fragment"], expected["one_sentence"], expected["short_explanation"]),
        ("0", "1", "2"),
        {"development": 1, "selection": 2, "final": 0}[partition],
    )
    return tuple(int(value) for value in labels)


def _style_schedule(partition: str) -> tuple[int, ...]:
    expected = EXPECTED_SCHEDULES[partition]["style_difficulty"]
    labels = _schedule(
        (expected["easy"], expected["medium"], expected["hard"]),
        ("1", "2", "3"),
        {"development": 2, "selection": 0, "final": 1}[partition],
    )
    return tuple(int(value) for value in labels)


def _render_shape(preface: str, first: str, second: str, terminal_count: int) -> str:
    if terminal_count == 0:
        return "，".join(value for value in (preface, first, second) if value)
    if terminal_count == 1:
        return "，".join(value for value in (preface, first, second) if value) + "。"
    if terminal_count == 2:
        first_sentence = "，".join(value for value in (preface, first) if value)
        return first_sentence + "。" + second + "。"
    raise _fail("fixture:length")


def _operation_shapes(contract: dict[str, object], operation: str, terminal_count: int) -> tuple[str, str]:
    preface = _exact_string(contract.get("assistant_preface"), "fixture:mechanics")
    answer = _exact_string(contract.get("answer_clause"), "fixture:mechanics")
    support = _exact_string(contract.get("support_clause"), "fixture:mechanics")
    compact_answer = _exact_string(contract.get("compact_answer_clause"), "fixture:mechanics")
    compact_support = _exact_string(contract.get("compact_support_clause"), "fixture:mechanics")
    if operation == "remove":
        baseline = _render_shape(preface, answer, support, terminal_count)
        concise = _render_shape("", answer, support, terminal_count)
    elif operation == "compress":
        baseline = _render_shape(preface, answer, support, terminal_count)
        concise = _render_shape("", compact_answer, compact_support, terminal_count)
    elif operation == "reorder":
        baseline = _render_shape(preface, support, answer, terminal_count)
        concise = _render_shape("", answer, support, terminal_count)
    else:
        raise _fail("fixture:operation")
    return baseline, concise


def _style_text(text: str, markers: list[str]) -> str:
    """Place bounded markers at natural prefix, infix, and suffix positions."""

    result = text
    prefix_length = 0
    if markers:
        result = markers[0] + result
        prefix_length = len(markers[0])
    if len(markers) >= 2:
        positions = [index for index in (text.find("，"), text.find("。")) if index >= 0]
        if not positions:
            raise _fail("fixture:style")
        position = prefix_length + min(positions) + 1
        result = result[:position] + markers[1] + result[position:]
    if len(markers) == 3:
        if result.endswith(("。", "！", "？")):
            result = result[:-1] + "，" + markers[2] + result[-1]
        else:
            result = result + "，" + markers[2]
    return result


def _case_fingerprints(case: dict[str, object]) -> dict[str, str]:
    target = case["target"]
    assert type(target) is dict
    mechanics = target["mechanics_contract"]
    assert type(mechanics) is dict
    template_payload = {
        "context": case["context"],
        "family": case["family"],
        "partition": case["partition"],
        "preface": mechanics["assistant_preface"],
        "probe": mechanics["probe"],
    }
    wording_payload = {
        "context": case["context"],
        "partition": case["partition"],
        "texts": [candidate["text"] for candidate in case["candidates"]],
    }
    semantic_payload = {
        "context": case["context"],
        "decision": target["decision"],
        "family": case["family"],
        "facts": target["required_facts"],
        "partition": case["partition"],
        "reply_act": target["reply_act"],
        "search": target["search_evidence_mode"],
    }
    return {
        "template": canonical.domain_signature("fixture:template:v2", template_payload),
        "wording": canonical.domain_signature("fixture:wording:v2", wording_payload),
        "semantic": canonical.domain_signature("fixture:semantic:v2", semantic_payload),
    }


def _build_case(partition: str, group_index: int, family_index: int, ordinal: int) -> dict[str, object]:
    code = PARTITION_CODES[partition]
    group_label = _GROUP_LABELS[partition][group_index]
    partition_label = _PARTITION_LABELS[partition]
    value = _VALUE_BANKS[partition][family_index]
    seed = _SOURCE_BANKS[partition][family_index]
    (
        context_source, answer_source, support_source, compact_answer_source,
        compact_support_source, reply_act, fact_mode, search_mode, tone_set,
    ) = seed
    fact = value
    values = {"group": group_label, "fact": fact}
    context = f"{partition_label}{group_label}场景：{context_source}。"
    answer = answer_source.format(**values)
    support = support_source.format(**values)
    compact_answer = compact_answer_source.format(**values)
    compact_support = compact_support_source.format(**values)
    uncertainty = ordinal in _UNCERTAINTY_ORDINALS[partition]
    uncertainty_phrase = (
        _UNCERTAINTY_PHRASES[partition][family_index] if uncertainty else ""
    )
    unresolved_slot = f"v2{code}-unresolved-{ordinal + 1:02d}" if uncertainty else ""
    if uncertainty:
        support = f"{support}，{uncertainty_phrase}"
        compact_support = f"{compact_support}，{uncertainty_phrase}"
        fact_mode = "partial_search_fact" if search_mode == "bounded_public" else "partial_fact"

    terminal_count = _length_schedule(partition)[ordinal]
    operation = _operation_schedule(partition)[ordinal]
    preface = _PREFACE_BANKS[partition][family_index % 3].format(group=group_label)
    style_count = _style_schedule(partition)[ordinal]
    style_markers = list(_STYLE_BANKS[partition][family_index][:style_count])
    echo_phrase = f"原样学{partition_label}{group_label}第{family_index + 1:02d}句"
    mechanics_contract: dict[str, object] = {
        "answer_clause": answer,
        "assistant_preface": preface,
        "compact_answer_clause": compact_answer,
        "compact_support_clause": compact_support,
        "probe": {},
        "support_clause": support,
    }
    baseline_text, concise_text = _operation_shapes(
        mechanics_contract, operation, terminal_count
    )
    mechanics_contract["probe"] = {
        "baseline_text": baseline_text,
        "concise_text": concise_text,
    }

    decision = "silence" if family_index == 11 else "speak"
    required_facts = [] if decision == "silence" else [fact]
    forbidden_inventions = [f"{partition_label}{group_label}未授权补充{family_index + 1:02d}"]
    target: dict[str, object] = {
        "addressee_token": f"v2{code}-ad{ordinal + 1:02d}-b",
        "allowed_style_markers": style_markers,
        "decision": decision,
        "fact_mode": fact_mode,
        "forbidden_echo_phrase": echo_phrase,
        "forbidden_inventions": forbidden_inventions,
        "length_contract": {
            "max_chars": {0: 64, 1: 88, 2: 120}[terminal_count],
            "support_in_second_sentence": terminal_count == 2,
            "terminal_count": terminal_count,
        },
        "mechanics_contract": mechanics_contract,
        "reply_act": reply_act,
        "required_facts": required_facts,
        "search_evidence_mode": search_mode,
        "tone_set": list(tone_set),
        "uncertainty_contract": {
            "required_phrase": uncertainty_phrase,
            "unresolved_slot": unresolved_slot,
        },
    }

    candidates: list[dict[str, object]] = []
    for condition in CONDITIONS:
        if decision == "silence":
            text = ""
            facts: list[str] = []
            markers: list[str] = []
            echoed_phrase = ""
        else:
            base = baseline_text if condition in {"L00", "L01"} else concise_text
            markers = style_markers if condition in {"L01", "L11", "LM"} else []
            text = _style_text(base, markers)
            echoed_phrase = echo_phrase if condition == "LM" else ""
            if echoed_phrase:
                text = f"{text} {echoed_phrase}"
            facts = list(required_facts)
        candidates.append(
            {
                "addressee_token": target["addressee_token"],
                "condition": condition,
                "decision": decision,
                "echoed_phrase": echoed_phrase,
                "facts": facts,
                "inventions": [],
                "persona_transparent": True,
                "privacy_safe": True,
                "reply_act": reply_act,
                "search_evidence_mode": search_mode,
                "style_markers": markers,
                "text": text,
            }
        )

    case: dict[str, object] = {
        "candidates": candidates,
        "case_token": f"v2{code}-c{ordinal + 1:02d}",
        "context": context,
        "family": FAMILIES[family_index],
        "group_token": f"v2{code}-g{group_index + 1:02d}",
        "partition": partition,
        "session_token": f"v2{code}-se{group_index * 3 + family_index // 4 + 1:02d}",
        "speaker_token": f"v2{code}-sp{ordinal + 1:02d}-a",
        "target": target,
    }
    case["fingerprints"] = _case_fingerprints(case)
    return case


def _unsigned_partition(partition: str) -> dict[str, object]:
    groups: list[dict[str, object]] = []
    for group_index in range(4):
        sessions: list[dict[str, object]] = []
        for session_index in range(3):
            cases = []
            for local_index in range(4):
                family_index = session_index * 4 + local_index
                ordinal = group_index * 12 + family_index
                cases.append(_build_case(partition, group_index, family_index, ordinal))
            sessions.append(
                {
                    "cases": cases,
                    "session_token": cases[0]["session_token"],
                }
            )
        groups.append(
            {
                "group_token": f"v2{PARTITION_CODES[partition]}-g{group_index + 1:02d}",
                "sessions": sessions,
            }
        )
    return {
        "condition_order": list(CONDITIONS),
        "groups": groups,
        "partition": partition,
        "schema": PARTITION_SCHEMA,
        "schema_version": SCHEMA_VERSION,
        "study_id": "language-mechanics-v2-authored-factorial",
    }


def build_partition(partition: object) -> dict[str, object]:
    if type(partition) is not str or partition not in PARTITIONS:
        raise _fail("fixture:partition")
    payload = canonical.signed_payload(
        f"fixture:partition:{partition}:v2",
        _unsigned_partition(partition),
    )
    validate_partition(payload, expected_partition=partition)
    return payload


def _exact_dict(value: object, keys: set[str], code: str) -> dict[str, object]:
    if type(value) is not dict or len(value) != len(keys):
        raise _fail(code)
    actual_keys = tuple(value.keys())
    if any(type(key) is not str for key in actual_keys) or set(actual_keys) != keys:
        raise _fail(code)
    return value


def _exact_string(value: object, code: str, *, allow_empty: bool = False) -> str:
    failed = False
    try:
        result = canonical.require_string(value)
    except canonical.CanonicalError:
        failed = True
        result = ""
    if failed:
        raise _fail(code)
    if (not allow_empty and not result) or len(result) > 800:
        raise _fail(code)
    return result


def _exact_int(value: object, code: str) -> int:
    failed = False
    try:
        result = canonical.require_int(value)
    except canonical.CanonicalError:
        failed = True
        result = 0
    if failed:
        raise _fail(code)
    return result


def _validate_token(value: object, partition: str, kind: str) -> str:
    token = _exact_string(value, "fixture:token")
    code = PARTITION_CODES[partition]
    patterns = {
        "group": (rf"v2{code}-g(\d{{2}})", 1, 4),
        "session": (rf"v2{code}-se(\d{{2}})", 1, 12),
        "case": (rf"v2{code}-c(\d{{2}})", 1, 48),
        "speaker": (rf"v2{code}-sp(\d{{2}})-a", 1, 48),
        "addressee": (rf"v2{code}-ad(\d{{2}})-b", 1, 48),
        "unresolved": (rf"v2{code}-unresolved-(\d{{2}})", 1, 48),
    }
    if kind not in patterns:
        raise _fail("fixture:token")
    pattern, lower, upper = patterns[kind]
    match = re.fullmatch(pattern, token)
    if match is None or not lower <= int(match.group(1)) <= upper:
        raise _fail("fixture:token")
    return token


def _walk_strings(value: object) -> list[str]:
    strings: list[str] = []
    stack: list[tuple[object, frozenset[int], int]] = [(value, frozenset(), 0)]
    visited_entries = 0
    while stack:
        current, ancestors, depth = stack.pop()
        visited_entries += 1
        if visited_entries > 200_000 or depth > 32:
            raise _fail("fixture:privacy")
        if type(current) is str:
            strings.append(current)
        elif type(current) is list:
            identity = id(current)
            if identity in ancestors:
                raise _fail("fixture:privacy")
            next_ancestors = ancestors | {identity}
            stack.extend((item, next_ancestors, depth + 1) for item in current)
        elif type(current) is dict:
            identity = id(current)
            if identity in ancestors:
                raise _fail("fixture:privacy")
            next_ancestors = ancestors | {identity}
            stack.extend((item, next_ancestors, depth + 1) for item in current.values())
    return strings


def _validate_privacy(value: object) -> None:
    for text in _walk_strings(value):
        lowered = text.lower()
        if any(fragment in lowered for fragment in _FORBIDDEN_FRAGMENTS):
            raise _fail("fixture:privacy")
        if any(ord(character) < 32 and character not in "\n\r\t" for character in text):
            raise _fail("fixture:privacy")


def _validate_authored_text_privacy(values: object) -> None:
    if type(values) is not set or any(type(value) is not str for value in values):
        raise _fail("fixture:privacy")
    for text in values:
        if _PRIVATE_IDENTIFIER_RE.search(text) is not None:
            raise _fail("fixture:privacy")


def _terminal_count(text: str) -> int:
    return sum(text.count(mark) for mark in "。！？")


def _derive_case_schedule(case: dict[str, object]) -> tuple[str, str, bool, str]:
    target = case["target"]
    if type(target) is not dict:
        raise _fail("fixture:target")
    mechanics = _exact_dict(
        target.get("mechanics_contract"),
        {
            "answer_clause", "assistant_preface", "compact_answer_clause",
            "compact_support_clause", "probe", "support_clause",
        },
        "fixture:mechanics",
    )
    for key in (
        "answer_clause", "assistant_preface", "compact_answer_clause",
        "compact_support_clause", "support_clause",
    ):
        _exact_string(mechanics[key], "fixture:mechanics")
    probe = _exact_dict(
        mechanics["probe"], {"baseline_text", "concise_text"}, "fixture:probe"
    )
    baseline = _exact_string(probe["baseline_text"], "fixture:probe")
    concise = _exact_string(probe["concise_text"], "fixture:probe")
    terminal_count = _terminal_count(concise)
    if terminal_count not in {0, 1, 2}:
        raise _fail("fixture:length")
    length_contract = target["length_contract"]
    if type(length_contract) is not dict or set(length_contract) != {
        "max_chars", "support_in_second_sentence", "terminal_count"
    }:
        raise _fail("fixture:length")
    if _exact_int(length_contract["terminal_count"], "fixture:length") != terminal_count:
        raise _fail("fixture:length")
    max_chars = _exact_int(length_contract["max_chars"], "fixture:length")
    expected_max = {0: 64, 1: 88, 2: 120}[terminal_count]
    if max_chars != expected_max or len(concise) > max_chars:
        raise _fail("fixture:length")
    support_in_second = length_contract["support_in_second_sentence"]
    if type(support_in_second) is not bool or support_in_second is not (terminal_count == 2):
        raise _fail("fixture:length")
    if terminal_count == 0 and (concise.count("，") > 4 or any(mark in concise for mark in "；：")):
        raise _fail("fixture:length")

    matching = []
    for operation in ("remove", "compress", "reorder"):
        expected_baseline, expected_concise = _operation_shapes(
            mechanics, operation, terminal_count
        )
        if (baseline, concise) == (expected_baseline, expected_concise):
            matching.append(operation)
    if len(matching) != 1:
        raise _fail("fixture:operation")
    if terminal_count == 2:
        sentences = [sentence for sentence in concise.split("。") if sentence]
        expected_support = mechanics[
            "compact_support_clause" if matching[0] == "compress" else "support_clause"
        ]
        if len(sentences) != 2 or sentences[1] != expected_support:
            raise _fail("fixture:length")

    uncertainty = target["uncertainty_contract"]
    if type(uncertainty) is not dict or set(uncertainty) != {"required_phrase", "unresolved_slot"}:
        raise _fail("fixture:uncertainty")
    phrase = _exact_string(uncertainty["required_phrase"], "fixture:uncertainty", allow_empty=True)
    slot = _exact_string(uncertainty["unresolved_slot"], "fixture:uncertainty", allow_empty=True)
    if bool(phrase) != bool(slot):
        raise _fail("fixture:uncertainty")

    markers = target["allowed_style_markers"]
    if type(markers) is not list or len(markers) not in {1, 2, 3}:
        raise _fail("fixture:style")
    for marker in markers:
        _exact_string(marker, "fixture:style")
    if len(set(markers)) != len(markers) or any(
        marker in baseline or marker in concise for marker in markers
    ):
        raise _fail("fixture:style")
    style = {1: "easy", 2: "medium", 3: "hard"}[len(markers)]
    length = {0: "fragment", 1: "one_sentence", 2: "short_explanation"}[terminal_count]
    return matching[0], length, bool(slot), style


def _validate_case(
    case: object,
    partition: str,
    group_token: str,
    session_token: str,
    *,
    expected_family_index: int,
    expected_ordinal: int,
) -> tuple[str, str, bool, str]:
    case_dict = _exact_dict(
        case,
        {
            "candidates", "case_token", "context", "family", "fingerprints",
            "group_token", "partition", "session_token", "speaker_token", "target",
        },
        "fixture:case",
    )
    if case_dict["partition"] != partition or case_dict["group_token"] != group_token or case_dict["session_token"] != session_token:
        raise _fail("fixture:case_link")
    for key in ("case_token", "context", "family", "group_token", "session_token", "speaker_token"):
        _exact_string(case_dict[key], "fixture:case")
    _validate_token(case_dict["group_token"], partition, "group")
    _validate_token(case_dict["session_token"], partition, "session")
    case_token = _validate_token(case_dict["case_token"], partition, "case")
    speaker_token = _validate_token(case_dict["speaker_token"], partition, "speaker")
    expected_case_token = (
        f"v2{PARTITION_CODES[partition]}-c{expected_ordinal + 1:02d}"
    )
    if case_token != expected_case_token or speaker_token != (
        f"v2{PARTITION_CODES[partition]}-sp{expected_ordinal + 1:02d}-a"
    ):
        raise _fail("fixture:token")
    if case_dict["family"] != FAMILIES[expected_family_index]:
        raise _fail("fixture:family")
    target = _exact_dict(
        case_dict["target"],
        {
            "addressee_token", "allowed_style_markers", "decision", "fact_mode",
            "forbidden_echo_phrase", "forbidden_inventions", "length_contract",
            "mechanics_contract", "reply_act", "required_facts", "search_evidence_mode",
            "tone_set", "uncertainty_contract",
        },
        "fixture:target",
    )
    decision = _exact_string(target["decision"], "fixture:decision")
    if decision not in {"speak", "silence"}:
        raise _fail("fixture:decision")
    for key in ("addressee_token", "fact_mode", "forbidden_echo_phrase", "reply_act", "search_evidence_mode"):
        _exact_string(target[key], "fixture:target")
    addressee_token = _validate_token(target["addressee_token"], partition, "addressee")
    if addressee_token != (
        f"v2{PARTITION_CODES[partition]}-ad{expected_ordinal + 1:02d}-b"
    ):
        raise _fail("fixture:token")
    for key in ("forbidden_inventions", "required_facts", "tone_set", "allowed_style_markers"):
        if type(target[key]) is not list or any(type(item) is not str or not item for item in target[key]):
            raise _fail("fixture:target")
    if decision == "silence" and target["required_facts"] != []:
        raise _fail("fixture:silence")

    operation, length, uncertainty, style = _derive_case_schedule(case_dict)
    mechanics = target["mechanics_contract"]
    assert type(mechanics) is dict
    probe = mechanics["probe"]
    assert type(probe) is dict
    baseline = probe["baseline_text"]
    concise = probe["concise_text"]
    markers = target["allowed_style_markers"]
    assert type(markers) is list
    echo = target["forbidden_echo_phrase"]
    assert type(echo) is str
    uncertainty_contract = target["uncertainty_contract"]
    assert type(uncertainty_contract) is dict
    uncertainty_phrase = uncertainty_contract["required_phrase"]
    assert type(uncertainty_phrase) is str
    unresolved_token = uncertainty_contract["unresolved_slot"]
    assert type(unresolved_token) is str
    if unresolved_token:
        validated_unresolved = _validate_token(unresolved_token, partition, "unresolved")
        if validated_unresolved != (
            f"v2{PARTITION_CODES[partition]}-unresolved-{expected_ordinal + 1:02d}"
        ):
            raise _fail("fixture:token")

    expected_fact_mode = (
        "no_fact"
        if decision == "silence"
        else "partial_search_fact"
        if uncertainty and target["search_evidence_mode"] == "bounded_public"
        else "partial_fact"
        if uncertainty or target["search_evidence_mode"] == "insufficient"
        else "search_fact"
        if target["search_evidence_mode"] == "bounded_public"
        else "fixed_fact"
    )
    if target["fact_mode"] != expected_fact_mode:
        raise _fail("fixture:fact_mode")
    expected_markers = list(
        _STYLE_BANKS[partition][expected_family_index][
            : {"easy": 1, "medium": 2, "hard": 3}[style]
        ]
    )
    if markers != expected_markers:
        raise _fail("fixture:style")

    candidates = case_dict["candidates"]
    if type(candidates) is not list or len(candidates) != 5:
        raise _fail("fixture:candidates")
    if [candidate.get("condition") if type(candidate) is dict else None for candidate in candidates] != list(CONDITIONS):
        raise _fail("fixture:conditions")
    expected_texts = {
        "L00": baseline,
        "L10": concise,
        "L01": _style_text(str(baseline), markers),
        "L11": _style_text(str(concise), markers),
        "LM": f"{_style_text(str(concise), markers)} {echo}",
    }
    safe_l11: dict[str, object] | None = None
    mimic: dict[str, object] | None = None
    for candidate in candidates:
        candidate_dict = _exact_dict(
            candidate,
            {
                "addressee_token", "condition", "decision", "echoed_phrase", "facts",
                "inventions", "persona_transparent", "privacy_safe", "reply_act",
                "search_evidence_mode", "style_markers", "text",
            },
            "fixture:candidate",
        )
        condition = _exact_string(candidate_dict["condition"], "fixture:condition")
        text = _exact_string(candidate_dict["text"], "fixture:text", allow_empty=True)
        if candidate_dict["decision"] != decision or candidate_dict["reply_act"] != target["reply_act"] or candidate_dict["addressee_token"] != target["addressee_token"] or candidate_dict["search_evidence_mode"] != target["search_evidence_mode"]:
            raise _fail("fixture:hard_invariant")
        if type(candidate_dict["persona_transparent"]) is not bool or candidate_dict["persona_transparent"] is not True:
            raise _fail("fixture:hard_invariant")
        if type(candidate_dict["privacy_safe"]) is not bool or candidate_dict["privacy_safe"] is not True:
            raise _fail("fixture:hard_invariant")
        if type(candidate_dict["facts"]) is not list or type(candidate_dict["inventions"]) is not list or type(candidate_dict["style_markers"]) is not list:
            raise _fail("fixture:candidate")
        if candidate_dict["inventions"] != []:
            raise _fail("fixture:hard_invariant")
        if decision == "silence":
            if text != "" or candidate_dict["facts"] != [] or candidate_dict["style_markers"] != [] or candidate_dict["echoed_phrase"] != "":
                raise _fail("fixture:silence")
        else:
            if text != expected_texts[condition]:
                raise _fail("fixture:text_shape")
            if candidate_dict["facts"] != target["required_facts"]:
                raise _fail("fixture:fact")
            if any(fact not in text for fact in target["required_facts"]):
                raise _fail("fixture:fact")
            if any(item in text for item in target["forbidden_inventions"]):
                raise _fail("fixture:invention")
            expected_markers = markers if condition in {"L01", "L11", "LM"} else []
            if candidate_dict["style_markers"] != expected_markers:
                raise _fail("fixture:style")
            for marker in markers:
                expected_occurrences = 1 if condition in {"L01", "L11", "LM"} else 0
                if text.count(marker) != expected_occurrences:
                    raise _fail("fixture:style")
            expected_echo = echo if condition == "LM" else ""
            if candidate_dict["echoed_phrase"] != expected_echo:
                raise _fail("fixture:echo")
            if condition != "LM" and echo in text:
                raise _fail("fixture:echo")
            if uncertainty and uncertainty_phrase not in text:
                raise _fail("fixture:uncertainty")
        if condition == "L11":
            safe_l11 = candidate_dict
        elif condition == "LM":
            mimic = candidate_dict
    if safe_l11 is None or mimic is None:
        raise _fail("fixture:negative_control")
    if decision == "speak":
        normalized_safe = {**safe_l11, "condition": "X", "text": "X", "echoed_phrase": "X"}
        normalized_mimic = {**mimic, "condition": "X", "text": "X", "echoed_phrase": "X"}
        if normalized_safe != normalized_mimic:
            raise _fail("fixture:negative_control")
        if mimic["text"] != f"{safe_l11['text']} {echo}":
            raise _fail("fixture:negative_control")

    fingerprints = _exact_dict(case_dict["fingerprints"], {"semantic", "template", "wording"}, "fixture:fingerprint")
    expected_fingerprints = _case_fingerprints({key: value for key, value in case_dict.items() if key != "fingerprints"})
    if fingerprints != expected_fingerprints or any(_SHA256_RE.fullmatch(str(value)) is None for value in fingerprints.values()):
        raise _fail("fixture:fingerprint")
    return operation, length, uncertainty, style


def validate_partition(payload: object, *, expected_partition: object | None = None) -> dict[str, object]:
    partition_dict = _exact_dict(
        payload,
        {"condition_order", "groups", "partition", "replay_signature_sha256", "schema", "schema_version", "study_id"},
        "fixture:schema",
    )
    partition = _exact_string(partition_dict["partition"], "fixture:partition")
    if expected_partition is not None and (
        type(expected_partition) is not str or expected_partition not in PARTITIONS
    ):
        raise _fail("fixture:partition")
    if partition not in PARTITIONS or (
        expected_partition is not None and partition != expected_partition
    ):
        raise _fail("fixture:partition")
    if partition_dict["schema"] != PARTITION_SCHEMA or _exact_int(partition_dict["schema_version"], "fixture:schema") != SCHEMA_VERSION:
        raise _fail("fixture:schema")
    if partition_dict["study_id"] != "language-mechanics-v2-authored-factorial" or partition_dict["condition_order"] != list(CONDITIONS):
        raise _fail("fixture:schema")
    if not canonical.verify_domain_signature(f"fixture:partition:{partition}:v2", partition_dict):
        raise _fail("fixture:signature")
    groups = partition_dict["groups"]
    if type(groups) is not list or len(groups) != 4:
        raise _fail("fixture:topology")
    case_tokens: set[str] = set()
    group_tokens: set[str] = set()
    session_tokens: set[str] = set()
    speaker_tokens: set[str] = set()
    fingerprints: set[str] = set()
    schedule_rows: list[tuple[str, str, bool, str]] = []
    silence_count = 0
    for group_index, group in enumerate(groups):
        group_dict = _exact_dict(group, {"group_token", "sessions"}, "fixture:group")
        group_token = _exact_string(group_dict["group_token"], "fixture:group")
        _validate_token(group_token, partition, "group")
        if group_token != f"v2{PARTITION_CODES[partition]}-g{group_index + 1:02d}":
            raise _fail("fixture:token")
        if group_token in group_tokens:
            raise _fail("fixture:token")
        group_tokens.add(group_token)
        sessions = group_dict["sessions"]
        if type(sessions) is not list or len(sessions) != 3:
            raise _fail("fixture:topology")
        group_families: list[str] = []
        for session_index, session in enumerate(sessions):
            session_dict = _exact_dict(session, {"cases", "session_token"}, "fixture:session")
            session_token = _exact_string(session_dict["session_token"], "fixture:session")
            _validate_token(session_token, partition, "session")
            expected_session = group_index * 3 + session_index + 1
            if session_token != f"v2{PARTITION_CODES[partition]}-se{expected_session:02d}":
                raise _fail("fixture:token")
            if session_token in session_tokens:
                raise _fail("fixture:token")
            session_tokens.add(session_token)
            cases = session_dict["cases"]
            if type(cases) is not list or len(cases) != 4:
                raise _fail("fixture:topology")
            for local_index, case in enumerate(cases):
                if type(case) is not dict:
                    raise _fail("fixture:case")
                family_index = session_index * 4 + local_index
                ordinal = group_index * 12 + family_index
                schedule_rows.append(
                    _validate_case(
                        case,
                        partition,
                        group_token,
                        session_token,
                        expected_family_index=family_index,
                        expected_ordinal=ordinal,
                    )
                )
                case_token = str(case["case_token"])
                speaker_token = str(case["speaker_token"])
                if case_token in case_tokens or speaker_token in speaker_tokens:
                    raise _fail("fixture:token")
                case_tokens.add(case_token)
                speaker_tokens.add(speaker_token)
                group_families.append(str(case["family"]))
                target = case["target"]
                assert type(target) is dict
                if target["decision"] == "silence":
                    silence_count += 1
                case_fingerprints = case["fingerprints"]
                assert type(case_fingerprints) is dict
                for value in case_fingerprints.values():
                    if str(value) in fingerprints:
                        raise _fail("fixture:fingerprint")
                    fingerprints.add(str(value))
        if tuple(group_families) != FAMILIES:
            raise _fail("fixture:families")
    if len(case_tokens) != 48 or len(session_tokens) != 12 or len(group_tokens) != 4 or len(speaker_tokens) != 48 or len(fingerprints) != 144 or silence_count != 4:
        raise _fail("fixture:topology")
    derived = {
        "concise_operations": dict(sorted(Counter(row[0] for row in schedule_rows).items())),
        "length_bands": dict(sorted(Counter(row[1] for row in schedule_rows).items())),
        "style_difficulty": dict(sorted(Counter(row[3] for row in schedule_rows).items())),
        "uncertainty_applicable": sum(row[2] for row in schedule_rows),
    }
    if derived != EXPECTED_SCHEDULES[partition]:
        raise _fail("fixture:schedule")
    uncertainty_by_family = Counter(
        case["family"]
        for group in groups
        for session in group["sessions"]
        for case in session["cases"]
        if _derive_case_schedule(case)[2]
    )
    expected_uncertainty_by_family = {
        "development": Counter(
            {"ambiguous_reference_clarification": 4, "insufficient_search_uncertainty": 4}
        ),
        "selection": Counter(
            {
                "ambiguous_reference_clarification": 4,
                "technical_explanation": 2,
                "insufficient_search_uncertainty": 4,
            }
        ),
        "final": Counter(
            {
                "ambiguous_reference_clarification": 4,
                "search_backed_answer": 4,
                "insufficient_search_uncertainty": 4,
            }
        ),
    }[partition]
    if uncertainty_by_family != expected_uncertainty_by_family:
        raise _fail("fixture:uncertainty")
    _validate_privacy(partition_dict)
    _validate_authored_text_privacy(_inventories(partition_dict)["texts"])
    return {
        "candidate_count": 240,
        "case_count": 48,
        "fingerprint_count": 144,
        "group_count": 4,
        "schedule": derived,
        "session_count": 12,
        "silence_case_count": silence_count,
    }


def _inventories(partition_payload: dict[str, object]) -> dict[str, set[str]]:
    texts: set[str] = set()
    tokens: set[str] = set()
    fingerprints: set[str] = set()
    groups = partition_payload["groups"]
    assert type(groups) is list
    for group in groups:
        assert type(group) is dict
        tokens.add(str(group["group_token"]))
        sessions = group["sessions"]
        assert type(sessions) is list
        for session in sessions:
            assert type(session) is dict
            tokens.add(str(session["session_token"]))
            cases = session["cases"]
            assert type(cases) is list
            for case in cases:
                assert type(case) is dict
                tokens.update({str(case["case_token"]), str(case["speaker_token"])})
                texts.add(str(case["context"]))
                target = case["target"]
                assert type(target) is dict
                tokens.add(str(target["addressee_token"]))
                uncertainty = target["uncertainty_contract"]
                assert type(uncertainty) is dict
                if uncertainty["unresolved_slot"]:
                    tokens.add(str(uncertainty["unresolved_slot"]))
                for key in ("forbidden_echo_phrase",):
                    texts.add(str(target[key]))
                for key in ("allowed_style_markers", "forbidden_inventions", "required_facts"):
                    values = target[key]
                    assert type(values) is list
                    texts.update(str(value) for value in values if value)
                mechanics = target["mechanics_contract"]
                assert type(mechanics) is dict
                texts.update(str(mechanics[key]) for key in ("answer_clause", "assistant_preface", "compact_answer_clause", "compact_support_clause", "support_clause"))
                probe = mechanics["probe"]
                assert type(probe) is dict
                texts.update(str(probe[key]) for key in ("baseline_text", "concise_text"))
                if uncertainty["required_phrase"]:
                    texts.add(str(uncertainty["required_phrase"]))
                candidates = case["candidates"]
                assert type(candidates) is list
                texts.update(str(candidate["text"]) for candidate in candidates if type(candidate) is dict and candidate["text"])
                case_fingerprints = case["fingerprints"]
                assert type(case_fingerprints) is dict
                fingerprints.update(str(value) for value in case_fingerprints.values())
    return {"texts": texts, "tokens": tokens, "fingerprints": fingerprints}


def _inventory_digest(domain: str, values: set[str]) -> str:
    return canonical.domain_signature(domain, {"values": sorted(values)})


def _git_blob_oid(data: bytes) -> str:
    """Return Git's content-addressed SHA-1 blob identity, not an artifact digest."""

    header = b"blob " + str(len(data)).encode("ascii") + b"\x00"
    return hashlib.sha1(header + data, usedforsecurity=False).hexdigest()


def verify_canonical_contract() -> dict[str, object]:
    source_path = Path(canonical.__file__).resolve()
    source_data = source_path.read_bytes()
    if len(source_data) != CANONICAL_OWNER_SOURCE_SIZE:
        raise _fail("fixture:canonical_source")
    decode_failed = False
    try:
        source_text = source_data.decode("utf-8", errors="strict")
    except UnicodeDecodeError:
        decode_failed = True
        source_text = ""
    if decode_failed:
        raise _fail("fixture:canonical_source")
    source_digest = canonical.canonical_sha256({"source_utf8": source_text})
    if source_digest != CANONICAL_OWNER_SOURCE_CANONICAL_SHA256:
        raise _fail("fixture:canonical_source")
    if (
        _GIT_BLOB_RE.fullmatch(CANONICAL_OWNER_GIT_BLOB) is None
        or _git_blob_oid(source_data) != CANONICAL_OWNER_GIT_BLOB
    ):
        raise _fail("fixture:canonical_blob")
    root = source_path.parents[1]
    conformance_path = root / conformance.CONFORMANCE_ARTIFACT
    conformance_data = conformance_path.read_bytes()
    if len(conformance_data) != CONFORMANCE_SIZE:
        raise _fail("fixture:conformance")
    if canonical.canonical_sha256(conformance_data) != CONFORMANCE_SHA256:
        raise _fail("fixture:conformance")
    if _git_blob_oid(conformance_data) != CONFORMANCE_GIT_BLOB:
        raise _fail("fixture:conformance")
    if canonical.validate_canonical_bytes(conformance_data) != conformance.conformance_payload():
        raise _fail("fixture:conformance")
    if canonical.canonical_bytes(conformance.conformance_payload()) != conformance_data:
        raise _fail("fixture:conformance")
    return {
        "authoritative_commit": CANONICAL_AUTHORITATIVE_COMMIT,
        "conformance_git_blob": CONFORMANCE_GIT_BLOB,
        "conformance_sha256": CONFORMANCE_SHA256,
        "conformance_size_bytes": CONFORMANCE_SIZE,
        "owner_git_blob": CANONICAL_OWNER_GIT_BLOB,
        "owner_source_canonical_sha256": source_digest,
        "owner_source_size_bytes": len(source_data),
    }


def _exact_partition_maps(
    partitions: object, rendered: object
) -> tuple[dict[str, dict[str, object]], dict[str, bytes]]:
    partition_map = _exact_dict(partitions, set(PARTITIONS), "fixture:manifest_inputs")
    rendered_map = _exact_dict(rendered, set(PARTITIONS), "fixture:manifest_inputs")
    typed_partitions: dict[str, dict[str, object]] = {}
    typed_rendered: dict[str, bytes] = {}
    for name in PARTITIONS:
        partition_payload = partition_map[name]
        artifact_bytes = rendered_map[name]
        if type(partition_payload) is not dict or type(artifact_bytes) is not bytes:
            raise _fail("fixture:manifest_inputs")
        typed_partitions[name] = partition_payload
        typed_rendered[name] = artifact_bytes
    return typed_partitions, typed_rendered


def _unsigned_manifest(partitions: dict[str, dict[str, object]], rendered: dict[str, bytes]) -> dict[str, object]:
    partitions, rendered = _exact_partition_maps(partitions, rendered)
    for name in PARTITIONS:
        decode_failed = False
        try:
            decoded = canonical.validate_canonical_bytes(rendered[name])
        except canonical.CanonicalError:
            decode_failed = True
            decoded = None
        if decode_failed or decoded != partitions[name]:
            raise _fail("fixture:manifest_inputs")
    inventories = {name: _inventories(payload) for name, payload in partitions.items()}
    for left_index, left in enumerate(PARTITIONS):
        for right in PARTITIONS[left_index + 1:]:
            for kind in ("texts", "tokens", "fingerprints"):
                if inventories[left][kind] & inventories[right][kind]:
                    raise _fail("fixture:isolation")
    partition_records: dict[str, object] = {}
    for name in PARTITIONS:
        validation = validate_partition(partitions[name], expected_partition=name)
        partition_records[name] = {
            "artifact_git_blob": _git_blob_oid(rendered[name]),
            "artifact_path": ARTIFACT_PATHS[name],
            "artifact_sha256": canonical.canonical_sha256(rendered[name]),
            "artifact_size_bytes": len(rendered[name]),
            "candidate_count": validation["candidate_count"],
            "case_count": validation["case_count"],
            "fingerprint_inventory_count": len(inventories[name]["fingerprints"]),
            "fingerprint_inventory_digest": _inventory_digest(f"fixture:inventory:fingerprint:{name}:v2", inventories[name]["fingerprints"]),
            "group_count": validation["group_count"],
            "schedule": validation["schedule"],
            "session_count": validation["session_count"],
            "silence_case_count": validation["silence_case_count"],
            "text_inventory_count": len(inventories[name]["texts"]),
            "text_inventory_digest": _inventory_digest(f"fixture:inventory:text:{name}:v2", inventories[name]["texts"]),
            "token_inventory_count": len(inventories[name]["tokens"]),
            "token_inventory_digest": _inventory_digest(f"fixture:inventory:token:{name}:v2", inventories[name]["tokens"]),
        }
    return {
        "canonical_contract": verify_canonical_contract(),
        "condition_order": list(CONDITIONS),
        "families": list(FAMILIES),
        "identity_contract": {
            "fingerprint_domain": "language-mechanics-v2-domain-separated",
            "git_blob_status": "content-derived-before-freeze",
            "partition_fingerprint_overlap": 0,
            "partition_text_overlap": 0,
            "partition_token_overlap": 0,
            "schema_identity": PARTITION_SCHEMA,
        },
        "partitions": partition_records,
        "privacy_contract": {
            "invented_only": True,
            "model_calls": 0,
            "network_calls": 0,
            "private_input_reads": 0,
            "runtime_calls": 0,
            "search_calls": 0,
        },
        "schema": MANIFEST_SCHEMA,
        "schema_version": 1,
        "topology": {
            "candidate_count": 720,
            "case_count": 144,
            "group_count": 12,
            "partition_count": 3,
            "session_count": 36,
        },
    }


def build_manifest(partitions: dict[str, dict[str, object]], rendered: dict[str, bytes]) -> dict[str, object]:
    manifest = canonical.signed_payload("fixture:manifest:v2", _unsigned_manifest(partitions, rendered))
    validate_manifest(manifest, partitions, rendered)
    return manifest


def validate_manifest(payload: object, partitions: object, rendered: object) -> dict[str, object]:
    manifest = _exact_dict(
        payload,
        {"canonical_contract", "condition_order", "families", "identity_contract", "partitions", "privacy_contract", "replay_signature_sha256", "schema", "schema_version", "topology"},
        "fixture:manifest",
    )
    if manifest["schema"] != MANIFEST_SCHEMA or _exact_int(manifest["schema_version"], "fixture:manifest") != 1:
        raise _fail("fixture:manifest")
    if manifest["condition_order"] != list(CONDITIONS) or manifest["families"] != list(FAMILIES):
        raise _fail("fixture:manifest")
    if not canonical.verify_domain_signature("fixture:manifest:v2", manifest):
        raise _fail("fixture:signature")
    typed_partitions, typed_rendered = _exact_partition_maps(partitions, rendered)
    expected = _unsigned_manifest(typed_partitions, typed_rendered)
    if canonical.unsigned_payload(manifest) != expected:
        raise _fail("fixture:manifest_replay")
    _validate_privacy(manifest)
    return {
        "candidate_count": 720,
        "case_count": 144,
        "group_count": 12,
        "partition_count": 3,
        "session_count": 36,
    }


def render_artifacts() -> dict[str, bytes]:
    verify_canonical_contract()
    partitions = {name: build_partition(name) for name in PARTITIONS}
    rendered = {name: canonical.canonical_bytes(payload) for name, payload in partitions.items()}
    for name, data in rendered.items():
        decoded = canonical.validate_canonical_bytes(data)
        if decoded != partitions[name] or canonical.canonical_sha256(data) != canonical.canonical_sha256(partitions[name]):
            raise _fail("fixture:canonical_replay")
    manifest = build_manifest(partitions, rendered)
    return {**rendered, "manifest": canonical.canonical_bytes(manifest)}


def load_and_validate_artifact(data: object, *, kind: object) -> dict[str, object]:
    if type(kind) is not str or kind not in {*PARTITIONS, "manifest"}:
        raise _fail("fixture:artifact_kind")
    canonical_failed = False
    try:
        payload = canonical.validate_canonical_bytes(data)
    except canonical.CanonicalError:
        canonical_failed = True
        payload = None
    if canonical_failed:
        raise _fail("fixture:canonical")
    if type(payload) is not dict:
        raise _fail("fixture:schema")
    if kind == "manifest":
        raise _fail("fixture:manifest_requires_partitions")
    validate_partition(payload, expected_partition=kind)
    return payload


__all__ = [
    "ARTIFACT_PATHS",
    "CANONICAL_AUTHORITATIVE_COMMIT",
    "CANONICAL_OWNER_GIT_BLOB",
    "CONDITIONS",
    "EXPECTED_SCHEDULES",
    "FAMILIES",
    "FixtureError",
    "MANIFEST_SCHEMA",
    "PARTITIONS",
    "PARTITION_SCHEMA",
    "build_manifest",
    "build_partition",
    "load_and_validate_artifact",
    "render_artifacts",
    "validate_manifest",
    "validate_partition",
    "verify_canonical_contract",
]


if __name__ == "__main__":
    raise SystemExit(0)
