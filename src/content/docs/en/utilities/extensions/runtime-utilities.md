---
title: "Facades, dates, and runtime utilities"
description: "A facade is a class-level proxy to an object resolved by the Orionis service container. Imports are lazy, so importing orionis.support.facades does not eagerly load every…"
editUrl: true
lastUpdated: false
---

The detailed [Workers](/en/utilities/helpers/workers) and [PerformanceCounter](/en/utilities/helpers/performance-counter) references cover signatures, contexts and injection. Other services retain their module guides.

## Core concepts

### Facades

A facade is a class-level proxy to an object resolved by the Orionis service container. Imports are lazy, so importing `orionis.support.facades` does not eagerly load every subsystem. Runtime implementations are intentionally small, while adjacent `.pyi` files expose the proxied API to type checkers and editors.

Most facades are process-wide. `Session` is scoped, so its resolution follows the active request or execution scope. Do not retain resolved request services across scopes.

### Utility values

`Collection` provides fluent transformations around a list. Most query operations return a new collection; explicitly mutating methods such as `push`, `put`, `forget`, `merge`, and `transform` update the current object. `DotDict` enables recursive attribute access, `StdClass` stores validated dynamic attributes, `Stringable` is an immutable `str` subclass with fluent text operations, and `MISSING` distinguishes an omitted value from `None`.

### Entities and structures

`BaseEntity` is meant to be combined with `@dataclass`. It serializes nested dataclasses and enum fields through `toDict()` and describes field types, defaults, and metadata through `getFields()`. `FreezeThaw` converts dictionaries to read-only mapping proxies and sequences to tuples, with the cycle and shared-reference limits described in its reference.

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
| [`Http`](/en/http-client/integrations) | Build an outbound request for a named HTTPS integration and await its response. |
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

### Types and helpers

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

```python
from orionis.support.performance import PerformanceCounter

with PerformanceCounter() as counter:
    total = sum(range(100))

assert total == 4950
assert counter.getSeconds() >= 0
assert counter.getMilliseconds() >= 0
```

### Work with dates without bootstrapping the container

```python
from orionis.support.facades import DateTime

instant = DateTime.parse("2026-10-06T12:30:00Z", tz="UTC")
later = DateTime.addDays(instant, 2)

assert instant.timezone_name == "UTC"
assert later.to_date_string() == "2026-10-08"
assert DateTime.diffInDays(instant, later) == 2
```

### Call a container-backed facade

```python
from orionis.support.facades import Cache, Log, Storage

# Run after the Orionis application has booted and bound these services.
async def completed_import() -> None:
    Log.info("Import completed")
    await Cache.set("imports:last", "customers.csv", ttl=300)
    await Storage.disk("local").put("imports/customers.txt", b"done")
```



## Date and time API

### Choose between Orionis and the Python standard library

Import `DateTime` from `orionis.support.facades`. Its synchronous class methods work in a standalone script. A fresh process starts with timezone `UTC` and locale `en`. Creating an Orionis application applies `app.timezone` and `app.locale`, normally read from `APP_TIMEZONE` and `APP_LOCALE`. Supplying `tz=` makes an operation independent of the application timezone.

| When you need to… | Use | Result |
| --- | --- | --- |
| Parse an ISO timestamp or format a value in a library shared with other Python projects | `datetime.fromisoformat()`, `astimezone()`, `strftime()` and `zoneinfo.ZoneInfo` from the standard library | A standard `datetime.datetime` or a string. Choose the timezone and formatting pattern explicitly. |
| Interpret user input in the application timezone or calculate a local calendar boundary | `DateTime.fromDatetime()`, `parse()` or `startOfDay()` | A `pendulum.DateTime`, a subclass of `datetime.datetime` with calendar arithmetic and formatting methods. |
| Measure a fixed elapsed span or work with an interval between two dates | `datetime.timedelta` for a standard duration, or `DateTime.duration()` and `DateTime.interval()` for Pendulum operations | Respectively `timedelta`, `pendulum.Duration` and `pendulum.Interval`. |

Run this comparison in a Python script. Both paths preserve the instant when converting it from UTC to Bogotá. The Python format string uses `%` directives. Pendulum's `format()` uses tokens on the returned object.

