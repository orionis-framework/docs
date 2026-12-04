# Datos y servicios, edición 1.10.3

La referencia es el tag `v1.10.3` del framework (`67444ea`), con el manual tomado de `c62e211`. Las rutas de código parten de la raíz del framework y las páginas de `src/content/docs/{en,es}`. Los cambios de caché y almacenamiento conservan las rutas y anclas. La matriz agrupa las fachadas con sus contratos para evitar duplicar la misma operación.

## Orden, evidencia y límites

1. Caché. Comparar manager, fachada, repositorio y contratos. Seguir la carga diferida y los drivers. Ejecutar la suite de caché y el ejemplo HTTP del índice.
2. Almacenamiento. Seguir las referencias de archivo hasta el driver y comprobar errores y cambios de estado en disco local y memoria.
3. Faker. Contrastar el catálogo con el stub, el proxy y el Faker fijado. Distinguir la disponibilidad en una locale del conjunto de locales soportadas.
4. Correo. Composición, transporte de archivos y resultado observable. Distinguir entrega local, aceptación SMTP y entrega en un buzón.
5. Database y ORM. Seguir consultas, transacciones, tipos, planes y modelos. Separar ejecución SQLite de generación SQL y de servidores externos.

| Superficie y origen | Página EN/ES | Discrepancia y acción | Evidencia de esta revisión | Estado |
| --- | --- | --- | --- | --- |
| Aplicación, `orionis/cache/cache_manager.py::CacheManager.set,get`, `orionis/cache/repository.py::CacheRepository.set,get`, fachada `Cache` | `cache.md` | El ejemplo escribe y vuelve a leer el resumen. Conservado. | Dos aplicaciones independientes con los bloques de controlador y ruta de cada idioma. Sendos GET ASGI a `/cache-example` devolvieron HTTP 200 y `{"products":42}` con el driver file. | Integración local |
| Extensión, `orionis/cache/contracts/{cache_manager,repository}.py::ICacheManager,ICacheRepository`, métodos `lock` y `rememberOnce` | `cache/api-reference.md` | Faltaba el comportamiento del segundo método en repositorios personalizados. Se corrigieron ambos idiomas. | Los cuerpos del contrato delegan en `store()`. Un repositorio con ambos métodos heredados y las demás operaciones implementadas lanzó `NotImplementedError` en ambas llamadas a través del manager. | Ejecutado |
| Aplicación, `orionis/storage/{disk,file}.py::Disk.move,File.moveTo`, `drivers/memory.py::MemoryStorageDriver.move` bajo `orionis/storage` | `storage/files-and-directories.md#file-moveto` | El manual decía que mover a la misma ruta destruía la entrada. Corregida la descripción en ambos idiomas. | En `Disk("memory", MemoryStorageDriver())`, se guardó `b"example"` y se movió a `reports/./item.txt` desde `reports/item.txt`. Ambos objetos conservaron el contenido y mover una ruta ausente a sí misma produjo `StorageFileNotFoundException`. | Ejecutado |
| Drivers, `orionis/storage/drivers/{azure,gcs,s3}.py::move` | `storage/files-and-directories.md#file-moveto` | Aclarada la comprobación de existencia en los movimientos a la misma ruta normalizada. | Se siguió la rama que comprueba `exists()` antes de retornar. La prueba `tests/storage/drivers/test_remote_regressions.py::testRemoteMoveToTheSamePathPreservesTheObject` utiliza dobles de los SDK. | Estático para servicios externos |
| Aplicación, `orionis/storage/disk.py::Disk.put` y `orionis/storage/file.py::File.path,size` | `storage.md` | Confirmada la respuesta del ejemplo HTTP en el disco local. | En ambos idiomas, POST ASGI a `/storage/reports` devolvió 200 con `{"path":"reports/42.txt","size":12}`; el archivo existía en el disco local temporal. | Integración local |
| Aplicación, `orionis/mail/{manager,pending}.py` y `orionis/mail/transports/file.py::FileTransport.send` | `mail.md` | Confirmado el ejemplo del transporte de archivos. | En ambos idiomas, POST ASGI a `/mail-preview` devolvió 200, estado `stored` e identificador. Se abrió el MIME del archivo publicado y se comprobó el destinatario, asunto y cuerpo. | Integración local |

## Reproducción

