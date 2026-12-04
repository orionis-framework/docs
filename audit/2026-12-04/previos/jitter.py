"""Verify task jitter, selector order and the trigger stored by the running scheduler in v1.10.3."""

import re
from types import SimpleNamespace
from unittest.mock import patch

from orionis.console.fluent import Task


def comprobar_selector(metodo, args, kwargs):
    """Compare the global fallback to local samples on fresh instances of this selector."""
    exact = metodo in {
        "onceAt",
        "everySeconds",
        "everyMinuteAt",
        "everyMinutesAt",
        "hourlyAt",
        "everyHoursAt",
    } or bool(re.fullmatch(r"every[A-Z][a-zA-Z]*(?:Seconds|MinutesAt|HoursAt)", metodo))

    def choose(task):
        assert getattr(task, metodo)(*args, **kwargs) is True

    inherited = Task("audit:jitter", args=[])
    choose(inherited)
    base = inherited.entity()
    entity = inherited.entity(random_delay=13)
    assert entity.random_delay == (0 if exact else 13)
    assert (getattr(entity.trigger, "jitter", 0) or 0) == entity.random_delay
    if not exact:
        assert entity.trigger is not base.trigger
    assert not getattr(base.trigger, "jitter", None)

    for local in (0, 7):
        for before in (False, True):
            task = Task("audit:jitter", args=[])
            with patch(
                "orionis.console.fluent.task.secrets.randbelow", return_value=local
            ) as sampler:
                try:
                    if before:
                        task.randomDelay(10)
                        choose(task)
                    else:
                        choose(task)
                        task.randomDelay(10)
                except ValueError as error:
                    assert exact and local == 7 and "Random delay" in str(error), error
                else:
                    assert not (exact and local == 7)
                    configured = task.entity(random_delay=13)
                    assert configured.random_delay == local
                    assert (getattr(configured.trigger, "jitter", 0) or 0) == local
                sampler.assert_called_once_with(11)
    if exact:
        return f"{metodo} anuló el jitter global 13. randomDelay(10) con muestra 0 pasó y con muestra 7 lanzó ValueError en ambos órdenes."
    return f"{metodo} aplicó el jitter global 13 al trigger de la entidad. Las muestras locales 0 y 7 prevalecieron antes y después del selector."


async def comprobar_jitter(app):
    """Start a private native in-memory scheduler and inspect the jobs that it owns."""
    from orionis.console.core.contracts.reactor import IReactor
    from orionis.console.tasks._backend import SchedulerBackend
    from orionis.console.tasks.schedule import Schedule
    from orionis.console.tasks.store import ScheduleStore
    from orionis.database.contracts.connection_manager import IConnectionManager
    from orionis.failure.contracts.catch import ICatch

    reactor = await app.make(IReactor)
    signatures = sorted({command["signature"] for command in await reactor.info()})[:4]
    assert len(signatures) == 4
    local_config = {**app.config("scheduler"), "store": "memory", "jitter": 13}

    def config(key):
        assert key == "scheduler"
        return local_config

    stores = ScheduleStore(
        SimpleNamespace(config=config), await app.make(IConnectionManager)
    )
    schedule = Schedule(reactor, await app.make(ICatch), stores)
    for index, signature in enumerate(signatures):
        # Keep jobs dormant so the native backend never dispatches an application command.
        task = schedule.command(signature).startDate(2099, 1, 1)
        if index == 1:
            task.randomDelay(0)
        elif index == 2:
            with patch("orionis.console.fluent.task.secrets.randbelow", return_value=7):
                task.randomDelay(10)
        if index == 3:
            task.hourlyAt(17)
        else:
            task.dailyAt(2, 30)
    expected = dict(zip(signatures, (13, 0, 7, 0), strict=True))
    assert {
        row["signature"]: row["random_delay"] for row in await schedule.info()
    } == expected
    native = []
    original = SchedulerBackend.start

    def start(backend, *args, **kwargs):
        native.append(backend)
        return original(backend, *args, **kwargs)

    with patch.object(SchedulerBackend, "start", start):
        await schedule.boot()
    try:
        assert len(native) == 1
        jobs = {job.id: job for job in native[0].get_jobs("memory")}
        assert {
            name: (job.trigger.jitter or 0) for name, job in jobs.items()
        } == expected
        assert all(job.next_run_time.year >= 2099 for job in jobs.values())
    finally:
        schedule.shutdown(wait=0)
        await schedule.wait()
    return "Schedule.info y los cuatro jobs de APScheduler en memoria coincidieron: global 13, desactivación local 0, muestra local 7 y horario exacto 0."
