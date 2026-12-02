---
title: "Crear y arrancar una aplicación"
description: "Completa la instalación, inicia el servidor de desarrollo y abre tu aplicación Orionis en el navegador."
editUrl: true
lastUpdated: false
---

## 1. Instalar el proyecto

Este tutorial parte de una aplicación Blank. Si ya creaste `blog`, abre una terminal en esa carpeta. Para crearla ahora, instala uv y Git y ejecuta el instalador oficial.

```bash
uvx --python 3.14 --from orionis-installer==1.2.0 orionis new blog --stack blank --no-interaction
cd blog
```

El instalador crea `.venv` y un `.env` privado con seis entradas para este proyecto Blank, entre ellas la clave generada y los orígenes de navegador de MCP. Conserva la referencia completa en `.env.reference` para consultar otras opciones. Consulta los requisitos y el recorrido interactivo en [Ejecutar con uvx](/es/getting-started/installation#ejecutar-con-uvx).

## 2. Iniciar el servidor de desarrollo

Desde la raíz del proyecto generado, inicia el servidor con el entorno del proyecto.

```bash
uv run python -B reactor serve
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

En el archivo de rutas web registrado con `withRouting(web=...)`, normalmente `routes/web.py`, añade esta ruta en el nivel del módulo. Reinicia el servidor de desarrollo tras guardar ambos archivos.

```python
from app.http.controllers.greeting_controller import GreetingController
from orionis.support.facades import Route

Route.get("/greeting", [GreetingController, "show"])
```

Abre `/greeting` en el servidor local. El objeto JSON contiene `"message": "Hello"` y el nombre de la aplicación configurado en `config/app.py`. El contenedor proporciona `IApplication` al invocar la acción. Continúa con [parámetros y nombres de rutas](/es/http/routing) o con la [validación de datos de la petición](/es/validation/controllers-and-http).

Con el servidor en ejecución, abre otra terminal en la raíz del proyecto y comprueba la respuesta sin un navegador:

```bash
uv run python -c "import json; from urllib.request import urlopen; print(json.load(urlopen('http://127.0.0.1:8000/greeting'))['message'])"
```

El resultado esperado es `Hello`. Si elegiste otro puerto para `serve`, úsalo en la URL.