```python
from datetime import UTC, datetime
from zoneinfo import ZoneInfo

import pendulum
from orionis.support.facades import DateTime

source = datetime.fromisoformat("2026-01-15T14:30:00+00:00")
standard = source.astimezone(ZoneInfo("America/Bogota"))
local = DateTime.fromDatetime(source, tz="America/Bogota")

assert isinstance(local, pendulum.DateTime) and isinstance(local, datetime)
assert standard.strftime("%Y-%m-%d %H:%M") == local.format("YYYY-MM-DD HH:mm")
assert local.format("HH:mm Z") == "09:30 -05:00"
assert DateTime.fromTimestamp(local.timestamp(), tz="UTC") == source
assert datetime.fromisoformat(local.isoformat()).astimezone(UTC) == source
```

In an application using the stock configuration, set the following values in the project’s `.env`, then start the application from its root. Run the Python block from a controller or command after startup. The same input instant now uses the application’s zone and Spanish month name. [Configuration loading](/en/environment/compiled-configuration)

```dotenv
APP_TIMEZONE=America/Bogota
APP_LOCALE=es
```

```python
from orionis.support.facades import DateTime

assert DateTime.getTimezone() == "America/Bogota"
assert DateTime.getLocale() == "es"
assert DateTime.formatLocal("2026-01-15T14:30:00Z", "DD MMMM YYYY HH:mm") == "15 enero 2026 09:30"
```

### Interpret a wall time and compare instants

A naive datetime contains a calendar date and clock time without a usable UTC offset. Python raises `TypeError` when ordering a naive datetime against an aware one. Equality between the two returns `False`. Supply the zone that the input actually represents before comparing or serializing. A date-only `datetime.date` also requires an explicit clock time before passing it to `fromDatetime()`.

```python
from datetime import UTC, datetime

from orionis.support.facades import DateTime

appointment = datetime(2026, 1, 15, 9, 30)
local = DateTime.fromDatetime(appointment, tz="America/Bogota")
closing = datetime(2026, 1, 15, 15, 0, tzinfo=UTC)
assert local < closing
assert local == DateTime.parse("2026-01-15T14:30:00Z", tz="UTC")
assert local != appointment
assert DateTime.addMinutes(local, 30) == closing
assert local.minute == 30
```

When New York sets its clocks back, 01:30 occurs twice. An ISO timestamp with an offset identifies which occurrence the sender means. After conversion to New York, the two values share the same `tzinfo`. Python then compares their local date and time and ignores `fold`, the flag that distinguishes the second occurrence. Convert to UTC to order events by instant.

```python
from datetime import UTC
from orionis.support.facades import DateTime

zone = "America/New_York"
earlier = DateTime.parse("2025-11-02T01:30:00-04:00", tz=zone)
later = DateTime.parse("2025-11-02T01:30:00-05:00", tz=zone)
assert (earlier.fold, later.fold) == (0, 1)
assert earlier == later
assert earlier.astimezone(UTC) < later.astimezone(UTC)
assert DateTime.diffInHours(earlier, later) == 1
assert DateTime.interval(earlier, later).total_seconds() == 3600
```

When New York moves its clocks forward, 02:30 on March 9, 2025 never occurs. In Orionis 1.10.3, parsing this local input produces 01:30. If a booking must preserve the entered time, format the result with the input pattern and reject a mismatch. For a repeated time, ask for an explicit offset because both occurrences have the same clock reading.

```python
from orionis.support.facades import DateTime

entered = "2025-03-09 02:30"
pattern = "YYYY-MM-DD HH:mm"
result = DateTime.fromFormat(entered, pattern, tz="America/New_York")
assert result.format(pattern) == "2025-03-09 01:30"
```

Before application creation, `DateTime` uses UTC by default. During `create()`, Orionis applies the configured timezone and locale before registering eager providers. Read them with `getTimezone()` and `getLocale()`. Calendar boundaries such as `startOfMonth(dt, tz)` first convert the supplied instant into the selected zone. `parse()` and `fromDatetime()` interpret a naive input as wall time in that zone and convert an offset-aware input to it. `local()` uses the system zone and `naive()` produces a value without a zone.

`formatLocal()` converts the instant to the application timezone and applies the configured locale. `isToday()` compares local calendar dates. `diffInDays()` and `diffInHours()` return absolute differences in whole elapsed days (24 hours) and hours. A calendar day crossing a daylight-saving transition can contain 23 or 25 hours.

