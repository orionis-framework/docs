---
title: "Facades, dates, and runtime utilities"
description: "Resolve application facades and combine dates, diagnostics and patterns through executable examples."
editUrl: true
lastUpdated: false
---

Work from your **existing Orionis application** root, using its current environment and bootstrap. Add the named files only when those names are unused. Use these modules from a controller or service in the running application. The HTTP or CLI dispatcher owns the lifecycle; diagnostic commands and native tests below are optional verification.

The detailed [Workers](/en/utilities/helpers/workers) and [PerformanceCounter](/en/utilities/helpers/performance-counter) references cover signatures, contexts and injection. Other services retain their module guides.

## Core concepts

### Facades

A facade is a class-level proxy to an object resolved by the Orionis service container. Imports are lazy, so importing `orionis.support.facades` does not eagerly load every subsystem. Runtime implementations are intentionally small, while adjacent `.pyi` files expose the proxied API to type checkers and editors.

Most facades are process-wide. `Session` follows the current request or execution scope. The `Inertia` facade resolves the same `IInertia` service as dependency injection during an active page request. Keep resolved services within their scope.

### Utility values

`Collection` provides fluent transformations around a list. Most query operations return a new collection; explicitly mutating methods such as `push`, `put`, `forget`, `merge`, and `transform` update the current object. `DotDict` enables recursive attribute access, `StdClass` stores validated dynamic attributes, `Stringable` is an immutable `str` subclass with fluent text operations, and `MISSING` distinguishes an omitted value from `None`.

```python
from orionis.support.types import Collection

jobs = Collection(["daily", "weekly", "monthly"])
print(jobs.forPage(1, 2).all())
for batch in jobs.chunk(2):
    print(batch)
```

### Entities and structures

`BaseEntity` is meant to be combined with `@dataclass`. It serializes nested dataclasses and enum fields through `toDict()` and describes field types, defaults, and metadata through `getFields()`. `FreezeThaw` converts dictionaries to read-only mapping proxies and sequences to tuples, with the cycle and shared-reference limits described in its reference.

```python
from dataclasses import dataclass
from orionis.support.entities import BaseEntity
from orionis.support.structures.freezer import FreezeThaw
from orionis.support.types import DotDict


@dataclass(kw_only=True)
class ExportOptions(BaseEntity):
    limit: int = 20


options = ExportOptions()
print(options.getFields())
locked = FreezeThaw.freeze(options.toDict())
draft = DotDict(FreezeThaw.thaw(locked)).copy()
draft.limit = 50
print(draft.export(), locked["limit"])
```

### Cross-cutting helpers

`Singleton` implements one instance per concrete class with a lock-protected initialization path. `Final` prevents subclassing. `PerformanceCounter` measures synchronous or asynchronous intervals. `Workers` chooses a process count from cached logical CPU and total-memory limits. `Parser.exception()` creates a cached structured representation of an exception. `Inspire` returns a cryptographically selected quote.

## Public API

### Facades

Import facades from `orionis.support.facades`:

| Facade | Service area |
| --- | --- |
| `Application` | Application container and lifecycle. |
| `Auth` | Authentication manager. |
| `Cache` | Cache stores and operations. |
| `Catch` | Exception-reporting service. |
| `Crypt` | Encryption and decryption. |
| `DateTime` | Standalone date, time-zone, duration, and interval helpers. |
| `DB` | Database query builder. |
| [`Debug`](/en/utilities/helpers/debug) | Value inspection through `dump()` and `dd()`. |
| `Hash` | Password and value hashing. |
| `Http` | Outbound HTTP client, not the incoming request. |
| [`Inertia`](/en/inertia) | Render pages and navigate within the current Inertia visit. |
| `Lang` | Translation. |
| `Log` | Text event logging with severity filtering. |
| `Mail` | Mail construction and delivery. |
| `Mcp` | MCP server registration and notifications. |
| `Queue` | Queue dispatch, connections, workers, and failed jobs. |
| `Reactor` | Console command execution. |
| `Realtime` | Realtime hub clients and connections. |
| `Route` | HTTP, WebSocket, MCP, and view routing. |
| `Schedule` | Scheduled commands and callbacks. |
| `Schema` | Database schema operations. |
| `Session` | Scope-local session state. |
| `Storage` | Configured filesystem disks. |
| `Test` | Framework testing engine. |
| `View` | View factory and rendering. |

