---
title: "Storing, verifying, and upgrading passwords"
description: "Run complete password hashing examples, configure both drivers and safely verify, upgrade and migrate credentials."
editUrl: true
lastUpdated: false
---

This guide starts from **your existing, configured and running Orionis application**. Work from its root and preserve its environment, `APP_KEY`, configuration, models, bootstrap and routes. Add only missing components; integrate examples into existing files or routes without overwriting them. The following commands use that same application's native runtime.


Integrate the [verification service](/en/cryptography/hashing#verify-credentials-from-an-existing-service) into the existing account flow first. This guide explains verification, policy upgrades and persistence; commands using synthetic passwords are optional checks and require no new model, migration or login endpoint.

## Store passwords in an application

At registration or password change, validate the raw value at the HTTP boundary, call `await hashing.make(password)`, and persist the **complete returned string**, rather than the submitted password. Use a text/string column long enough for all supported encodings; a bcrypt-only 60-character column will not accommodate the generated Argon2id record. The ORM does not hash a field automatically just because it is named `password`.

This chapter's runnable command handles hashing and storage without HTTP prerequisites. For complete user models, schema validation, routes, migrations and account flows, continue with [account registration and recovery](/en/authentication/account-recovery). For login use [session authentication](/en/authentication/session-authentication); password verification alone does not create an authenticated identity. The application remains responsible for rate limiting, failed attempts, sessions, MFA and public error responses.

<a id="inject-the-service-through-the-constructor"></a>

## Verify a password

Call `await hashing.check(candidate, stored_hash)` in that order. Load `stored_hash` from the account's trusted credential record; do not accept it from the requester. The stored costs are used for verification even when the configured costs for new hashes have changed.

The command demonstrates action-method injection. For a reusable service, create `app/services/password_verifier.py` and inject the same contract into its constructor:

```python
"""Separate password verification from credential persistence."""

from orionis.hashing.contracts import IHashManager


class PasswordVerifier:
    """Verify a credential and propose an upgrade after a successful match."""

    def __init__(self, hashing: IHashManager) -> None:
        """Store the application's configured hashing manager.

        Parameters
        ----------
        hashing : IHashManager
            Service resolved by the application container.

        Returns
        -------
        None
            Store the dependency for subsequent checks.
        """
        self._hashing = hashing

    async def verify(
        self,
        candidate: str,
        stored_hash: str,
    ) -> tuple[bool, str | None]:
        """Verify a password and return any proposed replacement hash.

        Parameters
        ----------
        candidate : str
            Password submitted for the credential being checked.
        stored_hash : str
            Complete encoded hash retrieved from trusted credential storage.

        Returns
        -------
        tuple[bool, str | None]
            Match result and optional replacement for the caller to persist.
        """
        if not await self._hashing.check(candidate, stored_hash):
            return False, None
        if self._hashing.needsRehash(stored_hash):
            return True, await self._hashing.make(candidate)
        return True, None
```

The container can resolve `PasswordVerifier` when it appears as an injected dependency of an application command or action. Its `verify()` method is application code, **not** an added Orionis API. It performs the operations in the required order and returns a proposal without writing a user record.

| Return | Meaning | Caller responsibility |
| --- | --- | --- |
| `(False, None)` | Candidate did not match. | Reject the attempt; leave the credential unchanged. |
| `(True, None)` | Match and current policy. | Continue the application's authentication flow. |
| `(True, replacement)` | Match, but the stored policy differs. | Persist the replacement safely before completing the upgrade. |

Do not treat `needsRehash()` alone as evidence that the submitted password is correct. It also returns `True` for some unusable or foreign hashes. There is no `verifyAndRehash()` method in `Hash`, `IHashManager` or `IHasher`.

## Upgrade a hash through rehashing

You cannot upgrade a password by hashing its old hash. Generate the replacement from the **successfully verified candidate**. `needsRehash()` compares the format and costs against current policy: a policy difference can be either an increase or a decrease. Choose the target policy deliberately before rolling it out.

To observe each step in the current application command, create `app/console/commands/docs_try_password_rehash_command.py`:

```python
"""Exercise policy changes with synthetic credentials outside HTTP."""

from orionis.hashing import Argon2Hasher
from orionis.console.base import BaseCommand


async def main() -> None:
    """Check a policy upgrade using reduced costs reserved for this test.

    Returns
    -------
    None
        Print the verification and policy results without revealing hashes.
    """
    previous = Argon2Hasher(memory=32, threads=1, time=1)
    current = Argon2Hasher(memory=64, threads=1, time=2)
    candidate = "synthetic-password"
    stored = await previous.make(candidate)

    # Print only synthetic demonstration results through the CLI output stream.
    print(f"wrong_verifies={await current.check('wrong', stored)}")  # noqa: T201
    valid = await current.check(candidate, stored)
    # Print only synthetic demonstration results through the CLI output stream.
    print(f"previous_verifies={valid}")  # noqa: T201
    # Print only synthetic demonstration results through the CLI output stream.
    print(f"previous_needs_rehash={current.needsRehash(stored)}")  # noqa: T201
    if valid and current.needsRehash(stored):
        replacement = await current.make(candidate)
        # Print only synthetic demonstration results through the CLI output stream.
        print(f"replacement_verifies={await current.check(candidate, replacement)}")  # noqa: T201
        # Print only synthetic demonstration results through the CLI output stream.
        print(f"replacement_needs_rehash={current.needsRehash(replacement)}")  # noqa: T201


class DocsTryPasswordRehashCommand(BaseCommand):
    """Run the documented exercise in the configured application."""

    signature: str = "docs:try-password-rehash"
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
uv run orionis docs:try-password-rehash
```

```text
wrong_verifies=False
previous_verifies=True
previous_needs_rehash=True
replacement_verifies=True
replacement_needs_rehash=False
```

The deliberately tiny costs in this exercise are **only for synthetic test data**. Application code should use the configured manager and measured production costs. These concrete drivers do not read `.env` or `config/hashing.py` by themselves; their constructor arguments supply the policy. Await these helpers inside the native command action; no nested event loop is started.

### Persist a replacement without losing a concurrent password change

`PasswordVerifier.verify()` does not modify the account. Keep the credential snapshot you actually verified. In your repository, update only if the current credential or record version still matches that snapshot, and check whether the conditional update succeeded. If it lost a race to a password reset, reload and apply your authentication policy; do not unconditionally overwrite the newer password.

An unconditional `user.update({"password": replacement})` is insufficient for that guarantee. Hashing provides no transaction or account lock. The [query writes guide](/en/database/query-writes) explains conditional updates; the [native identity provider](/en/authentication/configuration-and-guards) verifies passwords but leaves automatic rehash persistence to application code.

For a concrete SQL example, the following helper assumes a booted database connection and an existing `users` table with unique `id` and complete string `password` columns. Adapt the names to the existing identity repository; the [account guide](/en/authentication/account-recovery) is a contract reference, not a prerequisite or instruction to create another account. It is not needed by `hash:demo`. Create `app/services/password_upgrade.py`:

```python
"""Persist credential upgrades only while the verified snapshot is current."""

from orionis.support.facades import DB


async def persist_password_upgrade(
    user_id: int,
    checked_hash: str,
    replacement: str,
) -> bool:
    """Replace a password hash with an exact conditional update.

    Parameters
    ----------
    user_id : int
        Unique account identifier from the trusted credential record.
    checked_hash : str
        Snapshot successfully verified before proposing the upgrade.
    replacement : str
        Complete replacement generated from the verified candidate.

    Returns
    -------
    bool
        Return true only when the matching credential row was updated.
    """
    updated = await (
        DB.table("users")
        .where("id", user_id)
        .where("password", checked_hash)
        .update({"password": replacement})
    )
    return updated == 1
```

Call it only when `PasswordVerifier.verify()` returned `(True, replacement)` with a non-`None` replacement, supplying the same `stored_hash` as `checked_hash`. Both conditions are part of one parameterized update: the helper returns `False` if the row disappeared or the password changed meanwhile. It does not claim that a previously verified snapshot is still a current login credential after losing that race. Ensure that the database compares stored hashes exactly (case-sensitive comparison), or use a dedicated record-version condition instead; algorithm labels must also be updated in the same conditional write when migrating algorithms.

<a id="use-the-facade"></a>

## Select a driver

Import `Hash` from `orionis.support.facades` in a booted application. `await Hash.make(...)`, `await Hash.check(...)` and `Hash.needsRehash(...)` use its default driver. The facade resolves the same singleton as injected `IHashManager`, rather than a separate policy.

| Selection | Behavior |
| --- | --- |
| `Hash.driver()` / `Hash.driver(None)` / `Hash.driver("")` | Return the configured default hasher. |
| `Hash.driver("argon2")` | Return the cached Argon2 hasher, generating Argon2id. |
| `Hash.driver("bcrypt")` | Return the cached bcrypt hasher without changing the default. |
| `Hash.getDefaultDriver()` | Return the configured name, `argon2` or `bcrypt`. |
| `Hash.getAlgorithm()` | Return the generated algorithm, `argon2id` or `bcrypt`. |

Explicit `driver(name)` calls require the canonical lowercase names. Unlike configuration normalization, `driver("ARGON2")` is not supported. A driver is cached by the manager after resolution, and each concrete backend is loaded when needed.

### Migrate bcrypt records to Argon2id

Set `HASH_DRIVER=argon2` for new credentials. An existing bcrypt record still requires bcrypt verification. In a mixed credential store, keep a trusted algorithm label alongside each hash, or determine the format from your own validated stored records. Never let a client choose the verifying algorithm or submit its own stored hash.

Create `app/services/stored_password_verifier.py` with this helper, called only after application boot:

```python
"""Verify stored algorithms before generating target-policy replacements."""

from typing import Literal

from orionis.support.facades import Hash


async def verify_stored_password(
    candidate: str,
    stored_hash: str,
    stored_driver: Literal["argon2", "bcrypt"],
) -> tuple[bool, str | None]:
    """Verify a known stored algorithm and propose a target-policy hash.

    Parameters
    ----------
    candidate : str
        Submitted password for the stored account.
    stored_hash : str
        Complete hash loaded from trusted credential storage.
    stored_driver : Literal["argon2", "bcrypt"]
        Algorithm label loaded from that same trusted record.

    Returns
    -------
    tuple[bool, str | None]
        Match result and replacement to persist with the target driver label.
    """
    verifier = Hash.driver(stored_driver)
    if not await verifier.check(candidate, stored_hash):
        return False, None
    if stored_driver == Hash.getDefaultDriver() and not Hash.needsRehash(stored_hash):
        return True, None
    return True, await Hash.make(candidate)
```

For a bcrypt-to-Argon2id migration, pass the old record's `stored_driver="bcrypt"` while `Hash.getDefaultDriver()` is `argon2`. After a match, the result contains a new Argon2id hash. Persist the new hash and its new driver label together using the conditional-write procedure above. A wrong password produces no replacement. A matching current-policy record of the target algorithm produces no unnecessary rewrite.

`Hash.check()` does not automatically try every driver. Compatible legacy bcrypt prefixes `$2a$`, `$2b$`, `$2x$` and `$2y$` are accepted; new bcrypt hashes use `$2b$`. The installed Argon2 backend can verify compatible Argon2i/Argon2d records, but new output is Argon2id. Always retain complete, valid encoded records.

## Complete configuration

The native configuration is present even if `config/hashing.py` is absent. To obtain the application template when needed, run `uv run orionis bootstrap:config hashing` and inspect the generated file. Do not overwrite an existing customized configuration. Both the template and the core entity read all five environment variables:

| Configuration | Environment | Default | Accepted values |
| --- | --- | --- | --- |
| `hashing.driver` | `HASH_DRIVER` | `argon2` | `argon2` / `bcrypt`; Python also accepts `Drivers` members. Configuration strings are stripped and normalized. |
| `hashing.argon2.memory` | `ARGON_MEMORY` | `65536` KiB | Integer `1..2**32 - 1`, with at least `8 * threads` KiB. |
| `hashing.argon2.threads` | `ARGON_THREADS` | `4` | Integer `1..2**24 - 1`, the number of lanes. |
| `hashing.argon2.time` | `ARGON_TIME` | `3` | Integer `1..2**32 - 1`, the number of passes. |
| `hashing.bcrypt.rounds` | `BCRYPT_ROUNDS` | `12` | Integer `4..31`, a base-two logarithmic work factor. |

The accepted upper bounds describe native representation limits, not feasible resource settings. The 65536 KiB default is 64 MiB **per operation in total**, before process/backend overhead; it is not 64 MiB multiplied by the lane count. Actual resource requirements also depend on the costs encoded in existing records and on all server processes.

Here is the complete application configuration, preserving environment overrides without `cast()`:

```python
"""Load password hashing policy from the application's environment."""

from dataclasses import dataclass, field

from orionis.environment import Env
from orionis.foundation.config.hashing import Argon2, Bcrypt, Drivers, Hashing


@dataclass(frozen=True, kw_only=True)
class BootstrapHashing(Hashing):
    """Configure password algorithms and their validated costs."""

    driver: Drivers | str = field(
        default_factory=lambda: Env.get("HASH_DRIVER", Drivers.ARGON2),
    )
    argon2: Argon2 | dict = field(
        default_factory=lambda: Argon2(
            memory=Env.get("ARGON_MEMORY", 65536),
            threads=Env.get("ARGON_THREADS", 4),
            time=Env.get("ARGON_TIME", 3),
        ),
    )
    bcrypt: Bcrypt | dict = field(
        default_factory=lambda: Bcrypt(rounds=Env.get("BCRYPT_ROUNDS", 12)),
    )
```

`BootstrapHashing`, `Argon2` and `Bcrypt` are frozen typed entities. Nested dictionaries are accepted and converted to those entities. Both algorithm configurations are validated, even if only one is the default. Costs reject booleans, floats and numeric strings that have not been converted into integers; the `int:` prefixes in the environment recipe make the intended types explicit.

The manager captures its configuration when resolved. Restart application processes after a policy change, and clear compiled bootstrap metadata if your deployment uses it (`uv run orionis optimize:clear`); rebuilding configuration does not rewrite existing hashes. It also does not mutate already resolved service instances.

## Per-operation options

If one operation needs different costs, use named `make()` options. For example, this helper explicitly chooses Argon2:

```python
"""Apply hashing costs to one operation without changing shared policy."""

from orionis.hashing.contracts import IHashManager


async def encode_password(hashing: IHashManager, password: str) -> str:
    """Generate an Argon2id hash with costs supplied to this call.

    Parameters
    ----------
    hashing : IHashManager
        Configured manager in a booted application.
    password : str
        Validated password to hash.

    Returns
    -------
    str
        Encoded Argon2id hash for the caller to persist.
    """
    return await hashing.driver("argon2").make(
        password,
        rounds=3,
        memory=65536,
        threads=4,
    )
```

| Option | Argon2 | Bcrypt |
| --- | --- | --- |
| `rounds` | Time cost, corresponding to `argon2.time`. | Bcrypt work factor. |
| `memory` | Total memory in KiB. | Ignored. |
| `threads` | Parallel lanes. | Ignored. |
| Omitted / `None` | Preserve that configured cost. | Preserve configured `rounds`. |

Overrides do not change the cached driver's defaults. A hash generated with different costs can immediately need rehash when compared against the configured policy.

### Setters and concrete classes

`Hash.setRounds(value)` modifies the shared default hasher and returns the manager. It changes time cost for Argon2 and work factor for bcrypt. Concrete `Argon2Hasher` additionally exposes `setMemory()` and `setThreads()`; concrete setters return that instance. Invalid combinations are rejected without changing the previous policy.

A cached driver is shared: a setter affects its other callers, and already running operations can finish with their earlier cost snapshot. Set global policy during startup. Prefer per-call overrides or an independent concrete driver for isolated work. Manager and facade do not expose `setMemory()`, `setThreads()` or `extend`; select the appropriate concrete driver or implement and bind the public contract when a custom service is required.

Use a dedicated instance for this policy test.

```python
from orionis.hashing import Argon2Hasher


async def check_costs(password: str):
    hasher = Argon2Hasher()
    hasher.setMemory(65536)
    hasher.setThreads(2)
    hasher.setRounds(3)
    digest = await hasher.make(password)
    return await hasher.check(password, digest)
```

## Operation reference

| Operation | Return | Notes |
| --- | --- | --- |
| `await make(value, *, rounds=None, memory=None, threads=None)` | `str` | Salted encoded output, not persisted automatically. |
| `await check(value, hashed)` | `bool` | Candidate first; stored complete hash second. |
| `needsRehash(hashed)` | `bool` | Synchronous policy inspection, not a password check. |
| `getAlgorithm()` | `str` | `argon2id` or `bcrypt`. |
| `setRounds(rounds)` | Same manager / driver | Mutates the selected shared default policy. |
| `driver(name=None)` | `IHasher`, or the concrete type for a literal supported name | Manager/facade only; no default switch. |
| `getDefaultDriver()` | `str` | Manager/facade only. |
| `await Hash.resolve()` / `await app.make(IHashManager)` | `IHashManager` | Explicit resolution in an initialized application. |

```python
from orionis.support.facades import Hash


async def current_policy():
    manager = await Hash.resolve()
    return manager.getDefaultDriver()
```

## Errors and verified behavior

| Situation | Behavior | What the application should do |
| --- | --- | --- |
| Wrong password, empty/foreign/rejected stored string | `check()` returns `False`; unusable hashes can make `needsRehash()` return `True`. | Reject without replacing the credential. |
| bcrypt password exceeds **72 UTF-8 bytes** | `make()` raises `ValueError`; checking an oversized candidate against a valid bcrypt record returns `False`. | Validate byte length for bcrypt; do not truncate or introduce an undocumented prehash. |
| Invalid config types / costs | Entities raise `TypeError` / `ValueError`. | Fix configuration before serving requests. |
| Invalid hasher constructor, setter or applicable override | `HashConfigurationException`. | Correct the policy; do not treat it as a bad password. |
| Unsupported explicit driver | `HashDriverNotSupportedException`. | Use a supported trusted algorithm label. |
| Missing backend | `MissingHashDependencyException`, with an installation hint. | Repair the environment; normal Orionis dependencies include both backends. |
| Hashing work queue full | `WorkQueueFullError`. | Apply an overload/admission policy; this is not a successful or failed password match. |

Public inputs are strings. Input type, encoding or other backend/executor failures can propagate; do not convert every exception into `False`. In particular, `"é" * 36` occupies 72 UTF-8 bytes, while `"é" * 37` occupies 74: a character-count validator alone does not enforce the bcrypt byte limit. Argon2 is the native choice for new credentials requiring a longer password policy.

Keep credential values and hashes out of logs, exception detail returned to clients and URLs/CLI arguments. A valid stored hash can encode expensive costs: accept it from trusted storage only. Use generic public authentication failures according to your authentication policy without hiding operational failures from internal monitoring.

<a id="hashing-worker-budget"></a>

## Bound concurrent password work

All default Argon2 and bcrypt instances share **two active calls and 14 pending calls per process**. The dedicated executor is separate from the event loop's default pool. Saturation raises `WorkQueueFullError` immediately; it does not lower hashing costs or turn queued work into extra free capacity.

Queued work can be cancelled before it starts. Cancellation of running native work waits for that work to finish, and its slot remains occupied until completion. An asyncio timeout is therefore not an immediate native-work termination guarantee. Count every server process and the native threads used by Argon2 when sizing capacity.

When this command owns a separate worker budget, pass the same `executor=` to both concrete drivers and close it after use. Save the following as `app/console/commands/docs_try_hash_pool_command.py`; its reduced costs are for this synthetic exercise only:

```python
"""Own a bounded executor for a application password hashing exercise."""

from orionis.hashing import Argon2Hasher, BcryptHasher
from orionis.support.concurrency import BoundedExecutor
from orionis.console.base import BaseCommand


async def main() -> None:
    """Check two drivers sharing a caller-owned worker budget.

    Returns
    -------
    None
        Print verification results and close the executor after use.
    """
    pool = BoundedExecutor(1, max_pending=0, name="password-demo")
    try:
        argon2 = Argon2Hasher(memory=32, threads=1, time=1, executor=pool)
        bcrypt = BcryptHasher(rounds=4, executor=pool)
        candidate = "synthetic-password"
        for hasher in (argon2, bcrypt):
            encoded = await hasher.make(candidate)
            # Print only synthetic demonstration results through the CLI output stream.
            print(f"{hasher.getAlgorithm()}={await hasher.check(candidate, encoded)}")  # noqa: T201
    finally:
        await pool.aclose()


class DocsTryHashPoolCommand(BaseCommand):
    """Run the documented exercise in the configured application."""

    signature: str = "docs:try-hash-pool"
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
uv run orionis docs:try-hash-pool
```

```text
argon2id=True
bcrypt=True
```

The example runs the calls sequentially through a shared executor; it is not a throughput benchmark. In a long-lived service create the pool once and close it on shutdown. The owner manages that lifetime; `executor` is not another `.env` hashing setting. See [executor cancellation and shutdown](/en/utilities/helpers/concurrency).

## Run the first demonstration

**Optional verification.** This is not a prerequisite for using the service above.

Use the existing application and its installed environment in [prepare the cryptography demo](/en/cryptography/encryption#crypto-demo). Work from its root. You do not need to run `crypto:demo` first; this hashing command is independent. Keep the current `APP_KEY` required by the application's other services, although the password hash itself does not use it.

Use the application's configured hashing policy. Do not change its default driver or costs for a demonstration. The command below uses that existing manager; its reported algorithm and policy details therefore follow the current configuration.

Create the directories used by this guide if they do not exist:

```shell
uv run python -c "from pathlib import Path; [Path(p).mkdir(parents=True, exist_ok=True) for p in ('app/console/commands', 'app/services', 'tools')]"
```

Create `app/console/commands/hash_demo.py` with this entire content. The default command directory is discovered automatically; preserve custom command paths if your bootstrap overrides them.

```python
"""Demonstrate password hashing through the application container."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory
from orionis.console.base import BaseCommand
from orionis.hashing.contracts import IHashManager


class HashDemoCommand(BaseCommand):
    """Check a synthetic password without exposing the credential record."""

    signature: str = "hash:demo"
    description: str = "Check password hashing and temporary persistence."
    timestamps: bool = False

    async def handle(self, hashing: IHashManager) -> int:
        """Persist and check a synthetic credential through the injected manager.

        Parameters
        ----------
        hashing : IHashManager
            Configured application password hashing service.

        Returns
        -------
        int
            Return zero after completing the demonstration.
        """
        candidate = "demo-password-Only-2026"
        encoded = await hashing.make(candidate)
        another = await hashing.make(candidate)

        with TemporaryDirectory(prefix="orionis-hash-demo-") as directory:
            path = Path(directory) / "credential.json"
            path.write_text(json.dumps({"password": encoded}), encoding="utf-8")
            stored = json.loads(path.read_text(encoding="utf-8"))["password"]

            self.writeLine(f"driver={hashing.getDefaultDriver()}")
            self.writeLine(f"algorithm={hashing.getAlgorithm()}")
            self.writeLine(f"stored_verifies={await hashing.check(candidate, stored)}")
            self.writeLine(f"wrong_verifies={await hashing.check('wrong', stored)}")
            self.writeLine(f"different_salts={encoded != another}")
            self.writeLine(f"needs_rehash={hashing.needsRehash(stored)}")

        return 0
```

Run it from the application root:

```shell
uv run orionis hash:demo
```

The expected output with the preceding settings is:

```text
driver=argon2
algorithm=argon2id
stored_verifies=True
wrong_verifies=False
different_salts=True
needs_rehash=False
```

The command writes only the encoded hash to a temporary JSON record, reads it back, checks the correct and incorrect candidates and removes its temporary directory on exit. The password is synthetic, the hash is not printed, and no account or login session is created. The temporary file illustrates what to persist; use your actual account repository for durable credentials, not a general-purpose shared JSON file.

The default provider supplies the `hashing` argument from its `IHashManager` annotation. Keep that annotation import available at runtime. You do not register a hasher yourself or create one for each request. Both backends are included through Orionis's normal `pwdlib[argon2,bcrypt]` dependency.

<a id="use-hashing-from-a-controller"></a>
<a id="validate-and-store-a-password"></a>
