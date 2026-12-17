---
title: "Sentinel"
description: "Usa MISSING para distinguir valores omitidos de None, falso y otros valores explícitos."
editUrl: true
lastUpdated: false
---

Utiliza este helper dentro de los servicios y handlers de tu **aplicación Orionis existente**. Conserva el entorno, la configuración y el runtime actuales. Las operaciones de referencia siguientes actúan sobre valores que tu aplicación ya posee; los comandos y las pruebas del final son diagnósticos opcionales.

En una operación de actualización existente, obtén el campo opcional mediante `payload.get("note", MISSING)` después de validar el payload. Pasa ese valor al servicio: `note is MISSING` significa conservar la nota guardada, mientras que un `None` explícito puede significar borrarla si la aplicación admite null. El texto vacío sigue siendo un valor suministrado. Esta decisión pertenece al servicio que realiza la actualización, no al bootstrap ni a un requisito de CLI; la referencia siguiente y el diagnóstico opcional `apply_note` muestran la distinción completa.

Utiliza `MISSING` para distinguir un campo omitido de un valor explícito como `None`, `False` o una cadena vacía.

`MISSING` es un objeto marcador exportado que representa un valor omitido. Distingue esa ausencia de `None`, `False`, `0` y cadenas vacías explícitos. El título «Sentinel» nombra este patrón; no existe una clase pública `Sentinel` para instanciar.

## Importación y uso directo

Utiliza la importación pública del paquete y compara por identidad. Tanto un argumento predeterminado como una consulta de diccionario pueden mantener la distinción entre datos ausentes y datos explícitamente vacíos.

```python
# ruff: noqa: FBT003, S101
# Exercise the documented positional boolean arguments explicitly.
# Keep executable assertions in the documented reference checks.
from orionis.support.types import MISSING


def describe(value: object = MISSING) -> str:
    """Distinguish omitted input from explicitly supplied values.

    Parameters
    ----------
    value : object
        Value supplied for ``value``.

    Returns
    -------
    str
        Return the documented result.
    """
    return "omitted" if value is MISSING else "supplied"


assert describe() == "omitted"
assert describe(None) == "supplied"
assert describe(False) == "supplied"
assert describe(0) == "supplied"
assert describe("") == "supplied"
payload = {"name": None}
assert payload.get("name", MISSING) is None
assert payload.get("email", MISSING) is MISSING
```

## Inyección de dependencias

Importa y pasa `MISSING`, o úsalo como argumento predeterminado. Es un valor ya creado, no una clase concreta de servicio inyectable. No hay una dependencia `Sentinel` que resolver mediante un constructor y no se requiere iniciar el contenedor. El tipo de implementación `_MISSING_TYPE` es privado.

<a id="sentinel-method-repr"></a>

## `__repr__(self) -> str`

Devuelve exactamente la cadena `"<MISSING>"` sin modificar el marcador. El comportamiento heredado de `str()` también utiliza esta representación; el texto sirve para diagnóstico, no para serializar su identidad.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import MISSING

assert repr(MISSING) == "<MISSING>"
assert str(MISSING) == "<MISSING>"
```

<a id="sentinel-method-bool"></a>

## `__bool__(self) -> bool`

Siempre devuelve `False`. `not MISSING` es `True` y las condiciones toman la rama falsa. Esto no hace que el marcador sea igual a `False`, `None` ni cero. Una comprobación booleana no distingue todos los valores ausentes de los valores falsos explícitos; utiliza `is MISSING`.

```python
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
from orionis.support.types import MISSING

assert bool(MISSING) is False
assert not MISSING
assert ("present" if MISSING else "absent") == "absent"
assert MISSING is not False
assert MISSING != 0
assert MISSING is not None
```

<a id="sentinel-protocol-identity"></a>

## Identidad, igualdad y hash

La clase privada de implementación no redefine la igualdad ni el hash. Sus instancias usan igualdad por identidad y el hash normal de objeto, por lo que el marcador importado puede ser una clave de diccionario o un miembro de un conjunto. Importar `MISSING` repetidamente devuelve el mismo objeto. La clase de implementación no impone una construcción singleton: crear una instancia con `type(MISSING)` produce un objeto diferente con la misma representación. El código de la aplicación debe importar el marcador exportado.

```python
# ruff: noqa: FURB171, S101
# Exercise sentinel hashing and singleton-set membership explicitly.
# Keep executable assertions in the documented reference checks.
from orionis.support.types import MISSING
from orionis.support.types.sentinel import MISSING as SAME_MARKER