Except for `DateTime`, these classes obtain their target from the container. Consult the owning module documentation for the complete proxied contract.

Only inspect synthetic data locally. The stop branch intentionally interrupts execution.

```python
from orionis.support.facades import Debug


def inspect_draft(draft, *, stop=False):
    if stop:
        Debug.dd(draft, show_types=True)
    else:
        Debug.dump(draft, show_types=True)
```

### Types and helpers

`ternary(condition, if_true, if_false)` from `orionis.support.helpers` returns the selected object unchanged. Python evaluates both arguments before the call. Use `build_preview() if preview else load_report()` when only the chosen operation should run.

```python
from orionis.support.helpers import ternary

draft = {"status": "draft"}
published = {"status": "published"}
assert ternary(True, draft, published) is draft
```

- `Collection(items=None)`: fluent selection, mapping, grouping, aggregation, pagination, serialization, and list-like protocols.
- `DotDict(mapping)`: key and attribute access; `export()` recursively restores dictionaries and `copy()` deeply copies mutable contents.
- `StdClass(**kwargs)`: dynamic attributes with reserved method and dunder names rejected; supports `fromDict`, `toDict`, `update`, and `remove`.
- `Stringable(value)`: immutable fluent text wrapper with casing, matching, replacement, encoding, hashing, parsing, truncation, and validation helpers.
- `MISSING`: falsey sentinel whose representation is `<MISSING>`.
- `BaseEntity`: `toDict()` and `getFields()` for dataclass entities.
- `FreezeThaw.freeze()` / `thaw()`: recursive immutable/mutable conversions.
- `PerformanceCounter`: `start`/`stop`, `astart`/`astop`, context-manager APIs, and duration conversions.
- `Workers.setRamPerWorker()` / `calculate()`: process capacity calculation.
- `Parser.exception(error)`: produces an `ExceptionParser`; call `toDict()` for `error_type`, `error_message`, `error_code`, and `stack_trace`.
- `Inspire.random()`: returns a `{"quote": ..., "author": ...}` mapping.
- `Final` and `Singleton`: metaclasses for final and singleton classes.

## Examples

### Measure an operation

Use [PerformanceCounter](/en/utilities/helpers/performance-counter) sync or async contexts inside the current command or service. They measure elapsed time; they do not create an executor or own the measured work. That guide includes a complete command and tests.

### Work with dates without bootstrapping the container

`DateTime` needs no service resolution, but this guide uses it from the existing application and preserves its configured clock. The complete service in the final section calculates instants and calendar boundaries using explicit zones without changing `app.timezone`.

### Call a container-backed facade

Resolve the target with `await SomeFacade.resolve()` before using synchronous selectors whose deferred provider might not have started yet. The complete example resolves `Application` and `Log` without calling `pin()` to replace shared services. A session additionally needs its binding in an active scope; starting another application does not supply one.

Reserve this for a process-wide service in an asynchronous provider hook.

```python
async def pin_shared_facade(facade):
    await facade.pin()
    return await facade.resolve()
```

## Date and time API

Before application creation, `DateTime` uses UTC by default. During `create()`, Orionis applies the configured timezone and locale before registering eager providers. Read them with `getTimezone()` and `getLocale()`. Calendar boundaries such as `startOfMonth(dt, tz)` first convert the supplied instant into the selected zone. `parse()` and `fromDatetime()` interpret a naive input as wall time in that zone and convert an offset-aware input to it. `local()` uses the configured application zone and `naive()` produces a value without a zone.

