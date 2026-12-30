---
title: "Application rules and validation with I/O"
description: "Implement reusable asynchronous rules, inspect siblings and verify SQL uniqueness with a complete SQLite command."
editUrl: true
lastUpdated: false
---

This guide starts from **your existing, configured and running Orionis application**. Work from its root and preserve its environment, `APP_KEY`, configuration, models, bootstrap and routes. Add only missing components; integrate examples into existing files or routes without overwriting them. The following commands use that same application's native runtime.


An application rule checks a condition on a value with a compatible declared type. A native structural constraint, such as `GreaterThanOrEqual(1)`, describes a bound compiled into the conversion layer. Combine both using `Field[T, ...]`; a rule does not replace the field's type.

Use the [current application](/en/validation#validation-demo). The exercises below use synthetic quantities and emails. They do not register users or grant access.

<a id="empty-and-no-empty"></a>

Integrate these rules into the current schema’s fields and use that schema from the controller or service receiving data. CLI checks and isolated SQLite tables optionally verify contracts; they neither replace the model nor require migrating the business database.

## Empty and non-empty values

`Empty()` and `NoEmpty()` from `orionis.schemas.rules` are exact opposites. They inspect values without trimming them or changing the instance.

| Value | Empty accepts | NoEmpty accepts |
| --- | --- | --- |
| `None`, `""`, whitespace-only text | Yes | No |
| Numeric zero or `False` | Yes | No |
| Empty sized containers or zero-byte uploads | Yes | No |
| `"0"`, `"false"`, `[None]`, `{"key": None}` | No | Yes |

Collection emptiness means its own length, not the contents of its elements. Unsized iterators are considered present without consuming them. Upload emptiness uses its byte size without reading contents. The declared type still decides whether `None` or a given container is accepted. Missing fields follow schema requiredness rather than either rule.

After `Coerce()`, these checks receive the converted value: `"0"` as text is present, while coerced integer zero is empty. See the complete [coercion and empty-value exercise](/en/validation/validation-and-errors#coercion-and-empty-rules).

## Custom rule contract

Subclass `Rule` from `orionis.schemas.rule`; merely implementing `IRule` does not make a metadata object executable. Define an asynchronous `enforce()` even when the predicate is local and needs no internal `await`.

| Part | Responsibility |
| --- | --- |
| `async enforce(field, value, instance) -> bool` | Return true to accept or false to add one failure. Do not return a transformed value. |
| `field` | Complete current path, including parent names and collection selectors. |
| `value` | Current converted value. |
| `instance` | Owning record, or available converted sibling fields on the recovery path. |
| `__code__` | Stable client-facing rule identifier; otherwise the lowercase class name. |
| `__message__` | Default failure message. `Rule(message="...")` overrides it for that declaration. |

The inherited `await rule.validate(...)` returns `None` or `ValidationFailure`; the schema executor calls it. Application code normally calls the validator once, rather than invoking each rule manually. A synchronous `enforce` override raises `TypeError` at rule-class declaration. Returning false adds a field error; an unexpected exception or cancellation propagates.

### Generate a rule with the CLI

```shell
uv run orionis make:http-schema-rule even
uv run orionis make:http-schema-rule --help
```

The generator creates `app/http/schemas/rules/even_rule.py` with `EvenRule`, based on the configured `app_http_schemas_rules` path. Its stub supplies placeholder code/message and an asynchronous method that raises `NotImplementedError`. Replace its logic before use. Existing files are preserved. The examples below instead use their own complete `batch_rules.py`, so they do not depend on that stub.

## Complete example: even quantities

Create directories as needed and save this complete module as `app/http/schemas/rules/batch_rules.py`:

```python
"""Define reusable local and sibling-field checks."""

from orionis.schemas.rule import Rule


class Even(Rule):
    """Require an even integer without storing invocation state."""

    __slots__ = ()
    __code__ = "even"
    __message__ = "Quantity must be even."

    # Retain the parameter names required by the native hook or accessor contract.
    async def enforce(self, field: str, value: object, instance: object) -> bool:  # noqa: ARG002
        """Check the converted integer's parity.

        Parameters
        ----------
        field : str
            Current field path supplied by the validator.
        value : object
            Converted value for this invocation.
        instance : object
            Available fields on the owning record.

        Returns
        -------
        bool
            Return true only for an even integer.
        """
        return type(value) is int and value % 2 == 0


class AtLeastMinimum(Rule):
    """Compare quantity with an available sibling minimum."""

    __slots__ = ()
    __code__ = "at_least_minimum"
    __message__ = "Quantity must meet the minimum."

    # Retain the parameter names required by the native hook or accessor contract.
    async def enforce(self, field: str, value: object, instance: object) -> bool:  # noqa: ARG002
        """Compare integers while allowing a missing sibling's own error.

        Parameters
        ----------
        field : str
            Current field path supplied by the validator.
        value : object
            Converted quantity for this invocation.
        instance : object
            Available sibling fields, possibly only partially converted.

        Returns
        -------
        bool
            Return true when no comparison is possible or quantity is sufficient.
        """
        minimum = getattr(instance, "minimum", None)
        if type(minimum) is not int:
            return True
        return type(value) is int and value >= minimum
```

`Even` uses only local data and does not block for I/O. `AtLeastMinimum` reads the sibling `minimum` defensively. When that sibling is missing or has an invalid type, it lets the sibling's own error describe the problem rather than inventing a comparison result.

Save the runner as `app/console/commands/docs_try_custom_rules_command.py`:

```python
"""Run custom rules using synthetic local inputs."""

from app.http.schemas.rules.batch_rules import AtLeastMinimum, Even
from orionis.schemas import Schema
from orionis.schemas.constraints import GreaterThanOrEqual
from orionis.schemas.exceptions import ValidationException
from orionis.schemas.fields import Field
from orionis.schemas.validator import Schema as Validator
from orionis.console.base import BaseCommand


class Batch(Schema):
    """Apply bounds, parity and a sibling comparison to a quantity."""

    minimum: Field[int, GreaterThanOrEqual(1)]
    quantity: Field[int, GreaterThanOrEqual(1), Even(), AtLeastMinimum()]


async def main() -> None:
    """Check valid data and independent failures on compatible fields.

    Returns
    -------
    None
        Print the accepted quantity and grouped machine-readable codes.
    """
    result = await Validator.validate({"minimum": 2, "quantity": 4}, Batch)
    # Print only synthetic demonstration results through the CLI output stream.
    print(f"quantity={result.quantity}")  # noqa: T201
    for payload in ({"minimum": 4, "quantity": 3}, {"minimum": "bad", "quantity": 3}):
        try:
            await Validator.validate(payload, Batch)
        except ValidationException as error:
            # Print only synthetic demonstration results through the CLI output stream.
            print(  # noqa: T201
                {
                    path: [item["rule"] for item in items]
                    for path, items in error.errors.items()
                },
            )
        else:
            message = "Invalid batch was accepted"
            raise AssertionError(message)


class DocsTryCustomRulesCommand(BaseCommand):
    """Run the documented exercise in the configured application."""

    signature: str = "docs:try-custom-rules"
    description: str = "Run the documentation exercise."
    timestamps: bool = False

    async def handle(self) -> int:
        """Run the example inside the current application runtime.

        Returns
        -------
        int
            Zero after the documented checks complete.
        """
        await main()
        return 0
```

Run it as a module so that the project root, including the `app` package, is on Python's import path:

```shell
uv run orionis docs:try-custom-rules
```

```text
quantity=4
{'quantity': ['even', 'at_least_minimum']}
{'minimum': ['type'], 'quantity': ['even']}
```

The first rejected quantity has the correct integer type but fails two rules. In the second input, the invalid sibling does not hide the valid quantity's parity failure. Rules do not short-circuit after the first false result.

## Inspect other fields

After a successful whole-object conversion, `instance` is the schema owning that field. On a partial-conversion path, it can be a namespace containing only converted fields. Use `getattr` for values that may be absent; do not require a specific schema class or assume defaults are available there. A child's context is that child, not its parent collection.

Rules execute in declaration order. Child traversal precedes rules attached to the containing field. Valid siblings and elements still run their rules when another type conversion fails. Do not rely on a previous rule transforming data: enforcement is a predicate.

## Rules with asynchronous I/O

An `async` declaration does not make synchronous network calls nonblocking. Await a native asynchronous service operation. The following complete local exercise calls the event loop's resolver and does not send HTTP requests. Save it as `app/console/commands/docs_try_schema_dns_command.py`:

```python
"""Demonstrate awaited resolver I/O with a local hostname."""

import asyncio
import socket
from orionis.schemas import Schema
from orionis.schemas.exceptions import ValidationException
from orionis.schemas.fields import Field
from orionis.schemas.rule import Rule
from orionis.schemas.validator import Schema as Validator
from orionis.console.base import BaseCommand


class NameResolves(Rule):
    """Require a hostname that the operating system can resolve."""

    __slots__ = ()
    __code__ = "name_resolves"
    __message__ = "The hostname could not be resolved."

    # Retain the parameter names required by the native hook or accessor contract.
    async def enforce(self, field: str, value: object, instance: object) -> bool:  # noqa: ARG002
        """Await name resolution without fetching an HTTP resource.

        Parameters
        ----------
        field : str
            Current field path supplied by the validator.
        value : object
            Hostname already checked by the schema's string type.
        instance : object
            Owning record or available sibling fields.

        Returns
        -------
        bool
            Return false for an empty name or a resolver lookup failure.
        """
        if not isinstance(value, str) or not value:
            return False
        try:
            await asyncio.get_running_loop().getaddrinfo(value, None)
        except socket.gaierror:
            return False
        return True


class HostInput(Schema):
    """Apply the asynchronous resolver rule to one hostname."""

    hostname: Field[str, NameResolves()]


async def main() -> None:
    """Resolve localhost and reject an empty name without external services.

    Returns
    -------
    None
        Print the two resolver-check outcomes.
    """
    result = await Validator.validate({"hostname": "localhost"}, HostInput)
    # Print only synthetic demonstration results through the CLI output stream.
    print(f"resolved={result.hostname}")  # noqa: T201
    try:
        await Validator.validate({"hostname": ""}, HostInput)
    except ValidationException as error:
        # Print only synthetic demonstration results through the CLI output stream.
        print(f"empty={error.errors['hostname'][0]['rule']}")  # noqa: T201


class DocsTrySchemaDnsCommand(BaseCommand):
    """Run the documented exercise in the configured application."""

    signature: str = "docs:try-schema-dns"
    description: str = "Run the documentation exercise."
    timestamps: bool = False

    async def handle(self) -> int:
        """Run the example inside the current application runtime.

        Returns
        -------
        int
            Zero after the documented checks complete.
        """
        await main()
        return 0
```

```shell
uv run orionis docs:try-schema-dns
```

```text
resolved=localhost
empty=name_resolves
```

The operating system must be able to resolve its local hostname entry. A `socket.gaierror` is a known lookup failure in this example; other operational exceptions and cancellation remain visible. The resolver returns no proof that a URL's HTTP resource exists, is trustworthy or is safe to download. The bundled `ActiveUrl` rule likewise checks DNS, not resource access. Define separate access policies before fetching external resources.

<a id="unique-with-sqlite"></a>

### Unique with an isolated SQLite table

`Unique` requires a booted database service and an existing table. Its identifiers and connection must come from trusted application code. It is a precheck, not a lock or a substitute for a database uniqueness constraint.

This native command prepares and removes its **own temporary connection and table**, without touching application tables. It adds a runtime connection named `validation_demo`; choose another fixed name if your application already reserves it. Save the entire module as `app/console/commands/unique_demo_command.py`:

```python
"""Exercise uniqueness checks on an isolated SQLite connection."""

from pathlib import Path
from tempfile import TemporaryDirectory
from orionis.console.base import BaseCommand
from orionis.database import QueryException
from orionis.database.contracts import IConnectionManager
from orionis.schemas import Schema
from orionis.schemas.exceptions import ValidationException
from orionis.schemas.fields import Field
from orionis.schemas.rules import Email, Unique
from orionis.schemas.validator import Schema as Validator


class NewContact(Schema):
    """Check email uniqueness against the demonstration connection."""

    email: Field[
        str,
        Email(),
        Unique("contacts", "email", connection="validation_demo"),
    ]


class ExistingContact(Schema):
    """Exclude the trusted current record from its uniqueness check."""

    email: Field[
        str,
        Unique("contacts", "email", ignore=42, connection="validation_demo"),
    ]


class OptionalContact(Schema):
    """Permit a null value without querying uniqueness."""

    email: Field[str | None, Unique("contacts", "email", connection="validation_demo")]


class UniqueDemoCommand(BaseCommand):
    """Separate validation-time prechecks from database uniqueness enforcement."""

    signature: str = "validation:unique-demo"
    description: str = "Verify Unique with temporary SQLite data."
    timestamps: bool = False

    async def handle(self, manager: IConnectionManager) -> int:
        """Check synthetic records and demonstrate a persistence conflict.

        Parameters
        ----------
        manager : IConnectionManager
            Native connection registry supplied by the application.

        Returns
        -------
        int
            Zero when every isolated check succeeds; one otherwise.
        """
        checks: dict[str, bool] = {}
        with TemporaryDirectory(prefix="orionis-unique-demo-") as directory:
            manager.addConnection(
                "validation_demo",
                {
                    "driver": "sqlite",
                    "database": str(Path(directory) / "contacts.sqlite"),
                },
            )
            connection = manager.connection("validation_demo")
            try:
                await connection.statement(
                    (
                        "CREATE TABLE contacts (id INTEGER PRIMARY KEY, email TEXT "
                        "NOT NULL UNIQUE)"
                    ),
                )
                await connection.execute(
                    "INSERT INTO contacts (id, email) VALUES (:id, :email)",
                    {"id": 42, "email": "ada@example.com"},
                )
                accepted = await Validator.validate(
                    {"email": "grace@example.com"},
                    NewContact,
                )
                checks["new value"] = accepted.email == "grace@example.com"
                try:
                    await Validator.validate({"email": "ada@example.com"}, NewContact)
                except ValidationException as error:
                    checks["duplicate rejected"] = (
                        error.errors["email"][0]["rule"] == "unique"
                    )
                else:
                    checks["duplicate rejected"] = False
                current = await Validator.validate(
                    {"email": "ada@example.com"},
                    ExistingContact,
                )
                checks["trusted exclusion"] = current.email == "ada@example.com"
                checks["null skipped"] = (
                    await Validator.validate({"email": None}, OptionalContact)
                ).email is None
                first = await Validator.validate(
                    {"email": "race@example.com"},
                    NewContact,
                )
                second = await Validator.validate(
                    {"email": "race@example.com"},
                    NewContact,
                )
                checks["both prechecks pass"] = first.email == second.email
                await connection.execute(
                    "INSERT INTO contacts (email) VALUES (:email)",
                    {"email": first.email},
                )
                try:
                    await connection.execute(
                        "INSERT INTO contacts (email) VALUES (:email)",
                        {"email": second.email},
                    )
                except QueryException:
                    checks["database rejects conflict"] = True
                else:
                    checks["database rejects conflict"] = False
            finally:
                await manager.disconnect("validation_demo")
        for label, passed in checks.items():
            self.writeLine(f"{label}: {'OK' if passed else 'FAILED'}")
        return 0 if all(checks.values()) else 1
```

```shell
uv run orionis validation:unique-demo
```

```text
new value: OK
duplicate rejected: OK
trusted exclusion: OK
null skipped: OK
both prechecks pass: OK
database rejects conflict: OK
```

The current record's `ignore=42` is trusted application data; never let a requester exclude an arbitrary row. `ignore_column` defaults to `id`. A null value skips the query; nullable requiredness still comes from its schema type/default. The check is a raw table query without ORM model scopes. It runs on the selected connection and preserves the caller's loop and transaction.

Both `race@example.com` prechecks succeed before either insert, reproducing the gap between validation and persistence. The second insert fails because of SQL `UNIQUE`. A production operation must handle the appropriate database conflict at its persistence boundary. SQL outages and cancellation are not duplicate-value validation failures. This exercise is specific to SQLite; it is not a test of other SQL backends.

### Built-in rules using external services

| Rule family | Actual behavior and prerequisites |
| --- | --- |
| `Unique` | Await database I/O on a configured table; enforce the corresponding database constraint as well. |
| `ActiveUrl` | Await hostname resolution, without fetching or authorizing the resource. |
| `File`, `MimeTypes`, `Encoding`, `Image`, `Dimensions` | Use uploaded-file-like objects, not untrusted server filesystem paths. |

File rules borrow the upload and do not close it. Content readers adapt synchronous `read()` calls through worker offloading; cancellation waits for an active read to finish. MIME matching uses the declared content type, while image rules inspect recognized headers rather than decoding the complete image. Enforce input-size limits before reading and keep ownership/cleanup with the HTTP upload lifecycle. The [native reference](/en/validation/constraints-and-reference) documents exact sizes, supported image formats and rule parameters.

Read a small, size-limited upload inside the request. The request owns the file.

```python
import asyncio

content = await asyncio.to_thread(lambda: upload.read())
print(len(content))
```

## Reuse and organize rules

Metadata rule objects and compiled plans are reused between validations. Keep only stable configuration in a rule; keep request-specific values, service results and mutable counters local to `enforce`. Rule constructors in schema declarations are ordinary Python calls: they do not receive container dependency injection automatically. Resolve I/O through the application's supported service entry points or provide stable collaborators deliberately, without retaining request-scoped services in shared rule metadata.

Schema plans are cached by type, so declare reusable classes rather than creating one per request. The package does not supply implicit query batching, a timeout policy or parallel execution for all rules. Each awaited check has its own cost and must respect the application's operational policy.

## Use rules outside HTTP

The same `await Validator.validate(payload, TargetSchema)` works in a command, service, import task or explicit adapter. Within an active event loop, await it directly; let the native application runtime own the event loop. A type-annotated HTTP action already runs validation before entry, so do not repeat it there. See [transport integrations](/en/validation/integrations) and [error handling](/en/validation/validation-and-errors).
