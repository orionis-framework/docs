---
title: "Rutas y configuración de Inertia"
description: "Separa páginas de API y vistas web, controla la publicación de recursos y configura las opciones de Inertia por aplicación."
editUrl: true
lastUpdated: false
---

**En desarrollo.** Esta guía corresponde a la rama `feature/inertia` de Orionis. La versión 1.17.0 publicada carece de esta integración.

## El archivo de rutas determina el comportamiento

En la [primera página](/es/inertia) usaste un solo archivo. Puedes separar el catálogo y la administración sin mover las vistas clásicas ni cambiar tu API.

```python
app.withRouting(
    api="routes/api.py",
    web="routes/web.py",
    inertia=["routes/catalog.py", "routes/admin.py"],
    health="/up",
    docs="/docs",
)
```

Elige archivos de tu proyecto que existan y no dupliques rutas. Declara también los POST de formularios en los archivos de páginas. Las entradas `inertia` mantienen la sesión web, CSRF e identidad. No admiten `.public()` para omitir estos controles. Un invitado puede ver una página sin middleware de autenticación obligatoria.

Una cabecera `X-Inertia` enviada a una ruta API no altera su respuesta. Las rutas de página conservan semántica web y quedan fuera de la documentación automática del API. Omite `inertia` para desactivar la capacidad. El simple hecho de configurar opciones no abre un cliente de renderizado.

## Opciones y prioridad

Usa una sola llamada a `app.withConfigInertia(...)` antes de `app.create()`. Una dataclass de configuración descubierta por el proyecto tiene prioridad sobre los campos del builder, incluidos los valores por defecto de esa clase. Verifica la configuración efectiva tras recrear las cachés del despliegue.

```python
from orionis.environment import Env

app.withConfigInertia(
    entry=Env.get("INERTIA_ENTRY", "resources/js/app.ts"),
    dev_origin=Env.get("INERTIA_DEV_ORIGIN", "") or None,
    version=Env.get("INERTIA_VERSION", "") or None,
)
```

Estas variables funcionan porque el ejemplo lee el entorno. Si tu plantilla ya tiene `config/inertia.py`, cambia sus opciones y evita duplicar su lectura. En producción deja `INERTIA_DEV_ORIGIN` vacío.

| Opción | Predeterminada | Cuándo cambiarla |
| --- | --- | --- |
| `entry` | `resources/js/app.ts` | Debe coincidir exactamente con la entrada de Vite. Para React usa `resources/js/app.tsx`. |
| `manifest` | `public/build/.vite/manifest.json` | Ruta relativa al proyecto. Las salidas pertenecen a `public/build`. |
| `dev_origin` | `None` | Dirección de desarrollo local con puerto, sin rutas, credenciales ni consulta. |
| `version` | `None` | Se deriva del manifiesto y la entrada. Para distribuir un ID común usa una cadena ASCII imprimible sin espacios de 1 a 256 caracteres. |
| `root_id` | `app` | Mismo identificador en `createInertiaApp` y servidor. |
| `shared` | `None` | Ruta importable de un proveedor de [datos compartidos](/es/inertia/properties). |
| `encrypt_history` | `False` | Pide al cliente cifrar nuevas entradas de historial en un contexto seguro. |
| `preserve_big_integers` | `False` | Activa BigInt para enteros que JavaScript no representa con precisión. |
| `external_origins` | `()` | Orígenes HTTPS exactos para `location`. |
| `ssr_url`, `ssr_required` | `None`, `False` | Activan el [renderizado privado](/es/inertia/rendering) y su política ante fallos. |
| `live`, `devtools` | `False`, `False` | Habilitan por separado datos en vivo y diagnósticos de desarrollo. |
| `max_page_bytes` | `1048576` | Tamaño máximo del JSON codificado. El documento HTML añade etiquetas. |
| `transfer_ttl` | `120` | Segundos de validez de los datos de retorno de un formulario. |

## Redirecciones

Después de mutar usa `inertia.redirect("/catalog")` para volver con GET. `inertia.back(fallback="/catalog")` prefiere una referencia local válida. `inertia.fragment("/catalog#results")` selecciona una sección y `preserve_fragment=True` conserva el fragmento original durante un render.

Para abrir otro documento usa `inertia.location("https://accounts.example/login")` y declara `external_origins=("https://accounts.example",)`. Mantén los destinos bajo tu control. Nunca introduzcas un valor enviado por el visitante directamente en una redirección.
