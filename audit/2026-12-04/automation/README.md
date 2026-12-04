# Colas, consola y utilidades

Código de referencia `v1.10.3` (`67444ea`), manual `c62e211`, Windows y Python 3.14.6 del entorno fijado por `uv.lock`. Las rutas de Python se refieren al framework y las de página a `src/content/docs/{en,es}`. Se revisaron primero el recorrido SQLite de la cola y el cierre del manager, luego los generadores, el registro de comandos y las operaciones de fecha. Las páginas conservan sus rutas y anclas.

| Superficie | Código y página | Hallazgo y cambio | Evidencia de esta revisión |
| --- | --- | --- | --- |
| Aplicación, envío, reserva y ejecución | `orionis/queues/{job,manager,worker}.py::BaseJob,QueueManager.dispatch,Worker`, `drivers/database.py` bajo `orionis/queues`; `queues.md` | El archivo de salida podía quedar de una ejecución anterior. La guía requiere empezar sin worker, usar un ID nuevo y comprobar la línea completa. | Un proyecto nuevo por idioma. Se prepararon las tablas dos veces, se generó el job, se copiaron literalmente ruta, controlador y job, y se emitió un POST ASGI. La respuesta devolvió un UUID y 202. Se comprobó la ausencia del archivo antes del worker y los bytes de la línea después de ejecutar un worker de Reactor en **otro proceso**. Una segunda ejecución sin mensajes salió con código 0. |
| Ciclo de vida, `QueueManager.close()` | `orionis/queues/manager.py::close,_closeOwned`; `queues/manager-and-injection.md#manager-close` | El texto garantizaba que el cierre se detenía en cuanto fallase un recurso. Se documentó que se intentan los demás recursos y que la cancelación tiene prioridad. | Lectura de la acumulación de excepciones, selección de la primaria y prueba del manager. `testCloseAttemptsAllResourcesAndPreservesTheFirstError` y `testCancelledCloseDrainsOwnedResources` ejercitan el cierre con recursos controlados. Son pruebas del protocolo, independientes de un servidor Redis real. |
| Aplicación, comando registrado, inyección y argumentos | `orionis/console/base/command.py::BaseCommand`, `orionis/console/core/{reactor,loader}.py`; `console.md`, `console/creating-commands.md`, `console/command-routing.md` | Se conservaron los tres ejemplos, que funcionan con los archivos y la configuración de rutas indicados. | En ambos idiomas se generó `GreetCommand`. El comando simple imprimió `Hello, Ada!`. La ausencia del argumento devolvió 2. El comando con opciones imprimió dos saludos con `--times 2` y devolvió 2 para `--times 0`. El handler de ruta recibió la instancia de `Console` mediante inyección e imprimió el saludo. |
| Extensión, fachadas tipadas | `orionis/console/commands/make/{facade,_facade_contract}.py::MakeFacade,interface_replacements`, `orionis/container/facades/facade.py::Facade.resolve`; `console/built-in-generators.md#command-make-facade` | Faltaba el contrato del ejemplo y el resultado que debe obtener el desarrollador. Se añadió una clase importable con una propiedad y un método público y se precisó qué nombres reserva la fachada. | Se generaron los dos archivos en cada proyecto. El `.pyi` contiene `currency: ClassVar[str]`, `title(cls, sku: str) -> str` y `resolve()` anotado con el tipo del servicio. Tras registrar una instancia por el alias `app.catalog`, se resolvió el servicio y se comprobaron `USD` y `Product A`. El filtro de los cuatro nombres reservados se comprobó en el código del generador. |
| Aplicación, tiempo local, aritmética, formatos y cambios de hora | `orionis/support/facades/datetime.py::DateTime`; `utilities/extensions/runtime-utilities.md` | Los ejemplos existentes incluyen la diferencia entre un intervalo de horas y un día de calendario. Se conservaron. | Por idioma se ejecutaron 7 bloques autónomos y el bloque que necesita `APP_TIMEZONE=America/Bogota`, `APP_LOCALE=es`. Este último se ejecutó en un proyecto temporal, con el bootstrap de la etiqueta y su `.env`. Pasaron las 16 ejecuciones, incluidas las aserciones de pliegue horario, hora civil inexistente y `15 enero 2026 09:30`. |
| Aplicación, valores omitidos, estructuras y estimación de procesos | `orionis/support/types/sentinel.py`, `orionis/support/structures/freezer.py`, `orionis/support/system/workers.py`; `utilities/helpers/{sentinel,freeze-thaw,workers}.md` | Se conservaron los bloques autónomos con aserciones. | Por idioma se ejecutaron 5 bloques de Sentinel, 5 de FreezeThaw y 3 de Workers. Se verificaron 26 bloques. Las declaraciones de clases inyectables y los fragmentos de firma se excluyeron de este conteo. |