| Superficie y origen | Página EN/ES | Discrepancia y acción | Evidencia de esta revisión | Estado |
| --- | --- | --- | --- | --- |
| Aplicación y extensión, `orionis/orm/factories/fake.py::Fake.unique,optional,locales,random,setFormatter` | `faker.md#fake-unique` y anclas de cada miembro | Las firmas presentaban cuatro propiedades como llamadas. Se corrigió la notación y se precisaron los errores de registro de un formateador. | Con Faker 40.54.0 y semilla 7 se comprobó cada descriptor y su tipo de retorno, las dos variantes de nombre inválido, un valor no invocable y el resultado de llamar a un nuevo proveedor dinámico. | Ejecutado |
| Aplicación, `orionis/mail/pending.py::PendingMail.raw`, `orionis/storage/disk.py::Disk.put` y rutas API | `mail.md`, `storage.md` | Se indicaron el archivo de rutas y el efecto del prefijo de grupo. Se añadió un comando para emitir el POST desde una segunda terminal. | En Windows se arrancó `reactor serve --host 127.0.0.1 --port <disponible> --no-reload` con cada versión de los controladores. Se ejecutó el código de cliente Python de los cuatro ejemplos contra el puerto publicado. Los dos envíos devolvieron `stored` y ambos reportes midieron 12 bytes. Se usó el intérprete del entorno directamente; el prefijo `uv run` pertenece al proyecto consumidor. Un POST sin token en el grupo web, en lugar de API, produjo 419 como diagnóstico. | Integración local |
| Aplicación, `orionis/orm/query/base_builder.py::QueryBuilderBase.insert`, `orionis/database/connection.py::Connection.insert`, `orionis/database/compiler.py::SQLCompiler.supportsBatchInsert,compileInsert` | `database/query-writes.md#api-insert` | El texto garantizaba que se rechazaba incluso una clave desconocida presente solo en una fila posterior. Se retiró esa garantía, se documentó la posible pérdida de un campo y se explicó cómo agrupar escrituras por columnas. También se precisó el parámetro de `update()`. | Con una tabla SQLite temporal y el modelo `Note`, `[{"id":1},{"id":2,"body":"late"}]` insertó dos filas que conservaron el valor predeterminado de `body`. Una clave desconocida solo en la segunda fila también se omitió. Con `body` en la primera y ausente en la segunda, la operación lanzó `QueryException`. El script [insert_shapes.py](insert_shapes.py) repite el caso en SQLite en memoria. | Discrepancia del framework reproducida, documentada en 1.10.3 |
| Aplicación, `orionis/orm/query/{base_builder,builder,raw_builder}.py::clone,forPage,paginate,get` | `orm/collections-and-pagination.md#modelquerybuilder-paginate` | Faltaba explicar por qué volver a llamar a `get()` sobre el constructor usado en `paginate()` devuelve una sola página. Se añadió la alternativa con `clone()`. | Tres filas SQLite. Con constructores de tabla y modelo, paginar la copia devolvió la segunda fila y dejó tres en el constructor original. Paginar el original dejó una sola fila para su siguiente `get()`. | Integración local |

## Suites y discrepancia entre prueba y manual

En la exportación del tag se ejecutó con el entorno del lockfile `python -X utf8 -B reactor test --start-dir=tests/<módulo> --verbosity=1 --fail-fast=0 --no-panel`. Todos los procesos terminaron con código 0. Se contaron 298 PASSED en storage, 198 en mail, 509 en orm y 341 en database (1.346 en total). Faker pertenece a `orm/factories` y su catálogo tiene una comprobación independiente en el registro global.

`tests/database/test_compilation_regressions.py::testBatchInsertRejectsAnyUnknownColumnShape` pone las mismas claves inválidas en ambas filas. Esa prueba pasó. El caso que contradice la afirmación previa del manual introduce una clave únicamente en la segunda fila. La suite del núcleo y ese caso adicional prueban condiciones diferentes. El script reproducible recibe una exportación local de la etiqueta y utiliza solo una base SQLite en memoria:

```powershell
& $py -X utf8 -B audit/2026-12-04/data/insert_shapes.py $fuenteDelTag
```

La [matriz de elementos](../elementos.tsv) contiene los símbolos, rutas y candidatos de página en ambos idiomas; las dos tablas de este registro dan la evidencia de comportamiento para los elementos seleccionados. El [inventario de páginas](../paginas.tsv) y los resultados globales conservan los denominadores de las verificaciones compartidas. No se extrapola la prueba de un elemento a toda la referencia.

