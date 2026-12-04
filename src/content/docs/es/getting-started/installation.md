---
title: "Instalación y primer proyecto"
description: "Crea tu primer proyecto de Orionis con el instalador oficial, ejecuta las pruebas de ejemplo y elige entre los siete stacks de aplicación."
editUrl: true
lastUpdated: false
---

El instalador oficial descarga la rama del stack elegido, prepara el entorno Python del proyecto y genera la clave de la aplicación. El instalador **1.2.0** puede resolver una versión posterior del framework según el rango de dependencias del stack. Para seguir este manual con **Orionis 1.13.2**, empieza con el [proyecto Blank de esta edición](#obtener-un-stack-manualmente).

## Requisitos previos

- **[uv](https://docs.astral.sh/uv/getting-started/installation/) y [Git](https://git-scm.com/downloads)** disponibles en `PATH`. Git descarga el esqueleto incluso si omites la inicialización del repositorio de tu nueva aplicación.
- **Python 3.14 o superior para ejecutar el instalador.** La aplicación utiliza específicamente **Python estable 3.14.x**. Si falta, uv puede descargarlo según sus políticas de red y descarga. La invocación con `uvx --python 3.14` selecciona también un intérprete compatible para el instalador.
- **Conectividad con GitHub y el índice de paquetes**, y con el servidor de descarga de Python cuando sea necesario.
- **Una carpeta de destino nueva y un directorio padre existente con permisos de escritura.** Se rechaza un destino que ya exista, incluso si está vacío.
- **Una terminal interactiva** para el asistente. En scripts, CI o terminales sin entrada y salida TTY, utiliza `--no-interaction`.

Puedes trabajar en Windows, macOS o Linux y elegir tu editor. El instalador no abre editores al terminar. Los comandos de esta guía no requieren activar manualmente un entorno virtual. En Windows, uv y Git deben resolverse como ejecutables nativos, no mediante envoltorios `.cmd` o `.bat`.

## Instalación y ejecución

### Ejecutar con uvx

En una carpeta con permisos de escritura y fuera de un workspace de uv existente, ejecuta el instalador de PyPI:

```bash
uvx --python 3.14 --from orionis-installer==1.2.0 orionis new blog
```

Para tu primer proyecto, acepta **Blank**, almacenamiento **local** y **SQLite**. Confirma la creación. Puedes omitir la inicialización de Git y las migraciones para este ejemplo. Al finalizar, comprueba el proyecto desde su nueva carpeta:

```bash
cd blog
uv run --locked python -c "from orionis.metadata import VERSION; print(VERSION)"
uv run --locked python -X utf8 -B reactor test
```

El primer comando dentro de `blog` muestra la versión instalada del framework. El esqueleto Blank actual incluye dos pruebas de ejemplo y ambas deben pasar. Continúa con [tu primer endpoint](/es/getting-started/quick-start) para iniciar el servidor y abrir `/up`.

La versión de `--from` selecciona el instalador. El esqueleto declara en `pyproject.toml` el requisito de versión del framework y `uv.lock` registra la versión resuelta para esa aplicación. Guarda ambos archivos en el control de versiones y mantén `.env` privado. Si prefieres gestionar el entorno y las dependencias por tu cuenta, sigue la [instalación manual](#obtener-un-stack-manualmente).

En CI, utiliza `uvx --python 3.14 --from orionis-installer==1.2.0 orionis new blog --stack blank --no-interaction` en una carpeta nueva. En modo interactivo puedes omitir `blog` para que el asistente te pregunte el nombre.

Para comprobar el propio instalador o consultar las opciones de creación, ejecuta:

```bash
uvx --python 3.14 --from orionis-installer==1.2.0 orionis --version
uvx --python 3.14 --from orionis-installer==1.2.0 orionis new --help
```

El comando de versión muestra `orionis-installer 1.2.0`.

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

Comprueba que `orionis --version` identifica a `orionis-installer`. El framework también puede proporcionar un ejecutable llamado `orionis`; la forma explícita con `uvx --from orionis-installer` selecciona el instalador. Dentro de la aplicación, utiliza `uv run python -B reactor ...` para sus comandos.

## Stacks disponibles

Los **siete stacks** proceden del [repositorio oficial de esqueletos](https://github.com/orionis-framework/skeleton). El instalador descarga únicamente la rama seleccionada; si falla, se detiene sin cambiar a otra variante.

| Valor de `--stack` | Nombre en el asistente | Punto de partida | Rama |
| --- | --- | --- | --- |
| `master` | Full application | Autenticación web, panel y perfil. Registra tus endpoints en `routes/api.py` o elige Slim API para empezar con un endpoint JSON funcional. | [master](https://github.com/orionis-framework/skeleton/tree/master) |
| `blank` | Blank | Base mínima para construir desde cero, con archivos de rutas preparados y sin funcionalidades de negocio iniciales. **Es el valor predeterminado.** | [blank_1.x](https://github.com/orionis-framework/skeleton/tree/blank_1.x) |
| `ssr` | Server-rendered web | Aplicación web con renderizado de vistas, autenticación y rutas de consola. | [ssr_1.x](https://github.com/orionis-framework/skeleton/tree/ssr_1.x) |
| `slim_api` | Slim API | API HTTP con endpoint JSON de ejemplo y configuración de base de datos. | [slim_api_1.x](https://github.com/orionis-framework/skeleton/tree/slim_api_1.x) |
| `slim_mcp` | Slim MCP | Servidor MCP HTTP con ejemplos de herramienta, recurso y prompt. | [slim_mcp_1.x](https://github.com/orionis-framework/skeleton/tree/slim_mcp_1.x) |
| `slim_worker` | Queue worker | Jobs, tareas programadas y comandos de consola. Selecciona una cola persistente para procesar los jobs en un worker separado. | [slim_worker_1.x](https://github.com/orionis-framework/skeleton/tree/slim_worker_1.x) |
| `slim_realtime` | Realtime | Conexiones WebSocket y hub de ejemplo. | [slim_realtime_1.x](https://github.com/orionis-framework/skeleton/tree/slim_realtime_1.x) |

El bootstrap de cada variante determina qué rutas se registran. Master y Blank incluyen archivos para web, API, consola, WebSocket y AI; SSR registra web, API y consola; Slim API registra API; Slim MCP registra AI; Slim Worker registra consola; Slim Realtime registra WebSocket. Utiliza `/up` para comprobar las variantes HTTP. Slim Worker está orientado a procesos de consola; las rutas internas del framework, como `/up`, pueden aparecer también en su inventario de rutas.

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
2. Actualiza los metadatos y extras de `pyproject.toml`, conservando la restricción de Orionis, la versión de la aplicación y sus grupos de dependencias. Escribe `.python-version` para Python 3.14 y mantiene la aplicación sin empaquetar mediante `tool.uv.package = false`. Si una dependencia utiliza el nombre solicitado, añade `-app` al nombre de distribución hasta obtener uno disponible. `APP_NAME` conserva el nombre que introdujiste.
3. Escribe el `.env` privado con las opciones de aplicación, base de datos y almacenamiento que elegiste. Conserva la referencia completa en `.env.reference`. Ajusta `.gitignore` para los secretos y archivos locales, manteniendo `uv.lock` versionable.
4. Resuelve las dependencias en el directorio temporal y coloca `uv.lock` en el proyecto. En el destino definitivo ejecuta `uv sync --locked` con el intérprete Python 3.14 verificado para crear allí la `.venv`.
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
| `--stack` | Uno de los siete valores de la tabla de stacks; `blank` por defecto. No distingue mayúsculas. |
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

Ejecuta cada ejemplo desde una carpeta con permisos de escritura. Cada comando crea un proyecto independiente.

API con almacenamiento local, SQLite e inicialización de Git:

```bash
uvx --python 3.14 --from orionis-installer==1.2.0 orionis new service --stack slim_api --no-interaction --git
```

Crea dos proyectos independientes con `--migrate`. En SSR se preparan las tablas de aplicación y autenticación. En el worker se incluyen las tablas de colas cuando la plantilla selecciona `QUEUE_CONNECTION=database`.

```bash
uvx --python 3.14 --from orionis-installer==1.2.0 orionis new jobs --stack slim_worker --no-interaction --migrate
uvx --python 3.14 --from orionis-installer==1.2.0 orionis new portal --stack ssr --no-interaction --migrate
```
Servidor MCP y aplicación realtime, en directorios distintos:

```bash
uvx --python 3.14 --from orionis-installer==1.2.0 orionis new tools --stack slim_mcp --no-interaction
uvx --python 3.14 --from orionis-installer==1.2.0 orionis new live --stack slim_realtime --no-interaction
```

Todos los drivers, con disco local y SQLite activos:

```bash
uvx --python 3.14 --from orionis-installer==1.2.0 orionis new team --stack master --no-interaction --storage all --default-storage local --database all --default-database sqlite
```

Destino personalizado y servicios externos pendientes de credenciales:

```bash
uvx --python 3.14 --from orionis-installer==1.2.0 orionis new analytics --no-interaction --path "./Proyecto con espacios" --description "Servicio de informes" --author-name "Jane Doe" --author-email jane@example.com --storage s3 --database redshift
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

El instalador crea **`.env`** con las opciones que elegiste y conserva intacta la **`.env.reference`** completa del esqueleto oficial. Orionis lee `.env` al arrancar. Cuando necesites configurar otra funcionalidad, busca sus variables en la referencia y añade a `.env` las que necesite tu aplicación. Si un esqueleto antiguo solo proporciona `.env.example` o `env.example`, el instalador conserva ese ejemplo como `.env.reference`.

Con almacenamiento local y SQLite, los siete stacks oficiales utilizan los siguientes cinco ajustes. El proyecto del ejemplo se llama `blog`.

| Variable | Valor en el proyecto nuevo |
| --- | --- |
| `APP_NAME` | `blog`, el nombre que introdujiste. |
| `APP_KEY` | Una clave que la aplicación genera para esta instalación. |
| `DB_CONNECTION` | `sqlite`. |
| `DB_DATABASE` | `database/database.sqlite`, relativa a la raíz del proyecto. |
| `FILESYSTEM_DISK` | `local`. |

**Blank, aplicación completa (Master) y Slim MCP** también incluyen `CORS_ALLOW_ORIGINS="list:[]"`. Su archivo `config/mcp.py` define un origen de respaldo para el inspector MCP. La lista vacía explícita deja sin orígenes de navegador de confianza la configuración inicial de MCP. Añade los orígenes exactos de los clientes de confianza cuando habilites el acceso desde el navegador. [Configuración de orígenes de MCP](/es/mcp/stdio-and-configuration#orígenes-http-permitidos).

Puedes comprobar el archivo desde la raíz del proyecto sin mostrar la clave.

```bash
uv run --locked python -c "from dotenv import dotenv_values; env = dotenv_values('.env'); print(sorted(env)); print(bool(env['APP_KEY']))"
```

Con Blank verás seis nombres en orden alfabético y, en la línea siguiente, `True`. Con SSR, Slim API, Slim Worker o Slim Realtime verás los cinco nombres de la tabla. Mantén privado el archivo `.env`. Cada instalación recibe su propia `APP_KEY`, incluso si la referencia contiene una clave de muestra.

**Bases de datos externas.** Si eliges un servidor, el instalador añade `DB_HOST`, `DB_PORT` y `DB_USERNAME` junto a `DB_CONNECTION`. Utiliza `DB_DATABASE` para el nombre de la base o `DB_SERVICE_NAME` para el servicio de Oracle. El instalador escribe `DB_PASSWORD` cuando introduces una contraseña al preparar las migraciones interactivas. En una instalación sin interacción, configura la conexión antes de ejecutar las migraciones. [Configuración de bases de datos](/es/database/configuration).

**Almacenamiento en la nube.** Al elegir un disco de nube, el instalador instala el driver y establece `FILESYSTEM_DISK`. Proporciona las credenciales del servicio en el entorno de despliegue o añade las variables correspondientes de `.env.reference` a tu `.env` privado. Aunque instales todos los drivers, seleccionas un único disco y una única conexión activos. [Configuración del almacenamiento](/es/storage/configuration).

**Otras opciones.** Cuando omites una variable, se aplica el valor predeterminado de la configuración de la aplicación. Por defecto, los trabajos se ejecutan en el proceso que los despacha (`QUEUE_CONNECTION=sync`) y las sesiones se guardan en la memoria del proceso (`SESSION_DRIVER=memory`). Para conservar sesiones entre reinicios, configura un [driver de sesiones persistente](/es/sessions/stores-and-concurrency).

Orionis conserva un nombre como `123` en forma de texto escribiendo `APP_NAME="str:123"`. Los valores de conexión que activarían la interpolación de dotenv pueden llevar el prefijo `base64:` para conservar su texto literal. Protege esos valores como credenciales dondequiera que los guardes. [Configuración tipada del entorno](/es/environment/typed-configuration).

## Primeros pasos después de la instalación

Ejecuta los comandos siguientes desde la raíz de tu aplicación, donde están `pyproject.toml` y `reactor`.

### Migraciones y datos iniciales

El instalador prepara las tablas sólo cuando aceptas esa acción o proporcionas `--migrate`. Aplica primero `reactor migrate` para las migraciones de aplicación y después los comandos internos requeridos:

| Stack o servicio activo | Comando adicional |
| --- | --- |
| Master o SSR, para sus tablas de autenticación | `auth:migrate` |
| `CACHE_STORE=database` | `cache:migrate` |
| `QUEUE_CONNECTION=database` | `queue:migrate` |
| `TASKS_STORE=database` | `schedule:migrate` |
| `SESSION_DRIVER=database` | `session:migrate` |

Slim Realtime omite la preparación si no tiene un directorio de migraciones de aplicación ni servicios con almacenamiento SQL. Los comandos internos crean sus tablas a partir de las definiciones del framework, conservando los datos existentes.

Si omitiste esta fase en Master o SSR, prepara la aplicación y la autenticación con:

```bash
uv run python -B reactor migrate
uv run python -B reactor auth:migrate
```

**El instalador no ejecuta seeders ni crea usuarios administrativos de ejemplo.** Para cargar datos iniciales, revisa primero los seeders de la aplicación y adapta sus credenciales; solicita su ejecución explícitamente después de preparar las tablas:

```bash
uv run python -B reactor seed
```

La preparación de una base externa requiere una conexión completa y accesible. En Redshift, los seeders no están soportados; las migraciones de esquema se ejecutan por separado. Consulta [Migraciones](/es/database/migrations) y [Seeders](/es/database/seeders) para sus contratos. Los flujos de cuenta que envían mensajes también requieren configurar [Correo](/es/mail).

### Iniciar y comprobar la aplicación

Para Master, SSR, Slim API, Slim MCP o Slim Realtime:

```bash
uv run python -B reactor serve
```

El servidor de desarrollo escucha por defecto en [http://127.0.0.1:8000](http://127.0.0.1:8000). Puedes comprobar [http://127.0.0.1:8000/up](http://127.0.0.1:8000/up) y continuar según el stack:

| Stack | Primer uso |
| --- | --- |
| Master o SSR | Abre `/`; prepara las tablas antes de utilizar la autenticación. |
| Slim API | Solicita `/api/example` para probar el endpoint JSON. |
| Slim MCP | Conecta un cliente MCP a `http://127.0.0.1:8000/mcp`; incluye ejemplos de herramienta, recurso y prompt. |
| Slim Realtime | Conecta un cliente WebSocket a `/ws/echo` o utiliza el hub `/realtime/echo`. |

Para Slim MCP, utiliza [Orionis Inspector](https://inspector.orionis-framework.com/) y consulta [Servidores MCP](/es/mcp). Una visita normal del navegador al endpoint no equivale a una petición MCP.

Blank te permite comenzar revisando los comandos y añadiendo tus rutas:

```bash
uv run python -B reactor list
```

También puedes ejecutar `reactor serve` en Blank y comprobar `/up`; la plantilla no incluye una página de negocio en `/`.

Para probar **Slim Worker** con su base de datos SQLite local, edita el valor existente en el `.env` del proyecto:

```dotenv
QUEUE_CONNECTION=database
```

Crea las tablas de colas y comprueba que el worker se conecta y termina al encontrar la cola vacía:

```bash
uv run python -B reactor queue:migrate
uv run python -B reactor queue:work --stop-when-empty
```

Con una base de datos nueva, el worker informa de cero intentos. Ejecuta `uv run python -B reactor queue:work` para seguir escuchando mientras otro proceso [despacha un job](/es/queues).

Si utilizas tareas programadas, ejecuta en otra terminal:

```bash
uv run python -B reactor schedule:work
```

Estos procesos no requieren iniciar `serve`. Consulta [Colas](/es/queues) y [Scheduler](/es/console/task-scheduling) para configurarlos.

Detén los procesos de desarrollo con Ctrl+C. Para cambiar el puerto HTTP o la dirección de escucha:

```bash
uv run python -B reactor serve --host 127.0.0.1 --port 8001
```

Consulta las [opciones de `serve`](/es/console/built-in-application#command-serve), [Crear y arrancar una aplicación](/es/getting-started/quick-start) y el [ciclo de vida](/es/application/lifecycle) para continuar.

## Obtener un stack manualmente

Desde un directorio con permisos de escritura, clona el stack Blank en una carpeta nueva y selecciona la revisión utilizada en esta edición. Su bootstrap ya registra `routes/web.py` y la ruta de salud.

```shell
git clone --single-branch --branch blank_1.x https://github.com/orionis-framework/skeleton.git blog
cd blog
git switch -c blog-app ce85880200c99768451c79b4e4c886ac345cffed
```

Crea `.env` junto a `reactor` con estas dos líneas. La primera asigna el nombre de la aplicación. La segunda deja vacía la lista inicial de orígenes de navegador de confianza para MCP. SQLite y el almacenamiento local utilizan los valores predeterminados del stack. Consulta `.env.reference` cuando necesites otros ajustes.

```dotenv
APP_NAME=blog
CORS_ALLOW_ORIGINS="list:[]"
```

Instala la versión en el entorno del proyecto, genera la clave de la aplicación y ejecuta las dos pruebas de ejemplo:

```bash
uv add --refresh-package orionis --python 3.14 "orionis==1.13.2"
uv run python -B reactor key:generate
uv run python -c "from orionis.metadata import VERSION; print(VERSION)"
uv run --locked python -X utf8 -B reactor test
```

El bootstrap puede generar `APP_KEY` antes de ejecutar `key:generate`. Si el comando indica que la clave ya existe, puedes continuar. Debes ver `1.13.2` y dos pruebas aprobadas. Guarda `pyproject.toml` y `uv.lock` en el control de versiones. Mantén `.env` privado. Continúa con [tu primer endpoint HTTP](/es/getting-started/quick-start). El ejemplo Blank utiliza servicios locales y funciona sin migraciones.

Para otro stack, elige una revisión compatible con tu versión del framework en la [tabla de stacks](#stacks-disponibles), conserva los extras del driver al fijar la versión (por ejemplo, `orionis[pgsql]==1.13.2`) y [prepara las tablas](#migraciones-y-datos-iniciales) si las necesita. Un clon manual conserva el historial y el remoto del esqueleto. El ZIP de la rama en GitHub contiene los mismos archivos sin metadatos Git.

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
uv run --locked python -B reactor key:generate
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
