---
title: "Comandos de aplicación y mantenimiento"
description: "Sintaxis y opciones de inspección, servidor, tests, optimización, mantenimiento, limpieza, claves y paquetes."
editUrl: true
lastUpdated: false
---

Esta referencia cubre los comandos de uso general del proyecto. Cada bloque muestra las dos alternativas de ejecución: usa la que corresponda a tu entorno. Los comandos sin parámetros no admiten filtros adicionales; todos permiten consultar `-h` / `--help`.

Las opciones de `serve` y `test` tienen precedencia sobre los valores de configuración que su implementación consulta. Las operaciones de limpieza actúan en ubicaciones concretas; sus efectos no son intercambiables.

<a id="command-about"></a>

## about

Muestra metadatos del framework instalado.

No recibe argumentos ni opciones específicas; solo la ayuda automática.

Presenta nombre, versión instalada, descripción, autor, requisito Python y enlaces del framework. Es información del paquete que ejecuta el proceso; no consulta actualizaciones remotas.

```shell
orionis about
python -B reactor about
```

<a id="command-clear-cache"></a>

## clear:cache

Vacía un store de caché concreto o el predeterminado.

Usa `--store NOMBRE` para elegir `file`, `memcached`, `memory`, `redis` o `database`. Si omites la opción, el comando vacía el store predeterminado. Devuelve `0` cuando el store confirma la limpieza y `1` si devuelve falso o produce un error de backend reconocido. Las demás excepciones se propagan. El store en memoria pertenece al proceso que lo ejecuta, así que vaciarlo desde la consola conserva los datos en memoria de los demás workers.

```shell
orionis clear:cache
python -B reactor clear:cache --store=file
```

<a id="command-clear-logs"></a>

## clear:logs

Elimina los archivos de log del framework.

No recibe argumentos ni opciones específicas; solo la ayuda automática.

Cierra primero `ILogger`, borra `.log` y `.log.gz` bajo `storage_logs`, y atiende también rutas `path` de canales configurados fuera de ese directorio (incluidos sufijos dinámicos en el nombre). Un directorio dinámico con `{suffix}` no se limpia y se informa como error. Muestra cantidad eliminada y devuelve `1` si alguna ruta falla.

```shell
orionis clear:logs
python -B reactor clear:logs
```

<a id="command-clear-testing"></a>

## clear:testing

Borra los resultados de pruebas guardados en caché.

No recibe argumentos ni opciones específicas; solo la ayuda automática.

Elimina recursivamente archivos `.json` de `storage_framework/cache/testing`. No borra archivos de pruebas ni inicia el runner. Informa el conteo y devuelve `1` si hubo errores de eliminación.

```shell
orionis clear:testing
python -B reactor clear:testing
```

<a id="command-clear-views"></a>

## clear:views

Elimina bytecode de las vistas compiladas.

No recibe argumentos ni opciones específicas; solo la ayuda automática.

Lee `view.cache_path` y borra recursivamente los archivos terminados en `.cache` de ese directorio. Una ruta relativa se resuelve desde la raíz de la aplicación. Si el valor es `None`, informa que la caché de vistas está desactivada y devuelve `0`; un tipo de ruta inválido o errores de eliminación devuelven `1`. No elimina las plantillas fuente.

```shell
orionis clear:views
python -B reactor clear:views
```

<a id="command-down"></a>

## down

Activa el estado de mantenimiento HTTP.

No recibe argumentos ni opciones específicas; solo la ayuda automática.

Escribe `down` en `storage_framework/maintenance`, mediante archivo temporal y reemplazo protegido por `FileLock`. El middleware HTTP consulta ese marcador compartido. No detiene el proceso HTTP ni workers de colas/scheduler. Devuelve `0` al guardar o `1` ante un error de filesystem.

```shell
orionis down
python -B reactor down
```

<a id="command-env"></a>

## env

Muestra el entorno de la aplicación.

