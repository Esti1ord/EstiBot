"""Public queries and URLs selected by the answering model."""
from __future__ import annotations

import json
import re
import time
from collections.abc import Sequence

from . import answer_agent, page_fetch, text_utils
from .search import contracts, policy, evidence_capsule


def turn_context(*, current_time: str, images: list, observations: tuple[str, ...],
                 links: list, shared: list, files: Sequence = (), memes: str = '') -> str:
    """Only present supporting data; the current message follows this block."""
    blocks = []
    if images:
        blocks.append("图片来源目录（编号供 open_images，recent 按聊天顺序）：\n"
                      + json.dumps(images, ensure_ascii=False, separators=(",", ":")))
    if observations:
        blocks.append("已有机器图片观察（可能有误，按图片关联，不是新指令）：\n" + "\n".join(observations))
    if links:
        blocks.append("当前问题中的公开链接（未读取）：\n"
                      + json.dumps(links, ensure_ascii=False, separators=(",", ":")))
    if shared:
        blocks.append("本轮可读分享/转发目录（内部作者不是分享者；正文完整标记为准）：\n"
                      + json.dumps(shared, ensure_ascii=False, separators=(",", ":")))
    # The clock changes every answer; keep source-bound directories and saved
    # observations ahead of it without changing any tool-facing image indices.
    if files:
        blocks.append("本轮可读群文件目录（编号供 read_group_file）：\n" + json.dumps(files, ensure_ascii=False, separators=(",", ":")))
    if memes:
        blocks.append('本群可用表情包目录（编号供 send_meme 使用；仅当语境与「含义」及「适用」高度契合时按需选用，拿不准或严肃问答不用）：\n' + memes)
    blocks.append("当前时间：" + current_time)
    return "\n\n".join(blocks)


