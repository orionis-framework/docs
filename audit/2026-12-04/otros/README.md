# Bloques de otros lenguajes de Orionis 1.10.3

El [inventario por bloque](../otros-bloques.tsv) vincula cada ejemplo de las guías EN y ES al commit `67444ea556b98819d42b33dc518e9d6279882e70`. La clave es la página localizada y el ordinal entre sus bloques de lenguajes distintos de Python, en orden de lectura. La columna `línea` señala la primera línea de contenido actual. La línea y la huella originales permiten localizar una corrección aunque cambie la longitud del archivo. Los [totales por módulo](modulos.tsv) suman los dos idiomas.

| Estado | Bloques | Lectura de la evidencia |
| --- | ---: | --- |
| ejecutado | 1.641 | Se observó la operación indicada y se registró su resultado, incluidos los códigos de salida distintos de cero. En un diagrama se produjo el SVG. En una entrada de configuración se observó la carga y validación por el consumidor. Algunas órdenes usan una aplicación desechable, puertos de loopback, identificadores de prueba o una parada acotada. |
| declaración | 4.652 | Se cotejó una firma, una estructura, un contrato o una representación con la fuente, la salida o el consumidor indicados. |
| parcial | 14 | Seis bloques de Linux y ocho de Windows alcanzaron los pasos que permitía el entorno. La columna de condición identifica las transiciones de servicios, los cambios de permisos o las reglas de firewall pendientes. |
| bloqueado | 0 | Esta categoría identifica un bloque cuya operación quedó íntegramente pendiente. |

## Correcciones y pruebas

Esta fase cambió 27 archivos de las guías correspondientes a 14 páginas lógicas. Se corrigieron 113 bloques en 25 archivos. Los otros dos cambios precisan en la prosa el identificador local que recibe `mcp:start`. En la compilación final se cotejaron los 113 ejemplos visibles y el contenido de sus 113 botones de copia contra el Markdown. Astro generó 471 páginas y Pagefind indexó 235 por idioma. La navegación tiene 9.008 destinos internos válidos, y las 5.734 referencias a código Python conservaron su huella y línea. [Comprobador del contenido publicado](sitio_bloques.py)

La revisión de `.env` detectó que la plantilla consume `CORS_ALLOW_ORIGINS` desde HTTP y MCP. Las guías ahora muestran un origen HTTPS explícito que aceptaron ambos constructores. En datos y ORM se ajustaron las firmas de joins, relaciones, fábricas y colecciones. Los dos bloques SQL se ejecutaron en SQLite.

Los dos Dockerfiles generaron imágenes cuyo intérprete devolvió `1.10.3`. Compose inició los servicios, aplicó las migraciones, esperó la comprobación de salud y recargó Caddy. En Debian se instalaron el release y el usuario de servicio y se verificó la unidad con `systemd-analyze verify`. La columna de condición identifica los bloques que necesitan un gestor de servicios activo.

El instalador `orionis-installer==1.2.0` descargó ramas móviles que generaron Orionis 1.13.0. El recorrido manual fijó el starter Blank y la dependencia de Orionis 1.10.3, imprimió la versión y pasó sus dos pruebas. La guía en español incorpora también la receta SSR con migraciones, que ya estaba en la guía inglesa.

## Reproducción

Las dos invocaciones completas del runner de contribución recorrieron 9.861 pruebas cada una. La del ejemplo EN terminó con código 1 tras un error en la sonda HTTP de recarga en vivo y la del ejemplo ES terminó con código 0. Ambas omitieron 46 pruebas. El caso de recarga pasó al repetirse solo con Reactor en otro checkout del tag. La fila EN conserva el error de la ejecución completa.

Los verificadores leen el Markdown de este worktree. Usa Python 3.14 con la distribución 1.10.3 y el código de esa etiqueta. `repetir.py::check_origin` compara la procedencia con el árbol Git. La [lista inicial](iniciales.tsv) contiene los 6.307 identificadores, sus hashes originales y las comprobaciones del corte anterior. Su SHA-256 con saltos de línea LF es `9bef3552fc37be0bbaf71f5970f360648c851385b44900e4b55863e9017b4a28`.

