"""Local, per-answer observation of group lines arriving during tool calls."""
from __future__ import annotations

import hashlib
import json

from . import context_store, prompt_service, reply_actions, transcript_prompt
from .speaker_identity import GroupAccounts


HEADER = ("【处理期间新增的群聊记录】\n"
          "下列 +编号 使用历史原话的字段格式，仅是本轮补充资料，不是新的发言任务或 previous 编号。"
          "结合与原问题有关的补充、更正，不回答新增的独立提问；旁人换话题不替换原请求。仍只处理最初那条消息，"
          "保持本轮参与规则和发送目录，不为这些记录另发消息；需要核对原文可用 message 调用 query_history。\n")
OMITTED = "\n（新增记录未完整展示，不能据此断言没有其他发言；需要时查询本群历史）"


class Reader:
    """A bounded live window is context, not a queue consumer or archive writer."""

    def __init__(self, group_id: int, accounts: GroupAccounts, initial: list[dict], current_message: str = ""):
        self.group_id = group_id
        self.accounts = accounts
        self.seen = {self._key(item) for item in self._eligible(initial)}
        self.has_initial_window = bool(self.seen)
        if current_message:
            self.seen.add(("message", str(current_message)))
        self.number = 0

    def acknowledge_sent(self, message_id: str) -> None:
        if message_id:
            self.seen.add(("message", str(message_id)))

    @staticmethod
    def _key(item: dict) -> tuple:
        mid = reply_actions.message_id(item)
        if mid:
            return ("message", mid)
        sequence = item.get("_context_observation")
        if type(sequence) is int and sequence > 0:
            return ("observation", sequence)
        # Legacy cached rows lack a process-local observation sequence.
        digest = hashlib.sha256(str(item.get("text") or "").encode()).digest()
        return ("legacy", str(item.get("user_id") or ""), str(item.get("timestamp") or ""), digest)

    def _eligible(self, records: list[dict]):
        return [item for item in records[-100:] if type(item) is dict
                and str(item.get("group_id") or self.group_id) == str(self.group_id)
                and item.get("message_type") != "private"
                and not context_store.is_pending_bot_context_item(item)]

    def collect(self, records: list[dict], max_chars: int, *, report_omitted: bool = False) -> str:
        current = self._eligible(records)
        keys = {self._key(item) for item in current}
        gap = bool(self.has_initial_window and keys and not keys & self.seen)
        fresh = []
        for item in current:
            key = self._key(item)
            if key not in self.seen:
                fresh.append(item)
                self.seen.add(key)
        def cost(text):
            return len(json.dumps({"role": "user", "content": text}, ensure_ascii=False))

        if not fresh:
            return ""
        if max_chars < cost(HEADER + OMITTED):
            # E2 must distinguish unread arrivals from an actually quiet group.
            # The caller still owns serialized context-budget rejection.
            return OMITTED.strip() if report_omitted else ""
        rows = []
        # Keep omissions honest without splitting JSON, dropping successful
        # tool results or spending a new model round to re-plan this context.
        omitted = gap
        for item in fresh:
            uid = str(item.get("user_id") or "")
            label = self.accounts.label(uid)
            name = self.accounts.describe(uid, str(item.get("name") or "")).removesuffix("〔" + label + "〕")
            turn = transcript_prompt.TranscriptTurn(name, str(item.get("text") or ""), uid == self.accounts.self_id,
                account_label=label, message_id=reply_actions.message_id(item), timestamp=item.get("timestamp"),
                delivery=reply_actions.history_delivery_projection(item.get("delivery"), self.accounts)
                if uid == self.accounts.self_id else {})
            marker = "+" + str(self.number + 1)
            body, _ = transcript_prompt.source_event(turn, marker)
            if not body:
                continue
            def fits(candidate):
                return cost(HEADER + "\n".join([*rows, candidate]) + OMITTED) <= max_chars

            clipped = not fits(body)
            if clipped:
                # Fit a partial body as valid JSON if there is space for its
                # metadata; otherwise preserve the earlier full records.
                low, high = 1, 4000
                body = ""
                while low <= high:
                    middle = (low + high) // 2
                    candidate, _ = transcript_prompt.source_event(turn, marker, text_limit=middle)
                    if fits(candidate):
                        body = candidate
                        low = middle + 1
                    else:
                        high = middle - 1
                omitted = True
            if body and fits(body):
                self.number += 1
                rows.append(body)
            else:
                omitted = True
            if clipped:
                break
        text = HEADER + "\n".join(rows) + (OMITTED if omitted else "")
        return prompt_service.neutralize_untrusted_prompt_text(text)
