---
title: "Comandos de aplicación y mantenimiento"
description: "Sintaxis y opciones de inspección, servidor, tests, optimización, mantenimiento, limpieza, claves y paquetes."
editUrl: true
lastUpdated: false
---

Esta referencia utiliza la **aplicación existente**, su entorno y sus rutas configuradas. Ejecuta los ejemplos desde su raíz con `uv run orionis`. Cada comando admite `-h` / `--help`; las operaciones sin argumentos no aceptan filtros adicionales.

Consulta la ayuda antes de ejecutar acciones de mantenimiento. `clear:cache`, la limpieza de logs, `down` y `key:generate --force` modifican recursos compartidos o el comportamiento de la aplicación. Sus efectos se explican en cada apartado; no forman una secuencia que debas ejecutar completa.

<a id="command-about"></a>

## about

Muestra metadatos del framework instalado.

No recibe argumentos ni opciones específicas; solo la ayuda automática.

Presenta nombre, versión instalada, descripción, autor, requisito Python y enlaces del framework. Es información del paquete que ejecuta el proceso; no consulta actualizaciones remotas.

```shell
uv run orionis about
```

<a id="command-clear-cache"></a>

## clear:cache

| Argumento u opción | Tipo | Valor al omitir | Propósito |
| --- | --- | --- | --- |
| `--store` | str | `cache.default` | Elegir `file`, `memcached`, `memory`, `redis` o `database`. |

Vacía un store de caché concreto o el predeterminado.

Usa `--store NOMBRE` para elegir `file`, `memcached`, `memory`, `redis` o `database`. Si omites la opción, el comando vacía el store predeterminado. Devuelve `0` cuando el store confirma la limpieza y `1` si devuelve falso o produce un error de backend reconocido. Las demás excepciones se propagan. El store en memoria pertenece al proceso que lo ejecuta, así que vaciarlo desde la consola conserva los datos en memoria de los demás workers.

```shell
uv run orionis clear:cache
uv run orionis clear:cache --store=file
```

<a id="command-clear-logs"></a>

## clear:logs

Elimina los archivos de log del framework.

No recibe argumentos ni opciones específicas; solo la ayuda automática.

Cierra primero `ILogger`, borra `.log` y `.log.gz` bajo `storage_logs`, y atiende también rutas `path` de canales configurados fuera de ese directorio (incluidos sufijos dinámicos en el nombre). Un directorio dinámico con `{suffix}` no se limpia y se informa como error. Muestra cantidad eliminada y devuelve `1` si alguna ruta falla.

```shell
uv run orionis clear:logs
```

<a id="command-clear-testing"></a>

## clear:testing

Borra los resultados de pruebas guardados en caché.

No recibe argumentos ni opciones específicas; solo la ayuda automática.

Elimina recursivamente archivos `.json` de `storage_framework/cache/testing`. No borra archivos de pruebas ni inicia el runner. Informa el conteo y devuelve `1` si hubo errores de eliminación.

```shell
uv run orionis clear:testing
```

<a id="command-clear-views"></a>

## clear:views

Elimina bytecode de las vistas compiladas.

No recibe argumentos ni opciones específicas; solo la ayuda automática.

Lee `view.cache_path` y borra recursivamente los archivos terminados en `.cache` de ese directorio. Una ruta relativa se resuelve desde la raíz de la aplicación. Si el valor es `None`, informa que la caché de vistas está desactivada y devuelve `0`; un tipo de ruta inválido o errores de eliminación devuelven `1`. No elimina las plantillas fuente.

```shell
uv run orionis clear:views
```

<a id="command-down"></a>

## down

Activa el estado de mantenimiento HTTP.

No recibe argumentos ni opciones específicas; solo la ayuda automática.

Escribe `down` en `storage_framework/maintenance`, mediante archivo temporal y reemplazo protegido por `FileLock`. El middleware HTTP consulta ese marcador compartido. No detiene el proceso HTTP ni workers de colas/scheduler. Devuelve `0` al guardar o `1` ante un error de filesystem.

```shell
uv run orionis down
```

<a id="command-env"></a>

## env

Muestra el entorno de la aplicación.

No recibe argumentos ni opciones específicas; solo la ayuda automática.

Lee `app.env` de la configuración y lo imprime. No recibe un nombre de entorno ni modifica `.env`.

```shell
uv run orionis env
```

<a id="command-key-generate"></a>

## key:generate

Genera y guarda la clave de cifrado de la aplicación.