## Entorno de las pruebas HTTP

Las peticiones se ejecutaron en procesos nuevos, en una exportación temporal del tag que contenía únicamente archivos seguidos por Git. Se creó un `.env` a partir de `.env.example` con una clave nueva local. Los controladores y rutas se extrajeron de los dos bloques de cada página, se guardaron como módulos importables y se registraron con `Application(base_path=...).withRouting(api=...).create()`. Se hizo `await app.boot()`, se emitió la petición con `httpx.AsyncClient(transport=httpx.ASGITransport(app), ...)` y se cerró con `await app.aclose()`. Se ajustó la consola a UTF-8 en Windows para capturar el diagnóstico. No se usaron credenciales de ninguna aplicación existente.

En la exportación, `python -B reactor test --start-dir=tests/cache --verbosity=1 --fail-fast=0 --no-panel` emitió 238 resultados PASSED y terminó con código 0. El intérprete fue Python 3.14.6 del entorno del framework. Se comprobó `orionis.__file__` bajo la exportación y `VERSION == "1.10.3"`. Los dos probes de contratos y disco de memoria también se ejecutaron con el entorno creado a partir del lock de la etiqueta. Una prueba previa en la canalización cp1252 de Windows falló al imprimir el indicador visual del registro de peticiones; con `PYTHONUTF8=1` fue posible capturar la respuesta.

En una comprobación adicional se iniciaron procesos propios de Redis 5.0.14.1 y Memcached 1.6.8, cada uno en un puerto libre de loopback. Antes de conectar se verificaron PID y puerto. Redis se configuró sin RDB ni AOF; Memcached sin UDP. Con `CacheRepository` y los constructores reales de `orionis/cache/stores/{redis,memcached}.py` se comprobaron un diccionario JSON, la conservación de `None` al usar `remember` y `pull`, las lecturas y escrituras por lote, `lock`, el conflicto de `add`, la expiración real de una clave con TTL de un segundo y dos borrados sucesivos. Ambos servidores pasaron todas las aserciones. Se detuvieron los procesos y se retiraron sus directorios. El caso prueba un cliente y una instancia de cada servicio, sin inferir exclusión entre procesos ni alta disponibilidad. Las pruebas adicionales de colas y limitación HTTP se detallan en [automatización](../automation/README.md).

Los historiales de otras revisiones conservan sus fechas y condiciones originales. S3, Azure, GCS y entrega por un proveedor SMTP externo quedan sin validación en servicios reales de esta revisión. La suite y la compilación de ejemplos tampoco demuestran que todos los textos, idiomas o variantes de driver sean correctos.

## Recepción SMTP local

En inglés y español se ejecutó la variante SMTP del controlador de bienvenida. La [sonda de recepción](smtp_local.py) extrajo el controlador de `mail.md`, eligió `Mail.mailer("smtp")` como indica la guía y escribió la configuración loopback de `mail/configuration.md` con el puerto efímero del receptor. Cada ejecución arrancó la aplicación, invocó el controlador y recibió el mensaje en un servidor `aiosmtpd` 1.4.6 ligado a `127.0.0.1`.

En ambos idiomas el controlador devolvió `status="accepted"` y un `message_id` no vacío. El receptor contestó `250 message captured` y guardó los bytes recibidos durante `DATA`. Al analizar el MIME se comprobó el destinatario `ana@example.com`, el asunto `Welcome` y el texto plano `Welcome, Ana.`. La configuración, el archivo recibido y el proceso del receptor fueron temporales. La entrega a un buzón externo queda pendiente.

## Clasificación de candidatos

La [clasificación de superficie](superficie.tsv) revisa las 979 entradas inicialmente ambiguas de los paquetes `cache`, `database`, `mail`, `orm` (incluido Faker), `queues` y `storage`. Cada fila identifica el símbolo, la categoría, su justificación y una página disponible en ambos idiomas.

| Paquete | A · Aplicación | B · Extensión | C · Interna | D · Ambigua |
| --- | ---: | ---: | ---: | ---: |
| Cache | 34 | 20 | 2 | 0 |
| Database | 87 | 32 | 8 | 0 |
| Mail | 47 | 31 | 2 | 0 |
| ORM y fábricas | 215 | 235 | 0 | 0 |
| Queues | 35 | 27 | 2 | 0 |
| Storage | 74 | 128 | 0 | 0 |
| **Total** | **492** | **473** | **14** | **0** |

