import asyncio
import time

from qq_hermes_bridge import ocr_scheduler


def test_scheduler_config_clamps_reservation_and_invalid_times():
    config = ocr_scheduler.OCRSchedulerConfig(
        fetch_limit="invalid",
        preprocess_limit=float("inf"),
        local_limit=float("inf"),
        background_local_limit=float("inf"),
        provider_limit=float("inf"),
        direct_reserved_preprocess_slots=9,
        direct_reserved_provider_slots=9,
        context_queue_timeout_seconds=float("nan"),
        context_result_ttl_seconds=-1,
    )

    assert config.fetch_limit == 4
    assert config.preprocess_limit == 2
    assert config.local_limit == 1
    assert config.background_local_limit == 1
    assert config.provider_limit == 2
    assert config.direct_reserved_preprocess_slots == 1
    assert config.background_preprocess_limit == 1
    assert config.direct_reserved_provider_slots == 1
    assert config.background_provider_limit == 1
    assert config.context_queue_timeout_seconds == 5
    assert config.context_result_ttl_seconds == 45


def test_direct_provider_slot_remains_available_under_background_saturation():
    async def run():
        scheduler = ocr_scheduler.OCRScheduler(
            ocr_scheduler.OCRSchedulerConfig(
                fetch_limit=2,
                provider_limit=2,
                direct_reserved_provider_slots=1,
                context_queue_timeout_seconds=1,
            )
        )
        first_background_started = asyncio.Event()
        second_background_started = asyncio.Event()
        direct_started = asyncio.Event()
        release_background = asyncio.Event()

        async def first_background():
            first_background_started.set()
            await release_background.wait()
            return "background-1"

        async def second_background():
            second_background_started.set()
            return "background-2"

        async def direct():
            direct_started.set()
            return "direct"

        first = asyncio.create_task(scheduler.run_provider("context", None, first_background))
        await asyncio.wait_for(first_background_started.wait(), timeout=1)
        second = asyncio.create_task(scheduler.run_provider("context", None, second_background))
        direct_result = await asyncio.wait_for(scheduler.run_provider("direct", None, direct), timeout=0.5)

        assert direct_started.is_set()
        assert not second_background_started.is_set()
        release_background.set()
        first_result, second_result = await asyncio.gather(first, second)
        return direct_result, first_result, second_result

    direct_result, first, second = asyncio.run(run())

    assert direct_result.value == "direct"
    assert first.value == "background-1"
    assert second.value == "background-2"


def test_direct_preprocess_slot_remains_available_under_background_saturation():
    async def run():
        scheduler = ocr_scheduler.OCRScheduler(
            ocr_scheduler.OCRSchedulerConfig(
                preprocess_limit=2,
                direct_reserved_preprocess_slots=1,
                context_queue_timeout_seconds=1,
            )
        )
        first_background_started = asyncio.Event()
        second_background_started = asyncio.Event()
        direct_started = asyncio.Event()
        release_background = asyncio.Event()

        async def first_background():
            first_background_started.set()
            await release_background.wait()
            return "background-1"

        async def second_background():
            second_background_started.set()
            return "background-2"

        async def direct():
            direct_started.set()
            return "direct"

        first = asyncio.create_task(scheduler.run_preprocess("context", None, first_background))
        await asyncio.wait_for(first_background_started.wait(), timeout=1)
        second = asyncio.create_task(scheduler.run_preprocess("context", None, second_background))
        direct_result = await asyncio.wait_for(
            scheduler.run_preprocess("direct", None, direct),
            timeout=0.5,
        )

        assert direct_started.is_set()
        assert not second_background_started.is_set()
        release_background.set()
        first_result, second_result = await asyncio.gather(first, second)
        return direct_result, first_result, second_result

    direct_result, first, second = asyncio.run(run())

    assert direct_result.value == "direct"
    assert first.value == "background-1"
    assert second.value == "background-2"