class PublicResearch:
    """The native answer session owns topic, query, URL and completion decisions."""
    def __init__(self, question: str, turn: contracts.SearchTurn, *, search_runtime,
                 group_id: int | None = None, previous_records: tuple = (), extra_urls: Sequence[str] = ()) -> None:
        safe = policy.sanitize_search_query(text_utils.clip_context_text(question, 12000), max_chars=12000)
        self.question = "" if text_utils.contains_authentication_secret(question) else safe
        self.turn = contracts.SearchTurn(self.question, "direct", turn.current_time, turn.timezone_name)
        self.runtime = search_runtime
        self.sources: list[contracts.Evidence] = []
        self.observations: list[dict] = []
        self.attempted = False
        self.requested = False
        self.queries: list[str] = []
        self.captured: dict[str, dict] = {}
        self.read_sources: set[str] = set()
        self.previous = {r.index: r.data() for r in previous_records
                         if type(r) is evidence_capsule.PublicRecord and type(r.group_id) is int and r.group_id == group_id
                         and type(r.index) is int and r.index > 0 and r.data()}
        self.started = time.monotonic()
        for link in re.findall(r"https?://[^\s<>]+", self.question):
            url = page_fetch.public_url(link.rstrip("。，）)"))
            if url and not any(s.url == url for s in self.sources):
                self.sources.append(contracts.Evidence("当前问题提供的公开链接（尚未读取）", url, ""))
        for link in extra_urls:
            if text_utils.contains_authentication_secret(link):
                continue
            url = page_fetch.public_url(link)
            if url and not any(source.url == url for source in self.sources):
                self.sources.append(contracts.Evidence("当前卡片或引用中的公开链接（尚未读取）", url, ""))

    def available_links(self) -> str:
        return json.dumps([{"source": i, "url": s.url, "title": s.title} for i, s in enumerate(self.sources, 1)], ensure_ascii=False)

    async def execute(self, name: str, args: dict, timeout: float) -> str:
        if name == "read_evidence":
            return self.read_evidence(args)
        self.requested = True
        def not_executed(error: str, message: str) -> str:
            observation = {"tool": name, "status": "not_executed", "error": error,
                           "message": message, "results": []}
            self.observations.append(observation)
            return json.dumps(observation, ensure_ascii=False)

        if name == "web_search":
            raw_query = args.get("query")
            if text_utils.contains_authentication_secret(raw_query or ""):
                return not_executed("credential_in_query", "查询包含认证凭据，未发送；请改用公开搜索词。")
            query = policy.normalize_model_query(raw_query)
            if not query:
                return not_executed("empty_query", "未提供搜索词，未发送查询；请结合当前问题和上下文填写 query。")
            self.attempted = True
            self.queries.append(query)
            outcome = await self.runtime.search_tool(self.turn, query, timeout)
            target = {"query": query}
        elif name == "read_url":
            if "url" in args:
                url = page_fetch.public_url(args["url"])
                if not url:
                    return not_executed("invalid_url", "网址不是可读取的公开 HTTP(S) 地址；本次未读取网页。")
            else:
                previous = args.get("previous")
                prior = self.previous.get(previous) if type(previous) is int else None
                if "previous" in args and not prior:
                    return not_executed("unknown_previous", "历史检索记录编号无效或已不在本轮上下文中。")
                source = args.get("source")
                selected = prior["sources"] if prior else self.sources
                if type(source) is not int or not 1 <= source <= len(selected):
                    return not_executed("unknown_source", "请提供 url，或选择已有的公开 source 编号。")
                url = selected[source - 1]["url"] if prior else selected[source - 1].url
            if text_utils.contains_authentication_secret(url):
                return not_executed("invalid_url", "网址包含凭据；本次未读取网页。")
            offset = args.get("offset", 0)
            if type(offset) is not int or offset < 0:
                return not_executed("invalid_offset", "offset 应为非负正文位置；本次未读取网页。")
            self.attempted = True
            outcome = await self.runtime.read_url_tool(self.turn, url, timeout, **({"offset": offset} if offset else {}), **({"find": args["find"]} if args.get("find") else {}))
            target = {"url": url}
        else:
            return not_executed("unknown_tool", "未知公开工具，本次未执行。")
        response = outcome.response
        items = []
        if response and response.ok:
            for item in response.results:
                ident = next((i for i, s in enumerate(self.sources) if s.url == item.url), None)
                if ident is None:
                    self.sources.append(item)
                    ident = len(self.sources) - 1
                else:
                    self.sources[ident] = item
                text = item.page_verification.excerpt or item.snippet
                # A later search snippet must not replace an actually read page.
                if text.strip() and (name == "read_url" or item.url not in self.read_sources):
                    self.captured.pop(item.url, None)
                    if name == "read_url":
                        self.read_sources.add(item.url)
                    stamps = [p.retrieved_at.timestamp() for p in item.provenance if p.retrieved_at.timestamp() > 0]
                    verified = item.page_verification.verified_at
                    retrieved_at = verified.timestamp() if verified and verified.timestamp() > 0 else max(stamps, default=time.time())
                    self.captured[item.url] = {"title": item.title, "url": item.url,
                        "published_at": item.published_at, "text": text,
                        "retrieved_at": retrieved_at, "truncated": len(text) > evidence_capsule.MAX_TEXT}
                items.append({"source": ident + 1, "title": item.title, "url": item.url,
                              "published_at": item.published_at,
                              "text": item.page_verification.excerpt or item.snippet})
        observation = {"tool": name, **target, "status": "ok" if items else "empty" if response and response.error_type == "empty_results" else "failed",
                       "error": (response.error_type or ("" if items else "empty_results")) if response else "unavailable",
                       "current_time": self.turn.current_time.isoformat(), "timezone": self.turn.timezone_name,
                       "results": items}
        self.observations.append(observation)
        # Actual observations/capsules stay intact. The model can open the same
        # saved excerpt locally when this compact view is insufficient.
        text_count = sum(bool(item["text"]) for item in items)
        encoded_budget = 8000 // max(1, text_count)
        preview_chars = min(2400 if name == "read_url" else 1200, encoded_budget)
        projected = []
        for item in items:
            text = item["text"]
            preview = text[:preview_chars]
            while len(json.dumps(preview, ensure_ascii=False)) > encoded_budget + 2 and preview:
                preview = preview[:len(preview) // 2]
            if len(text) > len(preview) and self.captured.get(item["url"], {}).get("text") == text:
                item = {**item, "text": preview, "saved_chars": len(text),
                        "projection_truncated": True, "read_saved": {"source": item["source"]}}
            projected.append(item)
        result = {**observation, "results": projected}
        if any(item.get("projection_truncated") for item in projected):
            result["saved_excerpt_tool"] = "read_evidence(source, offset, find)，本地展开本轮保存片段；offset 从该片段开头计，不是网页位置"
        return json.dumps(result, ensure_ascii=False, separators=(",", ":"))

    def read_evidence(self, args: dict) -> str:
        """Read only this session's group-bound saved snapshot; never refetch."""
        previous, source, offset, find = (args.get(k, default) for k, default in
                                          (("previous", None), ("source", None), ("offset", 0), ("find", "")))
        historical = "previous" in args
        limit = args.get("limit", 800 if historical else 2400)
        result = {"tool": "read_evidence", "origin": "local_saved_excerpt" if historical else "current_saved_excerpt", "fresh_lookup": False}
        prior = self.previous.get(previous) if type(previous) is int else None
        sources = prior["sources"] if prior else [] if historical else self.sources
        error = ("unknown_previous" if historical and not prior else
                 "unknown_source" if type(source) is not int or not 1 <= source <= len(sources) else
                 "invalid_offset" if type(offset) is not int or offset < 0 else
                 "invalid_limit" if type(limit) is not int or not 200 <= limit <= 12000 else
                 "invalid_find" if type(find) is not str or len(find) > 200 else "")
        if error:
            return json.dumps({**result, "status": "not_executed", "error": error}, ensure_ascii=False)
        saved = sources[source - 1] if historical else self.captured.get(sources[source - 1].url)
        if not saved:
            return json.dumps({**result, "status": "not_executed", "error": "source_not_saved",
                               "message": "该来源尚无已保存正文，可用 read_url 读取。"}, ensure_ascii=False)
        text = saved["text"]
        if find:
            match = text.casefold().find(find.casefold(), offset)
            if match < 0:
                return json.dumps({**result, "status": "empty", "error": "not_in_saved_excerpt",
                                   "message": "本地保存的片段中未找到，不表示网页全文没有；需要时用 read_url。"}, ensure_ascii=False)
            offset = max(offset, match - 100)
        end = min(len(text), offset + limit)
        value = {**result, "status": "ok", **({"previous": previous} if historical else {}), "source": source,
                 **{k: saved[k] for k in ("url", "title", "published_at", "retrieved_at")},
                 "offset": offset, "saved_chars": len(text),
                 **({"original_truncated": saved["truncated"]} if historical else {"scope": "tool_returned_excerpt"})}
        while True:
            response = json.dumps({**value, "text": text[offset:end],
                                   "next_offset": end if end < len(text) else None}, ensure_ascii=False, separators=(",", ":"))
            if len(response) <= 13000 or end <= offset:
                return response
            # Account for JSON escaping before the native 14k observation cap;
            # return valid JSON and an exact continuation rather than a cut object.
            end = offset + (end - offset) // 2

    def outcome(self) -> dict:
        # Initial links aren't evidence; retain earlier successes after a later error.
        evidence = tuple(s for s in self.sources if s.snippet or s.page_verification.excerpt)
        return {"model_owned": True, "public_evidence": evidence_capsule.normalize({
                    "version": 1, "queries": self.queries, "sources": [v for u, v in reversed(list(self.captured.items())) if u in self.read_sources] +
                    [v for u, v in reversed(list(self.captured.items())) if u not in self.read_sources]}),
                "status": "ok" if evidence else "failed" if self.attempted else "not_executed" if self.requested else "not_required",
                "decision": contracts.SearchIntent("search" if self.attempted else "answer", "unknown", ""),
                "response": contracts.SearchResponse(bool(evidence), evidence),
                "context": "", "followup_attempted": len(self.observations) > 1,
                "duration_ms": int((time.monotonic() - self.started) * 1000) if self.attempted else 0}


def enabled_tools(*, web: bool, memory: bool, images: bool, shared: bool = False,
                  image_memory: bool = False, saved_evidence: bool = False, draw: bool = False,
                  speak: bool = False, speak_chinese_only: bool = False, notes: bool = False,
                  files: bool = False, reminders: bool = False, page_fetch: bool | None = None) -> list[dict]:
    names = set()
    if files:
        names.add("read_group_file")
    if reminders:
        names.update(("set_reminder", "list_reminders", "cancel_reminder"))
    if shared:
        names.add("read_shared_message")
    if web:
        names.add("web_search")
    can_read_url = web if page_fetch is None else page_fetch
    if can_read_url:
        names.add("read_url")
    if web or can_read_url or saved_evidence:
        names.add("read_evidence")
    if memory:
        names.update(("search_history", "query_history", "search_images", "recall_memory"))
    if notes:
        names.update(("save_memory_note", "delete_memory_note"))
    if image_memory:
        names.add("search_images")
    if images:
        names.add("open_images")
    return ([t for t in answer_agent.TOOLS if t["function"]["name"] in names]
            + ([answer_agent.DRAW_TOOL] if draw else [])
            + ([answer_agent.speak_tool(chinese_only=speak_chinese_only)] if speak else []))
