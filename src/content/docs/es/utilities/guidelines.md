---
title: Consultar la API instalada
description: Busca guías locales de Orionis y verifica la firma de una ruta antes de conectar un controlador.
editUrl: true
lastUpdated: false
---

Antes de registrar una ruta, comprueba la firma disponible en **el entorno de tu aplicación**. Ejecuta los comandos en la raíz del proyecto. Leen los manuales y las declaraciones del paquete sin iniciar el servidor ni cambiar dependencias.

## Verifica una ruta antes de registrarla

```shell
uv run --no-sync python -I -B -m orionis.guidelines --operation Route.get --lang es
```

El encabezado identifica la versión importada y la ubicación del paquete. Comprueba la importación, la declaración de `get(path, action)` y el tipo de retorno `FluentRoute`. En el archivo de rutas HTTP que carga tu aplicación, vincula el método del controlador de la siguiente manera.

```python title="app/http/controllers/store_status.py"
class StoreStatusController:
    async def show(self) -> dict[str, str]:
        return {"store": "open"}
```

```python title="routes/web.py"
from app.http.controllers.store_status import StoreStatusController
from orionis.support.facades import Route

Route.get("/store/status", [StoreStatusController, "show"])
```

Conserva las demás rutas. Inicia el [servidor de desarrollo](/es/getting-started/quick-start) y solicita `GET /store/status` en la dirección del servidor. Debes recibir HTTP 200 y el JSON `{"store":"open"}`. Si tu proyecto utiliza otro [archivo de rutas o prefijo](/es/http/routing), adapta el registro y la URL. La firma por sí sola no confirma que la ruta esté activa.

## Busca y lee el manual

```shell
uv run --no-sync python -I -B -m orionis.guidelines --find Route.get --module support --lang es
uv run --no-sync python -I -B -m orionis.guidelines http/docs/es/README.md --lines 1:20
```

| Objetivo | Argumentos |
| --- | --- |
| Abrir el índice de fuentes | Ejecuta el módulo sin argumentos |
| Buscar una declaración pública exacta | `--operation Clase.metodo`, con `--lang es` o `--lang en` si necesitas elegir el idioma |
| Buscar texto en hasta cinco secciones | `--find TERMINO`, con `--module NOMBRE` para incluir fuentes Python y `--lang es` para español |
| Leer un documento concreto | Usa la ruta relativa al paquete y, si lo necesitas, `--lines INICIO:FIN` para leer hasta 80 líneas con ambos extremos incluidos |

Usa un solo modo de consulta por comando. Si Python no puede importar Orionis, comprueba la instalación del entorno de la aplicación y [sus metadatos](/es/utilities/metadata). Si un nombre es ambiguo, utiliza el nombre completo que aparece en los resultados.