def test_local_capacity_is_independent_from_fetch_and_provider_capacity():
    async def run():
        scheduler = ocr_scheduler.OCRScheduler(
            ocr_scheduler.OCRSchedulerConfig(
                fetch_limit=1,
                local_limit=1,
                provider_limit=1,
                direct_reserved_provider_slots=0,
            )
        )
        local_started = asyncio.Event()
        release_local = asyncio.Event()
        fetch_started = asyncio.Event()
        provider_started = asyncio.Event()

        async def local():
            local_started.set()
            await release_local.wait()
            return "local"

        async def fetch():
            fetch_started.set()
            return "fetch"

        async def provider():
            provider_started.set()
            return "provider"

        local_task = asyncio.create_task(
            scheduler.run_local("direct", None, local)
        )
        await asyncio.wait_for(local_started.wait(), timeout=1)
        fetch_result, provider_result = await asyncio.gather(
            scheduler.run_fetch("direct", None, fetch),
            scheduler.run_provider("direct", None, provider),
        )
        assert fetch_started.is_set()
        assert provider_started.is_set()
        release_local.set()
        local_result = await local_task
        return local_result, fetch_result, provider_result

    local_result, fetch_result, provider_result = asyncio.run(run())

    assert local_result.value == "local"
    assert fetch_result.value == "fetch"
    assert provider_result.value == "provider"


def test_background_local_cap_leaves_total_capacity_for_direct_work():
    async def run():
        scheduler = ocr_scheduler.OCRScheduler(
            ocr_scheduler.OCRSchedulerConfig(
                local_limit=2,
                background_local_limit=1,
                context_queue_timeout_seconds=1,
            )
        )
        first_background_started = asyncio.Event()
        second_background_started = asyncio.Event()
        direct_started = asyncio.Event()
        release_background = asyncio.Event()

        async def first_background():
            first_background_started.set()
            await release_background.wait()
            return "background-1"

        async def second_background():
            second_background_started.set()
            return "background-2"

        async def direct():
            direct_started.set()
            return "direct"

        first = asyncio.create_task(
            scheduler.run_local("context", None, first_background)
        )
        await asyncio.wait_for(first_background_started.wait(), timeout=1)
        second = asyncio.create_task(
            scheduler.run_local("context", None, second_background)
        )
        direct_result = await asyncio.wait_for(
            scheduler.run_local("direct", None, direct),
            timeout=0.5,
        )

        assert direct_started.is_set()
        assert not second_background_started.is_set()
        release_background.set()
        first_result, second_result = await asyncio.gather(first, second)
        return direct_result, first_result, second_result

    direct_result, first, second = asyncio.run(run())

    assert direct_result.value == "direct"
    assert first.value == "background-1"
    assert second.value == "background-2"


def test_fetch_capacity_is_independent_from_blocked_provider_capacity():
    async def run():
        scheduler = ocr_scheduler.OCRScheduler(
            ocr_scheduler.OCRSchedulerConfig(fetch_limit=1, provider_limit=1, direct_reserved_provider_slots=0)
        )
        provider_started = asyncio.Event()
        release_provider = asyncio.Event()
        fetch_started = asyncio.Event()

        async def provider():
            provider_started.set()
            await release_provider.wait()
            return "provider"

        async def fetch():
            fetch_started.set()
            return "fetch"

        blocked = asyncio.create_task(scheduler.run_provider("direct", None, provider))
        await asyncio.wait_for(provider_started.wait(), timeout=1)
        fetched = await asyncio.wait_for(scheduler.run_fetch("direct", None, fetch), timeout=0.5)
        assert fetch_started.is_set()
        release_provider.set()
        await blocked
        return fetched

    result = asyncio.run(run())

    assert result.status == "admitted"
    assert result.value == "fetch"


def test_background_queue_deadline_drops_before_provider_dispatch():
    async def run():
        scheduler = ocr_scheduler.OCRScheduler(
            ocr_scheduler.OCRSchedulerConfig(
                fetch_limit=1,
                provider_limit=1,
                direct_reserved_provider_slots=0,
                context_queue_timeout_seconds=0.05,
            )
        )
        provider_started = asyncio.Event()
        release_provider = asyncio.Event()
        background_calls = []

        async def direct():
            provider_started.set()
            await release_provider.wait()
            return "direct"

        async def background():
            background_calls.append(True)
            return "background"

        direct_task = asyncio.create_task(scheduler.run_provider("direct", None, direct))
        await asyncio.wait_for(provider_started.wait(), timeout=1)
        background_result = await scheduler.run_provider("context", time.monotonic(), background)
        release_provider.set()
        await direct_task
        return background_result, background_calls

    result, calls = asyncio.run(run())

    assert result.status == "stale"
    assert result.value is None
    assert calls == []