No recibe argumentos ni opciones específicas; solo la ayuda automática.

Lee `app.env` de la configuración y lo imprime. No recibe un nombre de entorno ni modifica `.env`.

```shell
orionis env
python -B reactor env
```

<a id="command-key-generate"></a>

## key:generate

Genera y guarda la clave de cifrado de la aplicación.

| Argumento u opción | Tipo y presencia | Valor efectivo al omitir | Propósito |
|---|---|---|---|
| `--force` | Bandera, opcional | `False` | Omitir confirmación (db:wipe) o reemplazar APP_KEY (key:generate). |

Lee `app.cipher` (fallback `AES_256_GCM`), genera una clave válida y la guarda mediante `Env.set("APP_KEY", ...)`. Si ya hay `APP_KEY`, la conserva y devuelve `0`; `--force` (`False` por defecto) permite reemplazarla al activarlo. Un fallo al guardar devuelve `1`. Reemplazar una clave afecta a los datos cifrados con la anterior: revisa la guía de cifrado antes de usar `--force` en una aplicación existente.

```shell
orionis key:generate
python -B reactor key:generate
```

<a id="command-list"></a>

## list

Lista el registro de comandos cargado por Reactor.

No recibe argumentos ni opciones específicas; solo la ayuda automática.

Muestra las firmas y descripciones de los comandos nativos, los comandos descubiertos en la aplicación y las rutas de consola. Por ejemplo, el archivo `routes/console.py` del repositorio del framework registra `example:command` con la descripción `Print a random inspirational quote.` El panel de uso incluye `python reactor make:http-controller --help` como ejemplo para consultar las opciones de un comando.

```shell
orionis list
python -B reactor list
```

<a id="command-optimize"></a>

## optimize

Valida la sintaxis Python del proyecto.

No recibe argumentos ni opciones específicas; solo la ayuda automática.

Recorre archivos `.py` del proyecto y los compila en memoria con `optimize=2`. No importa los módulos, no ejecuta pruebas, no produce bytecode ni precalienta cachés de servicios. Excluye entornos virtuales, `.git`, cachés habituales, `node_modules`, `build`, `dist` y directorios `*.egg-info`. Devuelve `1` ante errores de lectura, recorrido o compilación y `0` si valida todo.

```shell
orionis optimize
python -B reactor optimize
```

<a id="command-optimize-clear"></a>

## optimize:clear

Elimina los artefactos compilados de la aplicación.

No recibe argumentos ni opciones específicas; solo la ayuda automática.

Borra directorios `__pycache__`, archivos `.pyc` / `.pyo`, los directorios raíz `build`, `dist` y `*.egg-info`, y los archivos de caché `config`, `commands` y `routes` bajo `app.compiledPath` (o `storage_framework/cache` si no está configurado). Excluye entornos virtuales y dependencias del recorrido de bytecode. Para vaciar un store de la aplicación usa `clear:cache` y selecciónalo con `--store` si corresponde. Informa cada grupo de limpieza; devuelve `1` si alguna eliminación falla, `0` en caso contrario. No ofrece `--dry-run`.

```shell
orionis optimize:clear
python -B reactor optimize:clear
```

<a id="command-packages"></a>

## packages

Instala extras y grupos opcionales del catálogo de Orionis.

| Argumento u opción | Tipo y presencia | Valor efectivo al omitir | Propósito |
|---|---|---|---|
| `options` | str, opcional | `[]` | Cero o más nombres/números del catálogo. Cantidad: cero o más. |
| `--list` | Bandera, opcional | `False` | Mostrar catálogo sin instalar. |
| `--yes` / `-y` | Bandera, opcional | `False` | Omitir confirmación de instalación. |

