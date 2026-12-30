---
title: "Entidades y estructuras de datos"
description: "Define entidades, extras y snapshots con módulos completos y pruebas dentro de la aplicación."
editUrl: true
lastUpdated: false
---

<a id="flujos-de-trabajo-comunes"></a>
<a id="referencia-y-próximos-pasos"></a>

Trabaja desde la raíz de tu **aplicación Orionis existente**, con su entorno y bootstrap actuales. Añade los archivos indicados únicamente si sus nombres están disponibles. Utiliza estos módulos desde un controlador o servicio de la aplicación activa. El dispatcher HTTP o CLI gestiona su ciclo de vida; los comandos de diagnóstico y tests nativos siguientes son comprobaciones opcionales.

Utiliza dataclasses para resultados con campos conocidos. `BaseEntity` añade serialización y metadata, pero tu entidad define su validación. DotDict y StdClass se ajustan a claves dinámicas; una [Schema](/es/validation) sigue siendo el límite apropiado para entrada externa.

## Flujos comunes

```python
from orionis.support.types import DotDict

preferences = DotDict({"delivery": {"format": "csv"}})
draft = preferences.copy()
draft.delivery.format = "json"
print(preferences.export(), draft.export())
```

### Definir una entidad serializable

Añade este módulo completo. El hook valida el nombre; los demás campos siguen requiriendo las reglas que defina tu aplicación. Las anotaciones por sí solas no validan datos.

```python title="app/services/utilities_entities.py"
"""Model serializable application data and explicitly owned snapshots."""

from dataclasses import dataclass, field
from enum import Enum
from orionis.support.entities import BaseEntity
from orionis.support.structures.freezer import FreezeThaw
from orionis.support.types import DotDict, StdClass


class AccountState(Enum):
    """Identify the account states accepted by the example application."""

    ACTIVE = "active"


@dataclass(kw_only=True)
class AccountSummary(BaseEntity):
    """Describe a validated account using declared dataclass fields."""

    name: str
    state: AccountState = AccountState.ACTIVE
    tags: list[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        """
        Reject an empty or incorrectly typed account name.

        Returns
        -------
        None
            Retain the validated name and supplied application fields.

        Raises
        ------
        TypeError
            If the supplied name is not text.
        ValueError
            If the supplied name is blank.
        """
        if not isinstance(self.name, str):
            message = "Account name must be text"
            raise TypeError(message)
        if not self.name.strip():
            message = "Account name must not be blank"
            raise ValueError(message)


@dataclass(init=False, frozen=True)
class ReportOptions(BaseEntity):
    """Accept declared fields and explicitly allowed public extra keywords."""

    name: str


def entity_summary() -> dict[str, object]:
    """
    Build serializable entities and inspect their declared field metadata.

    Returns
    -------
    dict[str, object]
        Entity values, extra attributes and an independently thawed snapshot.
    """
    account = AccountSummary(name="Ada", tags=["admin"])
    options = ReportOptions(name="inventory", region="north")
    settings = DotDict({"delivery": {"format": "json"}})
    status = StdClass(active=True)
    status.update(role="reader")
    snapshot = FreezeThaw.freeze({"tags": account.tags})
    restored = FreezeThaw.thaw(snapshot)
    return {
        "account": account.toDict(),
        "declared_fields": [item["name"] for item in account.getFields()],
        "options": options.toDict(),
        "options_fields": [
            item["name"] for item in options.getFields(include_dynamic=True)
        ],
        "format": settings.delivery.format,
        "status": status.toDict(),
        "snapshot": restored,
    }
```

`@dataclass(kw_only=True)` genera el constructor de `AccountSummary`, que solo acepta sus campos declarados y ejecuta el hook. `toDict()` convierte `AccountState.ACTIVE` a `"active"`, serializa dataclasses y contenedores y copia las hojas restantes. No es un encoder universal de JSON y no admite grafos cíclicos.

### Conservar atributos propios de la aplicación

`ReportOptions` usa `init=False` para heredar el constructor keyword-only de `BaseEntity`. Inicializa campos y factories, almacena extras públicos y llama al hook. Por eso acepta `region="north"`. Los extras requieren `__dict__`; nombres privados, reservados, keywords o inválidos y campos `init=False` proporcionados por el usuario producen `TypeError`. `frozen=True` restringe asignaciones ordinarias, no congela profundamente los objetos almacenados.

