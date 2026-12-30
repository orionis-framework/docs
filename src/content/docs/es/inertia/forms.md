---
title: "Formularios, sesión y validación"
description: "Valida un formulario sin guardar datos, revisa las respuestas y protege las consultas y envíos."
editUrl: true
lastUpdated: false
---

Parte de una aplicación con [páginas de Inertia](/es/inertia), sesiones y protección CSRF. El ejemplo usa el esqueleto de Vue.

## Envía un título de prueba

En `routes/pages.py` añade un GET y un POST. El esquema limita el título a entre 3 y 80 caracteres. El ejemplo confirma la recepción sin escribir en una base de datos. En una acción real, exige permisos antes de modificar el recurso.

```python
from orionis.http import Response
from orionis.inertia import Inertia
from orionis.schemas import Schema
from orionis.schemas.constraints import MaxLength, MinLength
from orionis.schemas.fields import Field
from orionis.support.facades import Route


class Report(Schema):
    title: Field[str, MinLength(3), MaxLength(80)]


async def reports(inertia: Inertia) -> Response:
    return await inertia.render("Reports")


async def submit(payload: Report, inertia: Inertia) -> Response:
    return inertia.flash("notice", f"Received: {payload.title}").redirect("/reports")


Route.get("/reports", reports)
Route.post("/reports", submit).pageForm(back="/reports", precognition=True)
```

Crea `resources/js/Pages/Reports.vue`. El botón de comprobación valida el campo sin ejecutar la acción. El envío definitivo valida de nuevo.

```vue
<script setup lang="ts">
import { Form, usePage } from '@inertiajs/vue3'

const page = usePage()
</script>

<template>
  <main>
    <Form action="/reports" method="post" v-slot="{ errors, processing, validate }">
      <label for="title">Report title</label>
      <input id="title" name="title" :aria-invalid="!!errors.title" />
      <p role="alert" v-if="errors.title">{{ errors.title }}</p>
      <button type="button" @click="validate('title')">Check title</button>
      <button type="submit" :disabled="processing">Send</button>
    </Form>
    <p role="status" v-if="page.flash?.notice">{{ page.flash.notice }}</p>
  </main>
</template>
```

| Acción en `/reports` | Qué comprobar |
| --- | --- |
| Escribe `A` y comprueba el campo | La sonda `Precognition: true` devuelve `422` JSON con errores. La acción no se ejecuta. |
| Comprueba `Atlas` | `204` sin cuerpo y `Precognition-Success: true`. |
| Envía `A` | `303` al GET registrado. El cliente obtiene `props.errors.title` y mantiene el formulario. |
| Envía `Atlas` | `303` y GET con `props.errors` vacío. El mensaje transitorio se lee en `page.flash.notice`. |

`pageForm` declara una página GET interna para errores. Usa `precognition=True` sólo cuando la acción tiene un único esquema de entrada y las reglas carecen de efectos secundarios. El permiso para validar debe comprobarse en middleware de ruta, incluso si la acción verifica permisos por su cuenta. Para envíos sin sondeo omite esa opción y el botón de comprobación.

Si dos formularios tienen un campo `title`, asigna a cada uno una bolsa diferente, por ejemplo `error-bag="draft"` y `error-bag="published"` en Vue. El cliente envía `X-Inertia-Error-Bag` y el servidor agrupa el error como `props.errors.draft.title`. Usa identificadores cortos con letras ASCII, números, guiones y guiones bajos.

Para rechazos de negocio usa `inertia.withErrors({"title": "Title already exists"}, bag="draft")` antes de devolver `inertia.redirect("/reports")`. Hazlo dentro de la petición que procesa el formulario. Elige la misma bolsa que en el cliente para que cada formulario muestre sus propios errores. Omite `bag` en un formulario sin nombre. El valor predeterminado es `"default"`. La bolsa separa mensajes dentro de la visita y no concede acceso a un recurso.

```python
from orionis.inertia import Inertia


def duplicate_title(inertia: Inertia):
    inertia.withErrors({"title": "Title already exists"}, bag="draft")
    return inertia.back(fallback="/reports")
```

## Autenticación y CSRF

Para exigir identidad de sesión en ambos extremos, sustituye las dos declaraciones de ruta anteriores por las siguientes. Configura el inicio de sesión y comprueba el acceso de la persona al recurso y a la organización antes de devolver datos.

```python
from orionis.auth.middleware import AuthenticateSessionMiddleware

Route.get("/reports", reports).middleware(AuthenticateSessionMiddleware)
Route.post("/reports", submit).middleware(AuthenticateSessionMiddleware).pageForm(
    back="/reports",
    precognition=True,
)
```

Si el usuario pierde la sesión, el [middleware nativo de autenticación](/es/authentication/middleware) aplica la redirección del navegador al destino de inicio de sesión configurado en una página de Inertia compilada. Una petición JSON ordinaria sin autenticar recibe `401`. Prueba ambos recorridos.

Mantén CSRF activo. En un GET de página Orionis prepara la cookie `XSRF-TOKEN` que el cliente oficial puede reenviar al mismo origen en `X-XSRF-TOKEN`. La cookie del ID de sesión debe seguir siendo `HttpOnly`. Usa HTTPS, cookies seguras y un alcance restringido en producción. Si el token vence, vuelve a abrir la página y confirma el estado de la operación antes de reenviar.

El arranque rechaza una sesión sin `HttpOnly` o dos cookies con el mismo nombre. Si una cuenta puede cambiar de organización sin cambiar de identificador, regenera la sesión al cambiar de organización y vuelve a autorizar el recurso. Las entregas temporales se vinculan a la sesión, la identidad y el destino. La aplicación define la organización activa.

## Archivos y mensajes transitorios

Los envíos con archivos usan `multipart/form-data`. Deja que el navegador establezca el delimitador y lee los campos repetidos mediante `await request.form()` y `form.getAll(...)`. Comprueba permisos, tipo, tamaño y contenido. Persiste el archivo autorizado antes del fin de la petición. No confíes en que `_method` cambie el verbo del router.

Los errores y avisos de retorno se asocian a la sesión y al destino con un parámetro efímero `_orionis_visit`. El parámetro puede aparecer en `Location`. Exclúyelo de los registros del proxy, analítica y trazas. No lo incluyas manualmente en tus enlaces. La carga final debe mostrar la URL limpia. Un lote vencido o consumido puede devolver `410`. Sólo una petición puede reclamarlo. Una desconexión posterior puede perder la notificación. Guarda los resultados durables en tu aplicación.

El límite de transferencia es de 16 KiB y su duración predeterminada es de 120 segundos. Envía mensajes breves sin datos confidenciales. Comprueba en [pruebas y despliegue](/es/inertia/testing) los escenarios de dos pestañas, cambio de versión y sesión revocada.

Valida los archivos y los permisos antes de guardar cualquier carga.

```python
from orionis.http import Request
from orionis.http.payload.uploaded_file import UploadedFile


async def uploaded_files(request: Request):
    form = await request.form()
    return [item for item in form.getAll("files") if isinstance(item, UploadedFile)]
```