`formatLocal()` converts the instant before formatting and applies the configured locale. `isToday()` compares local calendar dates. `diffInDays()` and `diffInHours()` return absolute truncated elapsed-time differences, so a calendar day crossing a daylight-saving transition need not be 24 hours. `fromFormat()` and `formatLocal()` use Pendulum tokens; `Stringable.toDate()` uses Python strptime tokens. Invalid dates, units, locales and zones propagate their validation errors.


| Signature | Result |
| --- | --- |
| `getTimezone() -> str` | Return the configured timezone. |
| `getLocale() -> str` | Return the configured locale. |
| `getZoneInfo() -> ZoneInfo` | Return the ZoneInfo object for the configured timezone. |
| `now(tz: str \| None=None) -> pendulum.DateTime` | Get the current date and time. |
| `today(tz: str \| None=None) -> pendulum.DateTime` | Return the current date at midnight in the selected timezone. |
| `tomorrow(tz: str \| None=None) -> pendulum.DateTime` | Return tomorrow's date in the specified or default timezone. |
| `yesterday(tz: str \| None=None) -> pendulum.DateTime` | Return the date for yesterday in the specified or default timezone. |
| `parse(date_string: str, tz: str \| None=None, *, strict: bool=True) -> pendulum.DateTime` | Parse a date string and convert it to the configured timezone. |
| `fromFormat(date_string: str, fmt: str, tz: str \| None=None, locale: str \| None=None) -> pendulum.DateTime` | Parse a date string using explicit format tokens. |
| `local(year: int, month: int=1, day: int=1, hour: int=0, minute: int=0, second: int=0, microsecond: int=0) -> pendulum.DateTime` | Create a datetime in the configured application timezone. |
| `naive(year: int, month: int=1, day: int=1, hour: int=0, minute: int=0, second: int=0, microsecond: int=0) -> pendulum.DateTime` | Create a timezone-naive datetime object. |
| `fromTimestamp(timestamp: float, tz: str \| None=None) -> pendulum.DateTime` | Convert a Unix timestamp to a datetime in the configured timezone. |
| `fromDatetime(dt: stdlib_datetime \| pendulum.DateTime, tz: str \| None=None) -> pendulum.DateTime` | Convert a standard datetime object to the configured timezone. |
| `datetime(year: int, month: int=1, day: int=1, hour: int=0, minute: int=0, second: int=0, microsecond: int=0, tz: str \| None=None) -> pendulum.DateTime` | Create a datetime object in the configured timezone. |
| `duration(*, days: float=0, seconds: float=0, microseconds: float=0, milliseconds: float=0, minutes: float=0, hours: float=0, weeks: float=0, years: float=0, months: float=0) -> pendulum.Duration` | Create a Duration instance representing a span of time. |
| `interval(start: pendulum.DateTime, end: pendulum.DateTime, *, absolute: bool=False) -> pendulum.Interval` | Create an Interval instance between two datetimes. |
| `startOf(unit: str, dt: pendulum.DateTime \| None=None, tz: str \| None=None) -> pendulum.DateTime` | Return the start of the given unit of time (e.g. 'hour', 'decade'). |
| `endOf(unit: str, dt: pendulum.DateTime \| None=None, tz: str \| None=None) -> pendulum.DateTime` | Return the end of the given unit of time (e.g. 'hour', 'decade'). |
| `startOfDay(dt: pendulum.DateTime \| None=None, tz: str \| None=None) -> pendulum.DateTime` | Return the start of the day (00:00:00). |
| `endOfDay(dt: pendulum.DateTime \| None=None, tz: str \| None=None) -> pendulum.DateTime` | Return the end of the day (23:59:59). |
| `convertToLocal(dt: str \| stdlib_datetime \| pendulum.DateTime) -> pendulum.DateTime` | Convert a date to the configured local timezone. |
| `formatLocal(dt: str \| stdlib_datetime \| pendulum.DateTime \| None=None, format_string: str='YYYY-MM-DD HH:mm:ss') -> str` | Format a date in the configured timezone and locale. |
| `startOfWeek(dt: pendulum.DateTime \| None=None, tz: str \| None=None) -> pendulum.DateTime` | Return the start of the week (Monday 00:00:00). |
| `endOfWeek(dt: pendulum.DateTime \| None=None, tz: str \| None=None) -> pendulum.DateTime` | Return the end of the week (Sunday 23:59:59). |
| `startOfMonth(dt: pendulum.DateTime \| None=None, tz: str \| None=None) -> pendulum.DateTime` | Return the start of the month (first day at 00:00:00). |
| `endOfMonth(dt: pendulum.DateTime \| None=None, tz: str \| None=None) -> pendulum.DateTime` | Return the end of the month (last day at 23:59:59). |
| `startOfYear(dt: pendulum.DateTime \| None=None, tz: str \| None=None) -> pendulum.DateTime` | Return the start of the year (January 1st at 00:00:00). |
| `endOfYear(dt: pendulum.DateTime \| None=None, tz: str \| None=None) -> pendulum.DateTime` | Return the end of the year (December 31st at 23:59:59). |
| `addDays(dt: pendulum.DateTime, days: int) -> pendulum.DateTime` | Add days to a given date. |
| `addHours(dt: pendulum.DateTime, hours: int) -> pendulum.DateTime` | Add hours to a given datetime. |
| `addMinutes(dt: pendulum.DateTime, minutes: int) -> pendulum.DateTime` | Add minutes to a given datetime. |
| `diffInDays(dt1: pendulum.DateTime, dt2: pendulum.DateTime) -> int` | Calculate the difference in days between two dates. |
| `diffInHours(dt1: pendulum.DateTime, dt2: pendulum.DateTime) -> int` | Compute the difference in hours between two dates. |
| `isWeekend(dt: pendulum.DateTime \| None=None) -> bool` | Determine if the given date falls on a weekend. |
| `isToday(dt: pendulum.DateTime) -> bool` | Check whether the date is today in the configured timezone. |
| `isFuture(dt: pendulum.DateTime) -> bool` | Determine if the given date is in the future. |
| `isPast(dt: pendulum.DateTime) -> bool` | Determine if the given date is in the past. |
| `isLeapYear(dt: pendulum.DateTime \| None=None) -> bool` | Determine if the year of the given date is a leap year. |
| `isBirthday(dt: pendulum.DateTime, other: pendulum.DateTime \| None=None) -> bool` | Determine if the given date shares month and day with another date. |
| `closest(dt: pendulum.DateTime, *others: pendulum.DateTime) -> pendulum.DateTime` | Return the datetime closest to the given one among the candidates. |
| `farthest(dt: pendulum.DateTime, *others: pendulum.DateTime) -> pendulum.DateTime` | Return the datetime farthest from the given one among the candidates. |
| `add(dt: pendulum.DateTime, *, years: int=0, months: int=0, weeks: int=0, days: int=0, hours: int=0, minutes: int=0, seconds: float=0, microseconds: int=0) -> pendulum.DateTime` | Add a combination of time units to a given date. |
| `subtract(dt: pendulum.DateTime, *, years: int=0, months: int=0, weeks: int=0, days: int=0, hours: int=0, minutes: int=0, seconds: float=0, microseconds: int=0) -> pendulum.DateTime` | Subtract a combination of time units from a given date. |
| `diff(dt1: pendulum.DateTime, dt2: pendulum.DateTime \| None=None, *, absolute: bool=True) -> pendulum.Interval` | Return the full Interval between two dates. |
| `diffForHumans(dt: pendulum.DateTime, other: pendulum.DateTime \| None=None, *, absolute: bool=False, locale: str \| None=None) -> str` | Return a human-readable difference between two dates. |
| `next(dt: pendulum.DateTime, day_of_week: int \| None=None, *, keep_time: bool=False) -> pendulum.DateTime` | Move to the next occurrence of the given day of the week. |
| `previous(dt: pendulum.DateTime, day_of_week: int \| None=None, *, keep_time: bool=False) -> pendulum.DateTime` | Move to the previous occurrence of the given day of the week. |
| `average(dt1: pendulum.DateTime, dt2: pendulum.DateTime \| None=None) -> pendulum.DateTime` | Return the middle datetime between two dates. |
| `firstOf(dt: pendulum.DateTime, unit: str, day_of_week: int \| None=None) -> pendulum.DateTime` | Return the first day of the given unit, optionally on a weekday. |
| `lastOf(dt: pendulum.DateTime, unit: str, day_of_week: int \| None=None) -> pendulum.DateTime` | Return the last day of the given unit, optionally on a weekday. |
| `nthOf(dt: pendulum.DateTime, unit: str, nth: int, day_of_week: int) -> pendulum.DateTime` | Return the n-th occurrence of a weekday within the given unit. |

