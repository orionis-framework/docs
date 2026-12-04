---
title: "Fundamentos de Orionis"
description: "Instala Orionis Framework 1.13.2, ejecuta tu primer endpoint HTTP y crea un comando de consola."
editUrl: true
lastUpdated: false
---

El esqueleto oficial proporciona los archivos iniciales de la aplicación. Elige un stack para tu proyecto o sigue el tutorial de Blank que aparece a continuación. El archivo generado `bootstrap/app.py` conecta la aplicación, el kernel y el contenedor de servicios.

La instalación y los primeros pasos utilizan **Orionis Framework 1.13.2** con Python 3.14 o posterior. Esta versión permite [usar expresiones SQL nativas como valores predeterminados en las migraciones](/es/database/schema-modifiers#columndefinition-defaultraw) y actualiza el formato de los docstrings en los [controladores HTTP generados](/es/http/controllers). Comprueba la versión instalada desde la raíz de la aplicación.

```bash
uv run python -c "from orionis.metadata import VERSION; print(VERSION)"
```

## Tu primera sesión de desarrollo

1. [Crea el proyecto Blank para Orionis 1.13.2](/es/getting-started/installation#obtener-un-stack-manualmente). Fija la revisión del esqueleto y la versión del framework y ejecuta las dos pruebas de ejemplo.
2. [Arranca la aplicación y devuelve JSON](/es/getting-started/quick-start). Abre `/up` en el servidor local para comprobar su estado, añade `/greeting` y verifica que devuelve `Hello`.
3. [Configura la aplicación](/es/application/configuration): utiliza `.env` para los valores de cada entorno y `config/` para los ajustes tipados.
4. [Añade parámetros a una ruta o asígnale un nombre](/es/http/routing). Usa [plantillas](/es/views) para servir HTML junto a tu endpoint JSON.
5. [Escribe y ejecuta una prueba](/es/testing/writing-and-running-tests) antes de incorporar persistencia, autenticación, trabajos en segundo plano, Realtime o MCP.

Ejecuta los comandos de la aplicación desde la carpeta generada que contiene `reactor` y `pyproject.toml`. En la guía de instalación, esa carpeta se llama `blog`.

## Descripción general

`Application` extiende el `Container` de inyección y es el objeto exportado desde `orionis`. Coordina bootstrap, sirve como entrada ASGI/RSGI, despacha CLI, guarda configuración y rutas, carga providers y posee el ciclo de vida.

Foundation también define entidades congeladas para cada subsistema, metadata core inmutable, el servicio de rutas `Directory`, enums y presentación de startup/shutdown. Las aplicaciones lo configuran en `bootstrap/app.py`, llaman `create()` y dejan que servidor HTTP o Reactor dirijan el runtime.

<a id="requisitos"></a>

## Estructura del proyecto

El proyecto generado incluye la raíz de la aplicación, el módulo de arranque y los archivos de rutas. Orionis construye la configuración predeterminada y aplica las dataclasses congeladas que descubre en `config/`. Añade tu propia dataclass allí para [definir una sección de configuración](/es/application/configuration#configuration-own).

Un archivo de rutas registrado en `bootstrap/app.py` debe existir y puede estar vacío. Cuando añadas rutas, importa la fachada desde `orionis.support.facades`, como en el [ejemplo del primer controlador](/es/getting-started/quick-start).

## Recorrido del módulo

- [Referencia de API: clases, métodos y firmas](https://api.orionis-framework.com/) corresponde a la versión vigente del framework. Consulta la implementación de estos ejemplos en el [código de 1.13.2](https://github.com/orionis-framework/framework/tree/v1.13.2/orionis).
- [Arquitectura y ciclo de vida de la aplicación](/es/getting-started/architecture-and-lifecycle)
- [Ciclo de vida y recursos de aplicación](/es/application/lifecycle)
- [Configuración tipada y valores en ejecución](/es/application/configuration)
- [Preparar un despliegue](/es/deployment)
- [Crear y arrancar una aplicación](/es/getting-started/quick-start)
- [Directorios y caché de arranque](/es/application/paths-and-caching)

Consulta también [variables de entorno](/es/environment), [inyección de dependencias](/es/application/container), [HTTP](/es/http) y [comandos de consola](/es/console).