`options` consume cero o más nombres o números del catálogo. Acepta nombres simples no ambiguos, `extra:NOMBRE`, `group:NOMBRE`, números de la lista y selección separada por espacios o comas. `--list` (`False` por defecto) muestra el catálogo sin instalar al activarlo. `--yes` / `-y` (`False` por defecto) evita la confirmación. Sin selección, una terminal interactiva pregunta qué instalar (`0` cancela); sin terminal informa que deben pasarse nombres. Con selección y sin terminal se exige `--yes`.

El manifiesto se busca primero empaquetado en Orionis, después en la raíz del framework source/editable y finalmente en la aplicación. Se leen `[project.optional-dependencies]`, `[dependency-groups]` (también inclusiones de grupos, con detección de ciclos) y textos de `[tool.orionis.packages]`. Se deduplican requisitos conservando sus marcadores.

Ejecuta `uv pip install --python <intérprete actual> -- <requisitos>` sin shell. Requiere `uv` en PATH y conectividad cuando los paquetes no estén disponibles localmente. Cambia ese entorno, sin reescribir el manifiesto ni el lockfile. Devuelve el código positivo del instalador, `1` si falta `uv`/hay un error y `130` ante interrupción. Para reproducibilidad, declara las dependencias requeridas en el proyecto y actualiza su lockfile.

```shell
orionis packages --list
python -B reactor packages --list
```

<a id="command-route-list"></a>

## route:list

Inspecciona las rutas HTTP y WebSocket registradas.

No recibe argumentos ni opciones específicas; solo la ayuda automática.

La tabla ordena las rutas por URI y muestra el método, la URI, el nombre, la acción y el middleware compilado de cada una. Las rutas WebSocket muestran `WEBSOCKET` en la columna `Method`. No admite filtros `--path`, `--method` ni formato JSON. Si no hay rutas, informa el problema y devuelve `1`; con rutas devuelve `0`.

```shell
orionis route:list
python -B reactor route:list
```

<a id="command-serve"></a>

## serve

Inicia el servidor HTTP Granian de la aplicación.

| Argumento u opción | Tipo y presencia | Valor efectivo al omitir | Propósito |
|---|---|---|---|
| `--interface` / `-i` | str, opcional | `rsgi` | Interfaz HTTP del servidor. Valores: `rsgi`, `asgi`. |
| `--host` | str | `app.host` | Dirección de escucha. El valor de reserva es loopback en desarrollo y todas las interfaces en producción. |
| `--port` / `-p` | int | `app.port` | Puerto TCP. El valor de reserva es `8000`. |
| `--log` | Bandera, opcional | `False` | Activar el logging del servidor a nivel info. |
| `--no-reload` | Bandera | `False` | Desactiva la recarga automática del worker. |
| `--export` | Bandera | `False` | Muestra el comando resuelto para PowerShell en Windows o un shell POSIX en Linux. |

Granian inicia un worker de desarrollo y lo recarga al detectar cambios. Con la compilación del bootstrap habilitada, supervisa los archivos y directorios de invalidación configurados. Si ninguno existe o se desactiva la compilación, vigila la raíz de la aplicación. Excluye el almacenamiento interno del framework y los logs. La ruta del proyecto, las observadas y la del disco público pueden contener espacios en Windows y Linux.

Las opciones de la CLI tienen prioridad sobre `app.host` y `app.port`. En producción la recarga se desactiva. Windows usa un worker y loop `auto`. En Linux el número de workers en producción depende de las CPU disponibles para el proceso y el loop es `uvloop`. Con `--log` se registra desde el nivel info. Por defecto se usa error en producción y se desactiva el log en desarrollo.

Para depurar en el mismo proceso en Windows, conecta el depurador y usa `--no-reload`. Con `--export` puedes inspeccionar el comando nativo sin iniciar un servidor. El disco público se monta cuando existe su directorio.

```shell
orionis serve --interface asgi --host 127.0.0.1 --port 8001
python -B reactor serve --interface asgi --host 127.0.0.1 --port 8001
```

