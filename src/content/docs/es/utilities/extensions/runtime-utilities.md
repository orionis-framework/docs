---
title: "Facades, fechas y utilidades del runtime"
description: "Resuelve fachadas de la aplicación y combina fechas, diagnósticos y patrones con ejemplos ejecutables."
editUrl: true
lastUpdated: false
---

Trabaja desde la raíz de tu **aplicación Orionis existente**, con su entorno y bootstrap actuales. Añade los archivos indicados únicamente si sus nombres están disponibles. Utiliza estos módulos desde un controlador o servicio de la aplicación activa. El dispatcher HTTP o CLI gestiona su ciclo de vida; los comandos de diagnóstico y tests nativos siguientes son comprobaciones opcionales.

Las referencias detalladas de [Workers](/es/utilities/helpers/workers) y [PerformanceCounter](/es/utilities/helpers/performance-counter) incluyen sus firmas, contextos e inyección. Los demás servicios mantienen sus guías de módulo.

## Conceptos principales

### Fachadas

Una fachada es un proxy a nivel de clase hacia un objeto resuelto por el contenedor de servicios de Orionis. Las importaciones son diferidas, por lo que importar `orionis.support.facades` no carga ansiosamente todos los subsistemas. Las implementaciones de runtime son deliberadamente pequeñas, mientras los archivos `.pyi` adyacentes exponen la API delegada a verificadores de tipos y editores.

La mayoría de las fachadas operan en todo el proceso. `Session` se resuelve en el ámbito de petición o ejecución activo. Durante una petición de página, la fachada `Inertia` resuelve el mismo servicio `IInertia` que la inyección de dependencias. Usa cada servicio dentro de su ámbito.

### Valores auxiliares

`Collection` aporta transformaciones fluidas alrededor de una lista. La mayoría de consultas devuelve una colección nueva; métodos explícitamente mutables como `push`, `put`, `forget`, `merge` y `transform` actualizan el objeto actual. `DotDict` permite acceso recursivo por atributos, `StdClass` almacena atributos dinámicos validados, `Stringable` es una subclase inmutable de `str` con operaciones fluidas, y `MISSING` diferencia un valor omitido de `None`.

```python
from orionis.support.types import Collection

jobs = Collection(["daily", "weekly", "monthly"])
print(jobs.forPage(1, 2).all())
for batch in jobs.chunk(2):
    print(batch)
```

### Entidades y estructuras

`BaseEntity` está pensado para combinarse con `@dataclass`. Serializa dataclasses anidados y campos enum mediante `toDict()` y describe tipos, valores predeterminados y metadatos mediante `getFields()`. `FreezeThaw` convierte recursivamente diccionarios en proxies de mapeo de solo lectura y secuencias en tuplas, con los límites de ciclos y referencias compartidas descritos en su referencia.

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

### Auxiliares transversales

`Singleton` implementa una instancia por clase concreta con una ruta de inicialización protegida por bloqueo. `Final` impide crear subclases. `PerformanceCounter` mide intervalos síncronos o asíncronos. `Workers` elige una cantidad de procesos a partir de límites en caché de CPU lógica y memoria total. `Parser.exception()` crea una representación estructurada y cacheada de una excepción. `Inspire` devuelve una cita elegida criptográficamente.

## API pública

### Fachadas

Importa las fachadas desde `orionis.support.facades`:

| Fachada | Área de servicio |
| --- | --- |
| `Application` | Contenedor y ciclo de vida de la aplicación. |
| `Auth` | Gestor de autenticación. |
| `Cache` | Almacenes y operaciones de caché. |
| `Catch` | Servicio de reporte de excepciones. |
| `Crypt` | Cifrado y descifrado. |
| `DateTime` | Utilidades autónomas de fecha, zona horaria, duración e intervalo. |
| `DB` | Constructor de consultas de base de datos. |
| [`Debug`](/es/utilities/helpers/debug) | Inspección de valores con `dump()` y `dd()`. |
| `Hash` | Hash de contraseñas y valores. |
| `Http` | Cliente HTTP saliente; no representa la petición entrante. |
| [`Inertia`](/es/inertia) | Renderizado de páginas y navegación durante la visita Inertia activa. |
| `Lang` | Traducción. |
| `Log` | Registro de eventos de texto con filtros de severidad. |
| `Mail` | Construcción y entrega de correo. |
| `Mcp` | Registro de servidores MCP y notificaciones. |
| `Queue` | Despacho, conexiones, workers y trabajos fallidos de colas. |
| `Reactor` | Ejecución de comandos de consola. |
| `Realtime` | Clientes de hubs y conexiones en tiempo real. |
| `Route` | Enrutamiento HTTP, WebSocket, MCP y de vistas. |
| `Schedule` | Comandos y callbacks programados. |
| `Schema` | Operaciones de esquema de base de datos. |
| `Session` | Estado de sesión local al ámbito. |
| `Storage` | Discos configurados del sistema de archivos. |
| `Test` | Motor de pruebas del framework. |
| `View` | Fábrica y renderizado de vistas. |