def test_context_result_ttl_uses_monotonic_age_and_fails_closed():
    current = [100.0]
    scheduler = ocr_scheduler.OCRScheduler(
        ocr_scheduler.OCRSchedulerConfig(context_result_ttl_seconds=5),
        clock=lambda: current[0],
    )

    assert scheduler.context_result_expired(96.0) is False
    current[0] = 102.0
    assert scheduler.context_result_expired(96.0) is True
    assert scheduler.context_result_expired(float("nan")) is True
    current[0] = 90.0
    assert scheduler.context_result_expired(96.0) is True


def test_scheduler_observer_is_content_free_and_failure_is_non_blocking():
    observations = []

    def observer(stat, fields):
        observations.append((stat, fields))
        raise RuntimeError("observer failure")

    async def run():
        scheduler = ocr_scheduler.OCRScheduler(
            ocr_scheduler.OCRSchedulerConfig(),
            observer=observer,
        )
        return await scheduler.run_fetch("direct", None, lambda: asyncio.sleep(0, result="ok"))

    result = asyncio.run(run())

    assert result.value == "ok"
    assert len(observations) == 1
    stat, fields = observations[0]
    assert stat == "ocr_scheduler_wait"
    assert {key: fields[key] for key in ("stage", "route", "status")} == {
        "stage": "fetch",
        "route": "direct",
        "status": "admitted",
    }
    assert fields["queue_wait_ms"] >= 0


def test_slow_active_work_does_not_spend_next_stage_queue_budget():
    async def run():
        now = [100.0]
        scheduler = ocr_scheduler.OCRScheduler(
            ocr_scheduler.OCRSchedulerConfig(), clock=lambda: now[0],
        )
        async def work():
            now[0] += 6
            return 'ok'
        for stage in (scheduler.run_fetch, scheduler.run_preprocess,
                      scheduler.run_local, scheduler.run_provider):
            result = await stage('background', 100.0, work)
            assert result.status == 'admitted' and result.value == 'ok'
        assert not scheduler.context_result_expired(100.0)
    asyncio.run(run())


def test_old_initial_fetch_drops_and_result_ttl_keeps_original_age():
    async def run():
        scheduler = ocr_scheduler.OCRScheduler(
            ocr_scheduler.OCRSchedulerConfig(), clock=lambda: 100.0,
        )
        async def forbidden():
            raise AssertionError('stale operation dispatched')
        assert (await scheduler.run_fetch('background', 94.0, forbidden)).status == 'stale'
        assert scheduler.context_result_expired(54.0)
    asyncio.run(run())


def test_stage_queue_timeout_releases_reserved_slots():
    async def run():
        scheduler = ocr_scheduler.OCRScheduler(ocr_scheduler.OCRSchedulerConfig(
            provider_limit=2, context_queue_timeout_seconds=.02,
        ))
        # All total slots occupied, background reservation itself is available.
        await scheduler._provider_slots.acquire()
        await scheduler._provider_slots.acquire()
        async def work():
            return 'ok'
        blocked = await scheduler.run_provider('background', time.monotonic() - 6, work)
        assert blocked.status == 'stale' and blocked.queue_wait_ms >= 10
        scheduler._provider_slots.release()
        scheduler._provider_slots.release()
        result = await scheduler.run_provider('background', time.monotonic() - 6, work)
        assert result.value == 'ok'
    asyncio.run(run())


def test_cancelling_downstream_wait_releases_reserved_slots():
    async def run():
        scheduler = ocr_scheduler.OCRScheduler(ocr_scheduler.OCRSchedulerConfig())
        await scheduler._provider_slots.acquire()
        await scheduler._provider_slots.acquire()
        async def work():
            return 'ok'
        task = asyncio.create_task(scheduler.run_provider('background', time.monotonic(), work))
        await asyncio.sleep(.01)
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass
        else:
            raise AssertionError('cancellation swallowed')
        scheduler._provider_slots.release()
        scheduler._provider_slots.release()
        assert (await scheduler.run_provider('background', time.monotonic(), work)).value == 'ok'
    asyncio.run(run())
