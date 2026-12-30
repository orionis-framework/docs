---
title: "Scopes, isolation, and concurrency"
description: "Scoped service lifetimes, HTTP and CLI scopes, nested contexts, asynchronous concurrency, and resource cleanup."
editUrl: true
lastUpdated: false
---

A scope delimits a unit of work and holds its own instances. Two requests can use the same scoped contract and receive different objects; resolving that contract repeatedly within one request returns the same object.

The HTTP kernel and Reactor already manage these scopes. Open a manual scope when implementing a unit of work that does not have one yet; ordinary controllers do not need another scope.

<a id="container-begin-scope"></a>

## Open a scope

```text
beginScope() -> ScopeManager
```

Returns a new manager that is not active yet. Entering `async with` publishes that scope in a `ContextVar`; exiting clears its references, marks it closed, and restores the previous context, even when an exception occurs.

First install `container_examples.py` and `container_work_provider.py` from [Bindings and invocation](/en/application/container/bindings-and-invocation). Save this native command:

Save as `app/console/commands/container_scopes_command.py`:

```python
# ruff: noqa: S101
# Keep assertions in documentation verification commands and test helpers.
"""Check owned scopes inside the application command scope."""

from app.providers.container_work_provider import WorkState
from orionis.console.base import BaseCommand
from orionis.foundation.contracts.application import IApplication


class ContainerScopesCommand(BaseCommand):
    """Check service identity within the native command and nested units."""

    signature = "docs:container-scopes"
    description = "Check scoped service identity."
    timestamps = False

    async def handle(self, app: IApplication, state: WorkState) -> int:
        """Check owned units and restore the scope provided by Reactor.

        Parameters
        ----------
        app : IApplication
            Existing application supplied by the console.
        state : WorkState
            State resolved in the command's active scope.

        Returns
        -------
        int
            Zero after confirming independent scope state.
        """
        command_scope = app.getCurrentScope()
        assert command_scope is not None
        assert command_scope.isActive
        assert await app.make(WorkState) is state
        async with app.beginScope():
            first = await app.make(WorkState)
            first.visited.append("catalog")
            assert await app.make(WorkState) is first
            assert first is not state
        async with app.beginScope():
            second = await app.make(WorkState)
            assert second is not first
            assert second.visited == []
        assert app.getCurrentScope() is command_scope
        assert await app.make(WorkState) is state
        self.writeLine("independent scopes; command scope restored")
        return 0
```

Run `uv run orionis docs:container-scopes`; it prints `independent scopes; command scope restored`. The command already has a Reactor scope; the two explicit scopes represent separate nested units with independent instances. Return simple operation data; avoid continuing to use a scope-owned dependency after its scope closes.

<a id="container-current-scope"></a>

## Inspect the current context

```text
getCurrentScope() -> ScopeManager | None
```

Returns the manager associated with the current context or `None` when none exists. In an ordinary context, exiting the scope restores its parent, which may be another scope or `None`.

A child task can retain a reference to a manager whose scope has already closed. Also check `scope.isActive` when working with low-level contexts; `getCurrentScope()` does not automatically turn that inherited reference into `None`. Resolving a new scoped service in that closed scope raises `RuntimeError`.

```python
async def owns_scope(app):
    async with app.beginScope() as scope:
        return scope is app.getCurrentScope()
```

<a id="scope-http"></a>

## HTTP request scope

ASGI and RSGI follow the same resolution boundary:

```mermaid
flowchart TD
    A[ASGI or RSGI request] --> B[Initial policy and admission]
    B -->|Early response| C[Send response]
    B -->|Admitted| D[Open scope and mark HTTP context]
    D --> E[Global checks and route resolution]
    E -->|Resolved HTTP route| F[Create and publish Request in the scope]
    F --> G[Middleware and action with DI]
    E -->|Early response or error| H[Prepare response]
    G --> H
    H --> I[Await transmission through the adapter]
    I --> J[Close Request if created]
    J --> K[Close scope and release admission]
```

The scope includes action execution and the adapter's awaited response transmission, including progressive content. The kernel's `finally` closes the `Request` if it was created; the manager then releases its references.

Not every early response has a `Request`: some policies and capacity rejections run before opening the scope, and checks before route resolution use the transport adapter. Request dependencies must be requested at a point where the flow has already created them.

HTTP middleware can be built at startup and reused. Do not store a `Request` or scoped service in their constructors; use the `request` passed to `handle()` or resolve the context during the appropriate execution. See [Middleware](/en/http/middleware).

### WebSocket connections