Salvo `DateTime`, estas clases obtienen su destino del contenedor. Consulta la documentación del módulo propietario para el contrato delegado completo.

Inspecciona solo datos de prueba locales. La rama de detención interrumpe deliberadamente la ejecución.

```python
from orionis.support.facades import Debug


def inspect_draft(draft, *, stop=False):
    if stop:
        Debug.dd(draft, show_types=True)
    else:
        Debug.dump(draft, show_types=True)
```

### Tipos y auxiliares

`ternary(condition, if_true, if_false)` de `orionis.support.helpers` devuelve el objeto seleccionado sin modificarlo. Python evalúa ambos argumentos antes de la llamada. Si solo debe ejecutarse la operación elegida, usa `build_preview() if preview else load_report()`.

```python
from orionis.support.helpers import ternary

draft = {"status": "draft"}
published = {"status": "published"}
assert ternary(True, draft, published) is draft
```

- `Collection(items=None)`: selección, mapeo, agrupación, agregación, paginación, serialización y protocolos de lista fluidos.
- `DotDict(mapping)`: acceso por clave y atributo; `export()` restaura diccionarios recursivamente y `copy()` copia profundamente los contenidos mutables.
- `StdClass(**kwargs)`: atributos dinámicos que rechazan nombres reservados o dunder; admite `fromDict`, `toDict`, `update` y `remove`.
- `Stringable(value)`: envoltorio inmutable y fluido de texto con utilidades de formato, coincidencia, reemplazo, codificación, hash, análisis, truncado y validación.
- `MISSING`: centinela falso cuya representación es `<MISSING>`.
- `BaseEntity`: `toDict()` y `getFields()` para entidades dataclass.
- `FreezeThaw.freeze()` / `thaw()`: conversiones recursivas inmutables/mutables.
- `PerformanceCounter`: `start`/`stop`, `astart`/`astop`, gestores de contexto y conversiones de duración.
- `Workers.setRamPerWorker()` / `calculate()`: cálculo de capacidad de procesos.
- `Parser.exception(error)`: produce un `ExceptionParser`; invoca `toDict()` para `error_type`, `error_message`, `error_code` y `stack_trace`.
- `Inspire.random()`: devuelve un mapeo `{"quote": ..., "author": ...}`.
- `Final` y `Singleton`: metaclases para clases finales y singleton.

## Ejemplos

### Medir una operación

Utiliza los contextos sync o async de [PerformanceCounter](/es/utilities/helpers/performance-counter) dentro del comando o servicio actual. Miden tiempo transcurrido; no crean un executor ni administran el trabajo medido. Esa guía incluye un comando completo y sus pruebas.

### Trabajar con fechas sin inicializar el contenedor

La clase `DateTime` no necesita resolver un servicio, pero en esta guía se utiliza desde la aplicación existente y conserva su reloj configurado. El servicio completo de la sección final calcula instantes y límites de calendario con zonas explícitas, sin cambiar `app.timezone`.

### Invocar una fachada respaldada por el contenedor

Resuelve el destino con `await Fachada.resolve()` antes de usar selectores síncronos cuyo proveedor diferido todavía podría no haber arrancado. El ejemplo completo resuelve `Application` y `Log`; no llama a `pin()` para reemplazar servicios compartidos. Una sesión requiere además su binding en un scope activo; no se obtiene iniciando otra aplicación.

Resérvalo para un servicio compartido por el proceso en un método asíncrono del proveedor.

```python
async def pin_shared_facade(facade):
    await facade.pin()
    return await facade.resolve()
```

## API de fechas y horas

Antes de crear la aplicación, `DateTime` usa UTC por defecto. Durante `create()`, Orionis aplica la zona horaria y el idioma configurados antes de registrar los providers eager. Consúltalos con `getTimezone()` y `getLocale()`. Operaciones como `startOfMonth(dt, tz)` convierten primero el instante a la zona elegida y calculan allí el límite del calendario. `parse()` y `fromDatetime()` interpretan una fecha sin zona como hora local en la zona elegida y convierten a ella una fecha con desplazamiento. `local()` usa la zona configurada de la aplicación y `naive()` devuelve un valor sin zona.

