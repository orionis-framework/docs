---
title: "Fundamentos de Orionis"
description: "Conoce Orionis Framework y utiliza la aplicación existente, su bootstrap y uv run orionis para desarrollar y ejecutar pruebas."
editUrl: true
lastUpdated: false
---

Orionis es un framework para Python que integra aplicaciones web, APIs, WebSockets, servidores MCP, acceso a datos y procesos de consola. Las guías de funcionalidades parten de una aplicación Orionis ya configurada; incorpora sus componentes a ese proyecto. Su archivo `bootstrap/app.py` configura `Application`, registra las rutas y exporta el objeto `app` que utilizan el servidor y la consola.

**¿Es tu primer proyecto?** [Crea una API con el instalador](/es/getting-started/installation) y [añade un endpoint de cotizaciones](/es/getting-started/quick-start). Conectarás una ruta HTTP, un controlador y un servicio, y escribirás una prueba.

El framework requiere **Python 3.14 o posterior** y el instalador prepara las aplicaciones con Python estable **3.14.x**. Los esqueletos declaran un rango de versiones de Orionis y `uv.lock` registra la versión resuelta. Comprueba la de tu proyecto desde su directorio raíz.

```bash
uv run python -c "from orionis.metadata import VERSION; print(VERSION)"
```

**Explora la consola.** Ejecuta `uv run orionis reactor` para buscar y revisar comandos. El [explorador Reactor](/es/console/reactor) se abre en inglés de forma predeterminada. Usa `--lang es` para ver la interfaz en español.

**Desarrolla la interfaz.** Sigue la [guía de Inertia](/es/inertia) para servir páginas de Vue, React o Svelte desde Python. Para vistas Jinja renderizadas en el servidor, consulta [recursos de Vite](/es/views/vite).

## Consulta la documentación de la versión instalada

Los manuales incluidos en el paquete corresponden al framework instalado en tu proyecto. Ejecuta estos comandos desde su raíz.

```bash
uv run python -m orionis.guidelines --help
uv run python -m orionis.guidelines --find reactor --module console --lang es
uv run python -m orionis.guidelines console/docs/es/built-in-commands.md --lines 23:66
```

Usa `--find` para localizar secciones. Indica la ruta del documento y `--lines` para leer hasta 80 líneas consecutivas. El idioma de búsqueda predeterminado es inglés.

## Explora el framework

**Referencia de API.** Abre [OpenAPI y Swagger UI](/es/openapi) para publicar el contrato de tus rutas en `/openapi.json` y probar peticiones desde `/docs`. Elige las operaciones que verán los clientes y comprueba la validación y la autenticación con tu aplicación.

**Colas.** Con los [jobs únicos](/es/queues/jobs-and-dispatch#jobs-unicos) puedes evitar envíos duplicados. Si un job conserva la clave `unique_id`, el siguiente envío devuelve el mismo UUID. También puedes ajustar `timeout`, `retry_after` y `backoff` [por envío](/es/queues/jobs-and-dispatch#per-job-timing).

## Tu primera sesión de desarrollo

1. Abre la raíz de tu aplicación existente, donde están `pyproject.toml` y `bootstrap/app.py`. Conserva su `.env`, `APP_KEY`, lock de dependencias y registros de bootstrap. Si todavía no tienes una aplicación, sigue [Instalación](/es/getting-started/installation) una vez antes de continuar.
2. Utiliza tu servicio HTTP activo o inicia el servidor local con `uv run orionis serve`. Comprueba la ruta de salud, normalmente `/up`. Consulta las verificaciones de cada plantilla en [Arranque de la aplicación](/es/getting-started/quick-start).
3. Revisa las rutas registradas en `bootstrap/app.py` y configura los servicios que vayas a utilizar mediante `.env` y los archivos tipados de `config/`. Consulta la [configuración de la aplicación](/es/application/configuration).
4. Implementa una ruta, un comando, un job o un servidor MCP según el propósito de tu aplicación. Empieza por [rutas HTTP](/es/http/routing), [consola](/es/console), [colas](/es/queues) o [MCP](/es/mcp).
5. [Escribe y ejecuta pruebas](/es/testing/writing-and-running-tests) para tus cambios con los datos y servicios que necesite tu aplicación.

Utiliza **`uv run orionis ...`** desde la raíz de la aplicación para ejecutar el CLI del framework en el entorno del proyecto.

```bash
uv run orionis list
uv run orionis tests
```

La creación de proyectos corresponde a [Instalación](/es/getting-started/installation). Las demás guías se ejecutan dentro del proyecto existente. Los esqueletos también incluyen `reactor` como lanzador de compatibilidad mediante `uv run python reactor ...`; prefiere el CLI nativo mostrado arriba.

## Descripción general

`from orionis import Application` importa la clase que extiende el contenedor de inyección de dependencias. La instancia configurada en `bootstrap/app.py` coordina la configuración, los servicios, las rutas y el ciclo de vida. El CLI carga esa instancia y despacha el comando solicitado. El servidor HTTP utiliza sus interfaces ASGI o RSGI.

El esqueleto define qué capacidades se habilitan mediante sus registros de bootstrap. Por ejemplo, una aplicación SSR registra rutas web, API y consola, mientras que Slim Worker registra el programador de tareas y utiliza los comandos de consola sin archivo de rutas. Los drivers opcionales se instalan mediante extras y necesitan su propia configuración y servicios externos cuando corresponda. La guía de [arquitectura y ciclo de vida](/es/getting-started/architecture-and-lifecycle) explica cómo se preparan los servicios y quién controla el arranque y el cierre de cada runtime.

| Ruta de la aplicación | Propósito |
| --- | --- |
| `bootstrap/app.py` | Componer la aplicación y exportar `app`. |
| `app/` | Organizar controladores, comandos, jobs, providers y demás código de la aplicación. |
| `routes/` | Declarar las rutas de los contextos registrados en bootstrap. |
| `config/` | Personalizar la configuración tipada del framework. |
| `.env` y `.env.reference` | Guardar los valores privados del entorno y consultar los ajustes disponibles. |
| `tests/` | Mantener las pruebas de la aplicación. |

Cada esqueleto incluye los directorios que necesita. Los generadores del CLI permiten añadir componentes al proyecto.

## Requisitos

- Una aplicación Orionis existente con su entorno uv y lock de dependencias.
- Python 3.14 o posterior y uv disponibles para ese proyecto.
- Permisos de escritura sobre los archivos y recursos utilizados por la guía elegida.
- Servicios externos y credenciales configurados solo cuando la funcionalidad los requiera.

Mantén `.env` privado y versiona `uv.lock` con el código de tu aplicación para conservar las versiones resueltas.

## Recorrido del módulo

- [Referencia de API: clases, métodos y firmas](https://api.orionis-framework.com/)
- [Arquitectura y ciclo de vida de la aplicación](/es/getting-started/architecture-and-lifecycle)
- [Ciclo de vida y recursos de aplicación](/es/application/lifecycle)
- [Configuración tipada y valores en ejecución](/es/application/configuration)
- [Preparar un despliegue](/es/deployment)
- [Crear y arrancar una aplicación](/es/getting-started/quick-start)
- [Directorios y caché de arranque](/es/application/paths-and-caching)
