---
title: "FreezeThaw"
description: "Convierte diccionarios y secuencias entre formas congeladas y mutables, con sus límites de referencias."
editUrl: true
lastUpdated: false
---

Utiliza este helper dentro de los servicios y handlers de tu **aplicación Orionis existente**. Conserva el entorno, la configuración y el runtime actuales. Las operaciones de referencia siguientes actúan sobre valores que tu aplicación ya posee; los comandos y las pruebas del final son diagnósticos opcionales.

En un servicio existente de instantáneas o reportes, llama a `FreezeThaw.freeze(source)` sobre los contenedores admitidos que pertenecen a esa operación. Entrega el resultado congelado a sus lectores y usa `FreezeThaw.thaw(snapshot)` cuando otra operación necesite una copia editable de los contenedores. Mantén el resultado dentro de ese flujo en lugar de sustituir la configuración de la aplicación. Los objetos no admitidos y los mapping proxies existentes conservan referencias compartidas, como se detalla abajo; congelar no valida ni serializa una respuesta.

## Importación y uso directo

Importa `FreezeThaw` desde `orionis.support.structures.freezer`; `orionis.support.structures` no lo reexporta. Sus operaciones públicas son estáticas y no necesitan instancia ni binding.

## Inyección de dependencias

Usa llamadas estáticas en el código habitual. Un constructor anotado explícitamente puede recibir una instancia concreta sin estado mediante el contenedor de la aplicación actual, pero esto no cambia la conversión ni su propiedad. No necesitas otro `Container` ni arrancar otra aplicación.

<a id="freezethaw-method-freeze"></a>

## `freeze(obj: object) -> object`

Los diccionarios admitidos pasan a `MappingProxyType`; listas y tuplas pasan a tuplas. Se recorren valores y elementos, mientras que las claves de diccionario se conservan. Los diccionarios vacíos pasan a proxies vacíos y las secuencias vacías a `()`. La fuente no se modifica.

Un mapping proxy existente se devuelve **sin cambios**, sin inspeccionar su contenido. Los sets y objetos arbitrarios también conservan su identidad. Es congelación de contenedores, no una garantía universal de inmutabilidad profunda: un set, objeto propio o valor mutable detrás de un proxy existente puede seguir compartido y mutable. Asignar sobre el proxy o tupla nuevos produce el `TypeError` de Python.

```python
from orionis.support.structures.freezer import FreezeThaw

limits = FreezeThaw.freeze({"reports": [10, 25]})
print(limits["reports"])
```

<a id="freezethaw-method-thaw"></a>

## `thaw(obj: object) -> object`

Los diccionarios y proxies pasan a diccionarios nuevos; listas y tuplas pasan a listas nuevas. Los descendientes admitidos se copian y sus referencias se reconectan. Las claves no cambian y los objetos no admitidos conservan identidad. Los mappings vacíos pasan a `{}`; las secuencias vacías a `[]`. Una tupla original no vuelve como tupla: la descongelación la convierte en lista.

<a id="freezethaw-boundaries"></a>

```python
from orionis.support.structures.freezer import FreezeThaw

limits = FreezeThaw.freeze({"reports": [10, 25]})
editable = FreezeThaw.thaw(limits)
editable["reports"].append(50)
print(editable, limits)
```

## Grafos compartidos y ciclos al congelar

Ambas conversiones conservan referencias repetidas de contenedores admitidos. `freeze()` también conserva ciclos que atraviesan diccionarios, incluidos ciclos mixtos de diccionario y lista. Un ciclo formado solo por listas y tuplas produce `ValueError`, porque las tuplas inmutables no pueden representarlo. `thaw()` conserva los ciclos al construir contenedores mutables. El recorrido es iterativo y evita los límites de profundidad de recursión de Python para esos grafos.

<a id="freezethaw-protocol-serialization"></a>

## Protocolos de Python y serialización

El helper no define protocolos propios de igualdad, hash, construcción, copia o serialización. Los resultados utilizan los protocolos nativos de sus contenedores. Un mapping proxy no se serializa directamente con JSON o pickle; `copy.copy()` y `copy.deepcopy()` también lo rechazan. Descongela primero y codifica solo si las claves y valores restantes son compatibles con el formato. No deserialices pickle de entradas no confiables.

Convertir no es serializar: objetos propios, sets o referencias cíclicas restantes pueden impedir JSON. Sus arrays no conservan identidad de objetos Python.

```python
import copy
from orionis.support.structures.freezer import FreezeThaw

snapshot = FreezeThaw.freeze({"limits": [10, 50]})
editable = FreezeThaw.thaw(snapshot)
print(copy.copy(editable), copy.deepcopy(editable))
```