`formatLocal()` convierte el instante antes de formatear y aplica el locale configurado. `isToday()` compara fechas locales. `diffInDays()` y `diffInHours()` devuelven diferencias absolutas truncadas de tiempo transcurrido; un día de calendario que cruza un cambio horario no necesariamente dura 24 horas. `fromFormat()` y `formatLocal()` usan tokens Pendulum; `Stringable.toDate()` usa tokens strptime de Python. Fechas, unidades, locales o zonas inválidas propagan sus errores de validación.


| Firma | Resultado |
| --- | --- |
| `getTimezone() -> str` | Zona horaria configurada. |
| `getLocale() -> str` | Locale configurado. |
| `getZoneInfo() -> ZoneInfo` | ZoneInfo de la zona configurada. |
| `now(tz: str \| None=None) -> pendulum.DateTime` | Instante actual en la zona elegida. |
| `today(tz: str \| None=None) -> pendulum.DateTime` | Hoy a medianoche. |
| `tomorrow(tz: str \| None=None) -> pendulum.DateTime` | Mañana a medianoche. |
| `yesterday(tz: str \| None=None) -> pendulum.DateTime` | Ayer a medianoche. |
| `parse(date_string: str, tz: str \| None=None, *, strict: bool=True) -> pendulum.DateTime` | Analiza texto y convierte a la zona elegida. |
| `fromFormat(date_string: str, fmt: str, tz: str \| None=None, locale: str \| None=None) -> pendulum.DateTime` | Analiza con tokens de formato explícitos. |
| `local(year: int, month: int=1, day: int=1, hour: int=0, minute: int=0, second: int=0, microsecond: int=0) -> pendulum.DateTime` | Crea una fecha y hora en la zona configurada en la aplicación. |
| `naive(year: int, month: int=1, day: int=1, hour: int=0, minute: int=0, second: int=0, microsecond: int=0) -> pendulum.DateTime` | Construye sin información de zona. |
| `fromTimestamp(timestamp: float, tz: str \| None=None) -> pendulum.DateTime` | Convierte segundos Unix a una fecha. |
| `fromDatetime(dt: stdlib_datetime \| pendulum.DateTime, tz: str \| None=None) -> pendulum.DateTime` | Convierte datetime estándar o Pendulum. |
| `datetime(year: int, month: int=1, day: int=1, hour: int=0, minute: int=0, second: int=0, microsecond: int=0, tz: str \| None=None) -> pendulum.DateTime` | Construye en la zona elegida. |
| `duration(*, days: float=0, seconds: float=0, microseconds: float=0, milliseconds: float=0, minutes: float=0, hours: float=0, weeks: float=0, years: float=0, months: float=0) -> pendulum.Duration` | Construye una duración. |
| `interval(start: pendulum.DateTime, end: pendulum.DateTime, *, absolute: bool=False) -> pendulum.Interval` | Construye un intervalo entre fechas. |
| `startOf(unit: str, dt: pendulum.DateTime \| None=None, tz: str \| None=None) -> pendulum.DateTime` | Inicio de la unidad indicada. |
| `endOf(unit: str, dt: pendulum.DateTime \| None=None, tz: str \| None=None) -> pendulum.DateTime` | Final de la unidad indicada. |
| `startOfDay(dt: pendulum.DateTime \| None=None, tz: str \| None=None) -> pendulum.DateTime` | Inicio de día. |
| `endOfDay(dt: pendulum.DateTime \| None=None, tz: str \| None=None) -> pendulum.DateTime` | Final de día. |
| `convertToLocal(dt: str \| stdlib_datetime \| pendulum.DateTime) -> pendulum.DateTime` | Convierte a la zona configurada de la aplicación. |
| `formatLocal(dt: str \| stdlib_datetime \| pendulum.DateTime \| None=None, format_string: str='YYYY-MM-DD HH:mm:ss') -> str` | Formatea en la zona y locale configurados. |
| `startOfWeek(dt: pendulum.DateTime \| None=None, tz: str \| None=None) -> pendulum.DateTime` | Inicio de semana. |
| `endOfWeek(dt: pendulum.DateTime \| None=None, tz: str \| None=None) -> pendulum.DateTime` | Final de semana. |
| `startOfMonth(dt: pendulum.DateTime \| None=None, tz: str \| None=None) -> pendulum.DateTime` | Inicio de mes. |
| `endOfMonth(dt: pendulum.DateTime \| None=None, tz: str \| None=None) -> pendulum.DateTime` | Final de mes. |
| `startOfYear(dt: pendulum.DateTime \| None=None, tz: str \| None=None) -> pendulum.DateTime` | Inicio de año. |
| `endOfYear(dt: pendulum.DateTime \| None=None, tz: str \| None=None) -> pendulum.DateTime` | Final de año. |
| `addDays(dt: pendulum.DateTime, days: int) -> pendulum.DateTime` | Suma de días. |
| `addHours(dt: pendulum.DateTime, hours: int) -> pendulum.DateTime` | Suma de horas. |
| `addMinutes(dt: pendulum.DateTime, minutes: int) -> pendulum.DateTime` | Suma de minutos. |
| `diffInDays(dt1: pendulum.DateTime, dt2: pendulum.DateTime) -> int` | Diferencia absoluta truncada de días de 24 horas. |
| `diffInHours(dt1: pendulum.DateTime, dt2: pendulum.DateTime) -> int` | Diferencia absoluta truncada de horas. |
| `isWeekend(dt: pendulum.DateTime \| None=None) -> bool` | Comprueba sábado o domingo. |
| `isToday(dt: pendulum.DateTime) -> bool` | Compara fechas en la zona configurada. |
| `isFuture(dt: pendulum.DateTime) -> bool` | Comprueba si está en el futuro. |
| `isPast(dt: pendulum.DateTime) -> bool` | Comprueba si está en el pasado. |
| `isLeapYear(dt: pendulum.DateTime \| None=None) -> bool` | Comprueba si el año es bisiesto. |
| `isBirthday(dt: pendulum.DateTime, other: pendulum.DateTime \| None=None) -> bool` | Compara mes y día. |
| `closest(dt: pendulum.DateTime, *others: pendulum.DateTime) -> pendulum.DateTime` | Devuelve el candidato más próximo. |
| `farthest(dt: pendulum.DateTime, *others: pendulum.DateTime) -> pendulum.DateTime` | Devuelve el candidato más lejano. |
| `add(dt: pendulum.DateTime, *, years: int=0, months: int=0, weeks: int=0, days: int=0, hours: int=0, minutes: int=0, seconds: float=0, microseconds: int=0) -> pendulum.DateTime` | Suma unidades de calendario y tiempo. |
| `subtract(dt: pendulum.DateTime, *, years: int=0, months: int=0, weeks: int=0, days: int=0, hours: int=0, minutes: int=0, seconds: float=0, microseconds: int=0) -> pendulum.DateTime` | Resta unidades de calendario y tiempo. |
| `diff(dt1: pendulum.DateTime, dt2: pendulum.DateTime \| None=None, *, absolute: bool=True) -> pendulum.Interval` | Devuelve un intervalo entre fechas. |
| `diffForHumans(dt: pendulum.DateTime, other: pendulum.DateTime \| None=None, *, absolute: bool=False, locale: str \| None=None) -> str` | Describe la diferencia en lenguaje humano. |
| `next(dt: pendulum.DateTime, day_of_week: int \| None=None, *, keep_time: bool=False) -> pendulum.DateTime` | Siguiente día de semana seleccionado. |
| `previous(dt: pendulum.DateTime, day_of_week: int \| None=None, *, keep_time: bool=False) -> pendulum.DateTime` | Anterior día de semana seleccionado. |
| `average(dt1: pendulum.DateTime, dt2: pendulum.DateTime \| None=None) -> pendulum.DateTime` | Punto medio entre fechas. |
| `firstOf(dt: pendulum.DateTime, unit: str, day_of_week: int \| None=None) -> pendulum.DateTime` | Primera fecha de la unidad, opcionalmente en un día de semana. |
| `lastOf(dt: pendulum.DateTime, unit: str, day_of_week: int \| None=None) -> pendulum.DateTime` | Última fecha de la unidad, opcionalmente en un día de semana. |
| `nthOf(dt: pendulum.DateTime, unit: str, nth: int, day_of_week: int) -> pendulum.DateTime` | Enésima ocurrencia de un día de semana en la unidad. |