The kernel opens a dedicated scope for each admitted connection and publishes `WebSocket`. The scope remains open throughout the connection handler; the kernel attempts to close the socket in its `finally`, then releases the scope and admission slot. Do not assume an ordinary HTTP `Request` is available in this context. See [WebSocket](/en/realtime/websocket).

<a id="scope-cli"></a>

## CLI command scope

Every `Reactor.call()` opens a new scope, including programmatic execution:

```mermaid
flowchart TD
    A[Reactor.call] --> B[Open scope and mark CONSOLE context]
    B --> C[Discover command and parse arguments]
    C --> D[Build the command with DI]
    D --> E[BaseCommand: assign CLI values]
    E --> F[Invoke method with DI]
    F --> G[Result or exception handling]
    G --> H[Close scope and restore previous context]
```

For `BaseCommand`, CLI values are stored through `setArguments()` and read through `getArgument()`; method parameters request dependencies. A console route handler that does not extend `BaseCommand` receives the parsed values as named arguments. Both forms use the same container.

When a command calls another through Reactor, the inner execution receives a separate scope and restores the outer one on completion. It does not inherit instances from the parent scope. An `Exception` handled by Reactor normally produces exit code `1`; parser exits and cancellation retain their own rules. The manager's cleanup does not suppress those exceptions. See [programmatic execution](/en/console/reactor-and-injection).

```python
async def inspect_command(reactor, command):
    command.setArguments({"mode": "summary"})
    print(command.getArgument("mode"))
    return await reactor.call("list")
```

<a id="scope-precedence"></a>

## Resolution precedence and nested scopes

An instance published with `app.instance()` in the current scope takes precedence over a cached global singleton for the same contract. This applies when resolving by type, using the existing global alias, or injecting the service into a callable. The first local registration can use the default `override=False`. Replacing an entry already present **in that same scope** requires `override=True`.

With the [catalog provider](/en/application/container/bindings-and-invocation) installed, run `uv run orionis docs:container-nested`; it prints `nested scope restored`.

Save as `app/console/commands/container_nested_command.py`:

```python
# ruff: noqa: S101
# Keep assertions in documentation verification commands and test helpers.
"""Check nested local instances using the existing application."""

from app.services.container_examples import Catalog, ICatalog
from orionis import IApplication
from orionis.console.base import BaseCommand


async def check_catalog(app: IApplication) -> None:
    """Check local shadowing and restoration across nested scopes.

    Parameters
    ----------
    app : IApplication
        Existing application supplied by the native runtime.

    Returns
    -------
    None
        Complete the operation without returning a value.
    """
    original = await app.make(ICatalog)
    local = Catalog()
    async with app.beginScope():
        app.instance(ICatalog, local)
        assert await app.make("docs.container.catalog") is local
        async with app.beginScope():
            assert await app.make(ICatalog) is original
        assert await app.make(ICatalog) is local
    assert await app.make("docs.container.catalog") is original


class NestedCommand(BaseCommand):
    """Run the nested checks through the native console."""

    signature = "docs:container-nested"
    description = "Check container nested behavior."
    timestamps = False

    async def handle(self, app: IApplication) -> int:
        """Execute the check with the application's injected container.

        Parameters
        ----------
        app : IApplication
            Existing application supplied by the native console.

        Returns
        -------
        int
            Zero after the check succeeds.
        """
        await check_catalog(app)
        self.writeLine("nested scope restored")
        return 0
```

- An inner scope has its own dictionary and does not consult the outer dictionary. Global bindings and singletons remain available.
- Exiting the inner scope restores the outer scope and its objects.
- `transient()`, `singleton()`, and `scoped()` always modify global registrations, even when called inside a scope. `instance()` is the registration method that selects the active scope as its destination.

The context is shared by container instances running in the same task; it is not a separate store for each `Container` object. In an application, use the existing `IApplication` instance.

```python
def register_lifetimes(app, formatter, repository, request_state):
    app.transient(formatter, formatter)
    app.singleton(repository, repository)
    app.scoped(request_state, request_state)
```

<a id="scope-concurrency"></a>

## Concurrent tasks and identity

Child tasks inherit their creation context. When created within a scope without opening another, they share that manager and its scoped services. A `TaskGroup` lets you await their completion before closing the unit of work:

Save as `app/console/commands/container_shared_command.py`:

```python
"""Join child tasks while their inherited scope remains active."""

import asyncio
from app.providers.container_work_provider import WorkState
from orionis.foundation.contracts.application import IApplication
from orionis.console.base import BaseCommand


async def shared_work(app: IApplication) -> bool:
    """Resolve the same scoped service from two joined child tasks.

    Parameters
    ----------
    app : IApplication
        Existing application supplied by the native runtime.

    Returns
    -------
    bool
        Whether both child tasks resolved the same instance.
    """
    async with app.beginScope():
        async with asyncio.TaskGroup() as tasks:
            first = tasks.create_task(app.make(WorkState))
            second = tasks.create_task(app.make(WorkState))
        return first.result() is second.result()


class SharedCommand(BaseCommand):
    """Run the shared checks through the native console."""

    signature = "docs:container-shared"
    description = "Check container shared behavior."
    timestamps = False

    async def handle(self, app: IApplication) -> int:
        """Execute the check with the application's injected container.

        Parameters
        ----------
        app : IApplication
            Existing application supplied by the native console.

        Returns
        -------
        int
            Zero after the check succeeds.
        """
        value = await shared_work(app)
        self.writeLine(str(value))
        return 0
```

Run `uv run orionis docs:container-shared`; it prints `True`. For independent units, each task must enter its own `beginScope()`. Sharing the manager does not make arbitrary mutable state safe: your service must coordinate its own concurrent operations.

Initial singleton construction is serialized per contract within the same event loop. Scoped services use one lock per contract and scope; deferred providers also coordinate initialization. Failed or cancelled construction releases its lock and lets a later resolution retry. Deferred boot failures after registration retry the same provider registration; see [Providers and facades](/en/application/container/providers). A child task created during construction also inherits the active dependency chain, and re-entering that chain raises `CircularDependencyException` before waiting on its own creation lock.

Container creation itself uses a thread lock and returns one instance per subclass. Binding registration mutates dictionaries without additional coordination. Singleton and provider construction locks are replaced when the event loop changes: there is no single-construction guarantee across concurrent loops in different threads.

<a id="scope-cleanup"></a>

## Resource cleanup and retained dependencies

Replacing an entry, clearing the scope, or exiting closes discarded native coroutines that were never started; assigning the same object preserves it. Exiting the scope removes its references; it does not automatically call `close()` or `aclose()` on all services, cancel arbitrary tasks, or await tasks you created yourself. Use the resource's context manager or `try/finally` in the component that owns it.

A child task that continues after scope exit retains its inherited context, but the manager is closed. It cannot publish new instances, and an in-flight resolution that attempts to store its result raises `RuntimeError`. Await tasks that depend on the scope before leaving it.

The container does not prevent a singleton from storing a scoped service: that reference could outlive the request and leak state between users. Avoid this incompatible lifetime dependency. Previously returned objects are not automatically destroyed when the scope is cleared.

```python
async def release_owned_resources(stream, client):
    try:
        stream.close()
    finally:
        await client.aclose()
```

<a id="scope-manager"></a>

## `ScopeManager` reference

Normally obtained through `beginScope()`. Its public constructor `ScopeManager()` creates an empty, single-use manager.

| Member | Signature and behavior |
|---|---|
| `isActive` | `bool` property: `False` before entry and after exit. |
| `__aenter__` | `async __aenter__() -> Self`: publishes the context and returns the manager. Reentry or reuse after closure raises `RuntimeError`. |
| `__aexit__` | `async __aexit__(exc_type: type[BaseException] | None, exc_val: BaseException | None, exc_tb: types.TracebackType | None) -> None`: clears and restores the context without suppressing exceptions. |
| Key lookup | `__getitem__(key: object) -> object | None`: returns the stored value or `None`. |
| Key assignment | `__setitem__(key: object, value: object) -> None`: stores or replaces; fails after closure. |
| Membership | `__contains__(key: object) -> bool`: checks whether a key exists. |
| `set()` | `set(key: object, value: Any) -> None`: equivalent to key assignment, with the same closure check. |
| `get()` | `async get(key: object) -> Any | None`: returns the value; turns a coroutine into a `Task`, awaits it, and stores its result. Also awaits a stored `asyncio.Task`. |
| `resolve()` | `async resolve(key: object) -> Any`: uses `get()`; raises `KeyError` if no value exists or the result is `None`. |
| `clear()` | `clear() -> None`: clears stored references without closing or restoring the context. |
| `creationLock()` | `creationLock(key: object) -> asyncio.Lock`: returns the per-key lock; a closed manager raises `RuntimeError`. |

While `get()` awaits a stored task, a replacement or `clear()` is preserved: the waiter receives the original result without overwriting the newer entry. Successful completion after scope exit raises `RuntimeError`. Cancelling a waiter requests cancellation of the shared task; a failed or cancelled task remains stored until replaced or cleared.