| Argumento u opción | Tipo y presencia | Valor efectivo al omitir | Propósito |
|---|---|---|---|
| `--force` | Bandera, opcional | `False` | Reemplazar el APP_KEY existente sin solicitar confirmación. |

Lee `app.cipher` (fallback `AES_256_GCM`), genera una clave válida y la guarda mediante `Env.set("APP_KEY", ...)`. Si ya hay `APP_KEY`, la conserva y devuelve `0`; `--force` (`False` por defecto) permite reemplazarla al activarlo. Un fallo al guardar devuelve `1`. Reemplazar una clave afecta a los datos cifrados con la anterior: revisa la guía de cifrado antes de usar `--force` en una aplicación existente.

```shell
uv run orionis key:generate
```

Para probar el método en un proceso aislado, usa una variable temporal y conserva intacta la clave de la aplicación.

```python
from orionis.environment import Env


def set_demo_flag():
    key = "DOCS_KEY_CHECK"
    if Env.get(key) is None:
        try:
            Env.set(key, True, "bool", only_os=True)
            return Env.get(key)
        finally:
            Env.unset(key, only_os=True)
    return None
```

<a id="command-list"></a>

## list

Lista el registro de comandos cargado por Reactor.

No recibe argumentos ni opciones específicas; solo la ayuda automática.

Muestra las firmas y descripciones de comandos nativos, comandos descubiertos en la aplicación y comandos definidos por rutas. No recibe filtros ni nombres de comando como argumentos. Para opciones de una firma, ejecuta esa firma con `--help`.

```shell
uv run orionis list
```

<a id="command-optimize"></a>

## optimize

Valida la sintaxis Python del proyecto.

No recibe argumentos ni opciones específicas; solo la ayuda automática.

Recorre archivos `.py` del proyecto y los compila en memoria con `optimize=2`. No importa los módulos, no ejecuta pruebas, no produce bytecode ni precalienta cachés de servicios. Excluye entornos virtuales, `.git`, cachés habituales, `node_modules`, `build`, `dist` y directorios `*.egg-info`. Devuelve `1` ante errores de lectura, recorrido o compilación y `0` si valida todo.

```shell
uv run orionis optimize
```

<a id="command-optimize-clear"></a>

## optimize:clear

Elimina los artefactos compilados de la aplicación.

No recibe argumentos ni opciones específicas; solo la ayuda automática.

Borra directorios `__pycache__`, archivos `.pyc` / `.pyo`, los directorios raíz `build`, `dist` y `*.egg-info`, y los archivos de caché `config`, `commands` y `routes` bajo `app.compiledPath` (o `storage_framework/cache` si no está configurado). Excluye entornos virtuales y dependencias del recorrido de bytecode. Para vaciar un store de la aplicación usa `clear:cache` y selecciónalo con `--store` si corresponde. Informa cada grupo de limpieza; devuelve `1` si alguna eliminación falla, `0` en caso contrario. No ofrece `--dry-run`.

```shell
uv run orionis optimize:clear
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
uv run orionis packages --list
```

<a id="command-route-list"></a>

## route:list

Inspecciona las rutas HTTP registradas.

No recibe argumentos ni opciones específicas; solo la ayuda automática.

Carga las rutas con `RouteLoader` y muestra método, URI, nombre, acción y middleware compilados, ordenadas por ruta. No admite filtros `--path`, `--method` ni formato JSON. Si no hay rutas, informa el problema y devuelve `1`; con rutas devuelve `0`.

```shell
uv run orionis route:list
```

<a id="command-serve"></a>

## serve

Inicia el servidor de desarrollo Granian de la aplicación. Las opciones explícitas prevalecen sobre los valores indicados en esta tabla.

| Argumento u opción | Tipo | Valor al omitir | Propósito |
| --- | --- | --- | --- |
| `--interface` / `-i` | str | `rsgi` | Elegir `rsgi` o `asgi`. |
| `--host` | str | `APP_HOST`, luego `app.host` y por último `127.0.0.1` fuera de producción o `0.0.0.0` en producción | Dirección de escucha. |
| `--port` / `-p` | int | `APP_PORT`, luego `app.port` y por último `8000` | Puerto TCP. |
| `--hot` | Bandera | `False` | Iniciar Vite junto con la aplicación para actualizar módulos en caliente (HMR). |
| `--vite-port` | int | `VITE_PORT` o un puerto libre desde `5173` con `--hot` | Elegir un puerto libre entre 1 y 65535 para Vite. |
| `--log` | Bandera | `False` | Activar logs de Granian a nivel `info`. |
| `--no-reload` | Bandera | `False` | Desactivar recarga automática de workers. |
| `--debugger` | Bandera | `False` | Ejecutar Python y el depurador en el mismo proceso. Requiere desarrollo local con depuración activa. |
| `--debug-port` | int | `5678` con `--debugger` | Seleccionar un puerto local libre de 1 a 65535 para el depurador. |
| `--debug-wait` | Bandera | `False` | Esperar a que se conecte el editor antes de iniciar HTTP. |
| `--export` | Bandera | `False` | Imprimir la invocación resuelta sin iniciar el servidor. |