Para agrupar eventos por día local, interpreta primero la fecha de origen y después calcula el inicio del día. Una fecha sin desplazamiento pertenece a la zona seleccionada. El sufijo `Z` identifica un instante UTC que puede corresponder al día anterior en la zona local.


`DateTime.local()` y las operaciones de calendario usan `app.timezone`. En `America/New_York`, la hora local `2024-03-10 02:30` cae en el salto de primavera. Al convertir un `datetime` de Python con `DateTime.fromDatetime()`, `fold=0` se normaliza a `01:30-05:00` y `fold=1` a `03:30-04:00`. No existe un argumento `fold` en `DateTime.local()`. Un instante con desplazamiento explícito conserva su identidad al convertirlo.

Consulta el reloj configurado y normaliza las fechas importadas.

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

Elige los límites de un informe.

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

Compara un vencimiento con su recordatorio.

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

Localiza el segundo lunes del mes.

```python
from orionis.support.facades import DateTime

start = DateTime.datetime(2024, 2, 1)
print(DateTime.isLeapYear(start), DateTime.isBirthday(start, DateTime.today()))
print(DateTime.next(start, 0), DateTime.previous(start, 0))
print(DateTime.firstOf(start, "month"), DateTime.lastOf(start, "month"))
print(DateTime.nthOf(start, "month", 2, 0))
```