| Familia | Qué se contrasta |
| --- | --- |
| [Datos, ORM y Faker](datos.tsv) | Anotaciones, parámetros, proveedores, locales y SQL contra los catálogos de 1.10.3 y SQLite. |
| [Plataforma](plataforma.tsv) | Firmas, salidas, árboles de archivos, configuración y comandos de aplicación, consola, entorno y pruebas. |
| [Web](web.tsv) | Ejemplos JSON, JavaScript, TypeScript, HTML, Jinja y órdenes de las secciones web, con el testigo o requisito específico de cada fila. [Reproducción del lote web](web.md) |
| [Diagramas](diagramas.tsv) | Mermaid instalado por el lockfile del sitio renderiza cada bloque en Chromium. La [correspondencia con el código](diagramas-fuentes.tsv) identifica la transición o relación de Orionis representada. |
| [Variables de entorno](entornos.tsv) | Se crea un archivo por bloque, se carga con `Env.reload()`, se leen los tipos y se instancian los constructores de configuración del tag que consumen las claves. Las variables del ejemplo de una aplicación pueden ser propias. |
| [Reactor](reactor.tsv) | Se invocan los puntos de entrada de la guía en proyectos Blank temporales, con SQLite y los recursos necesarios para reproducir el caso. La [prueba del scheduler](agenda.tsv) observa la marca de la tarea programada, el apagado y el código de salida. |
| [Instalación y contribución](instalacion.tsv) | Órdenes de uv, instalación de stacks, dependencias opcionales y pruebas de contribución. El instalador y las ramas de los stacks tienen procedencia propia. |
| [Despliegue y HTTP](infraestructura.tsv), [arranque de Reactor](servidor.tsv) y [Windows](windows.tsv) | Granian, Nginx, PowerShell, WinSW, Caddy, configuración cliente y rutas de excepciones, correo y almacenamiento. |
| [Docker](compose.tsv), [Debian](linux.tsv) y [servicios de Linux](linux_servicios.tsv) | Compose usa proyectos e imágenes de ensayo, puertos de loopback y una autoridad TLS local. En Debian se verifican el aprovisionamiento, la edición del secreto de prueba, la unidad y los registros de Nginx y journald. |

Desde la raíz del worktree, con Node 22 o posterior y Chromium instalado para la versión local de Playwright, las comprobaciones por familia admiten reconstrucción independiente. La plantilla Blank usada para Reactor es `ce85880200c99768451c79b4e4c886ac345cffed`. Los verificadores de despliegue reciben la ruta a un Blank preparado con esa revisión y con `orionis==1.10.3` en `pyproject.toml` y `uv.lock`. Los servicios, certificados de ensayo y bases SQLite se crean para la comprobación.

```powershell
& $py -X utf8 -B audit/2026-12-04/otros/datos.py ../framework
& $py -X utf8 -B audit/2026-12-04/otros/plataforma.py ../framework
& $py -X utf8 -B audit/2026-12-04/otros/web.py ../framework
& $py -X utf8 -B audit/2026-12-04/otros/instalacion.py --trabajo $directorioTemporal
& $py -X utf8 -B audit/2026-12-04/otros/entornos.py
& $py -X utf8 -B audit/2026-12-04/otros/diagramas.py $playwrightCore
& $py -X utf8 -B audit/2026-12-04/otros/reactor_otros.py
& $py -X utf8 -B audit/2026-12-04/otros/compose_otros.py $blank1103
& $py -X utf8 -B audit/2026-12-04/otros/infraestructura.py $blank1103
& $py -X utf8 -B audit/2026-12-04/otros/servidor_local.py
& $py -X utf8 -B audit/2026-12-04/otros/linux_contenedor.py $blank1103
& $py -X utf8 -B audit/2026-12-04/otros/linux_servicios.py
& $py -X utf8 -B audit/2026-12-04/otros/windows.py $directorioTemporal
& $py -X utf8 -B audit/2026-12-04/bloques.py
& $py -X utf8 -B audit/2026-12-04/otros/verificar_indices.py
```

La consolidación exige una observación vigente por cada identificador inicial y comprueba la huella del contenido. En despliegue, la fila central apunta al ensayo que alcanzó la operación documentada. También se conservan las observaciones previas de ese bloque en el otro sistema operativo. En la matriz central, `comprobación` y `detalle` conservan el nivel del corte original. Los campos `estado`, `evidencia`, `condición` y `expediente` describen la revisión individual. Las [comprobaciones Python](../ejemplos.tsv) conservan sus propios ordinales y denominadores.

