"""Offline round-two review probes; only invented data and temporary files."""
from __future__ import annotations

import asyncio
from collections import Counter
from datetime import datetime, timezone
import hashlib
import importlib.metadata
import json
from pathlib import Path
import socket
import sys
import tempfile
from types import SimpleNamespace
import xml.etree.ElementTree as ET
import zlib

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

import httpx
from qq_hermes_bridge import command_utils, group_files, page_fetch, persona_service, search_config
from qq_hermes_bridge.search.contracts import SearchTurn
from qq_hermes_bridge.search.runtime import SearchRuntime


def persona_paths():
    results = {}
    with tempfile.TemporaryDirectory(prefix="review-followup-persona-") as directory:
        groups = Path(directory) / "groups"
        default = groups / "101" / "persona.md"
        default.parent.mkdir(parents=True)
        default.write_text("虚构旧人设", encoding="utf-8")
        custom = Path(directory) / "custom.md"
        custom.write_text("虚构覆盖人设", encoding="utf-8")
        for explicit in (False, True):
            selected = custom if explicit else default
            candidate = lambda gid: group_files.persona_file_for_group(
                gid, group_config_dir=groups, target_group_id=101,
                persona_file=selected, default_persona_file=default,
                default_group_config_dir=groups,
            )
            prompt_path = group_files.persona_file_for_prompt(
                101, target_group_id=101, people_file=groups / "101" / "people.md",
                persona_file=selected, default_people_file=groups / "101" / "people.md",
                default_persona_file=default, persona_file_for_group_fn=candidate,
            )
            # Same constructor wiring as runtime.PERSONA_ADMIN_SERVICE.
            admin = persona_service.PersonaService(groups, path_overrides={101: selected})
            updated = admin.replace(101, "虚构更新人设，诚实自然地交流。")
            results["explicit_override" if explicit else "default"] = {
                "prompt_admin_same_path": prompt_path == admin.path_for_group(101),
                "replace_visible_to_prompt": updated and prompt_path.read_text(encoding="utf-8").startswith("虚构更新"),
                "other_group_uses_own_path": admin.path_for_group(202) == groups / "202" / "persona.md",
            }
    return results


async def short_page():
    html = "<p>短句一。</p><p>短句二。</p>"
    requests = []

    def handler(request):
        requests.append(1)
        return httpx.Response(200, headers={"content-type": "text/html; charset=utf-8"}, text=html)

    fetcher = page_fetch.SafePageFetcher(
        page_fetch.PageFetchConfig(enabled=True), transport=httpx.MockTransport(handler),
        resolver=lambda *args, **kwargs: [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("93.184.216.34", 443))],
    )
    config = search_config.SearchConfig(
        enabled=True,
        primary=search_config.SearchProviderConfig("tavily", "https://public.example/search", "INVENTED_KEY"),
        assist=search_config.SearchProviderConfig("anysearch", "https://public.example/assist", "INVENTED_KEY"),
        timeout_seconds=1.0, max_results=5,
    )
    runtime = SearchRuntime(config=config, v2_stack=SimpleNamespace(fetcher=fetcher))
    outcome = await runtime.read_url_tool(
        SearchTurn("读取虚构网页", "direct", datetime(2026, 10, 23, tzinfo=timezone.utc)),
        "https://public.example/invented", 1,
    )
    rendered = outcome.rendered_context
    return {
        "native_status": outcome.status,
        "both_short_paragraphs_present": all(text in rendered for text in ("短句一。", "短句二。")),
        "mock_requests": len(requests),
        "legacy_extractor_empty": not page_fetch.extract_relevant_text(html, "短句"),
    }


def environment():
    result = {"python": sys.version, "executable": str(Path(sys.executable).relative_to(ROOT))}
    for name in ("pytest", "Pillow", "numpy", "onnxruntime", "rapidocr-onnxruntime"):
        try:
            result[name] = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            result[name] = None
    from PIL import features
    result["freetype"] = features.version("freetype2")
    result["zlib"] = zlib.ZLIB_RUNTIME_VERSION
    font = Path("/usr/share/fonts/opentype/noto/NotoSansCJK-Medium.ttc")
    result["font_exists"] = font.is_file()
    result["font_sha256"] = hashlib.sha256(font.read_bytes()).hexdigest() if font.is_file() else None
    return result


def suite(path):
    root = ET.parse(path).getroot()
    counts = Counter()
    modules = {}
    for case in root.iter("testcase"):
        status = next((tag for tag in ("failure", "error", "skipped") if case.find(tag) is not None), "passed")
        counts[status] += 1
        name = case.get("classname", "")
        modules.setdefault(name, Counter())[status] += 1
    return {"counts": dict(counts), "modules": {name: dict(count) for name, count in modules.items()}}


if __name__ == "__main__":
    print(json.dumps({
        "environment": environment(),
        "persona_paths": persona_paths(),
        "short_page": asyncio.run(short_page()),
        "command_syntax": {text: command_utils.is_context_command(text) for text in ("/context", "/context。", "/context呢", "/contextual", "/context 参数")},
        "targeted": suite("/tmp/qq-hermes-review-followup-targeted.xml"),
        "contracts": suite("/tmp/qq-hermes-review-followup-contracts.xml"),
    }, ensure_ascii=False, indent=2))