## Opcional: comprobar un caso sintético con un comando

Si quieres una comprobación aislada, añade este módulo completo solo cuando su ruta esté libre y el descubrimiento de comandos existente incluya ese directorio. Usa datos sintéticos mediante el despacho normal del CLI; no es necesario instalarlo para utilizar el helper en un servicio.

```python title="app/console/commands/utility_freeze_command.py"
"""Exercise the runtime helper inside the existing Orionis application."""

import json
from orionis.console.base import BaseCommand
from orionis.support.structures.freezer import FreezeThaw


class UtilityFreezeCommand(BaseCommand):
    """Publish an editable copy of a supported container snapshot."""

    signature: str = "docs:utility-freeze"
    description: str = "Edit a container snapshot without changing the source list."
    timestamps: bool = False

    def handle(self) -> int:
        """
        Execute the documented operation in the existing application.

        Returns
        -------
        int
            Zero after completing the documented command.
        """
        source = {"items": ["summary"]}
        frozen = FreezeThaw.freeze(source)
        editable = FreezeThaw.thaw(frozen)
        if not isinstance(editable, dict):
            message = "The snapshot must contain a mapping."
            raise TypeError(message)
        editable["items"].append("daily")
        self.writeLine(json.dumps({"source": source, "editable": editable}))
        return 0
```

```shell
uv run orionis docs:utility-freeze
```

La fuente contiene solo `summary`; la copia editable también contiene `daily`.

## Comprobaciones nativas opcionales

Las pruebas siguientes son comprobaciones de regresión opcionales dentro de la aplicación actual. No forman parte de la preparación del runtime del helper.

Estas tres pruebas completas cubren referencias compartidas, ciclos, valores no admitidos y límites de serialización:

```python title="tests/utility_runtime_docs/test_freeze.py"
# ruff: noqa: PT009, PT027
# Preserve native TestCase assertions and explicit expected fixture values.
"""Exercise the runtime helper inside the existing Orionis application."""

import copy
import json
import pickle
from types import MappingProxyType
from orionis.support.structures.freezer import FreezeThaw
from orionis.test import TestCase


class TestUtilityFreeze(TestCase):
    """Verify supported container graphs and conversion boundaries."""

    def testSharedReferences(self) -> None:
        """
        Verify container copying and shared-reference preservation.

        Returns
        -------
        None
            Complete the assertions or documented operation.
        """
        shared = [1]
        source = {"first": shared, "second": shared}
        frozen = FreezeThaw.freeze(source)
        self.assertIs(frozen["first"], frozen["second"])
        self.assertIsInstance(frozen["first"], tuple)
        editable = FreezeThaw.thaw(frozen)
        self.assertIs(editable["first"], editable["second"])
        editable["first"].append(2)
        self.assertEqual(source["first"], [1])
        with self.assertRaises(TypeError):
            frozen["added"] = True

    def testCyclesAndUnsupportedValues(self) -> None:
        """
        Verify cycle handling and the limits of freezing.

        Returns
        -------
        None
            Complete the assertions or documented operation.
        """
        source = {}
        source["self"] = source
        frozen = FreezeThaw.freeze(source)
        self.assertIs(frozen["self"], frozen)
        editable = FreezeThaw.thaw(frozen)
        self.assertIs(editable["self"], editable)
        sequence = []
        sequence.append(sequence)
        with self.assertRaises(ValueError):
            FreezeThaw.freeze(sequence)
        mutable = []
        proxy = MappingProxyType({"items": mutable})
        self.assertIs(FreezeThaw.freeze(proxy), proxy)
        mutable.append("shared")
        self.assertEqual(proxy["items"], ["shared"])
        unsupported = {1, 2}
        self.assertIs(FreezeThaw.freeze(unsupported), unsupported)

    def testSerializationBoundary(self) -> None:
        """
        Verify that serialization requires a mutable container snapshot.

        Returns
        -------
        None
            Complete the assertions or documented operation.
        """
        frozen = FreezeThaw.freeze({"pair": (1, 2)})
        for encode in (json.dumps, pickle.dumps, copy.copy, copy.deepcopy):
            with self.subTest(encoder=encode), self.assertRaises(TypeError):
                encode(frozen)
        editable = FreezeThaw.thaw(frozen)
        self.assertEqual(json.loads(json.dumps(editable)), {"pair": [1, 2]})
```

```shell
uv run orionis tests --start-dir tests/utility_runtime_docs/test_freeze.py --no-panel --verbosity 1
```