If a report groups events by local calendar day, parse its source timestamps before computing the boundary. An offset-free timestamp belongs to the selected zone. A timestamp ending in `Z` identifies a UTC instant and can fall on the previous local date.


`DateTime.local()` and calendar operations use `app.timezone`. In `America/New_York`, the local time `2024-03-10 02:30` falls in the spring gap. When converting a Python `datetime` through `DateTime.fromDatetime()`, `fold=0` becomes `01:30-05:00` and `fold=1` becomes `03:30-04:00`. `DateTime.local()` has no `fold` argument. An input with an explicit offset retains its instant when converted.

Read the configured clock and normalize imports.

```python
from orionis.support.facades import DateTime
from orionis.support.types import Stringable

print(DateTime.getTimezone(), DateTime.getLocale(), DateTime.getZoneInfo())
print(DateTime.now(), DateTime.yesterday(), DateTime.today(), DateTime.tomorrow())
imported = Stringable("29/02/2024").toDate("%d/%m/%Y")
print(DateTime.fromDatetime(imported, tz="UTC"))
print(DateTime.fromFormat("2024-02-29", "YYYY-MM-DD", tz="UTC"))
print(DateTime.fromTimestamp(1_700_000_000, tz="UTC"))
print(DateTime.local(2024, 2, 29), DateTime.naive(2024, 2, 29))
instant = DateTime.parse("2024-02-29T14:30:00Z")
print(DateTime.convertToLocal(instant), DateTime.formatLocal(instant))
```

