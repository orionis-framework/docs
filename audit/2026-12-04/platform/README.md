# Clasificación de plataforma

Se cruzaron 917 filas D del inventario de Orionis 1.10.3 (tag `67444ea5`). [superficie.tsv](superficie.tsv) vincula cada decisión con el registro, contrato, implementación o ejemplo que la justifica. Cuando existe, identifica una prueba de la etiqueta que importa el módulo. Esa prueba sirve de referencia para la familia sin atribuir una ejecución individual a cada miembro.

| Componente | Candidatos revisados |
| --- | ---: |
| Consola, argumentos, comandos y tareas | 441 |
| Utilidades de support y fachadas | 365 |
| Manejo de fallos | 44 |
| Pruebas | 24 |
| Logging | 23 |
| Entorno | 20 |

En el primer corte, 765 entradas se clasificaron como aplicación, 119 como extensión y seis como implementación interna. Las seis internas pertenecían a `IHTTPRequestPrinter`. El kernel HTTP construye y retiene `HTTPRequestPrinter`, configura su salida y controla sus tiempos. Las dataclasses globales de configuración se tratan en el inventario de configuración independiente.

## Resolución de los contratos de consola y soporte

Las 27 filas que quedaron inicialmente como D se clasificaron como C al verificar cómo las consume el framework. Las sondas recorrieron el contenedor, las implementaciones concretas y las operaciones que sí recibe una aplicación. La matriz de plataforma contiene ahora 770 entradas A (incluidas cuatro del formateador incorporadas en la revisión), 119 B y 33 C. [Evidencia individual y pruebas del tag](../ambiguas/README.md)

| Contrato | Filas revisadas | Evidencia decisiva en 1.10.3 |
| --- | ---: | --- |
| `ILoader` | 5 | Al enlazar otro `ILoader` en una aplicación, Reactor conservó su `Loader` concreto. |
| `IExecutor` e `IHelpCommand` | 4 y 3 | Reactor utiliza `Executor` y el método estático `HelpCommand.printActions`. Las pruebas contrastaron cada operación con los ABC y el comportamiento del comando. |
| `IVarDumper` | 13 | Las operaciones se ejecutaron sobre `VarDumper`. La fachada `Debug` resuelve el contrato registrado `IDumper`. |
| `IExceptionParser` | 2 | `Parser.exception()` construye y devuelve `ExceptionParser` concreto. El consumidor puede llamar `toDict()` sobre ese resultado. |

## Cuatro precisiones en el manual

Se modificaron tres rutas en ambos idiomas. La validación se ejecutó en Windows con Python 3.14, una copia temporal de Blank `ce858802`, el núcleo 1.10.3 y datos ficticios.

- **`console/commands-and-arguments`.** Un comando declaró `Argument(name_or_flags="--count", default="ordinary", extra={"default":"override"})`. Tanto su primera ejecución como una segunda en otro proceso con la caché existente produjeron `override`. `storage/framework/bootstrap/commands` retuvo `extra` en JSON y su fecha de modificación no cambió durante la segunda ejecución. Con `--count 4` el resultado fue `4`.
- **`console/scheduler-listeners`.** Se comprobó que `BaseTaskListener` implementa `IBaseTaskListener`. Los siete métodos abstractos del contrato disponen de una implementación asíncrona en la base. Todas devolvieron `None` al recibir una entidad `TaskEvent`.
- **`exceptions/policies-and-reference`, `report`.** Con el logger real de la aplicación y un handler en memoria se observaron dos `DeprecationWarning`. Para `ValueError`, `await handler.report(exception, log)` emitió un mensaje y devolvió `Throwable`. Un `KeyError` incluido en `dont_catch` devolvió `None` y no añadió mensajes.
- **`exceptions/policies-and-reference`, `correlation_id`.** En una operación con dos capturas, ambos contextos heredaron el mismo `correlation_id`, mantuvieron `event_id` diferentes y conservaron el identificador del primer incidente como `parent_event_id` del segundo.

## Cruce adicional de configuración HTTP

La captura anterior dejaba `HTTPProxies.trusted_proxies` sin página asignada porque el nombre del propietario faltaba en la página que ya contenía la ruta de configuración. Se añadió esa fila A a [superficie.tsv](superficie.tsv), además de las 917 filas D iniciales. Las guías `deployment/reverse-proxies` de ambos idiomas identifican el import público `orionis.foundation.config.http.HTTPProxies`, el campo de la dataclass, la variable `TRUSTED_PROXIES` y la consulta `app.config("http.proxies.trusted_proxies")`. La variable `ALLOWED_HOSTS` corresponde a `http.security.allowed_hosts`.

Se iniciaron dos copias nuevas del Blank `ce858802`, con la distribución publicada 1.10.3. En la primera, sin variables de proxy ni de host, tanto `HTTPProxies().trusted_proxies` como la consulta `app.config(...)` contenían solo `127.0.0.1` y la lista de hosts estaba vacía. En la segunda, un `.env` temporal fijó `TRUSTED_PROXIES=list:["192.0.2.10","198.51.100.0/28"]` y `ALLOWED_HOSTS=list:["app.example.invalid"]`. Los dos puntos de acceso devolvieron los mismos valores de proxy y la lista de hosts devolvió el dominio, sin intercambio de claves.

Las cuatro pruebas específicas del tag pasaron con `python -X utf8 -B reactor test --start-dir tests/http/layer/shared --file-pattern test_proxies.py --no-panel --verbosity 1`.

Al revisar el inventario regenerado de 6.221 entradas se encontraron 4.590 A, todas con al menos una ruta en inglés y otra en español. El campo de proxies enlaza exactamente con la página de proxies inversos en los dos idiomas.

## Reproducción de la verificación individual

Las comprobaciones individuales de plataforma se pueden repetir con las sondas del repositorio. Los pasos, la etiqueta y el alcance de cada nivel constan en la [guía de reproducción](../individual/plataforma/README.md).