Keys must be usable in a dictionary. `get()` does not execute stored functions or automatically await every kind of `Future`. Exceptions from the coroutine propagate.

The asynchronous behavior of `ScopeManager.get()` is explicit. `app.make()` reads the scoped entry directly; it does not use that method to await a stored coroutine. Publish initialized services for ordinary dependency injection.

Save these integration tests as `tests/container_docs/test_scope_ownership.py`:

```python
# ruff: noqa: PT009, PT027, S101
# Keep the framework's native TestCase assertions.
# Keep the framework's native TestCase exception assertions.
# Keep assertions in documentation verification commands and test helpers.
"""Check scope inheritance and explicitly owned coroutine lifecycles."""

import asyncio
import inspect
import io
from app.providers.container_work_provider import WorkState
from orionis.container.context.manager import ScopeManager
from orionis.foundation.contracts.application import IApplication
from orionis.test import TestCase


async def delayed_value(entered: asyncio.Event, release: asyncio.Event) -> str:
    """Return a value after the owner releases the operation.

    Parameters
    ----------
    entered : asyncio.Event
        Signal that the owned coroutine has started.
    release : asyncio.Event
        Signal that permits the owned coroutine to finish.

    Returns
    -------
    str
        Original value supplied to all waiters.
    """
    entered.set()
    await release.wait()
    return "original"


async def isolated_state(app: IApplication) -> WorkState:
    """Resolve state inside a child task's independent unit.

    Parameters
    ----------
    app : IApplication
        Existing application supplied by the test runner.

    Returns
    -------
    WorkState
        Object retained only to compare identity in the test.
    """
    async with app.beginScope():
        return await app.make(WorkState)


async def observe_closed_scope(app: IApplication, release: asyncio.Event) -> bool:
    """Check an inherited manager after its owner has closed it.

    Parameters
    ----------
    app : IApplication
        Existing application supplied by the test runner.
    release : asyncio.Event
        Signal that the owner has left its scope.

    Returns
    -------
    bool
        Whether the inherited manager is closed and resolution was rejected.
    """
    await release.wait()
    scope = app.getCurrentScope()
    assert scope is not None
    try:
        await app.make(WorkState)
    except RuntimeError:
        return not scope.isActive
    return False


class TestScopeOwnership(TestCase):
    """Verify child context, resource ownership, and stored coroutine cleanup."""

    async def testChildTaskIdentity(self, app: IApplication) -> None:
        """Share parent state and isolate independent child units.

        Parameters
        ----------
        app : IApplication
            Existing application supplied by the test runner.

        Returns
        -------
        None
            Check both inherited and independently created managers.
        """
        async with app.beginScope():
            parent = await app.make(WorkState)
            async with asyncio.TaskGroup() as group:
                shared = group.create_task(app.make(WorkState))
                first = group.create_task(isolated_state(app))
                second = group.create_task(isolated_state(app))
            self.assertIs(shared.result(), parent)
            self.assertIsNot(first.result(), parent)
            self.assertIsNot(first.result(), second.result())

    async def testClosedInheritedContext(self, app: IApplication) -> None:
        """Reject scoped resolution from a child retaining a closed manager.

        Parameters
        ----------
        app : IApplication
            Existing application supplied by the test runner.

        Returns
        -------
        None
            Join the deliberately delayed child before the test finishes.
        """
        release = asyncio.Event()
        async with asyncio.TaskGroup() as group:
            async with app.beginScope():
                child = group.create_task(observe_closed_scope(app, release))
            release.set()
        self.assertTrue(child.result())

    async def testOwnerClosesResource(self, app: IApplication) -> None:
        """Close an owned buffer after its scope discards the reference.

        Parameters
        ----------
        app : IApplication
            Existing application supplied by the test runner.

        Returns
        -------
        None
            Check explicit cleanup using a standard context manager.
        """
        with io.StringIO() as resource:
            async with app.beginScope():
                app.instance(io.TextIOBase, resource)
                self.assertIs(await app.make(io.TextIOBase), resource)
            self.assertFalse(resource.closed)
        self.assertTrue(resource.closed)

    async def testUnstartedCoroutineCleanup(self) -> None:
        """Close discarded native coroutines without starting their bodies.

        Returns
        -------
        None
            Check replacement, clearing, and scope exit separately.
        """
        entered, release = asyncio.Event(), asyncio.Event()
        async with ScopeManager() as scope:
            replaced = delayed_value(entered, release)
            scope.set("value", replaced)
            scope.set("value", replaced)
            self.assertEqual(inspect.getcoroutinestate(replaced), inspect.CORO_CREATED)
            scope.set("value", "replacement")
            self.assertEqual(inspect.getcoroutinestate(replaced), inspect.CORO_CLOSED)
            cleared = delayed_value(entered, release)
            scope.set("value", cleared)
            scope.clear()
            self.assertEqual(inspect.getcoroutinestate(cleared), inspect.CORO_CLOSED)
            discarded = delayed_value(entered, release)
            scope.set("value", discarded)
        self.assertEqual(inspect.getcoroutinestate(discarded), inspect.CORO_CLOSED)
        self.assertFalse(entered.is_set())
        with self.assertRaises(RuntimeError):
            scope.set("value", "closed")
        with self.assertRaises(RuntimeError):
            async with scope:
                pass

    async def testReplacementDuringSharedResolution(self) -> None:
        """Preserve a replacement while joined waiters receive the old result.

        Returns
        -------
        None
            Verify that completion never overwrites an intervening change.
        """
        entered, release = asyncio.Event(), asyncio.Event()
        async with ScopeManager() as scope:
            scope.set("value", delayed_value(entered, release))
            async with asyncio.TaskGroup() as group:
                first = group.create_task(scope.get("value"))
                second = group.create_task(scope.get("value"))
                await entered.wait()
                scope.set("value", "replacement")
                release.set()
            self.assertEqual(first.result(), "original")
            self.assertEqual(second.result(), "original")
            self.assertEqual(await scope.resolve("value"), "replacement")
            self.assertIsNone(await scope.get("missing"))
            with self.assertRaises(KeyError):
                await scope.resolve("missing")

    async def testCompletionAfterClosure(self) -> None:
        """Reject successful publication after the owning scope has closed.

        Returns
        -------
        None
            Await the deliberately late completion and its expected error.
        """
        entered, release = asyncio.Event(), asyncio.Event()
        async with ScopeManager() as scope:
            scope.set("value", delayed_value(entered, release))
            waiter = asyncio.create_task(scope.get("value"))
            await entered.wait()
        release.set()
        with self.assertRaises(RuntimeError):
            await waiter

    async def testCancellationReachesSharedTask(self) -> None:
        """Propagate waiter cancellation to the scope's stored task.

        Returns
        -------
        None
            Retain the cancelled entry until the owner clears it.
        """
        entered, release = asyncio.Event(), asyncio.Event()
        async with ScopeManager() as scope:
            scope.set("value", delayed_value(entered, release))
            waiter = asyncio.create_task(scope.get("value"))
            await entered.wait()
            waiter.cancel()
            with self.assertRaises(asyncio.CancelledError):
                await waiter
            stored = scope["value"]
            self.assertIsInstance(stored, asyncio.Task)
            self.assertTrue(stored.cancelled())
            with self.assertRaises(asyncio.CancelledError):
                await scope.get("value")
            scope.clear()
            self.assertIsNone(scope["value"])
```