Use `parse()` for ISO input. A date alone gives midnight, a time alone uses today in the selected zone, and `"now"` returns the current instant. The default `strict=True` raises `ValueError` for unrecognized text. `strict=False` also accepts text such as `"January 15, 2026 at 9:30 AM"`. A duration such as `"P1D"` raises `TypeError`. If the input format is known, use `fromFormat()` with an explicit Pendulum pattern to disambiguate the month and day.

`fromFormat()` and `formatLocal()` use Pendulum tokens. `Stringable.toDate()` returns a standard `datetime.datetime`. Its default pattern is `%Y-%m-%d` and it accepts Python `strptime()` directives. Passing `None` selects `datetime.fromisoformat()`, which preserves an explicit offset. Orionis attaches the application zone when the input has none.

```python
from orionis.support.facades import DateTime

instant = DateTime.parse("2026-10-06T12:30:00Z", tz="UTC")
month_start = DateTime.startOfMonth(instant, tz="UTC")
deadline = DateTime.add(instant, days=2, hours=3)
assert month_start.to_iso8601_string() == "2026-10-01T00:00:00Z"
assert DateTime.diffInHours(instant, deadline) == 51
assert DateTime.fromFormat("06/10/2026", "DD/MM/YYYY", tz="UTC").day == 6
assert DateTime.parse("January 15, 2026 at 9:30 AM", tz="UTC", strict=False) == (
    DateTime.fromFormat("15/01/2026 09:30", "DD/MM/YYYY HH:mm", tz="UTC")
)
```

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
| `local(year: int, month: int=1, day: int=1, hour: int=0, minute: int=0, second: int=0, microsecond: int=0) -> pendulum.DateTime` | Create a datetime object in the local system timezone. |
| `naive(year: int, month: int=1, day: int=1, hour: int=0, minute: int=0, second: int=0, microsecond: int=0) -> pendulum.DateTime` | Create a timezone-naive datetime object. |
| `fromTimestamp(timestamp: float, tz: str \| None=None) -> pendulum.DateTime` | Convert a Unix timestamp to a datetime in the configured timezone. |
| `fromDatetime(dt: stdlib_datetime \| pendulum.DateTime, tz: str \| None=None) -> pendulum.DateTime` | Convert a standard datetime object to the configured timezone. |
| `datetime(year: int, month: int=1, day: int=1, hour: int=0, minute: int=0, second: int=0, microsecond: int=0, tz: str \| None=None) -> pendulum.DateTime` | Create a datetime object in the configured timezone. |
| `duration(*, days: float=0, seconds: float=0, microseconds: float=0, milliseconds: float=0, minutes: float=0, hours: float=0, weeks: float=0, years: float=0, months: float=0) -> pendulum.Duration` | Create a Duration instance representing a span of time. |
| `interval(start: pendulum.DateTime, end: pendulum.DateTime, *, absolute: bool=False) -> pendulum.Interval` | Create an Interval instance between two datetimes. |
| `startOf(unit: str, dt: pendulum.DateTime \| None=None, tz: str \| None=None) -> pendulum.DateTime` | Return the start of the given unit of time (e.g. 'hour', 'decade'). |
| `endOf(unit: str, dt: pendulum.DateTime \| None=None, tz: str \| None=None) -> pendulum.DateTime` | Return the end of the given unit of time (e.g. 'hour', 'decade'). |
| `startOfDay(dt: pendulum.DateTime \| None=None, tz: str \| None=None) -> pendulum.DateTime` | Return the start of the day (00:00:00). |
| `endOfDay(dt: pendulum.DateTime \| None=None, tz: str \| None=None) -> pendulum.DateTime` | Return the end of the day (`23:59:59.999999`). |
| `convertToLocal(dt: str \| stdlib_datetime \| pendulum.DateTime) -> pendulum.DateTime` | Convert a date to the configured local timezone. |
| `formatLocal(dt: str \| stdlib_datetime \| pendulum.DateTime \| None=None, format_string: str='YYYY-MM-DD HH:mm:ss') -> str` | Format a date in the configured timezone and locale. |
| `startOfWeek(dt: pendulum.DateTime \| None=None, tz: str \| None=None) -> pendulum.DateTime` | Return the start of the week (Monday 00:00:00). |
| `endOfWeek(dt: pendulum.DateTime \| None=None, tz: str \| None=None) -> pendulum.DateTime` | Return the end of the week (Sunday `23:59:59.999999`). |
| `startOfMonth(dt: pendulum.DateTime \| None=None, tz: str \| None=None) -> pendulum.DateTime` | Return the start of the month (first day at 00:00:00). |
| `endOfMonth(dt: pendulum.DateTime \| None=None, tz: str \| None=None) -> pendulum.DateTime` | Return the end of the month (last day at `23:59:59.999999`). |
| `startOfYear(dt: pendulum.DateTime \| None=None, tz: str \| None=None) -> pendulum.DateTime` | Return the start of the year (January 1st at 00:00:00). |
| `endOfYear(dt: pendulum.DateTime \| None=None, tz: str \| None=None) -> pendulum.DateTime` | Return the end of the year (December 31st at `23:59:59.999999`). |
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