La recarga se activa fuera de producción salvo que indiques `--no-reload` o `--debugger`. Observa las rutas de invalidación existentes del bootstrap compilado; si no están disponibles, observa la raíz del proyecto. Los directorios de almacenamiento de framework y logs se excluyen de la recarga. Las rutas con espacios se pasan como argumentos separados y siguen siendo válidas.

Windows usa un worker y loop `auto`. En otros sistemas el desarrollo usa un worker; producción usa el número de CPU disponible y loop `uvloop`. Sin `--log`, el launcher desactiva el log del servidor en desarrollo y usa nivel `error` en producción. El montaje estático toma el directorio y la URL del disco `public` si existe su carpeta.

```shell
uv run orionis serve --help
uv run orionis serve --interface asgi --host 127.0.0.1 --port 8001 --no-reload --export
uv run orionis serve --interface asgi --host 127.0.0.1 --port 8001 --no-reload
```

El segundo comando permite revisar la invocación; el tercero mantiene el servidor activo. `--export` genera sintaxis para PowerShell en Windows o para un shell POSIX en otros sistemas. En Windows, un depurador adjunto permite servir dentro del proceso cuando la recarga está desactivada; el modo habitual usa un worker separado. El launcher espera su cierre antes de terminar el ciclo de consola. Detén el servidor con Ctrl+C.

