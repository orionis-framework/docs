"""Use a fenced database reservation for queue examples running in the disposable app."""

from uuid import uuid4


async def queue_value(p, name, app):
    """Return (handled, value) for the argument requested by the services runner."""
    from orionis.queues.context import JobContext
    from orionis.queues.contracts.manager import IQueueManager
    from orionis.queues.contracts.serializer import IJobSerializer

    if p.name == "connection" and name in {"str", "str | None"}:
        return True, "database"
    if p.name in {"error", "exception"} and name in {"BaseException", "Exception"}:
        return True, ValueError("Error de trabajo de la prueba local")
    if name == "IJobSerializer":
        from app.jobs.write_report_job import WriteReportJob

        serializer = await app.make(IJobSerializer)
        serializer.register(WriteReportJob)
        return True, serializer
    wants_failure = p.name in {"failure_id", "failed_id"}
    if not wants_failure and name not in {"ReservedJob", "JobContext", "IFailedJobRepository"}:
        return False, None

    manager = await app.make(IQueueManager)
    await manager.migrate()
    if name == "IFailedJobRepository":
        return True, await manager.failed()

    from app.jobs.process_record_job import ProcessRecordJob

    channel = "audit-" + uuid4().hex
    job_id = await manager.dispatch(ProcessRecordJob(42)).onConnection("database").onQueue(channel)
    driver = await manager.connection("database")
    reserved = await driver.reserve((channel,), retry_after=90)
    assert reserved is not None and reserved.id == job_id
    assert reserved.queue == channel and reserved.attempts == 1 and reserved.token
    if name == "ReservedJob":
        return True, reserved
    if name == "JobContext":
        # Use the worker's actual terminal-failure callback, as the tag does in
        # tests/queues/test_failure_observation.py::testExplicitFailureIsDeliveredWithoutRaiseErrors.
        worker = await manager.worker("database", queues=(channel,))
        return True, JobContext(driver, reserved, "database", worker._fail)

    repository = await manager.failed()
    recorded = await repository.record(reserved, "database", ValueError("Fallo de la reserva local"))
    assert await driver.delete(reserved)
    stored = await repository.find(recorded.id)
    assert stored is not None and stored.job_id == job_id and stored.connection == "database"
    return True, stored.id

