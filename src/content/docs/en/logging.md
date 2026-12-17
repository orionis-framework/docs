---
title: "Application logs"
description: "Record events through Log or ILogger, select a channel, and understand how Orionis writes and retains its files."
editUrl: true
lastUpdated: false
---

Work inside your **existing Orionis application**, using its current environment, providers and bootstrap. Run commands from that application's root; add the named example files only when those names are unused. No second application or manual event loop is needed.

Logs let you follow the behavior of a request, command, or job through events with different severity levels. Orionis includes the `Logger` service, the `ILogger` contract, and the `Log` facade: all three access paths belong to the same component.

The service writes UTF-8 text files and uses one active channel per process. Configuration provides six channels: `stack`, `hourly`, `daily`, `weekly`, `monthly`, and `chunked`. **`stack` is a single file**, rather than a channel aggregation. The component requires no additional driver installation.

## Start recording

Use the logger already configured by your application. No environment change is needed to call it. The following values are only an optional daily-channel recipe:

```dotenv
LOG_CHANNEL=daily
LOG_LEVEL=INFO
LOG_RETENTION=int:7
```

The `config/logging.py` file reads these variables during configuration. Read environment values while constructing configuration; in controllers consume the service that the application has already prepared. [Channels and configuration](/en/logging/configuration) explains every variable, its defaults, and file locations.

After application startup, use the facade from a controller:

```python title="app/http/controllers/report_status_controller.py"
"""Exercise logging through the existing application runtime."""

from orionis.http import JSONResponse
from orionis.support.facades import Log


class ReportStatusController:
    """Report the demonstration status and record its access."""

    async def index(self) -> JSONResponse:
        """
        Record the status lookup and return its result.

        Returns
        -------
        JSONResponse
            Complete the operation and return its documented result.
        """
        Log.info("event=report-status-read")
        return JSONResponse({"status": "ready"})
```

In your API route file:

```python title="routes/api.py"
"""Exercise logging through the existing application runtime."""

from app.http.controllers.report_status_controller import ReportStatusController
from orionis.support.facades import Route


Route.get("/reports/status", [ReportStatusController, "index"])
```

Append the registration to the API route file already registered by your application, preserving its other routes and access controls.

Save the controller as `app/http/controllers/report_status_controller.py`. If the current configuration selects the daily channel and admits INFO, an example record looks like:

```text
2026-10-23 10:30:00 [INFO]: event=report-status-read
```

For that optional daily recipe, the file follows `storage/logs/daily_YYYY-MM-DD.log`, relative to the project root. With another channel, level threshold or custom path, retain those settings and use its actual destination. The provider pins the facade during its asynchronous boot; after that startup completes, `Log.info()` is a **synchronous** call, including inside an `async` method. Do not add `await`. For integrations accessing it before that boot, see [facade dispatch](/en/logging/writing-logs#logger-facade).

## From the component to the file

```mermaid
flowchart TD
    accTitle: Application log record flow
    A[config/logging.py: channel, level, and file] --> B[Provider: ILogger singleton and Log facade]
    B --> C[Controller, command, job, or service]
    C --> D[Log or ILogger: synchronous method]
    D --> E[Lazy logger and handler initialization]
    E --> F{Does the level meet the effective threshold?}
    F -->|Yes| G[Format the UTF-8 record]
    F -->|No| H[Filter the record]
    G --> Q{Queued delivery enabled?}
    Q -->|Yes| L[Bounded queue and listener thread]
    Q -->|No| I[Handler: check rotation and retention]
    L --> I
    I --> J[Write the line]
```

Rotating handlers check rotation before writing the line; there is no independent process rotating files at a fixed time. The process's standard logger is named `__orionis__` and does not propagate records to Python's root logger.

## Choose a guide

| Need | Guide |
| --- | --- |
| Select a channel, level, and directory | [Channels and configuration](/en/logging/configuration). |
| Use every method, inject ILogger, or record an exception | [Writing logs](/en/logging/writing-logs). |
| Understand suffixes, retention, compression, shutdown, and multiple workers | [Rotation and lifecycle](/en/logging/rotation-and-lifecycle). |

Retention limits **file counts**, including settings named `retention_days` or `retention_hours`; it does not delete a file at an exact age. The `chunked` channel accumulates records until `mb_size` is reached, then rotates before the next record. Review [policy behavior](/en/logging/rotation-and-lifecycle) before choosing one.

Exception handling and presentation are documented in [Exceptions](/en/exceptions). That section explains when the handler reports an error; these guides explain how that record is written and retained.

## Run the existing example

Save the controller and append the route block to the API file already registered by bootstrap, normally `routes/api.py`. Use the running server and its actual base URL to request `/reports/status`. Only if you need to start the development server, use `uv run orionis serve`. The API context does not automatically add `/api`: use `/api/reports/status` only if your application declares that prefix. Preserve its access controls and other routes; do not replace the file or recreate the application.