```python
from orionis.support.facades import DateTime

zone = "America/Bogota"
wall_time = DateTime.parse("2026-01-15T00:30", tz=zone)
instant = DateTime.parse("2026-01-15T00:30Z", tz="UTC")
start = DateTime.startOfDay(instant, tz=zone)
assert wall_time.to_iso8601_string() == "2026-01-15T00:30:00-05:00"
assert start.to_iso8601_string() == "2026-01-14T00:00:00-05:00"
```

## Console quotes

For a command that can accept different sources of quotations, annotate its dependency as `IInspire` from `orionis.support.inspirational.contracts`. An implementation supplies the synchronous `random() -> dict` method. Register your implementation in your application provider if you resolve it by that contract.

`Inspire(quotes=None)` uses the built-in catalog. A custom nonempty list is retained by reference and its entries must provide `quote` and `author`. `random()` returns a quote mapping; `printQuote(console)` prints it through the supplied `Console` and returns `None`. If the retained list later becomes empty, selection uses the fallback quote.

```python
from orionis.console import Console
from orionis.support.inspirational.inspire import Inspire

quotes = Inspire([{"quote": "Keep examples executable.", "author": "Documentation team"}])
assert quotes.random()["author"] == "Documentation team"
quotes.printQuote(Console())
```

## Configuration

A timezone passed as `tz` applies to that operation. To change the application timezone, use the [runtime configuration setter](/en/application/api#application-config).

`Workers` defaults to 0.5 GiB per worker. `setRamPerWorker()` changes a class-level process-wide budget. `Inspire` accepts a custom list of mappings with mandatory `quote` and `author` keys. The other helper types require no global configuration.

## Integration with Orionis

Use facades at application boundaries—controllers, commands, jobs, listeners, and providers—where concise access to a configured service is useful. Prefer constructor injection inside reusable domain services when explicit dependencies and isolated tests matter.

The lazy facade package avoids importing all subsystems at startup. Service type stubs keep static completion aligned with the actual manager contracts. `BaseEntity`, `Collection`, and `Stringable` are also used throughout Orionis to provide consistent serialization and fluent value operations.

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
| `inspirational/` | Quote provider and quote catalog. |
| `patterns/final/` | `Final` metaclass. |
| `patterns/singleton/` | Thread-safe `Singleton` metaclass. |
| `performance/` | Sync/async `PerformanceCounter`. |
| `structures/` | Recursive `FreezeThaw` conversions. |
| `system/` | CPU/RAM-aware worker calculation. |
| `types/` | `Collection`, `DotDict`, `StdClass`, `Stringable`, and `MISSING`. |

## Read the details of an exception

Use `Parser.exception(error)` when reporting an exception from your application. The factory constructs an `ExceptionParser` directly. Its `toDict()` method returns the same dictionary on repeated calls to that instance. If several consumers share the parser, changes to that dictionary are visible to all of them.

```python
from orionis.support.formatter.serializer import Parser

error = ValueError("invalid quantity")
parsed = Parser.exception(error)
details = parsed.toDict()
assert details["error_type"] == "ValueError"
assert parsed.toDict() is details
```

## Reference and next steps

[__init__.py](https://github.com/orionis-framework/framework/blob/v1.10.3/orionis/support/facades/__init__.py) · [datetime.py](https://github.com/orionis-framework/framework/blob/v1.10.3/orionis/support/facades/datetime.py) · [counter.py](https://github.com/orionis-framework/framework/blob/v1.10.3/orionis/support/performance/counter.py) · [workers.py](https://github.com/orionis-framework/framework/blob/v1.10.3/orionis/support/system/workers.py)

[Return to the module index](/en/utilities).