`getFields()` describe campos, no sus valores actuales. `include_dynamic=True` añade extras con metadata `dynamic`. Describir defaults puede ejecutar sus factories: manténlas sin efectos externos.

### Usar datos orientados a atributos

En el mismo servicio, `DotDict` accede a `delivery.format` por atributos; una clave ausente puede devolver `None`, por lo que usa `MISSING` para distinguir ausencia. Las claves que coincidan con métodos de dict se consultan con corchetes. `DotDict.copy()` es profunda; `export()` no copia profundamente las listas. `StdClass.toDict()` es superficial y `update`/`remove` mutan devolviendo `None`.

### Congelar instantáneas de configuración

La instantánea del ejemplo convierte diccionarios/listas/tuplas con `FreezeThaw` y devuelve un mapping congelado; `thaw()` crea diccionarios y listas para el consumidor. Conserva referencias compartidas y ciclos que pasen por diccionarios, pero no ciclos de solo secuencias. Un `MappingProxyType` existente se considera congelado sin recorrer su contenido. Otros objetos, incluidos sets, conservan su identidad. Consulta la [referencia completa](/es/utilities/helpers/freeze-thaw) antes de prometer inmutabilidad de un grafo arbitrario.

Opcionalmente, comprueba el servicio de entidades con este comando de diagnóstico en la misma aplicación:

```python title="app/console/commands/utilities_entities_command.py"
"""Run the entity integration workflow inside the existing application."""

import json
from orionis.console.base import BaseCommand
from app.services.utilities_entities import entity_summary


class UtilitiesEntitiesCommand(BaseCommand):
    """Print serializable account and report settings."""

    signature: str = "docs:utilities-entities"
    description: str = "Inspect entity serialization and field metadata."
    timestamps: bool = False

    async def handle(self) -> int:
        """
        Print the owned entity workflow result.

        Returns
        -------
        int
            Zero after printing the serialized structures.
        """
        self.writeLine(json.dumps(entity_summary()))
        return 0
```

```shell
uv run orionis docs:utilities-entities
```

La salida contiene la cuenta con estado `active`, los extras de opciones, los campos `name/state/tags`, formato `json` y la instantánea de tags. Verifica también el rechazo del nombre vacío:

```python title="tests/utilities_docs/test_utilities_entities.py"
# ruff: noqa: PT009, PT027
# Keep the framework's native TestCase assertions and exception checks.
"""Verify the entities utility workflow through the existing application."""

from orionis.test import TestCase
from app.services.utilities_entities import AccountSummary, entity_summary


class TestUtilitiesEntities(TestCase):
    """Verify the documented entities integration."""

    def testEntities(self) -> None:
        """
        Serialize enum fields, extras and independently owned snapshots.

        Returns
        -------
        None
            Complete entity and field-metadata assertions.
        """
        result = entity_summary()
        self.assertEqual(result["account"], {
            "name": "Ada", "state": "active", "tags": ["admin"],
        })
        self.assertEqual(result["declared_fields"], ["name", "state", "tags"])
        self.assertEqual(result["options"], {
            "name": "inventory", "region": "north",
        })
        self.assertEqual(result["options_fields"], ["name", "region"])
        self.assertEqual(result["snapshot"], {"tags": ["admin"]})

    def testEntityValidation(self) -> None:
        """
        Reject a blank name using the entity's explicit validation hook.

        Returns
        -------
        None
            Complete the domain exception assertion.
        """
        with self.assertRaisesRegex(ValueError, "must not be blank"):
            AccountSummary(name=" ")
```

```shell
uv run orionis tests --start-dir tests/utilities_docs/test_utilities_entities.py --no-panel --verbosity 1
```

Los casos heredan de `orionis.test.TestCase`; ejecuta el comando desde la misma raíz. Los métodos seleccionados reciben inyección, no los hooks de preparación o limpieza. Si tu aplicación registra un comando propio llamado `tests`, utiliza `uv run orionis test` con los mismos argumentos.

## Referencia y siguientes pasos

[BaseEntity](https://github.com/orionis-framework/framework/blob/1.x/orionis/support/entities/base.py) · [DotDict](/es/utilities/helpers/dot-dict) · [StdClass](/es/utilities/helpers/std-class) · [FreezeThaw](/es/utilities/helpers/freeze-thaw)