assert SAME_MARKER is MISSING
assert MISSING == SAME_MARKER
assert {MISSING: "absent"}[SAME_MARKER] == "absent"
assert MISSING in {MISSING}
another = type(MISSING)()
assert another is not MISSING
assert another != MISSING
assert repr(another) == repr(MISSING)
```

<a id="sentinel-protocol-copy-serialization"></a>

## Copia y serialización de Python

Las copias superficial y profunda y los ciclos de pickle conservan la identidad canónica de `MISSING` mediante sus métodos de copia y reducción. Puedes seguir comprobando `is MISSING` después. JSON no tiene representación integrada para este marcador y lanza `TypeError`; representa explícitamente la ausencia en ese límite.

```python
# ruff: noqa: S101, S301
# Keep executable assertions in the documented reference checks.
# Deserialize only the value serialized by this same trusted reference check.
import copy
import json
import pickle
from orionis.support.types import MISSING

for result in (
    copy.copy(MISSING),
    copy.deepcopy(MISSING),
    pickle.loads(pickle.dumps(MISSING)),
):
    assert result is MISSING
    assert repr(result) == "<MISSING>"
    assert bool(result) is False
try:
    json.dumps({"value": MISSING})
except TypeError:
    pass
else:
    message = "Expected TypeError"
    raise AssertionError(message)
```

El marcador no define otros métodos públicos, propiedades, operaciones de diccionario ni protocolo de iteración.

## Opcional: comprobar un caso sintético con un comando

Si quieres una comprobación aislada, añade este módulo completo solo cuando su ruta esté libre y el descubrimiento de comandos existente incluya ese directorio. Usa datos sintéticos mediante el despacho normal del CLI; no es necesario instalarlo para utilizar el helper en un servicio.

```python title="app/console/commands/helper_sentinel_command.py"
# ruff: noqa: S101
# Keep executable assertions in the documented reference checks.
"""Distinguish an omitted note from an explicitly empty note."""

from orionis.console.base import BaseCommand
from orionis.support.types import MISSING


def apply_note(
    record: dict[str, str | None], note: object = MISSING,
) -> dict[str, str | None]:
    """Return an updated record while preserving omitted input.

    Parameters
    ----------
    record : dict[str, str | None]
        Original record retained by the caller.
    note : object, optional
        Omitted marker, string or explicit None.

    Returns
    -------
    dict[str, str | None]
        New record with the note changed only when supplied.

    Raises
    ------
    TypeError
        If the supplied note is neither text nor None.
    """
    result = record.copy()
    if note is MISSING:
        return result
    if note is not None and (not isinstance(note, str)):
        message = "A supplied note must be text or None"
        raise TypeError(message)
    result["note"] = note
    return result


class SentinelReportCommand(BaseCommand):
    """Check omitted, explicit null and supplied text values."""

    signature: str = "docs:helper-sentinel"
    description: str = "Check omission-aware record changes."
    timestamps: bool = False

    async def handle(self) -> int:
        """Check omission without conflating it with falsy values.

        Returns
        -------
        int
            Return zero after checking the update rules.
        """
        original = {"note": "Keep"}
        assert apply_note(original) == original
        assert apply_note(original, None) == {"note": None}
        assert apply_note(original, "") == {"note": ""}
        assert original == {"note": "Keep"}
        self.writeLine("omission and explicit null are distinct")
        return 0
```

```shell
uv run orionis docs:helper-sentinel
```

El comando verifica datos de demostración propios y termina con código `0`. Los fragmentos de la referencia son operaciones independientes sobre valores locales: no sustituyen configuración ni cargan datos de una petición o de la base de datos. La prueba completa al final permite comprobar el contrato desde el runner nativo.

## Comprobar el contrato en la aplicación

Si quieres una comprobación de regresión automatizada, añade este módulo opcional a las pruebas existentes de la aplicación. No necesita otro contenedor ni conexiones externas. Su importación de `apply_note` procede del módulo de demostración opcional anterior; conserva esa fixture solo si decides ejecutar esta prueba.

```python title="tests/utility_value_docs/test_sentinel.py"
# ruff: noqa: FBT003, PT009, PT027, S301
# Exercise the documented positional boolean arguments explicitly.
# Keep the framework's native TestCase assertions.
# Keep the framework's native TestCase exception assertions.
# Deserialize only the value serialized by this same trusted reference check.
"""Verify the documented sentinel rules through the existing application."""

import copy
import pickle
from orionis.support.types import MISSING
from app.console.commands.helper_sentinel_command import apply_note
from orionis.test import TestCase


class TestSentinelHelper(TestCase):
    """Check ownership and boundary behavior of the helper."""

    def testDocumentedBehavior(self) -> None:
        """Check the helper's documented results and error cases.

        Returns
        -------
        None
            Complete the native assertions without external side effects.
        """
        original = {"note": "Keep"}
        self.assertEqual(apply_note(original), original)
        self.assertEqual(apply_note(original, None), {"note": None})
        self.assertEqual(apply_note(original, ""), {"note": ""})
        with self.assertRaises(TypeError):
            apply_note(original, False)
        self.assertIs(copy.deepcopy(MISSING), MISSING)
        self.assertIs(pickle.loads(pickle.dumps(MISSING)), MISSING)
```

```shell
uv run orionis tests --start-dir tests/utility_value_docs/test_sentinel.py --no-panel --verbosity 1
```
