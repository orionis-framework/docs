---
title: "Instalación y primer proyecto"
description: "Crea una aplicación Orionis 1.21.0 con el instalador 1.3.0, elige una plantilla publicada y comprueba el proyecto con uv."
editUrl: true
lastUpdated: false
---

El asistente **`orionis-installer` 1.3.0** crea una aplicación, configura sus servicios e instala las dependencias en una `.venv` propia. Ejecútalo en el directorio padre del proyecto. Elige una de las siete plantillas publicadas. Para Vue, React o Svelte, consulta la [preparación de Inertia](#inertia-starter).

```bash
uvx --python 3.14 --from orionis-installer==1.3.0 orionis new blog
```

Sigue el asistente para elegir el stack y los servicios. Si quieres crear directamente una aplicación web SSR con SQLite y sus tablas preparadas:

```bash
uvx --python 3.14 --from orionis-installer==1.3.0 orionis new portal --stack ssr --no-interaction --migrate
cd portal
uv run orionis serve
```

Los siete esqueletos publicados declaran `orionis>=1.21.0,<2.0` en `pyproject.toml`. El instalador conserva este rango y añade los extras seleccionados. Una resolución nueva puede elegir una versión 1.x compatible posterior.

Comprueba la versión resuelta con el siguiente comando y conserva `uv.lock` en el repositorio. Para reproducir esta guía, declara `orionis==1.21.0` en el proyecto, conserva los extras elegidos como `orionis[pgsql]==1.21.0` y ejecuta `uv sync`.

```bash
uv run python -c "from orionis.metadata import VERSION; print(VERSION)"
```

Desde la raíz del proyecto, usa `uv run orionis reactor` para [explorar comandos](/es/console/reactor) o `uv run orionis list` para listarlos. El archivo de compatibilidad `reactor` también permite ejecutarlos, por ejemplo `uv run python reactor list`.

## Requisitos previos

- **[uv](https://docs.astral.sh/uv/getting-started/installation/) y [Git](https://git-scm.com/downloads)** disponibles en `PATH`. Git descarga el esqueleto incluso si omites la inicialización del repositorio de tu nueva aplicación.
- **Python 3.14 o superior para ejecutar el instalador.** La aplicación utiliza específicamente **Python estable 3.14.x**. Si falta, uv puede descargarlo según sus políticas de red y descarga. La invocación con `uvx --python 3.14` selecciona también un intérprete compatible para el instalador.
- **Conectividad con GitHub y el índice de paquetes**, y con el servidor de descarga de Python cuando sea necesario.
- **Una carpeta de destino nueva y un directorio padre existente con permisos de escritura.** Se rechaza un destino que ya exista, incluso si está vacío.
- **Una terminal interactiva** para el asistente. En scripts, CI o terminales sin entrada y salida TTY, utiliza `--no-interaction`.

Puedes trabajar en Windows, macOS o Linux y elegir tu editor. El instalador no abre editores al terminar. Los comandos de esta guía no requieren activar manualmente un entorno virtual. En Windows, uv y Git deben resolverse como ejecutables nativos, no mediante envoltorios `.cmd` o `.bat`. Para compilar un cliente por separado usa Node.js 24 y npm.

## Instalación y ejecución

### Ejecutar con uvx

La forma explícita identifica el paquete que proporciona el comando:

```bash
uvx --python 3.14 --from orionis-installer==1.3.0 orionis new
uvx --python 3.14 --from orionis-installer==1.3.0 orionis new blog
```

Sin nombre, el asistente también lo pregunta; propone `orionis-app`. Con `new blog`, la carpeta predeterminada es `blog` dentro del directorio actual. Para elegir otra ubicación, proporciona `--path` con la ruta final del proyecto.

Consulta las opciones y comprueba la versión que estás ejecutando:

```bash
uvx --python 3.14 --from orionis-installer orionis --version
uvx --python 3.14 --from orionis-installer orionis --help
uvx --python 3.14 --from orionis-installer==1.3.0 orionis new --help
```

Si uvx reutiliza una versión anterior desde su caché, actualízala y comprueba su identidad con:

```bash
uvx --refresh --python 3.14 --from orionis-installer orionis --version
```

Para seleccionar la versión del instalador de los ejemplos generales, utiliza `--from orionis-installer==1.3.0`. La rama del esqueleto puede recibir cambios, por lo que conserva también el proyecto generado y su lockfile para reproducir la aplicación. Consulta la [guía de herramientas de uv](https://docs.astral.sh/uv/guides/tools/).

### Instalar como herramienta de uv

Para disponer del comando en tu terminal:

```bash
uv tool install --python 3.14 orionis-installer
orionis --version
orionis new blog
```

Para actualizar una instalación existente de la herramienta:

```bash
uv tool upgrade orionis-installer
```

Comprueba que `orionis --version` identifica a `orionis-installer`. El framework también proporciona un ejecutable llamado `orionis`. La forma explícita con `uvx --from orionis-installer` selecciona el instalador, y `uv run orionis ...` selecciona el CLI del entorno de la aplicación.

## Stacks disponibles

Los stacks proceden del [repositorio oficial de esqueletos](https://github.com/orionis-framework/skeleton). El instalador descarga únicamente la rama seleccionada; si falla, se detiene sin cambiar a otra variante.

| Valor de `--stack` | Nombre en el asistente | Punto de partida | Rama |
| --- | --- | --- | --- |
| `master` | Full application | Aplicación de referencia con autenticación web y ejemplo de API, más puntos de extensión para consola, WebSocket y MCP. | [master](https://github.com/orionis-framework/skeleton/tree/master) |
| `blank` | Blank | Base mínima para construir desde cero, con archivos de rutas preparados y sin funcionalidades de negocio iniciales. **Es el valor predeterminado.** | [blank_1.x](https://github.com/orionis-framework/skeleton/tree/blank_1.x) |
| `ssr` | Server-rendered web | Aplicación web con renderizado de vistas, autenticación y rutas de consola. | [ssr_1.x](https://github.com/orionis-framework/skeleton/tree/ssr_1.x) |
| `slim_api` | Slim API | API HTTP con endpoint JSON de ejemplo y configuración de base de datos. | [slim_api_1.x](https://github.com/orionis-framework/skeleton/tree/slim_api_1.x) |
| `slim_mcp` | Slim MCP | Servidor MCP HTTP con ejemplos de herramienta, recurso y prompt. | [slim_mcp_1.x](https://github.com/orionis-framework/skeleton/tree/slim_mcp_1.x) |
| `slim_worker` | Queue worker | Jobs, tareas programadas y comandos de consola; la cola utiliza base de datos por defecto. | [slim_worker_1.x](https://github.com/orionis-framework/skeleton/tree/slim_worker_1.x) |
| `slim_realtime` | Realtime | Conexiones WebSocket y hub de ejemplo. | [slim_realtime_1.x](https://github.com/orionis-framework/skeleton/tree/slim_realtime_1.x) |

El bootstrap de cada variante determina qué rutas se registran. Master y Blank incluyen archivos para web, API, consola, WebSocket y AI. SSR registra web, API y consola. Slim API registra API, Slim MCP registra AI, Slim Worker registra consola y Slim Realtime registra WebSocket. Las variantes con servidor registran `/up` para comprobar HTTP. Slim Worker está orientado a procesos de consola.

<a id="inertia-starter"></a>
<a id="inicia-un-proyecto-inertia"></a>

### Usa Inertia con Vue, React o Svelte

Orionis 1.21.0 admite los tres adaptadores. El instalador 1.3.0 carece de la opción `--frontend` y del stack `inertia`. Empieza con Blank y sigue la [preparación manual del cliente](/es/inertia#manual-client). Ejecuta el primer comando fuera de una aplicación existente.

```shell
uvx --python 3.14 --from orionis-installer==1.3.0 orionis new reports --stack blank --no-interaction
cd reports
uv run orionis about
```

Si ya tienes un proyecto Inertia preparado, conserva su entrada, `config/inertia.py` y el archivo de bloqueo. Una dependencia `file:vendor/npm/` necesita el archivo correspondiente en tu copia. Consulta [compilación del cliente y SSR](/es/inertia/rendering). La ruta manual anterior funciona independientemente de la publicación del plugin de Orionis en npm.

## Proceso de instalación paso a paso

El asistente se presenta en inglés. Usa las flechas o un número para seleccionar y Enter para confirmar; Home y End llevan al principio o al final de la lista. Ctrl+C cancela. Las opciones proporcionadas en la línea de comandos omiten sus preguntas correspondientes.

### 1. Comprobar herramientas y Python

Primero se comprueban uv, Git y Python estable 3.14.x. Si hace falta descargar Python, el instalador lo anuncia antes de intentarlo. Esto puede ocurrir antes de la confirmación de creación del proyecto.

### 2. Definir la aplicación

En **Application**, se solicitan el stack, nombre, descripción y autor opcional. La descripción propuesta es `A modern application built with Orionis Framework.`. Puedes dejar vacíos el nombre y el correo del autor para omitir esos metadatos.

El nombre de la aplicación admite de 1 a 100 caracteres ASCII: letras, números, puntos, guiones y guiones bajos. Debe comenzar y terminar con una letra o número. No admite `..`, separadores de ruta ni nombres reservados de Windows. Las descripciones y los nombres de autor admiten Unicode sin caracteres de control.

La ubicación no se pregunta: utiliza `--path` para establecer una carpeta final distinta de la que deriva del nombre.

### 3. Seleccionar los servicios

En **Services**, elige primero el almacenamiento y luego la base de datos. Los valores predeterminados son **local** y **SQLite**.

Seleccionar `all` instala todos los drivers de esa categoría y añade una pregunta para elegir el disco o la conexión activos. Sus valores predeterminados siguen siendo `local` y `sqlite`. La selección de drivers se traduce en extras de Orionis y en `FILESYSTEM_DISK` y `DB_CONNECTION` dentro de `.env`.

Las credenciales y la infraestructura externa se configuran por separado. Instalar un SDK no crea buckets, cuentas ni servidores de base de datos.

### 4. Revisar y confirmar

El plan muestra los metadatos, la ruta completa, el stack, la rama, el Python objetivo y los servicios y extras seleccionados. La confirmación propone **Yes**. Si eliges **No**, el proceso termina con código `0` sin descargar el esqueleto.

### 5. Crear y verificar el proyecto

La consola muestra las etapas **Source**, **Configuration**, **Dependencies** y **Verification**, con sus estados y tiempos. Durante ellas, el instalador:

1. Descarga la rama seleccionada en un directorio temporal junto al destino, verifica su origen y retira el `.git` de esa copia.
2. Actualiza los metadatos y extras de `pyproject.toml`, conservando la restricción de Orionis, la versión de la aplicación y sus grupos de dependencias. Escribe `.python-version` para Python 3.14 y mantiene la aplicación sin empaquetar mediante `tool.uv.package = false`. Si el nombre de distribución coincide con una dependencia, añade `-app` hasta obtener uno disponible. `APP_NAME` conserva el nombre elegido.
3. Genera un `.env` mínimo con la identidad y los servicios seleccionados, y conserva `.env.reference`. Ajusta `.gitignore` para los secretos y archivos locales, manteniendo `uv.lock` versionable.
4. Resuelve las dependencias en el directorio temporal con `uv lock`, coloca los archivos en el destino definitivo y ejecuta allí `uv sync --locked` con el Python 3.14 verificado. La `.venv` se crea en su ubicación final.
5. Verifica el intérprete, Orionis, sus dependencias, el lockfile y los drivers efectivos. Genera `APP_KEY` con el framework si falta y conserva una clave existente.

La creación no inicia el servidor. La pantalla inicial utiliza información local del instalador; la versión de Orionis se presenta después de instalarla y verificarla.

### 6. Elegir las operaciones finales

| Acción | Selección propuesta | Resultado al aceptar |
| --- | --- | --- |
| Inicializar Git | Yes | Ejecuta `git init`, sin crear commit, remoto ni push. |
| Preparar la base de datos | No | Ejecuta las migraciones de aplicación y los comandos internos necesarios según el stack y los servicios SQL activos. **No ejecuta seeders.** |

Si la conexión externa está incompleta, el modo interactivo puede solicitar host, puerto, base o servicio Oracle, usuario y contraseña enmascarada. La configuración adicional se propone con **No**. En modo no interactivo no se solicitan credenciales: la preparación de tablas falla si faltan los datos necesarios.

La pantalla final distingue el estado de creación, Git y migraciones y muestra los comandos adecuados para continuar con el stack elegido. Puedes abrir la carpeta en tu editor habitual.

## Parámetros y opciones disponibles

### Argumento y opciones de new

Todos los argumentos son opcionales. Los valores siguientes se aplican automáticamente con `--no-interaction`; en el asistente, los campos omitidos se preguntan cuando corresponde.

| Parámetro | Uso y valor predeterminado |
| --- | --- |
| `new [NAME]` | Nombre de la aplicación; `orionis-app` si se omite. |
| `--stack` | Uno de los valores de la tabla de stacks; `blank` por defecto. No distingue mayúsculas. |
| `--path PATH` | Ruta final del proyecto; por defecto, directorio actual más `NAME`. Admite espacios y Unicode. |
| `--description TEXT` | Descripción de la aplicación; utiliza la descripción propuesta por el asistente si se omite. |
| `--author-name TEXT`, `--author-email TEXT` | Autor opcional; un valor vacío omite el campo correspondiente. |
| `--storage` | `local`, `s3`, `azure`, `gcs` o `all`; `local` por defecto. |
| `--default-storage` | Disco activo con `--storage all`: `local`, `s3`, `azure` o `gcs`; `local` por defecto. |
| `--database` | `sqlite`, `mysql`, `pgsql`, `oracle`, `sqlserver`, `redshift` o `all`; `sqlite` por defecto. |
| `--default-database` | Conexión activa con `--database all`: cualquiera de las concretas anteriores; `sqlite` por defecto. |
| `--git` / `--no-git` | Inicializar Git u omitirlo. Sin flags, se pregunta en modo interactivo y se omite sin interacción. |
| `--migrate` / `--no-migrate` | Preparar las tablas u omitirlo. Sin flags, se pregunta en modo interactivo y se omite sin interacción. |
| `--no-interaction` | Aplicar valores predeterminados sin preguntas ni confirmación. |
| `--no-color` | Deshabilitar colores; también respeta la presencia de `NO_COLOR`, incluso vacío. |
| `--verbose` | Mostrar diagnósticos adicionales del plan sin volcar la salida cruda de los procesos ni secretos. |
| `--help` | Mostrar la ayuda del subcomando y salir. |

Escribe los valores de almacenamiento y base de datos en minúsculas. Un driver predeterminado debe ser concreto: `--default-storage` y `--default-database` no admiten `all`. Si no seleccionas todos los drivers, sólo pueden repetir el driver seleccionado. Utiliza comillas para las rutas con espacios.

### Opciones globales

`--version` muestra la identidad y versión del instalador; se utiliza en la raíz del comando. `--help` muestra la ayuda general antes de `new` y la ayuda de creación después. `--no-color` y `--verbose` se admiten antes o después de `new`.

### Ejemplos sin interacción

API con almacenamiento local, SQLite e inicialización de Git:

```bash
uvx --python 3.14 --from orionis-installer==1.3.0 orionis new service --stack slim_api --no-interaction --git
```

Worker con su cola SQL preparada:

```bash
uvx --python 3.14 --from orionis-installer==1.3.0 orionis new jobs --stack slim_worker --no-interaction --migrate
```

Servidor MCP y aplicación realtime, en directorios distintos:

```bash
uvx --python 3.14 --from orionis-installer==1.3.0 orionis new tools --stack slim_mcp --no-interaction
uvx --python 3.14 --from orionis-installer==1.3.0 orionis new live --stack slim_realtime --no-interaction
```

Todos los drivers en la aplicación completa, con disco local y SQLite activos.

```bash
uvx --python 3.14 --from orionis-installer==1.3.0 orionis new team --stack master --no-interaction --storage all --default-storage local --database all --default-database sqlite
```

Destino personalizado y servicios externos pendientes de credenciales:

```bash
uvx --python 3.14 --from orionis-installer==1.3.0 orionis new analytics --no-interaction --path "./Proyecto con espacios" --description "Servicio de informes" --author-name "Jane Doe" --author-email jane@example.com --storage s3 --database redshift
```

En este modo, Git y las migraciones se omiten salvo que pases `--git` y `--migrate`, respectivamente.

### Drivers y extras instalados

| Selección | Extra de Orionis añadido |
| --- | --- |
| Almacenamiento `local` o base de datos `sqlite` | Ninguno. |
| Almacenamiento `s3`, `azure` o `gcs` | El extra con ese mismo nombre. |
| Almacenamiento `all` | `storage`. |
| Base de datos `mysql`, `pgsql`, `oracle`, `sqlserver` o `redshift` | El extra con ese mismo nombre. |
| Base de datos `all` | `database`. |

Los extras se combinan con los del stack y se deduplican: S3 y Redshift añaden `redshift,s3`; ambas selecciones `all` añaden `database,storage`. Las dependencias de factories ya pertenecen al núcleo del framework. SQL Server requiere además un driver ODBC del sistema; las credenciales, servicios y componentes del sistema no se provisionan al instalar los extras.

## Configuración del entorno

El instalador genera un `.env` mínimo con `APP_NAME`, `APP_KEY`, `DB_CONNECTION`, el destino de la base de datos y `FILESYSTEM_DISK`. Agrupa las variables de cada servicio y separa los bloques con una línea vacía. Las conexiones externas añaden host, puerto y usuario, con valores que debes completar antes de conectarte.

Los esqueletos actuales distribuyen **`.env.reference`** como referencia completa de las variables disponibles. El instalador la conserva y también admite los nombres heredados `.env.example` y `env.example`, que retira después de generar `.env`. Configura la aplicación editando el `.env` generado.

Algunos valores generados para una aplicación local son:

```dotenv
APP_NAME="blog"

DB_CONNECTION="sqlite"
DB_DATABASE="database/database.sqlite"

FILESYSTEM_DISK="local"
```

El archivo incluye además una `APP_KEY` generada para ese proyecto. Blank, Master y Slim MCP añaden `CORS_ALLOW_ORIGINS="list:[]"` para requerir una autorización explícita de los orígenes del navegador que accedan a MCP. Los demás ajustes utilizan los valores de `config/` y del framework hasta que los añadas a `.env`.

`APP_NAME` se escribe como texto legible. Si el nombre parece un número, booleano o valor nulo, se utiliza `str:` para conservar su tipo de texto, por ejemplo `APP_NAME="str:123"`. Los valores entrecomillados utilizan comillas dobles por defecto y comillas simples cuando evitan escapar comillas dobles interiores. Los valores tipados sin comillas conservan su representación.

Los valores literales de conexión pueden utilizar el prefijo `base64:` para conservar exactamente caracteres especiales frente a la interpolación de dotenv. Esa codificación no cifra las credenciales; `.env` contiene los secretos locales y se excluye de Git.

`APP_KEY` se genera con el Python de la aplicación y sin forzar su sustitución. SQLite utiliza una ruta local persistente; se prepara su directorio padre y el archivo se crea cuando la base de datos se utiliza. Para proveedores cloud o bases externas, completa las opciones correspondientes en `.env` usando `.env.reference` y las guías de [almacenamiento](/es/storage/configuration) y [base de datos](/es/database/configuration).

Los valores de caché, colas, sesiones y correo dependen del esqueleto y de la configuración del framework. Slim Worker utiliza una cola en base de datos. Master y SSR utilizan colas síncronas y sesiones en memoria por defecto. El instalador verifica los drivers efectivos, incluidos los heredados del framework cuando falta un archivo de configuración de la aplicación.

### Obtener un stack manualmente

También puedes clonar una rama de la tabla de stacks. Este ejemplo utiliza SSR:

```bash
git clone --branch ssr_1.x --single-branch https://github.com/orionis-framework/skeleton.git portal
cd portal
```

Para obtener un ZIP, abre el enlace de la rama y utiliza **Code → Download ZIP**. Sitúate en la carpeta que contiene `pyproject.toml` y `bootstrap/`. En un clon o ZIP nuevo, prepara `.env` a partir de la referencia según tu terminal.

```bash
# macOS / Linux
cp .env.reference .env
```

```powershell
# Windows PowerShell
Copy-Item .env.reference .env
```

Revisa `APP_NAME`, los servicios de `.env` y los metadatos de `pyproject.toml`. Después instala las dependencias y genera la clave:

```bash
uv sync --python 3.14
uv run orionis key:generate
```

Si usas SQLite, comprueba que exista el directorio padre del archivo configurado antes de migrar. Para la ruta habitual `database/database.sqlite`:

```bash
uv run python -c "from pathlib import Path; Path('database').mkdir(exist_ok=True)"
```

Continúa con las migraciones y el arranque que correspondan a tu variante. La descarga manual conserva los archivos del esqueleto, incluidos los ejemplos de entorno; el clon también conserva su remoto e historial. Las operaciones de configuración y limpieza descritas para el instalador no se ejecutan automáticamente en este procedimiento.

## Primeros pasos después de la instalación

Ejecuta los comandos siguientes desde la raíz de tu aplicación, donde están `pyproject.toml` y `bootstrap/`. Comprueba el entorno y ejecuta las pruebas del esqueleto antes de comenzar a modificarlo.

```bash
uv run --locked python --version
uv run orionis list
uv run orionis tests
```

### Migraciones y datos iniciales

El instalador prepara las tablas cuando aceptas esa acción o proporcionas `--migrate`. Aplica primero `uv run orionis migrate` para las migraciones de aplicación y después los comandos internos requeridos.

| Stack o servicio activo | Comando adicional |
| --- | --- |
| Master o SSR, para sus tablas de autenticación | `auth:migrate` |
| `CACHE_STORE=database` | `cache:migrate` |
| `QUEUE_CONNECTION=database`, incluido el valor inicial de Slim Worker | `queue:migrate` |
| `TASKS_STORE=database` | `schedule:migrate` |
| `SESSION_DRIVER=database` | `session:migrate` |

Slim Realtime omite la preparación si no tiene un directorio de migraciones de aplicación ni servicios con almacenamiento SQL. Los comandos internos crean sus tablas a partir de las definiciones del framework, conservando los datos existentes.

Si omitiste esta fase en Master o SSR, prepara la aplicación y la autenticación con:

```bash
uv run orionis migrate
uv run orionis auth:migrate
```

Para Slim Worker, el almacenamiento inicial de la cola necesita:

```bash
uv run orionis migrate
uv run orionis queue:migrate
```

**El instalador no ejecuta seeders ni crea usuarios administrativos de ejemplo.** Para cargar datos iniciales, revisa primero los seeders de la aplicación y adapta sus credenciales; solicita su ejecución explícitamente después de preparar las tablas:

```bash
uv run orionis seed
```

La preparación de una base externa requiere una conexión completa y accesible. Redshift admite migraciones de esquema compatibles. Las tablas internas de autenticación, los seeders con seguimiento y el almacenamiento SQL de caché, sesiones, colas y scheduler requieren restricciones efectivas que Redshift no ofrece. Revisa la [compatibilidad de dialectos](/es/database/dialects-and-production) antes de elegirlo para esos servicios. Consulta [Migraciones](/es/database/migrations) y [Seeders](/es/database/seeders) para sus contratos. Los flujos de cuenta que envían mensajes también requieren configurar [Correo](/es/mail).

### Iniciar y comprobar la aplicación

Para Master, SSR, Slim API, Slim MCP o Slim Realtime:

```bash
uv run orionis serve
```

El servidor de desarrollo escucha por defecto en [http://127.0.0.1:8000](http://127.0.0.1:8000). Puedes comprobar [http://127.0.0.1:8000/up](http://127.0.0.1:8000/up) y continuar según el stack:

| Stack | Primer uso |
| --- | --- |
| Master o SSR | Abre `/`; prepara las tablas antes de utilizar la autenticación. |
| Slim API | Solicita `/api/example` para probar el endpoint JSON. |
| Slim MCP | Conecta un cliente MCP a `http://127.0.0.1:8000/mcp`; incluye ejemplos de herramienta, recurso y prompt. |
| Slim Realtime | Conecta un cliente WebSocket a `/ws/echo` o utiliza el hub `/realtime/echo`. |

Para usar el Inspector con Slim MCP, autoriza su origen en `.env` y reinicia el servidor.

```dotenv
CORS_ALLOW_ORIGINS="list:['https://inspector.orionis-framework.com']"
```

Conecta [Orionis Inspector](https://inspector.orionis-framework.com/) al endpoint MCP. Consulta [Servidores MCP](/es/mcp) para los clientes y las opciones del protocolo.

Blank te permite comenzar revisando los comandos y añadiendo tus rutas:

```bash
uv run orionis list
```

También puedes ejecutar `uv run orionis serve` en Blank y comprobar `/up`; la plantilla no incluye una página de negocio en `/`.

Slim Worker trabaja mediante procesos de consola. Después de preparar la cola:

```bash
uv run orionis queue:work
```

Si utilizas tareas programadas, ejecuta en otra terminal:

```bash
uv run orionis schedule:work
```

Estos procesos no requieren iniciar `serve`. Consulta [Colas](/es/queues) y [Scheduler](/es/console/task-scheduling) para configurarlos.

Detén los procesos de desarrollo con Ctrl+C. Para cambiar el puerto HTTP o la dirección de escucha:

```bash
uv run orionis serve --host 127.0.0.1 --port 8001
```

Consulta las [opciones de `serve`](/es/console/built-in-application#command-serve), [Crear y arrancar una aplicación](/es/getting-started/quick-start) y el [ciclo de vida](/es/application/lifecycle) para continuar.

## Consideraciones y recuperación

- **Destinos existentes:** `new` no sobrescribe carpetas y no ofrece `--force`. Utiliza otra ruta o continúa configurando el proyecto existente. Se rechazan enlaces simbólicos, junctions, rutas con `..` y destinos dentro de un workspace de uv heredado.
- **Python y red:** con `UV_PYTHON_DOWNLOADS=never` o `UV_OFFLINE` activo, Python estable 3.14.x debe estar disponible. El modo offline de uv no evita que el instalador necesite descargar el esqueleto desde GitHub.
- **Configuración aislada:** se rechaza un `UV_CONFIG_FILE` no vacío. Se conservan los ajustes admitidos de red, certificados e índices de uv; los servicios de la aplicación se configuran en su propio `.env`.
- **Bloqueos temporales en Windows:** la escritura de `.env` y la colocación final de los archivos reintentan fallos transitorios de acceso o bloqueo hasta cinco veces. Un error persistente se informa y detiene esa operación.
- **Fallos antes de colocar el proyecto:** se limpia únicamente el directorio temporal de esa instalación. Si los archivos ya están en el destino final, se conservan y se muestran pasos de recuperación.
- **Fallos de Git o migraciones:** el proyecto se conserva. Una migración fallida puede haber aplicado cambios; revisa la base antes de reintentar. No se ejecutan rollback automático ni `migrate:fresh`.

Para recuperar un proyecto conservado, corrige primero la causa indicada y ejecuta dentro de su carpeta:

```bash
uv sync --python 3.14
uv run orionis key:generate
```

La generación de clave conserva una existente; no necesita `--force`. Revisa las migraciones pendientes antes de iniciar la aplicación. Para problemas de configuración o caché, consulta [Configuración](/es/application/configuration) y [Directorios y caché de arranque](/es/application/paths-and-caching).

### Códigos de salida

| Código | Significado |
| --- | --- |
| `0` | Creación y acciones solicitadas completadas u omitidas; también al rechazar la confirmación. Puede haber configuración externa pendiente. |
| `1` | Fallo crítico al descargar, configurar, colocar los archivos o instalar dependencias. |
| `2` | Argumentos inválidos, requisitos ausentes o incompatibilidad detectada. |
| `3` | Proyecto creado, pero falló una operación final solicitada de Git o migraciones. |
| `130` | Cancelación del usuario o fin de la entrada interactiva. |
