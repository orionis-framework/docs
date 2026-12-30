---
title: "Referencia de Env y operaciones de configuración"
description: "API de Env, archivo y proceso, recarga, validadores y generación de claves durante la preparación de configuración."
editUrl: true
lastUpdated: false
---

Utiliza `Env` para operaciones que necesitan el entorno actual del proceso o administran deliberadamente su archivo dotenv. La API funciona antes del bootstrap y dentro de un comando o servicio en ejecución. Para ajustes de negocio, prefiere la configuración ya resuelta por `app.config()`: consulta el [ejemplo completo de reportes](/es/environment#reports-example). Una mutación del entorno no reconfigura un servicio existente.

Esta guía amplía tu **aplicación existente**. Ejecuta los comandos desde su raíz con su entorno actual. El comando ejecutable modifica una variable sintética del proceso y la restaura; la persistencia se demuestra únicamente con un archivo temporal propiedad del test.

<a id="env-api"></a>
## Importaciones y contrato

Importa `Env` y `env` desde `orionis.environment`. Son las exportaciones del paquete raíz. `Env` implementa `IEnv` mediante métodos de clase y delega en el singleton compartido `DotEnv`. No construyas `Env()` ni registres un binding en el contenedor. Todas las operaciones son síncronas: no añadas `await`, incluso dentro de un handler de comando asíncrono.

`IEnv`, en `orionis.environment.contracts.env`, declara los mismos cinco métodos; no introduce otra fuente. Las tablas siguientes distinguen tres estados: el archivo de respaldo en disco, su snapshot en caché y el entorno actual del proceso (`os.environ`).

<a id="env-get"></a>
<a id="env-helper"></a>
## Leer: Env.get() y env()

```text
Env.get(key: str, default: object | None = None) -> Any
env(key: str, default: object | None = None) -> Any
```

Ambos validan la clave exacta, leen su **valor actual en el proceso** y aplican las [reglas de tipado](/es/environment/typed-configuration). `env()` delega en `Env.get()` y acepta esos dos argumentos; no tiene un argumento de conversión. Los nombres públicos para consultar y modificar deben coincidir con `[A-Z][A-Z0-9_]*`: la primera posición es una letra mayúscula, seguida de mayúsculas, dígitos o guiones bajos.

El default se devuelve intacto solo cuando la clave está ausente del proceso. Un valor vacío o nulo presente puede devolver `None`; un prefijo reconocido inválido, como `int:invalid`, produce un error de conversión. El default no valida la anotación de un campo de configuración ni corrige contenido inválido. El comando de operaciones siguiente demuestra ambas formas de lectura.

`Any` refleja los distintos tipos de resultado. En `config/`, pasa el valor directamente al campo. Orionis convierte el valor de entorno y la entidad de configuración valida el campo al construirse.

```python
from orionis.environment import Env, env

print(Env.get("REPORT_LIMIT", 25), env("REPORT_LIMIT", 25))
```

<a id="env-set"></a>
## Escribir: Env.set()

```text
Env.set(
    key: str,
    value: object,
    type_hint: str | EnvironmentValueType | None = None,
    *,
    only_os: bool = False,
) -> bool
```

| Parámetro | Significado |
|---|---|
| `key` | Nombre validado obligatorio. |
| `value` | Valor Python obligatorio que se serializará. |
| `type_hint` | Opcional, `None`. Selecciona un prefijo tipado mediante un miembro de `EnvironmentValueType` o texto como `"INT"`, sin distinguir mayúsculas. No se eliminan espacios alrededor del hint. |
| `only_os` | Solo por nombre, `False`. Utiliza `True` para actualizar únicamente el proceso actual después de inicializar. |

Sin hint, la serialización convierte `None` en `null`, recorta strings, escribe booleanos como `true`/`false`, números como texto y colecciones mediante `repr()`. Los demás objetos utilizan `str()`. La lectura vuelve a aplicar inferencia; no se conserva la identidad ni el tipo de objetos arbitrarios.

Con hint, el validador admite `str`, `int`, `float`, `bool`, `list`, `dict`, `tuple` y `set`; después, el conversor seleccionado impone sus requisitos. Esta ruta rechaza `None`, `Path` y `bytes`. Utiliza texto compatible para `path` o `base64`; consulta los [detalles de conversión](/es/environment/typed-configuration#caster-construction). Un hint de texto desconocido produce `RuntimeError`, los tipos de valor o hint no admitidos producen `TypeError`, y una conversión inválida puede producir `ValueError`.

La operación predeterminada persiste el valor serializado, actualiza la entrada del snapshot y publica el valor en `os.environ`. Devuelve `True` al terminar. `only_os=True` conserva el archivo y el snapshot **después de inicializar**: incluso una primera llamada que solo modifica el proceso puede seleccionar, crear y cargar el archivo de respaldo.

### Ejecutar una operación solo en el proceso

Guarda este comando completo como `app/console/commands/environment_operations_command.py`, dentro de la ruta de comandos que descubre tu aplicación. Con las rutas estándar no requiere registro adicional; en otro caso utiliza el registro existente del proyecto. Ejecútalo después de implementar el archivo:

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

Salida esperada del comando:

```text
Process value: 8
File snapshot unchanged: True
Absent default: 2
```

El bloque `finally` restaura el **texto original sin convertir**, incluida una cadena vacía presente. Restaurarlo mediante `Env.set()` volvería a serializarlo. Este comando nunca escribe un ajuste en el `.env` de la aplicación; utiliza el singleton ya seleccionado por el bootstrap. No llama a `reload()`, que podría volver a publicar todas las asignaciones del archivo. Evita cambios temporales globales del proceso durante la atención concurrente de peticiones.

<a id="env-unset"></a>
## Eliminar: Env.unset()

```text
Env.unset(key: str, *, only_os: bool = False) -> bool
```

Por defecto elimina la entrada del archivo, del snapshot y del proceso. Con `only_os=True`, elimina únicamente el valor del proceso; `all()` todavía puede mostrar la entrada del archivo, y una recarga puede publicarla de nuevo. Una clave válida ausente también devuelve `True`, por lo que el resultado no demuestra que existiera antes. Los nombres inválidos producen `TypeError` o `ValueError`; los fallos de archivo se propagan. El comando anterior demuestra la eliminación solo en el proceso y el test aislado siguiente comprueba la persistencia.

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
<a id="inspeccionar-el-archivo-envall"></a>
## Inspeccionar el snapshot del archivo: Env.all()

```text
Env.all() -> dict[str, Any]
```

Devuelve un diccionario nuevo con las **entradas del archivo en caché**, convertidas. No enumera `os.environ` ni relee el disco. Una mutación solo en el proceso puede cambiar `get()` y conservar `all()` intacto. Las colecciones anidadas se vuelven a convertir en objetos nuevos. Una clave del archivo sin `=` aparece como `None` en este diccionario y deja intacto un valor existente del proceso durante la carga.

Un valor tipado inválido puede hacer fallar la conversión del diccionario completo. Evita imprimir o registrar `all()`: incluye las credenciales almacenadas en el archivo seleccionado. El comando compara snapshots y solo imprime un booleano.

```python
from orionis.environment import Env

print("REPORT_LIMIT" in Env.all())
```

<a id="env-reload"></a>
## Recargar: Env.reload()

```text
Env.reload() -> bool
```

La recarga lee el **mismo archivo seleccionado** y reemplaza su snapshot. Las asignaciones resueltas del archivo sobrescriben valores del proceso con los mismos nombres, salvo que la publicación esté desactivada. Una llamada satisfactoria devuelve `True`. Eliminar una línea externamente y recargar la retira de `all()`, pero no elimina su entrada previa del proceso; retira explícitamente el valor del proceso cuando esa sea la operación deseada.

`DotEnv.reload()` envuelve los fallos en `RuntimeError`, que la fachada propaga. Un archivo ilegible o con UTF-8 inválido, o una asignación no publicable en el proceso, conserva el snapshot anterior. La fachada devuelve `False` solo si recibe directamente un `OSError` o `ValueError`, por ejemplo un archivo inaccesible durante la primera inicialización. Los errores de conversión pueden aparecer después, al llamar a `get()` o `all()`.

La recarga no reconstruye dataclasses, instancias de servicios ni archivos de configuración compilada. Aplica el [flujo de invalidación de caché y reinicio](/es/environment/compiled-configuration#refresh-compiled-configuration) de la aplicación para modificar los ajustes usados por servicios existentes. El siguiente test nativo permite observar la recarga sin aplicarla a la fuente de la aplicación en ejecución.

```python
from orionis.environment import Env

def reload_in_maintenance():
    if Env.reload():
        return Env.get("REPORT_LIMIT", 25)
    return None
```

<a id="dotenv-service"></a>
## DotEnv y selección del archivo

```text
DotEnv(path: str | None = None) -> None
```

Importa `DotEnv` desde `orionis.environment.core.dot_env`. Su primera inicialización **satisfactoria** fija una ruta resuelta para todo el proceso. Sin ruta utiliza `.env` del directorio de trabajo en ese momento. Una ruta explícita expande `~` y se resuelve. Si falta el archivo se crea cuando existe su directorio padre; los directorios padres no se crean automáticamente.

Los constructores posteriores y todas las llamadas de la fachada comparten la instancia y ruta originales. Llamar a `DotEnv("another.env")` desde un comando ya iniciado no cambia de archivo. Selecciona una ruta explícita antes de cualquier llamada de la fachada en un proceso independiente. En una aplicación, conserva la selección realizada por su bootstrap. El test siguiente inicia un intérprete nuevo únicamente para ser propietario de un archivo desechable.

`DotEnv` expone los métodos de instancia `get`, `set`, `unset`, `all` y `reload` con los mismos parámetros y efectos de la fachada. La anotación de `all()` es `dict`; `reload()` devuelve `True` o produce `RuntimeError`. Un `threading.Lock` de clase coordina el acceso dentro del proceso. La API es síncrona y no proporciona bloqueo distribuido ni reconfiguración automática de servicios en ejecución.

```python
def show_project_name(app):
    return app.config("app.name")
```

### Carga, referencias y desactivación

El archivo UTF-8 se analiza una vez con python-dotenv durante la inicialización y la recarga. En la interpolación `${NAME}`, las asignaciones previas del archivo tienen precedencia sobre valores ya presentes en el proceso. Por eso, una referencia a una asignación posterior del archivo puede utilizar el valor del proceso anterior a la carga. `$NAME` sin llaves no se expande. Los valores resueltos alimentan tanto la caché como el proceso. Con `set()`, el texto que contiene una referencia se publica literalmente de inmediato; una recarga posterior del archivo evalúa esa referencia.

Establece `PYTHON_DOTENV_DISABLED` en el proceso como `1`, `true`, `t`, `yes` o `y`, sin distinguir mayúsculas, **antes de cargar** para omitir la publicación automática en el proceso. La inicialización y la recarga siguen analizando el archivo y llenando el snapshot. Las operaciones explícitas `set()` y `unset()` siguen funcionando. Este interruptor no desactiva la interpolación ni la conversión de tipos de Orionis.

### Verificar operaciones de archivo con el runner nativo

Crea `tests/environment/` en la aplicación existente. Guarda este helper como `tests/environment/dotenv_probe.py`. Importa únicamente la API de entorno y se ejecuta en otro proceso; nunca inicia otra aplicación. Solo su archivo propiedad del test recibe escrituras persistentes.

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

Guarda el caso nativo como `tests/environment/test_operations.py`:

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

El caso pasa cuando se cumplen todas las aserciones del helper y no se imprime nada. Comprueba precedencia e interpolación iniciales, selección fija del archivo, persistencia frente a valores solo en el proceso, snapshots desactualizados antes de recargar, entradas del proceso retenidas al borrar líneas y publicación desactivada. El singleton y el entorno de la aplicación padre permanecen intactos. El directorio temporal se elimina al finalizar el caso.

### Fallos, atomicidad y concurrencia

Las operaciones públicas validan claves con el formato estricto en mayúsculas. La carga acepta nombres dotenv y, cuando la publicación está habilitada, comprueba que las claves no estén vacías ni contengan `=` o NUL. Un valor serializado con NUL se rechaza antes de modificar estados; Windows también comprueba que `KEY=VALUE` quepa en 32.767 unidades UTF-16. La recarga valida todas las asignaciones antes de publicarlas, evitando que una entrada posterior inválida publique las anteriores.

Las escrituras persistentes utilizan el archivo temporal en el mismo directorio y el reemplazo de destino de python-dotenv. Esto protege cada reescritura del archivo; no es una transacción entre archivo, snapshot y proceso, ni existe rollback ante fallos posteriores arbitrarios. Los errores de acceso al archivo se propagan y la inicialización puede envolver otros fallos en `RuntimeError`. Coordina por separado otros escritores y editores externos. Evita escrituras síncronas a disco en operaciones frecuentes del event loop.

<a id="environment-validators"></a>
## Validadores de claves y hints

Ambos callables se exportan desde `orionis.environment.validators`:

```text
ValidateKeyName(key: str) -> str
ValidateTypes(
    *,
    value: str | float | bool | list | dict | tuple | set,
    type_hint: str | EnvironmentValueType | None = None,
) -> str
```

`ValidateKeyName` es un alias de función. Devuelve intacto un nombre válido, sin convertirlo a mayúsculas ni recortarlo. Una entrada distinta de string produce `TypeError`; un formato inválido produce `ValueError`.

`ValidateTypes` es una instancia invocable que también admite `int` durante la ejecución. Devuelve un hint canónico, o el nombre del tipo base admitido cuando no se proporciona hint. Por ejemplo, `ValidateTypes(value="50", type_hint="INT")` devuelve `"int"`, y `ValidateTypes(value=["eu", "us"])` devuelve `"list"`. No convierte el valor ni comprueba si el texto numérico es válido. Los hints de texto desconocidos producen `RuntimeError`; los tipos de valor o hint no admitidos producen `TypeError`. Utiliza [EnvironmentCaster](/es/environment/typed-configuration#caster-construction) para convertir y `Env.get()` para lecturas habituales.

```python
from orionis.environment.validators import ValidateKeyName, ValidateTypes

name = ValidateKeyName("REPORT_LIMIT")
hint = ValidateTypes(value="50", type_hint="INT")
print(name, hint)
```

<a id="environment-key-generator"></a>
## Generación de APP_KEY

```text
SecureKeyGenerator.generate(cipher: str | Cipher = Cipher.AES_256_GCM) -> str
```

Importa `SecureKeyGenerator` desde `orionis.environment.key.key_generator` y `Cipher` desde `orionis.foundation.config.app.enums`. El generador utiliza `os.urandom` y devuelve texto con prefijo `base64:`. `KEY_SIZES` contiene estas opciones admitidas exactas:

| Cipher o texto exacto | Bytes aleatorios |
|---|---|
| `Cipher.AES_128_CBC` / `"AES-128-CBC"` | 16 |
| `Cipher.AES_256_CBC` / `"AES-256-CBC"` | 32 |
| `Cipher.AES_128_GCM` / `"AES-128-GCM"` | 16 |
| `Cipher.AES_256_GCM` / `"AES-256-GCM"` | 32 |

El valor predeterminado es `AES-256-GCM`. Los textos desconocidos o con otras mayúsculas producen `ValueError`. El generador independiente conserva los identificadores CBC; el cifrado de la aplicación y `APP_CIPHER` solo admiten variantes GCM autenticadas.

Generar por sí solo no persiste nada. La entidad nativa de configuración `App` genera y escribe `APP_KEY` cuando su clave está ausente. Conserva la clave existente entre reinicios para poder descifrar el contenido almacenado. Para aprovisionar o rotar deliberadamente utiliza el [comando key:generate](/es/console/built-in-application#command-key-generate) y la [guía de cifrado](/es/cryptography/encryption).

Para comprobar la generación sin reemplazar ni mostrar la clave de la aplicación, guarda este caso completo como `tests/environment/test_keys.py` y ejecuta el mismo comando de tests acotado anterior:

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
