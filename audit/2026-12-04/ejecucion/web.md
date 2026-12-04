# Ejecución de los ejemplos web de Orionis 1.10.3

La corrida del 4 de diciembre de 2026 registró **242 bloques ejecutados y 114 declaraciones en cada idioma**. Se cotejaron los 712 hashes con el código actual. Las dos corridas completas de las pruebas de protocolo archivadas pasaron. En el resultado final hubo cero filas parciales o bloqueadas.

Desde la raíz de la documentación, con el entorno del tag descrito en `../README.md` y el repositorio de Orionis en un directorio hermano, se puede reproducir la matriz con este comando.

```shell
python -X utf8 -B audit/2026-12-04/ejecucion/web.py ../framework
```

El intérprete debe tener instalada la copia editable del tag `67444ea556b98819d42b33dc518e9d6279882e70`, incluidas las dependencias de desarrollo, los tests y la aplicación de ejemplo de ese árbol. La sonda comprueba el origen del paquete. La opción `--output OTRO.tsv` permite contrastar otra corrida. Cada idioma arranca nuevos procesos y proyectos temporales con SQLite, usuarios de muestra, almacenamiento y correo por archivo. Los clientes HTTP y WebSocket se comunican con la aplicación en memoria.

La selección parte de `iniciales.tsv`. Para las ocho secciones se extrajeron 356 bloques por idioma. El ordinal cuenta todos los bloques Python de la página. El SHA-256 se calcula sobre el código actual extraído, incluyendo su salto de línea final. Los fragmentos que continúan un archivo reciben sus importaciones y definiciones de los bloques de la guía. La recuperación de cuenta usa una plantilla de disposición mínima que expone los dos bloques de Jinja del formulario. Los recursos locales necesarios para cada ejemplo se preparan dentro del proyecto temporal.

| Archivo | Comprobación |
| --- | --- |
| `web.py` | Compila y ejecuta el literal, aísla los registros de rutas y servidores, prepara dependencias de aplicación y reúne las observaciones por página, ordinal y hash. |
| `web_asgi.py` | Instala los controladores y rutas como módulos de aplicación. Envía peticiones HTTP, comprueba códigos y compara respuestas, descargas, eventos, campos de formularios, plantillas y traducciones según la guía. |
| `web_casos.py` | Invoca directamente funciones, métodos y hooks con peticiones, servicios, sesiones, clientes MCP y conexiones WebSocket locales. Para declaraciones comprueba los campos, la configuración, las rutas exportadas o el catálogo compilado. |
| `web_flujos.py` | Valida el contenido del correo, el uso único del enlace de recuperación, entradas válidas y rechazadas, los recursos MCP y el contenido de eventos SSE. |
| `../repetir.py` | Reconstruye un proyecto efímero y enlaza los resultados del saludo HTTP, preferencias de sesión y flash, plantilla Welcome, sala de chat y caso MCP con los mismos bloques actuales. |

Los tiempos observados por `ConnectionTimer.elapsedMs` y los tamaños de algunas respuestas dependen de datos generados durante la ejecución. Para cotejar dos corridas, las claves son página, ordinal y hash del código. El estado y la descripción indican qué efecto se observó.

**Cómo leer la evidencia.** Una fila `ejecutado` describe la invocación y el resultado observado, o las aserciones literales del ejemplo. En las invocaciones directas de controladores y hooks se suministran las dependencias y la identidad indicadas por la sonda. Una fila `declaración` confirma la configuración, importación, esquema o registro que muestra ese bloque. Las filas con peticiones o pruebas de protocolo identifican el proyecto ASGI, el peer o el runner que hizo la llamada. La sonda toma hasta ocho elementos de un generador asíncrono invocado directamente. Cada fila cubre las entradas y ramas que constan en su observación. Los servicios externos, SMTP, navegadores y pruebas de carga quedan fuera de esta ejecución local.