Run `uv run orionis tests --start-dir=tests/container_docs/test_scope_ownership.py --no-panel`. The private `ScopeManager` instances exercise the low-level resource in isolation; all application services resolve through the injected application. The deliberately delayed children and waiters test failure boundaries and are awaited before their test returns.

```python
async def prepare_once(scope, prepare):
    async with scope.creationLock("report.index"):
        return await prepare()
```

<a id="scoped-context"></a>

## Low-level context

`orionis.container.context.scope.ScopedContext` exposes class methods for context-managing integrations:

```text
getCurrentScope() -> object | None
setCurrentScope(scope: object) -> contextvars.Token
reset(token: contextvars.Token) -> None
```

`setCurrentScope()` returns a token for the previous state; `reset()` restores it in the corresponding context. These operations only change the `ContextVar`: they do not activate, clear, or close a `ScopeManager`. An invalid token or one used from another context retains native `contextvars` errors.

The module also exposes `get_current_scope()`, `set_current_scope(scope)`, and `reset_scope(token)` as accessors for that same `ContextVar`. In application code, `IApplication.beginScope()` and `getCurrentScope()` provide the usual flow and manage cleanup.

Continue with [Registration and invocation](/en/application/container/bindings-and-invocation) or [Providers and facades](/en/application/container/providers).

```python
from orionis.container.context.scope import ScopedContext


def inspect_context(scope):
    token = ScopedContext.setCurrentScope(scope)
    try:
        return ScopedContext.getCurrentScope() is scope
    finally:
        ScopedContext.reset(token)
```
