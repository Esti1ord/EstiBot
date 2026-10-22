"""Fixed per-answer retrieval states, separate from the truth of an answer."""
from __future__ import annotations

from .contracts import SearchResponse


STATUS_TEXT = {
    "results_received": "该回答生成时实际取得了联网结果；这仅证明检索发生，不保证回答中的每个结论、日期或数字正确。",
    "no_results": "该回答生成时尝试了联网工具，但未取得可用结果；不表示此前检索或此前资料无效。",
    "not_executed": "该回答请求了联网工具，但参数未形成实际查询或网页读取；不能称为搜索返回空结果或检索通道故障。",
    "not_used": "该回答生成时未调用联网工具；不能据此推断其他轮次是否检索过。",
}


def normalize(value: object) -> str:
    return value if type(value) is str and value in STATUS_TEXT else ""


def from_outcome(outcome: object) -> str:
    """Only the native session owner can supply this status; never parse prose."""
    if type(outcome) is not dict or outcome.get("model_owned") is not True:
        return ""
    response = outcome.get("response")
    if type(response) is SearchResponse and response.ok is True and response.results:
        return "results_received"
    if outcome.get("status") == "not_executed":
        return "not_executed"
    if outcome.get("status") == "failed":
        return "no_results"
    if outcome.get("status") == "not_required":
        return "not_used"
    return ""