Se contrastaron contratos con las implementaciones y con la entrada que devuelve, consume o registra cada objeto. Por ejemplo, `DB.table` entrega `IRawQueryBuilder`, `StorageManager.extend` acepta una fábrica de `IStorageDriver` e `IQueueDriver.reserve` entrega la reserva que exigen `delete` y `release`. Se ejecutaron seis bloques adicionales extraídos del manual, uno por idioma para la compilación de un plan SQLite, la inspección de `ColumnOptions` y la serialización JSON de aiocache. Los recuentos de categorías describen destinatarios. Las tablas anteriores detallan qué operaciones se ejecutaron.

Las cuatro entradas de ORM que seguían ambiguas son de extensión en 1.10.3. El uso respaldado de `COLUMNLESS_WHERE_TYPES` y `SUPPORTED_OPERATORS` es la inspección de planes. `HasOneOrManyRelation` y `RelationsMixin` sirven como tipos de los objetos que produce el ORM. Las pruebas de clasificación cubren esas operaciones de lectura. [Casos y límites por símbolo](../ambiguas/orm.tsv)

## Cotejo individual pendiente al inicio de la última pasada

Las [1.148 filas individuales](../individual/datos.tsv) corresponden a las entradas A/B de estos seis paquetes seleccionadas en [pendientes-iniciales.tsv](../individual/pendientes-iniciales.tsv). Son 435 de ORM, 300 de almacenamiento, 115 de base de datos, 110 de correo, 94 de caché y 94 de colas. Cada entrada identifica una línea del manual por idioma y la comprobación realizada. Las cuatro decisiones D que quedaron fuera de aquella pasada se resolvieron después en la [revisión de superficie](../ambiguas/orm.tsv).

El [comprobador](../individual/comprobar_datos.py) usa el manifiesto inicial para seleccionar el trabajo y obtiene la declaración canónica y la página revisada de la matriz global. Comprueba la versión y los blobs Python importados. Para emparejar firmas examina los parámetros en orden, su modalidad y los valores predeterminados, y acota la página por paquete, clase o contrato, sección y ancla. Las filas de campos cotejan la anotación declarada y, cuando corresponde, los campos efectivos de la dataclass o del registro msgspec. Las pruebas de propiedades, enumeraciones, constructores y rutas concretas llevan su propio nivel y valores observados. Una firma cotejada solo acredita el aspecto declarado en su fila.

Para repetir desde el worktree del manual, el primer argumento debe señalar al repositorio Git que contiene el tag del framework. El comando acepta `--output <ruta>` para cotejar una copia sin sobrescribir el registro.

```powershell
$pythonRelease = Join-Path $env:TEMP 'orionis-release-67444ea-venv/Scripts/python.exe'
& $pythonRelease -X utf8 -B audit/2026-12-04/individual/comprobar_datos.py ../framework
```

### Discrepancias corregidas en ambos idiomas

| Guía | Cotejo y corrección |
| --- | --- |
| [Filtros EN](../../../src/content/docs/en/database/query-filters.md) y [ES](../../../src/content/docs/es/database/query-filters.md) | Las tablas de `whereColumn` y `orWhereColumn` atribuían a `first` el callback de un join. El argumento es una referencia de columna. Una prueba con los nombres cualificados `products.stock` y `products.reserved` comprobó ambos operandos, el operador y la combinación AND/OR del plan. |
| [Composición de correo EN](../../../src/content/docs/en/mail/composing-mail.md) y [ES](../../../src/content/docs/es/mail/composing-mail.md) | Se atribuía la declaración de `Recipients` a `orionis.mail.types`. El tipo se declara en `orionis.mail.entities.address`. Se verificó por identidad que `orionis.mail.types` lo reexporta. |
| [Fallos en colas EN](../../../src/content/docs/en/queues/failures-and-retries.md) y [ES](../../../src/content/docs/es/queues/failures-and-retries.md) | El contrato usa `failed_id` en `IFailedJobRepository.find` y `forget`. El repositorio nativo usa `failure_id`. Las dos firmas aceptaron el identificador por posición. Se documentó esa invocación común para consumidores de la interfaz. |
