# Revisión del manual bilingüe de Orionis 1.10.3

Fecha de corte: 4 de diciembre de 2026. Este directorio está fuera de las colecciones de Astro. El [resumen de resultados](resultados.md) identifica el alcance de cada comprobación y los pendientes.

## Fuentes y punto de partida

El [cierre de las 4.504 entradas pendientes](individual/README.md) incluye el desglose por módulo y nivel, las correcciones bilingües y los comandos de reproducción. El [inventario principal](elementos.tsv) incorpora sus resultados y los [expedientes individuales](individual/verificaciones.tsv) conservan los dos destinos y los testigos adicionales cuando los hay. La [revisión de las 36 entradas ambiguas](ambiguas/README.md) recoge la decisión del tag y las cuatro entradas de consumo del formateador.

El [inventario de los 5.734 bloques Python](ejemplos.tsv) reúne la [revisión de los 2.712 bloques que solo tenían análisis estático](ejecucion/README.md) y la [revisión individual de los 3.022 que ya tenían evidencia](previos/README.md). Se puede filtrar por cohorte, página, ordinal y estado. Cada observación remite al código que la produjo.

Los [6.307 bloques de otros lenguajes](otros-bloques.tsv) tienen su propia [guía de reproducción y lectura de la evidencia](otros/README.md). El [desglose por módulo](otros/modulos.tsv) distingue las declaraciones cotejadas, las ejecuciones y los casos con una condición pendiente.