## Citas en consola

Si tu comando admite distintas fuentes de citas, anota la dependencia como `IInspire` de `orionis.support.inspirational.contracts`. La implementación proporciona el método síncrono `random() -> dict`. Registra tu implementación en un provider de la aplicación si la resuelves mediante ese contrato.

`Inspire(quotes=None)` usa el catálogo integrado. Conserva por referencia una lista personalizada no vacía; sus entradas deben incluir `quote` y `author`. `random()` devuelve un mapa con la cita; `printQuote(console)` la imprime mediante la `Console` recibida y devuelve `None`. Si la lista retenida queda vacía, utiliza la cita de respaldo.

```python
from orionis.support.inspirational import Inspire


def show_quote(console):
    source = Inspire()
    source.printQuote(console)
```

## Configuración

La zona indicada en `tz` se aplica a esa operación. Para cambiar la zona horaria de la aplicación, usa la [configuración en ejecución](/es/application/api#application-config).

`Workers` usa por defecto 0,5 GiB por worker. `setRamPerWorker()` cambia un presupuesto de clase para todo el proceso. `Inspire` admite una lista personalizada de mapeos con las claves obligatorias `quote` y `author`. Los demás tipos auxiliares no requieren configuración global.

```python
from orionis.support.system import Workers


class ExportPool(Workers):
    pass


ExportPool.setRamPerWorker(1.0)
print(ExportPool.calculate())
```

## Integración con Orionis

Usa fachadas en límites de aplicación —controladores, comandos, trabajos, listeners y proveedores— donde resulte útil acceder concisamente a un servicio configurado. Prefiere inyección por constructor dentro de servicios de dominio reutilizables cuando importen las dependencias explícitas y las pruebas aisladas.

El paquete diferido de fachadas evita importar todos los subsistemas al arrancar. Los stubs de tipos conservan la finalización estática alineada con los contratos reales de gestores. `BaseEntity`, `Collection` y `Stringable` también se usan en Orionis para ofrecer serialización y operaciones fluidas de valores coherentes.

```python
def register_service(app, contract, implementation):
    app.singleton(contract, implementation)


def finish_bootstrap(app):
    return app.create()
```

## Errores y casos límite

- Una fachada respaldada por servicios falla si su binding no está disponible o no existe un ámbito requerido activo.
- `DotDict.missing` devuelve `None`; usa comprobación de pertenencia cuando `None` sea un valor almacenado significativo.
- `StdClass` rechaza nombres dunder y nombres que colisionan con su API de clase.
- `Collection.chunk()` y `forPage()` rechazan tamaños no positivos; las operaciones con callbacks exigen objetos invocables.
- `FreezeThaw.freeze()` transforma diccionarios/listas/tuplas y conserva proxies existentes. Los ciclos solo de secuencias lanzan `ValueError`; otros objetos conservan su identidad.
- `PerformanceCounter` impide leer antes de completar una medición y mezclar métodos de inicio/parada síncronos y asíncronos.
- `Final` rechaza la herencia al crear la clase. `Singleton` ignora argumentos del constructor después de existir la primera instancia.
- Zonas horarias inválidas y entradas de fecha incompatibles producen errores de validación de `DateTime`/`pendulum`.
- `Workers.setRamPerWorker()` exige un valor finito, positivo y suficiente para representar al menos un byte.

## Rendimiento y concurrencia

Las importaciones de fachadas y sus exportaciones raíz son diferidas y cacheadas. `BaseEntity` cachea metadatos normalizados de campos por clase de entidad. `ExceptionParser` analiza una vez y devuelve su diccionario cacheado en llamadas posteriores. `DateTime` cachea instancias de `ZoneInfo` hasta que cambia su zona horaria.

`Singleton` serializa la primera construcción con un bloqueo por clase. Su acceso asíncrono usa el mismo constructor síncrono, por lo que debe ser breve. La construcción recursiva del mismo singleton lanza `RuntimeError`; una construcción fallida puede reintentarse. `FreezeThaw` recorre contenedores iterativamente. `Workers` cachea CPU y RAM total al importar.

`Collection` y los auxiliares mutables no están sincronizados. No mutues una misma instancia de forma concurrente sin coordinación en la aplicación.

## Compatibilidad

Estas utilidades requieren Python 3.14 o posterior. Los nombres públicos usan la convención camelCase de Orionis. Los archivos `.pyi` de fachadas proporcionan autocompletado y verificación de tipos para los métodos disponibles en los servicios que invocan. Los tokens de formato enviados a `DateTime.fromFormat()` siguen las convenciones de Pendulum, distintas de las de `datetime.strptime()`.

## Estructura del módulo

| Ruta | Responsabilidad |
| --- | --- |
| `entities/` | Serialización y metadatos de campos de `BaseEntity` para dataclasses. |
| `facades/` | Proxies diferidos de servicios y contratos públicos `.pyi`. |
| `formatter/` | Conversión de excepciones a diccionarios. |
| `helpers/` | Función de selección condicional `ternary`. |
| `inspirational/` | Proveedor y catálogo de citas. |
| `patterns/final/` | Metaclase `Final`. |
| `patterns/singleton/` | Metaclase `Singleton` segura entre hilos. |
| `performance/` | `PerformanceCounter` síncrono/asíncrono. |
| `structures/` | Conversiones recursivas `FreezeThaw`. |
| `system/` | Cálculo de workers según CPU/RAM. |
| `types/` | `Collection`, `DotDict`, `StdClass`, `Stringable` y `MISSING`. |

## Referencia y próximos pasos

[__init__.py](https://github.com/orionis-framework/framework/blob/1.x/orionis/support/facades/__init__.py) · [datetime.py](https://github.com/orionis-framework/framework/blob/1.x/orionis/support/facades/datetime.py) · [counter.py](https://github.com/orionis-framework/framework/blob/1.x/orionis/support/performance/counter.py) · [workers.py](https://github.com/orionis-framework/framework/blob/1.x/orionis/support/system/workers.py)

[Volver al índice del módulo](/es/utilities).

## Integración completa en la aplicación existente

Guarda este servicio y llama sus métodos desde un componente inyectado de tu aplicación. El comando y los tests siguientes son comprobaciones opcionales. Resuelve `Application` y `Log` sin cambiar los servicios compartidos, usa zonas explícitas para el cálculo, conserva la configuración del reloj y limita el diagnóstico de error a su tipo. No escribe caché ni archivos de negocio.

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

Debe informar identidad de aplicación y catálogo compartidos, `elapsed_hours: 51`, `final_label: "updated"`, `error_type: "ValueError"` y un inicio de día de Bogotá `2026-10-06T00:00:00-05:00`. La zona global mostrada en `timezone` depende de tu configuración.

`Final` impide herencia, no cambios en la instancia. `Singleton` conserva una instancia por clase y proceso e ignora argumentos posteriores; no equivale a `app.singleton()` ni es adecuado para estado de petición. Su constructor sigue siendo síncrono, incluso en su entrada awaitable; no coloques I/O bloqueante allí.

`Parser.exception(...).toDict()` devuelve el mismo diccionario cacheado y puede contener texto, rutas y código. El ejemplo publica solo `error_type`; no uses todo el resultado como error público. `Inspire` usa el catálogo suministrado sin registrar un servicio; para inyectar `IInspire`, registra tu implementación en el proveedor existente.

### Verificar el runtime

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

Los casos heredan de `orionis.test.TestCase`; ejecuta el comando desde la misma raíz. Los métodos seleccionados reciben inyección, no los hooks de preparación o limpieza. Si tu aplicación registra un comando propio llamado `tests`, utiliza `uv run orionis test` con los mismos argumentos.
