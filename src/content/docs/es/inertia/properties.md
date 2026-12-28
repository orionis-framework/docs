---
title: "Propiedades y recargas parciales"
description: "Controla qué datos calcula cada petición con props opcionales, diferidas, compartidas y combinables."
editUrl: true
lastUpdated: false
---

**Compatibilidad.** Estas API de páginas están disponibles desde Orionis 1.18.0. La guía usa el [entorno de desarrollo de 1.21.0](/es/inertia).

## Calcula sólo lo autorizado y solicitado

El primer argumento de `render` es el componente final. Cada propiedad puede ser un valor JSON o una función sin argumentos, síncrona o asíncrona. Pasa `load_rows` para posponer el trabajo. Si escribes `load_rows()` lo inicias al construir el diccionario, antes de que Orionis pueda filtrar la selección.

```python
from orionis.http import Response
from orionis.inertia import Inertia, always, defer, once, optional


async def load_rows() -> list[dict]:
    return [{"id": "1", "title": "Atlas"}]


async def catalog(inertia: Inertia) -> Response:
    inertia.share({"site": {"name": "Library"}})
    return await inertia.render("Catalog", {
        "title": "Catalog",
        "rows": load_rows,
        "language": always("en"),
        "help": optional(lambda: "Search by title"),
        "summary": defer(lambda: {"count": 1}, group="stats"),
        "formats": once(["pdf", "csv"], key="formats.v1"),
    })
```

Sustituye la acción `catalog` del [ejemplo inicial](/es/inertia). Trata `help` y `summary` como opcionales en el componente. En la primera carga `summary` se anuncia bajo `deferredProps.stats` y el cliente hace una segunda visita para obtenerla. `help` no se anuncia. Para solicitarla, añade un botón en la página Vue.

```vue
<script setup lang="ts">
import { router } from '@inertiajs/vue3'

defineProps<{ title: string, help?: string, summary?: { count: number } }>()
</script>

<template>
  <main>
    <h1>{{ title }}</h1>
    <p v-if="summary">{{ summary.count }}</p>
    <button @click="router.reload({ only: ['help'] })">Help</button>
    <p v-if="help">{{ help }}</p>
  </main>
</template>
```

`only` selecciona ramas y `except` resta las excluidas. `always` prevalece y `errors` se incluye siempre. Una selección que sólo contiene exclusiones puede incluir propiedades opcionales. Los filtros sólo se aplican si la visita conserva el componente final. Una redirección al login no reutiliza la selección anterior.

Declara cada hoja de `{"profile": {"name": get_name, "photo": get_photo}}` para poder pedir `profile.name` sin calcular la foto. Una función que devuelve un objeto completo se evalúa como unidad. Autoriza y limita todos los campos de la proyección antes de devolverlos.

## Compartidas, diferidas y reutilizadas

Para compartir datos en todas las páginas, crea `app/http/page_data.py` y configura `shared="app.http.page_data.SharedPageData"`. Orionis construye la clase para la petición y admite un método `props` síncrono o asíncrono. Usa nombres únicos. `errors` se reserva para la validación. Si registras `site` aquí, quítalo de `inertia.share` en el ejemplo anterior.

```python
from orionis.http import Request


class SharedPageData:
    def props(self, request: Request) -> dict:
        return {"site": {"name": "Library"}}
```

Cada grupo de `defer` provoca otra petición con permisos y sesión propios. `rescue=True` permite recuperar fallos de conexión o tiempo de espera del productor, anunciando el nombre en `rescuedProps`. Las denegaciones de acceso, cancelaciones y los fallos de representación se propagan. Evita trabajo bloqueante en el bucle de eventos.

`once` permite al cliente recordar un valor. Usa `expires_at` en milisegundos Unix, una clave nueva o `fresh=True` para actualizarlo. Una parcial que lo pide también fuerza su cálculo. Elige datos públicos estables como formatos de archivo. Nunca uses datos recordados para decidir permisos.

<a id="page-translations"></a>

## Comparte traducciones públicas

