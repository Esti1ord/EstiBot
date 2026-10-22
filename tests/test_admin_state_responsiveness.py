import asyncio
import gc
import threading

import pytest
from fastapi import HTTPException

from test_admin_routes import FakeRequest, load_bridge_module


def test_slow_admin_state_does_not_block_health_and_retains_capacity(monkeypatch):
    bridge = load_bridge_module()
    bridge.ADMIN_OPERATION_TIMEOUT_SECONDS = .05
    bridge.ADMIN_OPERATION_MAX_TASKS = 1
    entered, release = threading.Event(), threading.Event()

    def slow_state(group_id):
        entered.set()
        release.wait(2)
        return {"ok": True}

    monkeypatch.setattr(bridge, "build_admin_state", slow_state)

    async def scenario():
        request = asyncio.create_task(bridge.admin_state(FakeRequest(), 101))
        try:
            assert await asyncio.to_thread(entered.wait, 1)
            assert not request.done()
            assert (await asyncio.wait_for(bridge.health(FakeRequest()), .2))["ok"]
            with pytest.raises(HTTPException) as busy:
                await bridge.admin_state(FakeRequest(), 202)
            assert busy.value.status_code == 503
            assert busy.value.detail == "admin_state_busy"
            with pytest.raises(HTTPException) as timeout:
                await request
            assert timeout.value.status_code == 503
            assert timeout.value.detail == "admin_state_timeout"
            assert len(bridge._admin_operation_tasks) == 1
            assert (await asyncio.wait_for(bridge.health(FakeRequest()), .2))["ok"]
        finally:
            release.set()
            await asyncio.gather(*tuple(bridge._admin_operation_tasks), return_exceptions=True)
            await asyncio.sleep(0)
        assert not bridge._admin_operation_tasks

    asyncio.run(scenario())


def test_late_admin_failure_is_observed_after_timeout(monkeypatch):
    bridge = load_bridge_module()
    bridge.ADMIN_OPERATION_TIMEOUT_SECONDS = .01
    release = threading.Event()

    def delayed_failure(group_id):
        release.wait(2)
        raise RuntimeError("invented diagnostic failure")

    monkeypatch.setattr(bridge, "build_admin_state", delayed_failure)

    async def scenario():
        loop = asyncio.get_running_loop()
        unhandled = []
        loop.set_exception_handler(lambda loop, context: unhandled.append(context))
        try:
            with pytest.raises(HTTPException) as timeout:
                await bridge.admin_state(FakeRequest(), 101)
            assert timeout.value.detail == "admin_state_timeout"
            release.set()
            for _ in range(100):
                if not bridge._admin_operation_tasks:
                    break
                await asyncio.sleep(.005)
            assert not bridge._admin_operation_tasks
            gc.collect()
            await asyncio.sleep(0)
            assert not unhandled
        finally:
            release.set()
            loop.set_exception_handler(None)

    asyncio.run(scenario())
