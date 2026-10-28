"""Isolated mutable text-tool owners, reusing existing storage and permissions."""
from __future__ import annotations

import asyncio

from . import answer_tools, source_lifetime
from .subagent import ToolSession
from .subagent_context import encode


def session(*, task: str, names: list[str], turn, group_id: int, search_runtime,
            memory_factory, shared_factory, permitted, context_leases=()) -> ToolSession:
    web = answer_tools.PublicResearch(task, turn, search_runtime=search_runtime, group_id=group_id)
    shared = shared_factory() if "read_shared_message" in names else None
    memory = None
    leases = list(context_leases)
    files = set()
    def observe_source(path):
        if path not in files:
            files.add(path)
            leases.append(source_lifetime.file_watch(path))

    def available():
        return all(permitted(name) for name in names) and all(lease() for lease in leases)

    async def execute(name, args, timeout):
        nonlocal memory
        if name not in names or not available():
            raise ValueError("tool_permission_changed")
        if name in {"web_search", "read_url", "read_evidence"}:
            result = await web.execute(name, args, timeout)
        elif name == "read_shared_message":
            result = await shared.execute(args, timeout)
        else:
            if memory is None:
                memory = memory_factory()
                memory.source_observer = observe_source
                for repository in (memory.repository, memory.fact_repository):
                    if repository is not None:
                        leases.append(source_lifetime.watch(repository.database_path))
            if not available():
                raise ValueError("source_changed")
            result = await asyncio.to_thread(memory.execute, {"action": name, **args})
        if not available():
            raise ValueError("source_changed")
        return result

    # New owners expose their own identifiers; parent web/episode/cursor state
    # is never copied. Shared records are immutable received-message snapshots.
    context = encode({"links": web.available_links(),
                      "shared": shared.catalog() if shared is not None else [],
                      "handles": "this_worker_only"}) if names else ""
    return ToolSession(execute, available, context)