La guía de [configuración](/es/inertia/configuration) distingue los valores de cada proyecto. En el núcleo, `translations=False` y `translation_groups=()`. Los esqueletos de Vue, React y Svelte activan el catálogo y eligen el grupo `ui`. Para habilitarlo en otro proyecto, define `INERTIA_TRANSLATIONS=True` e `INERTIA_TRANSLATION_GROUPS="list:['ui']"`. Si activas las traducciones sin grupos explícitos, falla la validación.

Para probar el idioma de respaldo, guarda `{"nav":{"skip":"Skip to content","home":"Home"}}` en `resources/lang/en/ui.json` y `{"nav":{"skip":"Saltar al contenido"}}` en `resources/lang/es/ui.json`. Con `APP_LOCALE=es` y `APP_FALLBACK_LOCALE=en`, el mensaje `ui.nav.skip` se muestra en español y `ui.nav.home` en inglés. El [traductor](/es/localization) resuelve el respaldo antes de enviar los mensajes. Mantén los textos privados fuera de los grupos públicos.

Cuando se activa esta opción, Orionis reserva `page.props.i18n` y sus claves hijas. Contiene el idioma activo en `locale`, los idiomas con grupos públicos en `locales` y un mapa plano de claves y textos en `messages`. Las visitas HTML, SSR y parciales usan el mismo catálogo y sus bytes cuentan para `max_page_bytes`. Una página `Error` puede incluirlo incluso antes de autenticar al usuario. Si falla la carga, esa página prescinde del catálogo y conserva el estado HTTP. Tampoco expone propiedades compartidas de la aplicación.

Si el proyecto incluye el [plugin de Orionis](/es/inertia/rendering), elige el ejemplo correspondiente a tu layout. Con un cliente manual puedes leer `page.props.i18n?.messages?.['ui.nav.skip']` desde el objeto de página del adaptador. Muestra cada traducción como texto.

**Vue**

```vue
<script setup lang="ts">
import { useTranslations } from '@orionis-framework/vite-plugin/i18n/vue'
const { __ } = useTranslations()
</script>

<template>
  <a href="#content">{{ __('ui.nav.skip', {}, 'Skip to content') }}</a>
</template>
```

**React**

```tsx
import { useTranslations } from '@orionis-framework/vite-plugin/i18n/react'

export default function SkipLink() {
  const { __ } = useTranslations()
  return <a href="#content">{__('ui.nav.skip', {}, 'Skip to content')}</a>
}
```

**Svelte**

```svelte
<script lang="ts">
  import { useTranslations } from '@orionis-framework/vite-plugin/i18n/svelte'
  const { __ } = useTranslations()
  const label = $derived(__('ui.nav.skip', {}, 'Skip to content'))
</script>

<a href="#content">{label}</a>
```

## Combina páginas de una colección

Dentro de una acción autorizada, pasa estos descriptores a `render`. El servidor devuelve sólo el lote nuevo y el cliente combina las entradas.

```python
from orionis.inertia import deepMerge, merge, scroll

props = {
    "updates": merge([{"id": "8", "title": "Atlas"}], match_on="id"),
    "notes": merge(["new"], prepend=True),
    "settings": deepMerge({"view": {"size": 10}}),
    "files": scroll({
        "data": [{"id": "7", "title": "Maps"}],
        "previousPage": None,
        "currentPage": "first",
        "nextPage": "second",
    }, page_name="files", match_on="id"),
}
```

`merge(..., path="data", match_on="id")` identifica la colección interna. Las identidades deben existir y ser únicas en el lote. `scroll` también acepta un `Paginator` nativo cuyos elementos ya sean datos públicos JSON. Usa nombres de página distintos para listas independientes. Al cambiar de filtro, `router.reload({ reset: ['files'] })` reemplaza los resultados previos.

## Límites de datos

Convierte entidades, fechas, importes y archivos en datos explícitos antes de devolverlos. La salida admite mapas de claves de texto, listas, cadenas, números finitos, booleanos y `None`. Para identificadores superiores a `2^53 − 1` o inferiores a su negativo usa texto. Si eliges `preserve_big_integers=True`, la clave `$bigint` queda reservada y el cliente reenvía estos enteros como texto decimal. Ningún dato privado debe entrar al historial o al servicio SSR.
