---
title: "Explorador de comandos Reactor"
description: "Busca, revisa y ejecuta comandos de Orionis en una terminal interactiva. Cambia el idioma, usa el modo compacto o de texto y recarga comandos del proyecto."
editUrl: true
lastUpdated: false
---

Abre **Reactor** en el directorio de la aplicación que contiene `pyproject.toml` y `bootstrap/app.py`. Desde Orionis 1.21.0 puedes explorar los comandos registrados en esa aplicación y preparar la siguiente ejecución sin salir de la terminal.

```shell
uv run orionis reactor
```

## Prueba un comando de consulta

1. Escribe `about` para filtrar la lista. Usa las flechas para seleccionar el comando que muestra la versión del framework.
2. Pulsa **Enter** para prepararlo. Revisa la firma y la vista previa. Pulsa **Esc** para volver sin ejecutarlo.
3. Vuelve a abrir `about` y pulsa **Enter** desde la vista de revisión para ejecutarlo. Lee la salida y vuelve al explorador.
4. Usa **F6** para encontrar la firma en el historial de la sesión. Pulsa **Esc** para volver o **Ctrl+D** para salir.

También puedes escribir el comando con sus argumentos, por ejemplo `make:http-controller Order --api`. Recorre los campos con **Tab** y **Mayús+Tab**. Usa **Espacio** para activar o desactivar una opción. Este ejemplo crea un archivo si lo ejecutas. Pulsa **Esc** para descartarlo.

## Elige la vista y el idioma

```shell
uv run orionis reactor --help
uv run orionis reactor --compact --lang es
uv run orionis reactor --plain
uv run orionis reactor --lang en
```

| Opción | Comportamiento |
| --- | --- |
| `--help` | Muestra las opciones de la sesión y termina. |
| `--compact` | Muestra un panel. La vista completa necesita al menos 120 columnas y 30 filas. |
| `--plain` | Presenta una lista numerada y solicita la selección por texto en una terminal. |
| `--lang en` o `--lang es` | Selecciona el idioma de la interfaz. El idioma predeterminado es inglés independientemente de `app.locale`. Cada descripción conserva el idioma elegido por quien escribió el comando. |

Si rediriges la entrada **o** la salida, Reactor imprime la lista una vez y termina. Para automatizar una tarea, invoca directamente su firma, por ejemplo `uv run orionis about`.

## Navegación y revisión

| Tecla | Acción |
| --- | --- |
| **F1** o `:help` | Muestra las opciones y los atajos. |
| **F2** o `:view` | Activa o desactiva la vista compacta. |
| **F4** | Fija o quita la selección de favoritos. Escribe `:favorites` para verlos. |
| **F5** o `:reload` | Reinicia la aplicación para detectar cambios en comandos y rutas de consola. |
| **F6** o `:history` | Prepara de nuevo un comando reciente. |
| **F7** al editar o `:isolated <firma>` | Solicita la ejecución en un proceso independiente de la CLI. |
| `:run <firma>` | Prepara un nombre exacto. Usa `:run reactor` si el proyecto define un comando llamado `reactor`. |
| **Esc** | Vuelve a la vista anterior o sale desde la vista principal. |
| **Ctrl+D** o `:exit` | Termina la sesión. |

La primera ejecución de un comando del proyecto y las operaciones de alto impacto, como `db:wipe`, requieren una revisión adicional. En ese diálogo **Enter cancela inicialmente**. Tras comprobar el destino y los argumentos, usa **Tab** y **Enter**, o **F8**, para continuar. El propio comando conserva sus comprobaciones.

El historial guarda hasta 100 firmas con códigos de salida y duración durante la sesión. Omite los valores de los argumentos y la salida de los comandos. Vuelve a proporcionar los argumentos al preparar otra ejecución.

## Interfaces relacionadas

- El [catálogo integrado](/es/console/built-in-commands) cubre 76 firmas nativas. La CLI abre el explorador por separado. La lista activa también refleja los [comandos del proyecto](/es/console/creating-commands) y las [rutas de consola](/es/console/command-routing).
- Usa el [servicio y la fachada Reactor](/es/console/reactor-and-injection) para ejecutar comandos desde Python.
- Un proyecto puede incluir un archivo de compatibilidad llamado `reactor`. Al invocar `uv run python reactor list` mediante ese archivo solicitas un listado. El punto de entrada interactivo es `uv run orionis reactor`.
