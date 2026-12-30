---
title: "Env reference and configuration operations"
description: "Env API, file and process values, reloads, validators and key generation while preparing configuration."
editUrl: true
lastUpdated: false
---

Use `Env` for operations that need the current process environment or deliberately manage its dotenv source. The API works before bootstrap and in a running command or service. For business settings, prefer the configuration already resolved by `app.config()`: see the [complete reports example](/en/environment#reports-example). An environment mutation does not reconfigure an existing service.

This guide extends your **existing application**. Run commands from its root with its current environment. The runnable command changes one synthetic process variable and restores it; persistence is demonstrated only on a test-owned temporary file.

<a id="env-api"></a>
## Imports and contract

Import `Env` and `env` from `orionis.environment`. They are the package root exports. `Env` implements `IEnv` using class methods and delegates to the shared `DotEnv` singleton. You do not construct `Env()` or register a container binding. All operations are synchronous: do not add `await` to them, even in an asynchronous command handler.

`IEnv`, in `orionis.environment.contracts.env`, declares the same five methods; it does not introduce a second source. The tables below distinguish three separate states: the backing file on disk, its cached snapshot, and the current process environment (`os.environ`).

<a id="env-get"></a>
<a id="env-helper"></a>
## Read: Env.get() and env()

```text
Env.get(key: str, default: object | None = None) -> Any
env(key: str, default: object | None = None) -> Any
```

Both validate the exact key, read its **current process value**, and apply the [typing rules](/en/environment/typed-configuration). `env()` delegates to `Env.get()` and accepts those two arguments; it has no conversion argument. Public lookup and mutation names must match `[A-Z][A-Z0-9_]*`: the first character is an uppercase letter, followed by uppercase letters, digits, or underscores.

The default is returned unchanged only when the key is absent from the process. A present blank or null value can return `None`; an invalid recognized prefix such as `int:invalid` raises a conversion error. A default does not validate a configuration field's annotation or rescue malformed content. The operations command below demonstrates both forms of reading.

`Any` reflects the range of possible results. In `config/`, pass the result directly to the field. Orionis converts the environment value and the configuration entity validates the field when it is built.

```python
from orionis.environment import Env, env

print(Env.get("REPORT_LIMIT", 25), env("REPORT_LIMIT", 25))
```

<a id="env-set"></a>
## Write: Env.set()

```text
Env.set(
    key: str,
    value: object,
    type_hint: str | EnvironmentValueType | None = None,
    *,
    only_os: bool = False,
) -> bool
```

| Parameter | Meaning |
|---|---|
| `key` | Required validated name. |
| `value` | Required Python value to serialize. |
| `type_hint` | Optional, `None`. Select a typed prefix using an `EnvironmentValueType` member or a case-insensitive hint string such as `"INT"`. Surrounding spaces in hint names are not removed. |
| `only_os` | Keyword-only, `False`. Use `True` to update only the current process after initialization. |

Without a hint, serialization maps `None` to `null`, strips strings, writes booleans as `true`/`false`, numbers as text, and collections with `repr()`. Other objects use `str()`. Reading the result applies inference again; arbitrary object identity and type are not preserved.

With a hint, the validator accepts `str`, `int`, `float`, `bool`, `list`, `dict`, `tuple`, and `set`, then the selected converter enforces its own requirements. `None`, `Path`, and `bytes` are rejected on this path. Use compatible text for `path` or `base64`; see [conversion details](/en/environment/typed-configuration#caster-construction). An unknown hint string raises `RuntimeError`, unsupported value or hint types raise `TypeError`, and invalid conversions can raise `ValueError`.

The default operation persists the serialized value, updates the cached file entry, and publishes the value to `os.environ`. It returns `True` when finished. `only_os=True` leaves the file and snapshot unchanged **after initialization**: even a first process-only call can select, create, and load the backing file.

### Run a process-only operation

Save this complete command as `app/console/commands/environment_operations_command.py`, under the command path your application discovers. With the standard paths it needs no additional registration; otherwise use your project's existing command registration. Run it after implementing the file:

```python
"""Demonstrate process-only environment operations in the existing application."""

import os
from orionis.console.base import BaseCommand
from orionis.environment import Env, env
from orionis.environment.enums import EnvironmentValueType


class EnvironmentOperationsCommand(BaseCommand):
    """Inspect one synthetic process value and restore its original text."""

    signature: str = "docs:environment-operations"
    description: str = "Demonstrate process-only environment operations."
    timestamps: bool = False

    async def handle(self) -> int:
        """Demonstrate reads and mutations without persisting a setting.

        Returns
        -------
        int
            Zero after restoring the original process value.
        """
        key = "ORIONIS_DOC_OPERATIONS_LIMIT"
        original = os.environ.get(key)
        snapshot = Env.all()
        try:
            Env.set(key, 8, EnvironmentValueType.INT, only_os=True)
            self.writeLine(f"Process value: {env(key)}")
            self.writeLine(f"File snapshot unchanged: {Env.all() == snapshot}")
            Env.unset(key, only_os=True)
            self.writeLine(f"Absent default: {Env.get(key, 2)}")
        finally:
            if original is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = original
        return 0
```

```shell
uv run --no-sync orionis docs:environment-operations
```

Expected command output:

```text
Process value: 8
File snapshot unchanged: True
Absent default: 2
```

The `finally` block restores the original **raw text**, including a present empty string. Restoring through `Env.set()` would serialize it again. This command never writes a setting to the application's `.env`; it uses the singleton already selected by bootstrap. It does not call `reload()`, which could republish every file assignment. Keep process-wide temporary changes out of concurrent request handling.

<a id="env-unset"></a>
## Remove: Env.unset()

```text
Env.unset(key: str, *, only_os: bool = False) -> bool
```

By default this removes the entry from the file, snapshot, and process. With `only_os=True`, it removes only the process value; `all()` can still show the file entry, and reload can publish it again. A valid missing key also returns `True`, so the result does not prove that an entry previously existed. Invalid names raise `TypeError` or `ValueError`; file failures propagate. The command above demonstrates process-only removal, and the isolated test below exercises persistence.

```python
from orionis.environment import Env

key = "DOCS_REPORT_LIMIT"
if Env.get(key) is None:
    try:
        Env.set(key, 50, "int", only_os=True)
        print(Env.get(key), key in Env.all())
    finally:
        Env.unset(key, only_os=True)
```

<a id="env-all"></a>
<a id="inspect-the-file-envall"></a>
## Inspect the file snapshot: Env.all()

```text
Env.all() -> dict[str, Any]
```

This returns a fresh dictionary of parsed **cached file entries**. It does not enumerate `os.environ` or reread the disk. A process-only mutation can change `get()` while leaving `all()` unchanged. Nested collections are reparsed into fresh objects. A bare file key without `=` appears as `None` in this mapping and leaves an existing process value untouched during loading.

An invalid typed value can make conversion of the entire mapping fail. Avoid printing or logging `all()`: it includes credentials stored in the selected file. The command compares snapshots and prints only a boolean.

```python
from orionis.environment import Env

print("REPORT_LIMIT" in Env.all())
```

<a id="env-reload"></a>
## Reload: Env.reload()

```text
Env.reload() -> bool
```

Reload reads the **same selected file** and replaces its snapshot. Resolved file assignments overwrite process values with the same names unless publication is disabled. A successful call returns `True`. Removing a line externally and reloading drops it from `all()` but does not remove the old process entry; explicitly remove the process value when that is the intended operation.

`DotEnv.reload()` wraps failures in `RuntimeError`, which the facade propagates. An unreadable or invalid UTF-8 file, or an assignment that cannot enter the process, leaves the preceding snapshot in place. The facade returns `False` only if an `OSError` or `ValueError` reaches it directly, for example an inaccessible file during first initialization. Conversion errors may surface later during `get()` or `all()`.

Reload does not rebuild dataclasses, service instances, or compiled configuration files. Apply the application's [cache invalidation and restart workflow](/en/environment/compiled-configuration#refresh-compiled-configuration) to change settings used by existing application services. The following native test makes reload observable without applying it to the running application's source.

```python
from orionis.environment import Env

def reload_in_maintenance():
    if Env.reload():
        return Env.get("REPORT_LIMIT", 25)
    return None
```

<a id="dotenv-service"></a>
## DotEnv and file selection

```text
DotEnv(path: str | None = None) -> None
```

Import `DotEnv` from `orionis.environment.core.dot_env`. Its first **successful** initialization fixes one resolved path for the process. Without a path it uses `.env` in the current working directory at that moment. An explicit path expands `~` and resolves it. A missing file is created if its parent exists; parent directories are not created automatically.

Later constructors and all facade calls share the original instance and path. Calling `DotEnv("another.env")` from a booted command does not switch files. Select an explicit path before any facade call in a standalone process. In an application, keep the selection made by its bootstrap. The test below starts a fresh interpreter solely to own a disposable file.

`DotEnv` exposes instance methods `get`, `set`, `unset`, `all`, and `reload` with the same parameters and effects as the facade. Its `all()` annotation is `dict`; its `reload()` returns `True` or raises `RuntimeError`. A class-level `threading.Lock` coordinates access within one process. The API is synchronous and supplies no distributed lock or automatic runtime service reconfiguration.

```python
def show_project_name(app):
    return app.config("app.name")
```

### Loading, references, and the disabled switch

The UTF-8 file is parsed once with python-dotenv during initialization and reload. For `${NAME}` interpolation, earlier file assignments take precedence over values already in the process. A reference to a later file assignment can therefore use the process value that existed before loading. Bare `$NAME` is not expanded. The resolved values populate both the cache and the process. With `set()`, text containing a reference is published literally at once; a subsequent file reload evaluates that reference.

Set `PYTHON_DOTENV_DISABLED` in the process to `1`, `true`, `t`, `yes`, or `y`, ignoring case, **before loading** to skip automatic process publication. Initialization and reload still parse the file and fill the snapshot. Explicit `set()` and `unset()` still work. This switch does not disable interpolation or Orionis type conversion.

### Verify file operations through the native runner

Create `tests/environment/` in the existing application. Save this helper as `tests/environment/dotenv_probe.py`. It imports only the environment API and runs in a separate process; it never boots another application. Only its test-owned file receives persistent writes.

```python
# ruff: noqa: PLR2004, S101
# Keep expected fixture values visible in documentation assertions.
# Keep assertions in documentation verification commands and test helpers.
"""Exercise a disposable dotenv file in a fresh interpreter."""

import os
import sys
from pathlib import Path
from orionis.environment import Env, env
from orionis.environment.core.dot_env import DotEnv


def exercise_dotenv(path: Path) -> None:
    """Verify persistence, reloads, and process publication on an owned file.

    Parameters
    ----------
    path : pathlib.Path
        File inside the test-owned temporary directory.

    Returns
    -------
    None
        Complete the assertions without printing environment values.
    """
    mode = "ORIONIS_DOC_MODE"
    workers = "ORIONIS_DOC_WORKERS"
    os.environ["PYTHON_DOTENV_DISABLED"] = "0"
    os.environ[mode] = "process"
    path.write_text(
        "ORIONIS_DOC_MODE=file\n"
        "ORIONIS_DOC_LABEL=${ORIONIS_DOC_MODE}\n",
        encoding="utf-8",
    )
    service = DotEnv(str(path))
    assert env(mode) == "file"
    assert Env.all()["ORIONIS_DOC_LABEL"] == "file"
    assert DotEnv(str(path.with_name("unused.env"))) is service
    assert not path.with_name("unused.env").exists()

    assert Env.set(workers, 4, "INT")
    assert Env.set(workers, 8, "int", only_os=True)
    assert Env.get(workers) == 8
    assert Env.all()[workers] == 4
    assert Env.unset(workers, only_os=True)
    assert Env.get(workers, 2) == 2
    assert Env.all()[workers] == 4

    path.write_text("ORIONIS_DOC_WORKERS=int:6\n", encoding="utf-8")
    assert Env.all()[workers] == 4
    assert Env.reload()
    assert Env.get(workers) == 6
    assert mode not in Env.all()
    assert Env.get(mode) == "file"
    assert Env.unset(workers)
    assert workers not in Env.all()
    assert Env.get(workers, 2) == 2

    os.environ["PYTHON_DOTENV_DISABLED"] = "true"
    path.write_text("ORIONIS_DOC_MODE=disabled-file\n", encoding="utf-8")
    assert Env.reload()
    assert Env.all()[mode] == "disabled-file"
    assert Env.get(mode) == "file"
    assert Env.set(mode, "explicit", only_os=True)
    assert Env.get(mode) == "explicit"


if __name__ == "__main__":
    exercise_dotenv(Path(sys.argv[1]))
```

Save the native case as `tests/environment/test_operations.py`:

```python
# ruff: noqa: PT009, S603
# Keep the framework's native TestCase assertions.
# Run only the trusted local helper with the selected interpreter and owned path.
"""Verify dotenv persistence without changing the application's selected file."""

import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from orionis.test import TestCase


class TestEnvironmentOperations(TestCase):
    """Run file operations against a test-owned temporary file."""

    def testDisposableFile(self) -> None:
        """Verify the public API in a separate interpreter.

        Returns
        -------
        None
            Assert that the isolated helper finishes successfully.
        """
        helper = Path(__file__).with_name("dotenv_probe.py").resolve()
        with TemporaryDirectory() as directory:
            path = Path(directory) / "sample.env"
            result = subprocess.run(
                [sys.executable, "-I", "-B", str(helper), str(path)],
                cwd=directory,
                capture_output=True,
                text=True,
                timeout=15,
                check=False,
            )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "")
```

```shell
uv run --no-sync orionis tests --start-dir=tests/environment --no-panel
```

The case passes when every helper assertion succeeds and nothing is printed. It checks initial precedence and interpolation, fixed file selection, persistence versus process-only values, stale snapshots before reload, retained process entries after deleting file lines, and disabled publication. The parent application's singleton and environment remain unchanged. The temporary directory is removed when the case finishes.

### Failures, atomicity, and concurrency

Public operations validate keys with the strict uppercase format. Loading accepts dotenv names and, when publication is enabled, checks that keys are nonempty and contain neither `=` nor NUL. A serialized NUL value is rejected before mutation; Windows also checks that `KEY=VALUE` fits in 32,767 UTF-16 code units. Reload validates all assignments before publishing them, preventing an invalid later entry from publishing earlier ones.

Persistent writes use python-dotenv's same-directory temporary file and destination replacement. This protects the individual file rewrite; it is not a transaction spanning file, snapshot, and process, and there is no rollback for arbitrary later failures. File access errors propagate, and initialization can wrap other failures in `RuntimeError`. Coordinate other writers and external editors separately. Keep synchronous disk writes out of frequent event-loop operations.

<a id="environment-validators"></a>
## Key and hint validators

Both callables are exported from `orionis.environment.validators`:

```text
ValidateKeyName(key: str) -> str
ValidateTypes(
    *,
    value: str | float | bool | list | dict | tuple | set,
    type_hint: str | EnvironmentValueType | None = None,
) -> str
```

`ValidateKeyName` is a function alias. It returns a valid name unchanged and does not uppercase or trim it. Non-string input raises `TypeError`; an invalid format raises `ValueError`.

`ValidateTypes` is a callable instance that also accepts `int` at runtime. It returns a canonical hint, or the supported base type name when no hint is supplied. For example, `ValidateTypes(value="50", type_hint="INT")` returns `"int"`, and `ValidateTypes(value=["eu", "us"])` returns `"list"`. It does not convert the value or check whether numeric text is valid. Unknown hint strings raise `RuntimeError`; unsupported value or hint types raise `TypeError`. Use [EnvironmentCaster](/en/environment/typed-configuration#caster-construction) for conversion and `Env.get()` for ordinary reads.

```python
from orionis.environment.validators import ValidateKeyName, ValidateTypes

name = ValidateKeyName("REPORT_LIMIT")
hint = ValidateTypes(value="50", type_hint="INT")
print(name, hint)
```

<a id="environment-key-generator"></a>
## APP_KEY generation

```text
SecureKeyGenerator.generate(cipher: str | Cipher = Cipher.AES_256_GCM) -> str
```

Import `SecureKeyGenerator` from `orionis.environment.key.key_generator` and `Cipher` from `orionis.foundation.config.app.enums`. The generator uses `os.urandom` and returns text with a `base64:` prefix. `KEY_SIZES` contains these exact supported options:

| Cipher or exact text | Random bytes |
|---|---|
| `Cipher.AES_128_CBC` / `"AES-128-CBC"` | 16 |
| `Cipher.AES_256_CBC` / `"AES-256-CBC"` | 32 |
| `Cipher.AES_128_GCM` / `"AES-128-GCM"` | 16 |
| `Cipher.AES_256_GCM` / `"AES-256-GCM"` | 32 |

The default is `AES-256-GCM`. Unknown or differently cased cipher strings raise `ValueError`. The standalone generator retains CBC identifiers; application encryption and `APP_CIPHER` accept only authenticated GCM variants.

Generation alone persists nothing. The native `App` configuration entity generates and writes `APP_KEY` when its key is absent. Retain the existing key across restarts so stored ciphertext remains decryptable. For deliberate provisioning or rotation, use the [key:generate command](/en/console/built-in-application#command-key-generate) and the [encryption guide](/en/cryptography/encryption).

To verify generation without replacing or displaying the application's key, save this complete case as `tests/environment/test_keys.py` and run the same scoped test command above:

```python
# ruff: noqa: PT009, PT027
# Keep the framework's native TestCase assertions.
# Keep the framework's native TestCase exception assertions.
"""Check generated key sizes without changing APP_KEY."""

import base64
from orionis.environment.key.key_generator import SecureKeyGenerator
from orionis.foundation.config.app.enums import Cipher
from orionis.test import TestCase


class TestEnvironmentKeys(TestCase):
    """Validate generated keys entirely in memory."""

    def testCipherSizes(self) -> None:
        """Check every cipher and reject an unknown spelling.

        Returns
        -------
        None
            Assert the prefix, decoded sizes, and invalid-cipher error.
        """
        for cipher, size in SecureKeyGenerator.KEY_SIZES.items():
            with self.subTest(cipher=cipher.value):
                generated = SecureKeyGenerator.generate(cipher.value)
                self.assertTrue(generated.startswith("base64:"))
                raw = base64.b64decode(generated[7:], validate=True)
                self.assertEqual(len(raw), size)
        default = SecureKeyGenerator.generate()
        self.assertEqual(len(base64.b64decode(default[7:], validate=True)), 32)
        self.assertEqual(SecureKeyGenerator.KEY_SIZES[Cipher.AES_128_GCM], 16)
        with self.assertRaises(ValueError):
            SecureKeyGenerator.generate("aes-256-gcm")
```