Choose boundaries for a report.

```python
from orionis.support.facades import DateTime

start = DateTime.datetime(2024, 2, 29, 9, tz="UTC")
finish = DateTime.addHours(start, 6)
print(DateTime.duration(hours=6), DateTime.interval(start, finish))
print(DateTime.startOf("hour", start), DateTime.endOf("hour", finish))
print(DateTime.startOfDay(start), DateTime.endOfDay(start))
print(DateTime.startOfWeek(start), DateTime.endOfWeek(start))
print(DateTime.startOfMonth(start), DateTime.endOfMonth(start))
print(DateTime.startOfYear(start), DateTime.endOfYear(start))
```

Compare a deadline with its reminder.

```python
from orionis.support.facades import DateTime

start = DateTime.today()
due = DateTime.addDays(start, 7)
notice = DateTime.subtract(due, hours=12)
print(DateTime.addMinutes(notice, 15), DateTime.add(start, weeks=1))
print(DateTime.diffInDays(start, due), DateTime.diffInHours(notice, due))
print(DateTime.diff(start, due), DateTime.diffForHumans(due, start))
print(DateTime.closest(start, notice, due), DateTime.farthest(start, notice, due))
print(DateTime.average(start, due))
print(DateTime.isToday(start), DateTime.isWeekend(due))
print(DateTime.isPast(notice), DateTime.isFuture(due))
```

Find the second Monday of the month.

```python
from orionis.support.facades import DateTime

start = DateTime.datetime(2024, 2, 1)
print(DateTime.isLeapYear(start), DateTime.isBirthday(start, DateTime.today()))
print(DateTime.next(start, 0), DateTime.previous(start, 0))
print(DateTime.firstOf(start, "month"), DateTime.lastOf(start, "month"))
print(DateTime.nthOf(start, "month", 2, 0))
```