| Fuente | Revisión y decisión |
| --- | --- |
| Manual publicado y origen Git | Ambas portadas identifican 1.10.3. El remoto de docs y su rama `master` apuntaban a `c62e21134591aa186b99f117be779f0049476e7d`. Se creó un worktree separado en `D:\WORKSPACE\ORIONIS_FRAMEWORK\documentation-audit-1.10.3` a ese commit. [Manual](https://docs.orionis-framework.com/en/getting-started/) |
| Directorio de documentación existente | `D:\WORKSPACE\ORIONIS_FRAMEWORK\documentation`, rama `codex/docs-1.9.0-application-examples`, `bd878cec93a86766876d55253e5a4af616ada051`. Sus guías identifican 1.9.0. Las modificaciones, los dos archivos eliminados y las imágenes preexistentes figuran en [estado-inicial.txt](estado-inicial.txt). |
| Núcleo | `D:\WORKSPACE\ORIONIS_FRAMEWORK\framework\orionis`, rama `1.x`, `fa977188a61370f353b9639f536957ae77aa7d7b` (1.13.0), limpio inicialmente. Para verificar el manual se extrajo de ese repositorio la etiqueta `v1.10.3`, commit `67444ea556b98819d42b33dc518e9d6279882e70`. Python 3.14.6 y `uv sync --frozen --all-extras` sobre el árbol temporal. El comprobador valida procedencia, versión y blobs Python contra Git. |
| Instalador y plantillas | Instalador local `main`, etiqueta `v1.2.0`, `0e23db6c373d702f64502977403a7354293f4ac7`. El directorio `skeleton` contiene varios checkouts. Las referencias específicas y las pruebas de la aplicación Blank se registran en la revisión de primeros pasos. |
| Referencia API | La página de metadatos remota normalizada a LF coincide con el HTML del checkout 1.13.0 y difiere del HTML de la etiqueta 1.10.3. SHA-256 del cuerpo descargado: `02c59cedf751712283bbe9a9b1cbe9936a75dc624b1313b21feb6aaaaea0e242`. Para esta edición, las firmas se cotejan con el tag. [Página comparada](https://api.orionis-framework.com/orionis.metadata.framework.html) |
| Índices | El adjunto de la solicitud contenía solo texto. En los adjuntos disponibles no aparecieron copias separadas de los dos JSON. Se compararon las copias del repo 1.9.0, de la rama publicada y el menú HTML servido en EN/ES. 1.10.3 añade los nueve IDs de `http-client`; conserva las 226 entradas anteriores con los mismos campos. El orden, grupos, rutas, idiomas y enlace API de las dos portadas publicadas coincidieron con los índices de `c62e211`. |

## Método y orden

1. Capturar estado Git, instrucciones, ambos índices y copia inmutable del contenido inicial. Instalar desde el lockfile con Node 22.22.1 y ejecutar `npm run build`. La rama publicada define únicamente `dev`, `build` y `preview` en `package.json`.
2. Recuperar como evidencia secundaria la auditoría del **mismo tag** en [7367c73](https://github.com/orionis-framework/docs/tree/7367c730829aa2faf6ab04917c94d57f1dcb546c/audit/1.10.3). Comparar sus fuentes con las actuales antes de reutilizar los resultados. Entre ese commit y la base publicada cambiaron cinco pares de Markdown: introducción, instalación, inicio rápido, entorno y contribución. El catálogo conservó los 235 IDs. Las pruebas históricas se identifican como tales salvo cuando se vuelven a ejecutar.
3. Revisar primero Blank, instalación, arranque, controlador y prueba. En ciclos independientes, revisar construcción desde traducciones y validación, y servicios desde caché y disco. Contrastar las secciones de operación y consola con sus contratos y pruebas. Reservar las páginas de comunidad para una revisión editorial.
4. Comprobar ejemplos acotados por módulo, registrar el resultado de cada ciclo y repetir el análisis global contra el contenido final. Un import resuelto, una coincidencia textual o una prueba unitaria del núcleo tienen distinto alcance que un ejemplo de la guía ejecutado con una aplicación.
5. Construir el sitio final, comprobar rutas/anclas, menús, selector de idiomas y navegación renderizada a dos anchuras. Revisar el diff en los repositorios fuente y conservar los pendientes con la siguiente acción.

## Cómo repetir las pruebas compartidas

Desde este worktree, usar el Python del entorno que instaló la exportación local del tag con su propio lockfile. El primer argumento del comprobador es el repositorio Git del framework; puede estar en otra rama. La comprobación usa su base de objetos para comparar todas las fuentes Python y los stubs importados con la etiqueta.

```powershell
$py = Join-Path $env:TEMP 'orionis-release-67444ea-venv/Scripts/python.exe'
& $py -X utf8 -B audit/2026-12-04/repetir.py ../framework static
& $py -X utf8 -B audit/2026-12-04/repetir.py ../framework platform
& $py -X utf8 -B audit/2026-12-04/repetir.py ../framework faker
foreach ($locale in 'en','es') {
    & $py -X utf8 -B audit/2026-12-04/repetir.py ../framework data $locale
    & $py -X utf8 -B audit/2026-12-04/repetir.py ../framework web $locale
}
npm.cmd run build -- --force
python -B audit/2026-12-04/individual/comprobar_html.py
python -B audit/2026-12-04/sitio.py
python -B audit/2026-12-04/sitio.py --published
```

Los ayudantes históricos se extraen por hash desde Git y trabajan sobre las páginas de este worktree. Se ejecutan en directorios temporales con la configuración de servicios de la aplicación aislada. La opción `--published` compara los dos menús servidos; el recorrido de todos los destinos y anclas se hace sobre el build local. Para continuar, comprueba el commit de cada fuente y el estado Git antes de reutilizar los resultados.

Para reconstruir los índices bidireccionales, se genera primero el inventario sobre el tag, se trazan los ejemplos y se vuelve a materializar la matriz para incorporar la traza. El directorio actual en estos comandos es el worktree de documentación. Los campos `pistas_en` y `pistas_es` conservan candidatos de búsqueda. `destino_revisado` identifica las asignaciones revisadas y `bloques_asociados_por_import_o_uso` utiliza página y línea. `paginas.tsv` incluye el archivo de cada página y la acción respecto de la base publicada.

```powershell
& $py -X utf8 -B audit/2026-12-04/inventario.py ../framework
& $py -X utf8 -B audit/2026-12-04/sonda_llamadas.py ../framework
& $py -X utf8 -B audit/2026-12-04/firmas.py ../framework
& $py -X utf8 -B audit/2026-12-04/inventario.py ../framework
& $py -X utf8 -B audit/2026-12-04/bloques.py
& $py -X utf8 -B audit/2026-12-04/configuracion.py
foreach ($locale in 'en','es') {
    & $py -X utf8 -B audit/2026-12-04/logging_example.py $locale
}
```

Para el recorrido de navegador, iniciar `npm.cmd run preview -- --host 127.0.0.1 --port 43574` en otra terminal después del build. Ejecutar `node audit/2026-12-04/navegador.cjs <ruta-a-playwright-core> http://127.0.0.1:43574` con Chromium instalado para esa versión de Playwright. Un tercer argumento opcional guarda las capturas en el directorio elegido. Detener el preview con Ctrl+C.

Las ocho matrices `*/superficie.tsv` reúnen 3.574 decisiones manuales sin símbolos repetidos. Al cierre se contrastaron sus páginas y anclas en ambas lenguas, las 6.284 rutas de fuente y líneas del inventario frente al tag, y los enlaces relativos del registro de auditoría. Los resultados de cada módulo incluyen sus discrepancias, correcciones y límites. La [matriz inversa de páginas](paginas.tsv) distingue cada variante corregida de las conservadas.

