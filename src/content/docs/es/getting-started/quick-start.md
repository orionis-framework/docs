---
title: "Crear y arrancar una aplicación"
description: "Completa la instalación, inicia el servidor de desarrollo y abre tu aplicación Orionis en el navegador."
editUrl: true
lastUpdated: false
---

## 1. Instalar el proyecto

Prepara el [proyecto Blank para Orionis 1.13.2](/es/getting-started/installation#obtener-un-stack-manualmente). Incluye el archivo de rutas y utiliza servicios locales. Cuando pasen las dos pruebas de ejemplo, mantén la terminal en el directorio que contiene `reactor` y `pyproject.toml`. Si utilizaste el instalador, comprueba qué versión del framework resolvió con `uv run --locked python -c "from orionis.metadata import VERSION; print(VERSION)"`.

## 2. Iniciar el servidor de desarrollo

Desde la raíz del proyecto generado, inicia el servidor con el entorno del proyecto.

```bash
uv run --locked python -B reactor serve
```

Si ya activaste el entorno del proyecto, el comando instalado `orionis serve` inicia el mismo servidor.

## 3. Acceder a la aplicación

Abre tu navegador y accede a la URL local que aparece en la consola. Por defecto, la dirección es [http://localhost:8000](http://localhost:8000). Si la consola muestra una dirección diferente, utiliza esa dirección.

En el stack Blank, abre `/up` para consultar la ruta de salud. La primera ruta que añadirás abajo es `/greeting`. Es normal recibir 404 en `/` hasta que registres una página de inicio.

:::note[Migraciones y seeders]
Las migraciones preparan la estructura de la base de datos y los seeders cargan datos iniciales. Pueden necesitarse antes de utilizar funciones que dependan de esas tablas o datos. Consulta [migraciones y datos iniciales](/es/getting-started/installation#migraciones-y-datos-iniciales) en el manual de instalación.
:::

## Devolver JSON desde un controlador

En un proyecto con rutas HTTP, crea `app/http/controllers/greeting_controller.py`. El controlador recibe la aplicación configurada en el parámetro de su acción.

```python
from orionis import IApplication
from orionis.http import JSONResponse


class GreetingController:
    async def show(self, app: IApplication) -> JSONResponse:
        return JSONResponse({"message": "Hello", "app": app.config("app.name")})
```

En el archivo de rutas web registrado con `withRouting(web=...)`, normalmente `routes/web.py`, añade esta ruta en el nivel del módulo. Tras guardar ambos archivos, pulsa Ctrl+C en la terminal del servidor y vuelve a ejecutar el mismo comando `serve`.

```python
from app.http.controllers.greeting_controller import GreetingController
from orionis.support.facades import Route

Route.get("/greeting", [GreetingController, "show"])
```

Abre `/greeting` en el servidor local. El objeto JSON contiene `"message": "Hello"` y el nombre de la aplicación configurado en `config/app.py`. El contenedor proporciona `IApplication` al invocar la acción. Continúa con [parámetros y nombres de rutas](/es/http/routing) o con la [validación de datos de la petición](/es/validation/controllers-and-http).

Con el servidor en ejecución, abre otra terminal en la raíz del proyecto y comprueba la respuesta sin un navegador:

```bash
uv run --locked python -c "import json; from urllib.request import urlopen; print(json.load(urlopen('http://127.0.0.1:8000/greeting'))['message'])"
```

El resultado esperado es `Hello`. Si elegiste otro puerto para `serve`, úsalo en la URL.

## Probar el controlador

Detén el servidor con Ctrl+C. Crea `tests/test_greeting.py`. Reactor inyecta la misma aplicación configurada que recibe la acción HTTP. La prueba llama directamente a la acción y comprueba el estado y el cuerpo decodificado.

```python
import json

from app.http.controllers.greeting_controller import GreetingController
from orionis import IApplication
from orionis.test import TestCase


class TestGreeting(TestCase):
    async def testGreeting(self, app: IApplication) -> None:
        response = await GreetingController().show(app)
        self.assertEqual(response.getStatusCode(), 200)
        self.assertEqual(
            json.loads(response.getBody()),
            {"message": "Hello", "app": app.config("app.name")},
        )
```

Ejecuta este comando desde la raíz del proyecto. La opción `-X utf8` de Python permite escribir el informe de pruebas en UTF-8 al redirigir la salida en Windows.

```shell
uv run --locked python -X utf8 -B reactor test --start-dir tests --file-pattern test_greeting.py
```

Debes ver una prueba aprobada. Si ejecutas `uv run --locked python -X utf8 -B reactor test`, se incluyen también las dos pruebas que trae esta revisión de Blank. Consulta cómo [organizar y seleccionar pruebas](/es/testing/writing-and-running-tests).
