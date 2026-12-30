---
title: "Tasks after the response"
description: "Attach short in-process callbacks to HTTP responses in an existing Orionis application; use persistent queues for durable work."
editUrl: true
lastUpdated: false
---

`BackgroundTask` defers a callable in the serving process. The HTTP adapter awaits it after its successful response-send step. This does not confirm that the client received the response. Work can be lost on process exit, cancellation or a send failure. Use [queues with a persistent backend](/en/queues) when you need persistence and retries.

## Return a response with a short follow-up action

Use your **existing application**, with Python 3.14 or later and its installed Orionis release. Follow the [application and CLI prerequisites](/en/queues#queues-demo); this example needs no queue connection, worker or new configuration.

Save this complete controller as `app/http/controllers/background_ack_demo_controller.py`:

```python
"""Accept a synthetic receipt and log its deferred follow-up."""

from orionis.background import BackgroundTask
from orionis.http import JSONResponse
from orionis.http.base import BaseController
from orionis.support.facades import Log


def record_background_ack(*, receipt_id: int) -> None:
    """Record the synthetic receipt in the application log.

    Parameters
    ----------
    receipt_id : int
        Identifier accepted by the demonstration endpoint.

    Returns
    -------
    None
        Write the follow-up log entry.
    """
    Log.info(f"background-ack-demo receipt={receipt_id}")


class BackgroundAckDemoController(BaseController):
    """Accept the fixed receipt through the existing HTTP application."""

    async def store(self) -> JSONResponse:
        """Attach a short follow-up to the accepted response.

        Returns
        -------
        JSONResponse
            Return status 202 with a pending background callback.
        """
        return JSONResponse(
            {"receipt_id": 42, "accepted": True},
            status_code=202,
            background=BackgroundTask(record_background_ack, receipt_id=42),
        )
```

Add this registration to the API route file **already loaded by your bootstrap**, normally `routes/api.py`, preserving its existing routes:

```python
from app.http.controllers.background_ack_demo_controller import BackgroundAckDemoController
from orionis.support.facades import Route


Route.post("/api/docs/background-ack", [BackgroundAckDemoController, "store"])
```

Use the application server already running and the route file it loads. If your deployment caches route metadata, follow its normal refresh procedure after adding this action. The optional requests below illustrate a localhost origin; use the origin and authentication of your current application.

In another terminal:

```shell
curl -i -X POST http://127.0.0.1:8000/api/docs/background-ack
```

Expect status `202`, JSON `{"receipt_id":42,"accepted":true}`, and a `background-ack-demo receipt=42` entry in the application's configured log output. Callback construction does not log the entry; the adapter invokes it. The task receives the callable and its explicit keyword argument, without container injection into the callback.

The adapter keeps handling the request while it awaits the callback. A failure cannot revise a status already sent. The [complete execution guide](/en/queues/background-tasks/response-tasks) adds observable local markers, injected services, ordered collections, a native command and failure checks.

## Learning path

1. [Running actions after responding](/en/queues/background-tasks/response-tasks): existing-application setup, complete HTTP and CLI examples, transport timing, cancellation and public API.

`BackgroundTask` has no configuration keys, service provider, broker, persistence or retry policy of its own. Manual execution belongs inside an initialized application entry point, such as an async `BaseCommand.handle()` with the normal logger available.

Related: [http](/en/http) · [queues](/en/queues) · [logging](/en/logging)

A queue job with no injected dependencies can be tested separately from a response task.

```python
from orionis.queues import BaseJob


async def test_handler(job: BaseJob):
    await job.handle()
```