Para escuchar en todas las interfaces, elige `--host 0.0.0.0` y accede mediante la IP o dominio del servidor. La dirección de escucha y [CORS HTTP](/es/http/middleware#cors-http) son configuraciones independientes. `serve` está orientado al desarrollo; revisa [despliegue](/es/deployment) para operar en producción.

```python
def watch_backend(app):
    return app.compile(invalidation_paths=["app", "routes", "config"])
```

<a id="serve-debugger"></a>

### Pausa una petición en un controlador

Añade el [controlador de información de la aplicación](/es/application#application-example) y su ruta. En el `.env` local del proyecto, define `APP_ENV=development` y `APP_DEBUG=True`. Detén el servidor actual y ejecuta estos comandos desde la raíz del proyecto.

```shell
uv add --dev debugpy
uv run orionis serve --host 127.0.0.1 --port 8000 --debugger --debug-wait
```

1. Coloca un punto de interrupción en la línea de retorno de `AppInfoController.__call__`.
2. Cuando aparezca `Waiting for debugger` en la terminal, conecta el depurador de Python del editor a `127.0.0.1:5678` mediante DAP. Mantén este puerto privado. El editor puede ejecutar código dentro de la aplicación.
3. Espera a que aparezca el panel del servidor HTTP y abre `http://127.0.0.1:8000/api/demo/application-info`. Inspecciona `self.app` mientras el navegador espera. Reanuda la ejecución para recibir el JSON del controlador.

Omite `--debug-wait` para iniciar HTTP de inmediato y conectar el editor después. Para cambiar el puerto del depurador, usa `--debug-port=5679` y actualiza el editor. Debe ser distinto de los puertos de HTTP y Vite. Ambas opciones requieren `--debugger`, que es incompatible con `--export`.

La CLI importa `bootstrap/app.py` antes de la espera. Para depurar esa importación, inicia el módulo `orionis.console.cli` desde el editor con los argumentos `serve --debugger` y el intérprete del proyecto. Tanto ASGI como RSGI admiten puntos de interrupción. Reinicia el servidor después de editar Python. Con `--hot --debugger`, Vite sigue actualizando los módulos del frontend.

### Inicia Vite y Orionis juntos

Usa un proyecto de confianza con [Inertia](/es/inertia/rendering) o [Jinja](/es/views/vite), `APP_ENV=development` y `APP_DEBUG=True`. Si Vite está activo para ese proyecto, detenlo primero. Para reutilizar los mismos puertos en cada inicio, guarda estos valores opcionales en el `.env` de la aplicación y ejecuta el comando desde la raíz.

```dotenv
APP_HOST=127.0.0.1
APP_PORT=8001
VITE_PORT=5174
```

```shell
uv run orionis serve --hot
```

El panel **Orionis HTTP Server** muestra la URL de la aplicación y la URL real de Vite en **Vite HMR**. Abre la URL de la aplicación. Con `--hot`, editar el frontend o las plantillas de `view.paths` mantiene activo el proceso HTTP. Al guardar un controlador u otro archivo del backend bajo vigilancia, Orionis reinicia el proceso HTTP. Selecciona las rutas con `app.compile(invalidation_paths=...)`. La opción `--no-reload` desactiva estos reinicios y Vite sigue actualizando los módulos en caliente.

Abre `http://127.0.0.1:8001/`. Vite sirve los módulos en el puerto 5174. Cada proyecto puede usar su propia dirección y sus propios puertos con el mismo comando. Reinicia `serve` si los cambias.

- `--host`, `--port` y `--vite-port` sobrescriben cada valor para una ejecución. Por ejemplo, `uv run orionis serve --hot --port=8080 --vite-port=5175` conserva `APP_HOST`.
- `serve` lee `VITE_PORT` solo con `--hot`. Los puertos deben ser distintos. Si el puerto fijo está ocupado, el inicio falla. Omite `VITE_PORT` y `--vite-port` para buscar un puerto libre a partir de 5173.
- `--vite-port` requiere `--hot`. El modo de producción y `--export` son incompatibles con `--hot`.
- Usa la URL que muestra Orionis. El servidor Vite que inicia Orionis admite `localhost` y `127.0.0.1` como alias entre sí en el puerto HTTP elegido. Las demás direcciones de bucle local requieren una coincidencia exacta. Mantén el mismo host durante la sesión porque las cookies dependen del host.

Pulsa Ctrl+C para detener ambos servidores. Ejecuta `uv run orionis serve` para usar los recursos compilados. Si ya administras Vite en otra terminal, conserva ese comando sin `--hot`.

<a id="command-test"></a>

## test

`tests` despacha el runner nativo `test` cuando no existe una firma `tests` propia de la aplicación. Esa firma personalizada tiene prioridad; en tal caso usa `uv run orionis test` para este runner. En el checkout del framework ambos nombres ejecutan su suite pública mediante una aplicación temporal interna.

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
uv run orionis tests --start-dir tests --file-pattern "test_*.py" --method-pattern "test*" --verbosity 2 --fail-fast 0 --no-panel
```

Un archivo Python explícito, como `--start-dir tests/unit/test_price.py`, ignora el glob de archivos. Las rutas relativas se resuelven desde la raíz de la aplicación y deben existir dentro de ella. El glob de métodos selecciona directamente nombres, incluido `check*` si eliges ese prefijo. Los errores de descubrimiento se propagan; una suite vacía no es una validación satisfactoria. Consulta [descubrimiento e informes](/es/testing/results-and-reference).

<a id="command-up"></a>

## up

Desactiva el estado de mantenimiento HTTP.

No recibe argumentos ni opciones específicas; solo la ayuda automática.

Escribe `up` en el mismo marcador compartido de mantenimiento; no elimina el archivo ni reinicia procesos. Usa el mismo reemplazo protegido que `down` y devuelve `0` / `1` según el resultado.

```shell
uv run orionis up
```

<a id="command-vite-paths"></a>

## vite:paths

Muestra en JSON las [rutas de Vite para Jinja](/es/views/vite). El plugin predeterminado de Orionis ejecuta este comando al iniciar Vite o compilar el cliente. La salida contiene rutas locales y debe mantenerse privada.

```shell
uv run orionis vite:paths --json
```

Omite `--json` para obtener el resultado con sangría. Ambos formatos contienen `root`, `publicPath`, `publicUrl`, `hotFile`, `buildDirectory` y `manifestFilename`. El comando devuelve `0` tras mostrar estos valores. No inicia Node.js ni compila recursos.

Para el funcionamiento de los servicios relacionados consulta [Cache](/es/cache), [Vistas](/es/views), [Cifrado](/es/cryptography/encryption) y [Testing](/es/testing). La [caché de comandos](/es/console/command-cache) explica cuándo se reconstruye el registro de Reactor.
