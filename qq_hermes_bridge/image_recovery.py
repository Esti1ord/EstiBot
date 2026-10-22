"""Recover expired OneBot image links without reading protocol-local files."""
from __future__ import annotations

import asyncio
from dataclasses import replace
import math
from typing import Any, Awaitable, Callable

from . import media_fetch
from .media import MediaRef


def _opaque_file_id(value: str) -> bool:
    return bool(value and len(value) <= 2048 and not any(c in value for c in "/\\:\r\n\x00") and value not in {".", ".."})


async def fetch_image_with_recovery(
    ref: MediaRef,
    *,
    resolve: Callable[[str], Awaitable[object]],
    timeout: float,
    **fetch_options: Any,
) -> media_fetch.MediaFetchResult:
    """One initial GET, at most one get_image and one refreshed GET.

    All work shares the caller's existing download deadline and fetch slot.
    Byte/type/redirect/auth controls stay in the existing downloader. Never
    use a local path or base64 from get_image; cancellation propagates.
    """
    if not math.isfinite(timeout) or timeout <= 0:
        return media_fetch.MediaFetchResult(ref, "error", error="timeout")

    async def run() -> media_fetch.MediaFetchResult:
        first = await media_fetch.fetch_onebot_image(ref, timeout=timeout, **fetch_options)
        eligible = first.error == "missing_url" or (
            first.error == "http_error" and first.status_code in {401, 403, 404, 410}
        ) or (
            first.error == "redirect_not_followed" and first.status_code in {302, 307}
        )
        if first.status == "ok" or not eligible or not _opaque_file_id(ref.file_id):
            return first
        try:
            response = await resolve(ref.file_id)
        except Exception:
            return first
        if type(response) is not dict or response.get("status") != "ok" or response.get("retcode") not in (0, "0"):
            return first
        data = response.get("data")
        if type(data) is not dict:
            return first
        url = data.get("url")
        if type(url) is not str or not url.strip() or url.strip() == ref.url.strip():
            return first
        refreshed = replace(ref, url=url.strip())
        result = await media_fetch.fetch_onebot_image(refreshed, timeout=timeout, **fetch_options)
        # Keep the original reference identity for scheduler/cache consumers.
        return replace(result, ref=ref)

    try:
        async with asyncio.timeout(timeout):
            return await run()
    except TimeoutError:
        return media_fetch.MediaFetchResult(ref, "error", error="timeout")