## Console quotes

For a command that can accept different sources of quotations, annotate its dependency as `IInspire` from `orionis.support.inspirational.contracts`. An implementation supplies the synchronous `random() -> dict` method. Register your implementation in your application provider if you resolve it by that contract.

`Inspire(quotes=None)` uses the built-in catalog. A custom nonempty list is retained by reference and its entries must provide `quote` and `author`. `random()` returns a quote mapping; `printQuote(console)` prints it through the supplied `Console` and returns `None`. If the retained list later becomes empty, selection uses the fallback quote.

```python
from orionis.support.inspirational import Inspire


def show_quote(console):
    source = Inspire()
    source.printQuote(console)
```

## Configuration

A timezone passed as `tz` applies to that operation. To change the application timezone, use the [runtime configuration setter](/en/application/api#application-config).

`Workers` defaults to 0.5 GiB per worker. `setRamPerWorker()` changes a class-level process-wide budget. `Inspire` accepts a custom list of mappings with mandatory `quote` and `author` keys. The other helper types require no global configuration.

```python
from orionis.support.system import Workers


class ExportPool(Workers):
    pass


ExportPool.setRamPerWorker(1.0)
print(ExportPool.calculate())
```

## Integration with Orionis

Use facades at application boundaries—controllers, commands, jobs, listeners, and providers—where concise access to a configured service is useful. Prefer constructor injection inside reusable domain services when explicit dependencies and isolated tests matter.

The lazy facade package avoids importing all subsystems at startup. Service type stubs keep static completion aligned with the actual manager contracts. `BaseEntity`, `Collection`, and `Stringable` are also used throughout Orionis to provide consistent serialization and fluent value operations.

```python
def register_service(app, contract, implementation):
    app.singleton(contract, implementation)


def finish_bootstrap(app):
    return app.create()
```

## Errors and edge cases

- A service-backed facade fails when its binding is unavailable or no required scope is active.
- `DotDict.missing` returns `None`; use membership testing when `None` is a meaningful stored value.
- `StdClass` rejects dunder names and names that collide with its class API.
- `Collection.chunk()` and `forPage()` reject non-positive sizes; callback-based operations require callables.
- `FreezeThaw.freeze()` transforms dictionaries/lists/tuples, retaining existing mapping proxies unchanged. Sequence-only cycles raise `ValueError`; other objects retain identity.
- `PerformanceCounter` rejects reading before a completed measurement and rejects mixing synchronous and asynchronous start/stop methods.
- `Final` rejects inheritance at class creation time. `Singleton` ignores constructor arguments after the first instance exists.
- Invalid time zones and incompatible date inputs raise validation errors from `DateTime`/`pendulum`.
- `Workers.setRamPerWorker()` requires a finite positive value large enough to represent at least one byte.

## Performance and concurrency

Facade imports and root facade exports are lazy and cached. `BaseEntity` caches normalized field metadata per entity class. `ExceptionParser` parses once and returns its cached dictionary on subsequent calls. `DateTime` caches `ZoneInfo` instances until its timezone changes.

`Singleton` serializes first construction with a per-class lock. Its async access method uses the same synchronous constructor, so keep construction short. Recursive construction of the same singleton raises `RuntimeError`; failed construction can be retried. `FreezeThaw` traverses containers iteratively. `Workers` caches CPU count and total RAM at import.

`Collection` and the mutable helpers are not synchronized. Do not mutate one instance concurrently without application-level coordination.

## Compatibility

These utilities require Python 3.14 or newer. Public names use Orionis's camelCase method convention. The facade `.pyi` files provide completion and type checking for the methods available on the underlying services. Date formatting tokens passed to `DateTime.fromFormat()` follow Pendulum conventions, which differ from `datetime.strptime()` tokens.

## Module structure

| Path | Responsibility |
| --- | --- |
| `entities/` | Dataclass-oriented `BaseEntity` serialization and field metadata. |
| `facades/` | Lazy service proxies and their `.pyi` public contracts. |
| `formatter/` | Exception-to-dictionary formatting. |
| `helpers/` | The `ternary` conditional selection helper. |
| `inspirational/` | Quote provider and quote catalog. |
| `patterns/final/` | `Final` metaclass. |
| `patterns/singleton/` | Thread-safe `Singleton` metaclass. |
| `performance/` | Sync/async `PerformanceCounter`. |
| `structures/` | Recursive `FreezeThaw` conversions. |
| `system/` | CPU/RAM-aware worker calculation. |
| `types/` | `Collection`, `DotDict`, `StdClass`, `Stringable`, and `MISSING`. |

## Reference and next steps

[__init__.py](https://github.com/orionis-framework/framework/blob/1.x/orionis/support/facades/__init__.py) · [datetime.py](https://github.com/orionis-framework/framework/blob/1.x/orionis/support/facades/datetime.py) · [counter.py](https://github.com/orionis-framework/framework/blob/1.x/orionis/support/performance/counter.py) · [workers.py](https://github.com/orionis-framework/framework/blob/1.x/orionis/support/system/workers.py)

[Return to the module index](/en/utilities).

## Complete existing-application integration

Save this service and call its methods from an injected application component. The command and tests that follow are optional checks. It resolves `Application` and `Log` without changing shared services, uses explicit zones for calculations, preserves clock configuration and limits error diagnostics to the type. It writes no cache or business files.

```python title="app/services/utilities_runtime.py"
"""Inspect facade ownership, dates, diagnostics and process-local patterns."""

from orionis.foundation.contracts.application import IApplication
from orionis.support.facades import Application as ApplicationFacade
from orionis.support.facades import DateTime, Log
from orionis.support.formatter.serializer import Parser
from orionis.support.inspirational import Inspire
from orionis.support.patterns.final import Final
from orionis.support.patterns.singleton import Singleton


class ProcessCatalog(metaclass=Singleton):
    """Retain one small catalog object per concrete class and process."""

    def __init__(self, label: str = "initial") -> None:
        """
        Store the first constructor's label without opening external resources.

        Parameters
        ----------
        label : str, optional
            Label retained when this process first constructs the catalog.

        Returns
        -------
        None
            Retain the first label for subsequent access.
        """
        self.label = label


class FinalOptions(metaclass=Final):
    """Prevent subclassing while retaining ordinary mutable instance data."""

    label: str = "initial"


class RuntimeUtilities:
    """Inspect application-owned services and standalone utility values."""

    async def describe(self, app: IApplication) -> dict[str, object]:
        """
        Resolve current services and calculate explicit-zone date values.

        Parameters
        ----------
        app : IApplication
            Current application that owns facade targets and clock settings.

        Returns
        -------
        dict[str, object]
            Application identity checks, dates and controlled diagnostic values.
        """
        current = await ApplicationFacade.resolve()
        logger = await Log.resolve()
        instant = DateTime.parse("2026-10-06T12:30:00Z", tz="UTC")
        deadline = DateTime.add(instant, days=2, hours=3)
        local_start = DateTime.startOfDay(instant, tz="America/Bogota")
        first = ProcessCatalog()
        second = ProcessCatalog("ignored")
        options = FinalOptions()
        options.label = "updated"
        try:
            message = "Synthetic utilities failure"
            raise ValueError(message)
        except ValueError as error:
            parsed = Parser.exception(error).toDict()
        quote = Inspire([
            {"quote": "Keep examples executable.", "author": "Documentation team"},
        ]).random()
        return {
            "same_application": current is app,
            "logger_resolved": logger is await Log.resolve(),
            "timezone": DateTime.getTimezone(),
            "utc_instant": instant.to_iso8601_string(),
            "deadline": deadline.to_iso8601_string(),
            "elapsed_hours": DateTime.diffInHours(instant, deadline),
            "local_day_start": local_start.to_iso8601_string(),
            "same_catalog": first is second,
            "final_label": options.label,
            "error_type": parsed["error_type"],
            "quote": quote,
        }
```

```python title="app/console/commands/utilities_runtime_command.py"
"""Run utility integration through the current application's native CLI."""

import json
from orionis.console.base import BaseCommand
from orionis.foundation.contracts.application import IApplication
from app.services.utilities_runtime import RuntimeUtilities


class UtilitiesRuntimeCommand(BaseCommand):
    """Print application identity and standalone runtime utility results."""

    signature: str = "docs:utilities-runtime"
    description: str = "Inspect facades, dates and process-local utilities."
    timestamps: bool = False

    async def handle(self, app: IApplication, utilities: RuntimeUtilities) -> int:
        """
        Print diagnostics without changing the application's clock or lifetime.

        Parameters
        ----------
        app : IApplication
            Existing application supplied by console dispatch.
        utilities : RuntimeUtilities
            Concrete utility service resolved by the container.

        Returns
        -------
        int
            Zero after printing the selected values.
        """
        self.writeLine(json.dumps(await utilities.describe(app)))
        return 0
```

```shell
uv run orionis docs:utilities-runtime
```

It should report shared application and catalog identity, `elapsed_hours: 51`, `final_label: "updated"`, `error_type: "ValueError"` and Bogotá day start `2026-10-06T00:00:00-05:00`. The global `timezone` depends on your configuration.

`Final` prevents inheritance, not instance mutation. `Singleton` retains one instance per class and process and ignores subsequent constructor arguments; it is distinct from `app.singleton()` and unsuitable for request state. Its constructor remains synchronous even through its awaitable entry point; do not put blocking I/O there.

`Parser.exception(...).toDict()` returns the same cached dictionary and can contain exception text, paths and code. This example exposes only `error_type`; do not use the full result as a public error response. `Inspire` uses the supplied catalog without registering a service; to inject `IInspire`, register your implementation in the existing provider.

### Verify runtime integration

```python title="tests/utilities_docs/test_utilities_runtime.py"
# ruff: noqa: PT009, PT027
# Keep the framework's native TestCase assertions and exception checks.
"""Verify the runtime utility workflow through the existing application."""

from orionis.test import TestCase
from types import new_class
from orionis.foundation.contracts.application import IApplication
from app.services.utilities_runtime import FinalOptions, RuntimeUtilities


class TestUtilitiesRuntime(TestCase):
    """Verify the documented runtime integration."""

    async def testRuntimeUtilities(self, app: IApplication) -> None:
        """
        Resolve facades and verify date and process-local pattern results.

        Parameters
        ----------
        app : IApplication
            Existing application supplying services and clock configuration.

        Returns
        -------
        None
            Complete runtime utility assertions.
        """
        utilities = await app.make(RuntimeUtilities)
        result = await utilities.describe(app)
        self.assertTrue(result["same_application"])
        self.assertTrue(result["logger_resolved"])
        self.assertTrue(result["same_catalog"])
        self.assertEqual(result["elapsed_hours"], 51)
        self.assertEqual(result["final_label"], "updated")
        self.assertEqual(result["error_type"], "ValueError")
        self.assertEqual(result["local_day_start"], "2026-10-06T00:00:00-05:00")

    def testFinalInheritance(self) -> None:
        """
        Reject subclassing without treating final instances as immutable.

        Returns
        -------
        None
            Complete final-class and ordinary-mutation assertions.
        """
        with self.assertRaises(TypeError):
            new_class("DerivedOptions", (FinalOptions,))
        options = FinalOptions()
        options.label = "mutable"
        self.assertEqual(options.label, "mutable")
```

```shell
uv run orionis tests --start-dir tests/utilities_docs/test_utilities_runtime.py --no-panel --verbosity 1
```

Cases extend `orionis.test.TestCase`; run the command from the same root. Selected methods receive injection; setup and cleanup hooks do not. If your application registers a command of its own named `tests`, use `uv run orionis test` with the same arguments.