## Reproducción

En cada proyecto desechable de las pruebas de CLI se copiaron los directorios de la aplicación de ejemplo y `reactor` desde la exportación de la etiqueta. Se eligió SQLite local y la ruta de almacenamiento local en el propio `.env`. Se importó Orionis desde la exportación mediante el entorno del lockfile. Los ejemplos españoles e ingleses se probaron en proyectos separados.

```powershell
python -X utf8 -B reactor queue:migrate
python -X utf8 -B reactor make:job process_record
# Copiar el job, ruta y controlador de queues.md. Enviar POST /records/17/process.
python -X utf8 -B reactor queue:work database --queue default --stop-when-empty
python -X utf8 -B reactor make:console-command greet --signature app:greet
# Sustituir el archivo generado por el ejemplo de console.md.
python -X utf8 -B reactor app:greet Ada
# Sustituirlo por el ejemplo con opciones de console/creating-commands.md.
python -X utf8 -B reactor app:greet Ada --times 2
python -X utf8 -B reactor app:greet Ada --times 0
# Copiar el handler invocable de console/command-routing.md en routes/console.py.
python -X utf8 -B reactor app:greet-route Ada
# Guardar primero el ejemplo Catalog de console/built-in-generators.md.
python -X utf8 -B reactor make:facade catalog --accessor app.catalog --contract app.services.catalog.Catalog
```

La prueba acotada `python -X utf8 -B reactor test --start-dir=tests/queues/test_manager.py --verbosity=2 --no-panel` devolvió 0. Forma parte de la suite de colas del informe global y no debe sumarse de nuevo. La existencia de un método en el inventario no acredita por sí misma su ejecución ni la revisión de cada párrafo que lo mencione.

## Redis real para colas y limitación HTTP

En Windows se inició una instancia nueva de Redis 5.0.14.1 en `127.0.0.1:15891`, con credencial efímera, RDB y AOF desactivados, y directorio temporal. Antes de las pruebas se verificaron mediante `INFO server` su PID y el puerto, y mediante `CONFIG GET` ambos ajustes de persistencia. Los procesos recibieron las variables `ORIONIS_QUEUE_REDIS_{HOST,PORT,DB,PASSWORD}` y `ORIONIS_HTTP_REDIS_{HOST,PORT,DB,PASSWORD}` apuntando a esa instancia. Al terminar se detuvo el proceso propio y se retiró el directorio. La contraseña no quedó en este registro.

| Comando con el intérprete del lockfile | Resultado |
| --- | --- |
| `python -X utf8 -B reactor test --start-dir=tests/queues/drivers/test_redis_integration.py --verbosity=1 --fail-fast=0 --no-panel` | 14 pasaron, 0 omitidas. Código 0. |
| `python -X utf8 -B reactor test --start-dir=tests/http/layer/store/test_redis_rate_limit_integration.py --verbosity=1 --fail-fast=0 --no-panel` | 4 pasaron, 0 omitidas. Código 0. |

Estas 18 pruebas reemplazan las omisiones del primer pase en los recuentos de cobertura del entorno. La prueba de la cola por HTTP con el job de las páginas EN/ES sigue correspondiendo a SQLite. Las reservas Redis utilizaron el cliente y el servidor reales con el reloj controlado por la suite para probar las condiciones de expiración.