Para escuchar en todas las interfaces de red, usa `--host 0.0.0.0`; accede desde el cliente mediante la IP o el dominio del servidor. La dirección de escucha y la política de [CORS HTTP](/es/http/middleware#cors-http) son opciones independientes.

Pulsa Ctrl+C una vez para detener el servidor de desarrollo. El supervisor espera a que el worker activo termine los hooks de apagado configurados. Durante una recarga, el worker anterior se cierra antes de iniciar su reemplazo. Una segunda interrupción puede forzar la salida de un proceso hijo bloqueado e interrumpir la limpieza. Si el apagado tarda, revisa los [hooks del ciclo de vida](/es/application/lifecycle) y los recursos que cierran.

<a id="command-test"></a>

## test

Ejecuta las pruebas de la aplicación.

| Argumento u opción | Tipo y presencia | Valor efectivo al omitir | Propósito |
|---|---|---|---|
| `--verbosity` / `-v` | int, opcional | `testing.verbosity` | Detalle de resultados: 0, 1 o 2. |
| `--fail-fast` / `-f` | int, opcional | `testing.fail_fast` | 1 detiene ante el primer fallo; 0 continúa. |
| `--start-dir` / `-s` | str, opcional | `testing.start_dir` | Directorio o archivo Python para descubrir pruebas. |
| `--file-pattern` | str, opcional | `testing.file_pattern` | Patrón de nombres de archivos de prueba. |
| `--method-pattern` | str, opcional | `testing.method_pattern` | Patrón de nombres de métodos de prueba. |
| `--panel` | Bandera, opcional | `True` | Activar/desactivar paneles de resultados. |
| `--no-panel` | Bandera, opcional | `True` | Activar/desactivar paneles de resultados. |

Las opciones de selección omitidas se resuelven desde `config/testing.py`: `verbosity` (`2` en la configuración base), `fail_fast` (`False`), `start_dir` (`tests`), `file_pattern` (`test_*.py`) y `method_pattern` (`test*`). `--verbosity` / `-v` acepta `0`, `1` o `2` y rechaza otros enteros. `--fail-fast` / `-f` recibe un entero, no es una bandera: usa `1` para detenerse al primer fallo y `0` para continuar. `--start-dir` / `-s`, `--file-pattern` y `--method-pattern` son cadenas. `--panel` mantiene el panel; `--no-panel` lo desactiva y no consume valor. Devuelve `1` si no hay resultados o alguno falla/produce error; devuelve `0` para resultados no vacíos sin fallos/errores.

```shell
orionis test --start-dir tests --file-pattern "test_*.py" --method-pattern "test*" --verbosity 2 --fail-fast 0 --no-panel
python -B reactor test --start-dir tests --file-pattern "test_*.py" --method-pattern "test*" --verbosity 2 --fail-fast 0 --no-panel
```

Un archivo Python explícito, como `--start-dir tests/unit/test_price.py`, ignora el glob de archivos. Las rutas relativas se resuelven desde la raíz de la aplicación y deben existir dentro de ella. El glob de métodos selecciona directamente nombres, incluido `check*` si eliges ese prefijo. Los errores de descubrimiento se propagan; una suite vacía no es una validación satisfactoria. Consulta [descubrimiento e informes](/es/testing/results-and-reference).

<a id="command-up"></a>

## up

Desactiva el estado de mantenimiento HTTP.

No recibe argumentos ni opciones específicas; solo la ayuda automática.

Escribe `up` en el mismo marcador compartido de mantenimiento; no elimina el archivo ni reinicia procesos. Usa el mismo reemplazo protegido que `down` y devuelve `0` / `1` según el resultado.

```shell
orionis up
python -B reactor up
```

Para el funcionamiento de los servicios relacionados consulta [Cache](/es/cache), [Vistas](/es/views), [Cifrado](/es/cryptography/encryption) y [Testing](/es/testing). La [caché de comandos](/es/console/command-cache) explica cuándo se reconstruye el registro de Reactor.
